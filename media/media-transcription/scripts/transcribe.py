#!/usr/bin/env python3
"""Turn a local audio or video file into a transcription package.

Two providers, chosen by MEDIA_TRANSCRIPTION_PROVIDER in config.env:
  openrouter  (default) OpenRouter /audio/transcriptions (ElevenLabs Scribe v2
              by default) for words, timestamps and speakers, and a Gemini
              Flash model over /chat/completions for semantic chapters.
  gemini      Google's Gemini API directly: Gemini 3.5 Transcribe through the
              Files and Interactions APIs, and Gemini Flash for chapters.
Standard library only; needs ffmpeg and ffprobe on PATH.

    transcribe.py MEDIA [options]          see --help

Prints one JSON summary line on stdout. Progress and errors go to stderr.
"""

import argparse
import base64
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import NoReturn

SCHEMA_VERSION = "1.1"
GEMINI_API = "https://generativelanguage.googleapis.com"
OPENROUTER_API = "https://openrouter.ai/api/v1"

# An opener that can only make https requests: unlike urlopen it has no file:,
# ftp: or data: handler. It keeps urlopen's proxy, redirect and HTTPError behavior.
_HTTPS_ONLY = urllib.request.OpenerDirector()
for _handler in (urllib.request.ProxyHandler(), urllib.request.UnknownHandler(),
                 urllib.request.HTTPSHandler(), urllib.request.HTTPDefaultErrorHandler(),
                 urllib.request.HTTPRedirectHandler(), urllib.request.HTTPErrorProcessor()):
    _HTTPS_ONLY.add_handler(_handler)
SKILL_DIR = Path(__file__).resolve().parent.parent
TURN_PAUSE_S = 2.0          # a silence this long starts a new turn
CUE_MAX_S, CUE_MAX_CHARS = 6.0, 84
UPLOAD_MAX_BYTES = 25_000_000   # OpenRouter's cap on a base64 audio body for most providers

# Per-provider defaults. config.env sets MEDIA_TRANSCRIPTION_<PROVIDER>_<NAME>;
# an unprefixed MEDIA_TRANSCRIPTION_<NAME> (usually from the environment) overrides it.
DEFAULTS = {
    "openrouter": {"MODEL": "elevenlabs/scribe-v2", "CHAPTER_MODEL": "google/gemini-3.8-flash",
                   "ENV_FILE": "~/.config/openrouter/.env", "CHUNK_SECONDS": "600",
                   "AUDIO_FORMAT": "opus", "ZDR": "true"},
    "gemini": {"MODEL": "gemini-3.5-transcribe", "CHAPTER_MODEL": "gemini-3.8-flash",
               "ENV_FILE": "~/.config/gemini/.env", "CHUNK_SECONDS": "1500", "AUDIO_FORMAT": "flac",
               "PRICE_IN": "2", "PRICE_OUT": "12", "CHAPTER_PRICE_IN": "0.75", "CHAPTER_PRICE_OUT": "3.75"},
}
KEY_NAMES = {"openrouter": ("OPENROUTER_API_KEY", "https://openrouter.ai/settings/keys"),
             "gemini": ("GEMINI_API_KEY", "https://aistudio.google.com/apikey")}
# ffmpeg codec args, file extension, and the format name OpenRouter expects.
AUDIO_FORMATS = {
    "flac": (["-c:a", "flac"], "flac", "flac"),
    "opus": (["-c:a", "libopus", "-b:a", "32k", "-application", "voip"], "ogg", "ogg"),
    "mp3": (["-c:a", "libmp3lame", "-b:a", "48k"], "mp3", "mp3"),
}


def log(msg):
    print(f"media-transcription: {msg}", file=sys.stderr, flush=True)


def die(msg, code=1) -> NoReturn:
    log(msg)
    sys.exit(code)


class ApiError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


# --- config and key ----------------------------------------------------------

def read_env_file(path):
    out = {}
    try:
        for line in Path(path).expanduser().read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            out[k.strip().removeprefix("export ").strip()] = v.strip().strip("\"'")
    except FileNotFoundError:
        pass
    return out


class Config:
    def __init__(self):
        cfg = read_env_file(SKILL_DIR / "config.env")
        cfg.update({k: v for k, v in os.environ.items() if k.startswith("MEDIA_TRANSCRIPTION_")})
        self.raw = cfg
        self.provider = cfg.get("MEDIA_TRANSCRIPTION_PROVIDER", "openrouter").strip().lower()
        if self.provider not in DEFAULTS:
            die(f"MEDIA_TRANSCRIPTION_PROVIDER must be openrouter or gemini, not {self.provider!r}")

    def get(self, name):
        return (self.raw.get(f"MEDIA_TRANSCRIPTION_{name}")
                or self.raw.get(f"MEDIA_TRANSCRIPTION_{self.provider.upper()}_{name}")
                or DEFAULTS[self.provider].get(name))

    def flag(self, name):
        return str(self.get(name)).strip().lower() in ("1", "true", "yes", "on")


def load_key(cfg):
    env_file = cfg.get("ENV_FILE")
    var, url = KEY_NAMES[cfg.provider]
    key = read_env_file(env_file).get(var) or os.environ.get(var)
    if not key:
        die(f"no {var} found in {env_file}. Get a key at {url} "
            f"and add the line {var}=... to that file in an editor (chmod 600).")
    return key


# --- HTTP --------------------------------------------------------------------

class Client:
    base = ""
    name = ""

    def __init__(self, key):
        self.key = key

    def auth(self):
        raise NotImplementedError

    def hint(self, code):
        return ""

    def _req(self, url, body=None, headers=None, method=None, allow=()):
        # The API key goes out as a header, so only send it to this provider's
        # API host, including any upload URL the server hands back.
        if not url.startswith(self.base + "/"):
            die(f"refusing to send the API key to a non-{self.name} URL: {url.split('?')[0]}")
        h = {**self.auth(), **(headers or {})}
        delays = [5, 15, 40]
        while True:
            req = urllib.request.Request(url, body, h, method=method)
            try:
                return _HTTPS_ONLY.open(req, timeout=900)
            except urllib.error.HTTPError as e:
                text = e.read().decode(errors="replace")
                if e.code in (429, 500, 502, 503, 504) and delays:
                    d = delays.pop(0)
                    log(f"HTTP {e.code}, retrying in {d}s")
                    time.sleep(d)
                    continue
                try:
                    text = json.loads(text)["error"]["message"]
                except Exception:
                    text = text[:1500]
                if e.code in allow:
                    raise ApiError(e.code, text) from None
                hint = self.hint(e.code)
                die(f"HTTP {e.code} from {url.split('?')[0]}: {text}" + (f" {hint}" if hint else ""))
            except urllib.error.URLError as e:
                if delays:
                    d = delays.pop(0)
                    log(f"network error ({e.reason}), retrying in {d}s")
                    time.sleep(d)
                    continue
                die(f"network error: {e.reason}")

    def json(self, url, payload=None, method=None, allow=()):
        body = json.dumps(payload).encode() if payload is not None else None
        hdr = {"Content-Type": "application/json"} if body else {}
        return json.load(self._req(url, body, hdr, method, allow))


class Gemini(Client):
    base, name = GEMINI_API, "Gemini"

    def auth(self):
        return {"x-goog-api-key": self.key}

    def upload(self, path, mime):
        size = path.stat().st_size
        start = self._req(f"{GEMINI_API}/upload/v1beta/files",
                          json.dumps({"file": {"display_name": path.name}}).encode(),
                          {"X-Goog-Upload-Protocol": "resumable",
                           "X-Goog-Upload-Command": "start",
                           "X-Goog-Upload-Header-Content-Length": str(size),
                           "X-Goog-Upload-Header-Content-Type": mime,
                           "Content-Type": "application/json"})
        url = start.headers["X-Goog-Upload-URL"]
        with open(path, "rb") as fh:
            f = json.load(self._req(url, fh.read(), {"X-Goog-Upload-Offset": "0",
                                                     "X-Goog-Upload-Command": "upload, finalize"}))["file"]
        for _ in range(120):
            if f.get("state", "ACTIVE") == "ACTIVE":
                return f
            if f.get("state") == "FAILED":
                die(f"Files API could not process {path.name}: {f.get('error')}")
            time.sleep(2)
            f = self.json(f"{GEMINI_API}/v1beta/{f['name']}")
        die("uploaded file never became ACTIVE")

    def delete(self, name):
        try:
            self._req(f"{GEMINI_API}/v1beta/{name}", method="DELETE")
        except SystemExit:
            log(f"could not delete {name}; it expires on its own after 48 hours")

    def interact(self, body):
        return self.json(f"{GEMINI_API}/v1beta/interactions", body)


class OpenRouter(Client):
    base, name = OPENROUTER_API, "OpenRouter"

    def auth(self):
        return {"Authorization": f"Bearer {self.key}"}

    def hint(self, code):
        if code == 401:
            return ("The key in the env file was rejected (revoked, or its account is gone). Create a new one "
                    "at https://openrouter.ai/settings/keys and replace it in that file in an editor.")
        if code == 402:
            return "The OpenRouter account is out of credits: https://openrouter.ai/settings/credits"
        return ""

    def post(self, path, body, allow=()):
        return self.json(f"{OPENROUTER_API}{path}", body, allow=allow)


def openrouter_provider_prefs(cfg, require_parameters=False):
    prefs = {"data_collection": "deny"}
    if cfg.flag("ZDR"):
        prefs["zdr"] = True
    if require_parameters:
        prefs["require_parameters"] = True
    return prefs


# --- media -------------------------------------------------------------------

def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format",
                          "-show_streams", str(path)], capture_output=True, text=True)
    if out.returncode:
        die(f"ffprobe cannot read {path}: {out.stderr.strip()[:300]}")
    info = json.loads(out.stdout)
    kinds = {s.get("codec_type") for s in info.get("streams", [])
             if not s.get("disposition", {}).get("attached_pic")}
    if "audio" not in kinds:
        die(f"{path} has no audio stream, so there is nothing to transcribe")
    return float(info["format"].get("duration") or 0), "video" in kinds


def extract_audio(src, dst, start=None, length=None, codec=("-c:a", "flac")):
    """Mono 16 kHz audio (FLAC by default): small, accepted by the APIs, same for every input."""
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y"]
    if start is not None:
        cmd += ["-ss", f"{start:.3f}"]
    cmd += ["-i", str(src)]
    if length is not None:
        cmd += ["-t", f"{length:.3f}"]
    cmd += ["-map", "0:a:0", "-vn", "-ac", "1", "-ar", "16000", *codec, str(dst)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        die(f"ffmpeg failed: {r.stderr.strip()[:500]}")


def chunk_bounds(audio, duration, target):
    """Cut points near silences so each part stays near the target length (never over 29 minutes)."""
    if duration <= target + 60:
        return [(0.0, duration)]
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "info", "-i", str(audio), "-af",
                        "silencedetect=noise=-35dB:d=0.4", "-f", "null", "-"],
                       capture_output=True, text=True)
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    mids = [(a + b) / 2 for a, b in zip(starts, ends)]
    cuts, pos = [], 0.0
    while duration - pos > target + 60:
        aim = pos + target
        near = [m for m in mids if aim - 120 <= m <= min(aim + 60, pos + 1740)]
        cut = min(near, key=lambda m: abs(m - aim)) if near else aim
        cuts.append(cut)
        pos = cut
    edges = [0.0, *cuts, duration]
    return list(zip(edges[:-1], [b - a for a, b in zip(edges[:-1], edges[1:])]))


# --- transcription: Gemini direct ---------------------------------------------

def gemini_transcribe_body(model, uri, langs):
    tc = {"mode": {"type": "verbatim", "diarization_mode": "speaker",
                   "timestamp_granularities": ["word"]}}
    if langs:
        tc["language_codes"] = langs
    return {"model": model,
            "input": [{"type": "audio", "uri": uri, "mime_type": "audio/flac"}],
            "generation_config": {"transcription_config": tc},
            "store": False}


def secs(v):
    if v is None:
        return None
    return float(str(v).rstrip("s") or 0)


def gemini_words(resp, offset, chunk_index):
    words, texts = [], []
    for step in resp.get("steps", []):
        if step.get("type") != "model_output":
            continue
        for c in step.get("content", []):
            if c.get("type") != "text":
                continue
            texts.append(c.get("text", ""))
            for a in c.get("annotations", []) or []:
                if a.get("type") != "word_info":
                    continue
                s, e = secs(a.get("start_offset")), secs(a.get("end_offset"))
                words.append({"text": a.get("text", "").strip(),
                              "start": round((s or 0) + offset, 3),
                              "end": round((e if e is not None else s or 0) + offset, 3),
                              "api_speaker": a.get("speaker") or "unknown",
                              "chunk": chunk_index})
    return [w for w in words if w["text"]], " ".join(texts)


# --- transcription: OpenRouter -------------------------------------------------

def openrouter_transcribe_body(cfg, model, data_b64, fmt, lang, diarize):
    body = {"model": model, "input_audio": {"data": data_b64, "format": fmt},
            "response_format": "verbose_json", "timestamp_granularities": ["word"],
            "provider": openrouter_provider_prefs(cfg)}
    if diarize:
        body["diarize"] = True
    if lang:
        body["language"] = lang
    return body


def openrouter_words(resp, offset, chunk_index):
    words = []
    for w in resp.get("words") or []:
        kind = w.get("type")
        if kind == "spacing":
            continue
        text = (w.get("word") or w.get("text") or "").strip()
        if not text:
            continue
        spk = w.get("speaker_label") or (f"speaker_{w['speaker']}" if w.get("speaker") is not None else "unknown")
        s, e = float(w.get("start") or 0), w.get("end")
        item = {"text": text, "start": round(s + offset, 3),
                "end": round((float(e) if e is not None else s) + offset, 3),
                "api_speaker": spk, "chunk": chunk_index}
        if kind == "audio_event":
            item["type"] = "event"
        if w.get("confidence") is not None:
            item["confidence"] = round(float(w["confidence"]), 4)
        words.append(item)
    return words, resp.get("text") or ""


def words_from_response(resp, offset, chunk_index, provider):
    if provider == "openrouter":
        return openrouter_words(resp, offset, chunk_index)
    return gemini_words(resp, offset, chunk_index)


def openrouter_language(langs, warnings):
    if not langs:
        return None
    if len(langs) > 1:
        warnings.append(f"OpenRouter takes one language hint; used {langs[0]!r} and ignored "
                        + ", ".join(repr(x) for x in langs[1:]) + ".")
    return langs[0].split("-")[0].lower()


# --- package building --------------------------------------------------------

def hms(t):
    t = int(round(t))
    return f"{t // 3600:02d}:{t % 3600 // 60:02d}:{t % 60:02d}"


def ts(t, sep):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms % 3600000 // 60000:02d}:{ms % 60000 // 1000:02d}{sep}{ms % 1000:03d}"


def is_event(w):
    return w.get("type") == "event"


def assign_speakers(words, names):
    """Package speaker IDs are S1, S2, ... in order of first appearance."""
    ids = {}
    for w in words:
        if w["api_speaker"] not in ids:
            ids[w["api_speaker"]] = f"S{len(ids) + 1}"
        w["speaker"] = ids[w["api_speaker"]]
    speakers = []
    for api, sid in ids.items():
        sw = [w for w in words if w["speaker"] == sid]
        spoken = [w for w in sw if not is_event(w)]
        speakers.append({"id": sid,
                         "label": names.get(sid) or f"Speaker {sid[1:]}",
                         "name": names.get(sid),
                         "api_labels": [api],
                         "word_count": len(spoken),
                         "talk_time_s": round(sum(w["end"] - w["start"] for w in spoken), 1),
                         "first_start": sw[0]["start"]})
    return speakers


def build_turns(words):
    turns = []
    for i, w in enumerate(words):
        prev = words[i - 1] if i else None
        if (not prev or w["speaker"] != prev["speaker"] or w["start"] - prev["end"] > TURN_PAUSE_S
                or w["chunk"] != prev["chunk"] and w["start"] - prev["end"] > 0.5):
            turns.append({"i": len(turns), "speaker": w["speaker"], "start": w["start"],
                          "end": w["end"], "word_range": [i, i], "text": ""})
        t = turns[-1]
        w["turn"] = t["i"]
        t["end"], t["word_range"][1] = w["end"], i
    for t in turns:
        a, b = t["word_range"]
        t["text"] = " ".join(w["text"] for w in words[a:b + 1])
    return turns


CHAPTER_SCHEMA = {
    "type": "object",
    "properties": {"chapters": {"type": "array", "items": {
        "type": "object",
        "properties": {
            "start_turn": {"type": "integer", "description": "Index of the turn where this chapter begins."},
            "title": {"type": "string", "description": "3-8 word topic title, no timestamp."},
            "summary": {"type": "string", "description": "1-2 sentences on what is covered."},
            "keywords": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["start_turn", "title", "summary", "keywords"]}}},
    "required": ["chapters"],
}


def strict_schema(schema):
    """Copy of a JSON schema with additionalProperties: false on every object (strict mode)."""
    if isinstance(schema, dict):
        out = {k: strict_schema(v) for k, v in schema.items()}
        if out.get("type") == "object":
            out["additionalProperties"] = False
        return out
    if isinstance(schema, list):
        return [strict_schema(x) for x in schema]
    return schema


def chapter_prompt(turns, duration):
    lines = "\n".join(f"[{t['i']}] {hms(t['start'])} {t['speaker']}: {t['text']}" for t in turns)
    minutes = max(duration / 60, 0.1)
    guide = ("Use 1-3 chapters." if minutes < 3 else
             f"Aim for roughly one chapter per 3-8 minutes (about {max(2, round(minutes / 5))}), "
             "following real topic shifts rather than equal lengths.")
    return ("Split this transcript into semantic chapters: contiguous sections that each cover one "
            "topic, in order, with no gaps. Each line is '[turn index] HH:MM:SS speaker: text'. "
            f"The first chapter must start at turn 0. {guide} Titles are specific to the content "
            "(not 'Introduction' unless it is one). Keywords are 2-6 searchable terms, names or "
            "products actually said.\n\nTRANSCRIPT\n" + lines)


def make_chapters(client, cfg, model, turns, duration):
    """Returns (chapters, raw response, cost in USD)."""
    prompt = chapter_prompt(turns, duration)
    if isinstance(client, OpenRouter):
        body = {"model": model, "messages": [{"role": "user", "content": prompt}],
                "response_format": {"type": "json_schema", "json_schema": {
                    "name": "chapters", "strict": True, "schema": strict_schema(CHAPTER_SCHEMA)}},
                "provider": openrouter_provider_prefs(cfg, require_parameters=True)}
        resp = client.post("/chat/completions", body)
        try:
            text = resp["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError, TypeError):
            text = ""
        cost = float((resp.get("usage") or {}).get("cost") or 0)
    else:
        body = {"model": model, "input": prompt, "store": False,
                "response_format": {"type": "text", "mime_type": "application/json", "schema": CHAPTER_SCHEMA}}
        resp = client.interact(body)
        text = "".join(c.get("text", "") for s in resp.get("steps", []) if s.get("type") == "model_output"
                       for c in s.get("content", []) if c.get("type") == "text")
        u = resp.get("usage", {})
        cost = (u.get("total_input_tokens", 0) * float(cfg.get("CHAPTER_PRICE_IN"))
                + (u.get("total_output_tokens", 0) + u.get("total_thought_tokens", 0))
                * float(cfg.get("CHAPTER_PRICE_OUT"))) / 1e6
    try:
        raw = json.loads(text)["chapters"]
    except (ValueError, KeyError, TypeError) as e:
        raise RuntimeError(f"chapter model returned unparseable JSON ({e})") from None
    return normalize_chapters(raw, turns, duration), resp, cost


def normalize_chapters(raw, turns, duration):
    seen, chs = set(), []
    for c in sorted(raw, key=lambda c: c.get("start_turn", 0)):
        st = min(max(int(c.get("start_turn", 0)), 0), len(turns) - 1)
        if st in seen:
            continue
        seen.add(st)
        chs.append({"title": c.get("title", "").strip() or "Untitled", "summary": c.get("summary", "").strip(),
                    "keywords": c.get("keywords", []), "start_turn": st})
    if not chs or chs[0]["start_turn"] != 0:
        chs.insert(0, {"title": "Opening", "summary": "", "keywords": [], "start_turn": 0})
        if len(chs) > 1 and chs[1]["start_turn"] == 0:
            chs.pop(0)
    for i, c in enumerate(chs):
        nxt = chs[i + 1]["start_turn"] if i + 1 < len(chs) else len(turns)
        c.update(i=i, start=0.0 if i == 0 else turns[c["start_turn"]]["start"],
                 end=turns[nxt]["start"] if nxt < len(turns) else round(duration, 3),
                 end_turn=nxt - 1)
    return [{k: c[k] for k in ("i", "title", "start", "end", "start_turn", "end_turn", "summary", "keywords")}
            for c in chs]


def single_chapter(turns, duration):
    return [{"i": 0, "title": "Full recording", "start": 0.0, "end": round(duration, 3), "start_turn": 0,
             "end_turn": len(turns) - 1, "summary": "", "keywords": []}]


def cues(words, turns, labels):
    out = []
    for t in turns:
        a, b = t["word_range"]
        cur = []
        for w in words[a:b + 1]:
            if cur and (w["end"] - cur[0]["start"] > CUE_MAX_S
                        or len(" ".join(x["text"] for x in cur)) + len(w["text"]) > CUE_MAX_CHARS):
                out.append(cur)
                cur = []
            cur.append(w)
            if w["text"][-1] in ".?!" and w["end"] - cur[0]["start"] > 2.5:
                out.append(cur)
                cur = []
        if cur:
            out.append(cur)
    res, last = [], None
    for c in out:
        spk = c[0]["speaker"]
        res.append({"start": c[0]["start"], "end": max(c[-1]["end"], c[0]["start"] + 0.5),
                    "speaker": labels[spk], "new_speaker": spk != last,
                    "text": " ".join(w["text"] for w in c)})
        last = spk
    for x, y in zip(res, res[1:]):
        x["end"] = min(x["end"], y["start"])
    return res


def write_captions(pkg, stem, cue_list):
    srt, vtt = [], ["WEBVTT", ""]
    for n, c in enumerate(cue_list, 1):
        prefix = f"{c['speaker']}: " if c["new_speaker"] else ""
        srt += [str(n), f"{ts(c['start'], ',')} --> {ts(c['end'], ',')}", prefix + c["text"], ""]
        vtt += [f"{ts(c['start'], '.')} --> {ts(c['end'], '.')}", f"<v {c['speaker']}>{c['text']}", ""]
    (pkg / f"{stem}.srt").write_text("\n".join(srt))
    (pkg / f"{stem}.vtt").write_text("\n".join(vtt))


def settings_phrase(settings):
    parts = ["verbatim" if settings.get("mode", "verbatim") == "verbatim" else "provider-default mode"]
    if settings.get("diarization", True):
        parts.append("speaker diarization")
    if settings.get("word_timestamps", True):
        parts.append("word timestamps")
    return ", ".join(parts)


def write_markdown(pkg, stem, meta, speakers, turns, chapters):
    labels = {s["id"]: s["label"] for s in speakers}
    L = [f"# {stem}", "",
         f"- **Source:** `{meta['source']['path']}`",
         f"- **Duration:** {hms(meta['source']['duration_s'])}",
         f"- **Transcribed:** {meta['created'][:10]} with `{meta['models']['transcribe']}` "
         f"({settings_phrase(meta.get('settings', {}))})",
         "- **Speakers:** " + ", ".join(f"{s['label']} ({s['id']})" for s in speakers), ""]
    if meta.get("warnings"):
        L += ["> **Note:** " + " ".join(meta["warnings"]), ""]
    L += ["## Chapters", ""]
    for c in chapters:
        L.append(f"{c['i'] + 1}. **{hms(c['start'])}** {c['title']}" + (f": {c['summary']}" if c["summary"] else ""))
    L += ["", "## Transcript", ""]
    by_start = {c["start_turn"]: c for c in chapters}
    for t in turns:
        if t["i"] in by_start:
            c = by_start[t["i"]]
            L += [f"### {hms(c['start'])} · {c['title']}", ""]
        L += [f"**{labels[t['speaker']]}** `[{hms(t['start'])}]`", t["text"], ""]
    (pkg / f"{stem}.transcript.md").write_text("\n".join(L).rstrip() + "\n")


def dump(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def word_record(i, w):
    rec = {"i": i, "text": w["text"], "start": w["start"], "end": w["end"], "speaker": w["speaker"], "turn": w["turn"]}
    if is_event(w):
        rec["type"] = "event"
    if "confidence" in w:
        rec["confidence"] = w["confidence"]
    return rec


def render(pkg, stem, meta, words, chapters, names):
    """Write every derived file from words + chapters. Safe to re-run (--rerender)."""
    for w in words:
        w.pop("speaker", None)
        w.pop("turn", None)
    speakers = assign_speakers(words, names)
    turns = build_turns(words)
    if chapters is None:
        chapters = single_chapter(turns, meta["source"]["duration_s"])
    labels = {s["id"]: s["label"] for s in speakers}
    files = {"transcript_md": f"{stem}.transcript.md", "words": f"{stem}.words.json",
             "speakers": f"{stem}.speakers.json", "chapters": f"{stem}.chapters.json",
             "captions_srt": f"{stem}.srt", "captions_vtt": f"{stem}.vtt"}
    meta["schema_version"] = SCHEMA_VERSION
    head = {"schema_version": SCHEMA_VERSION, "source": meta["source"]["path"],
            "duration_s": meta["source"]["duration_s"]}
    dump(pkg / files["words"], {**head, "time_unit": "seconds",
                                "words": [word_record(i, w) for i, w in enumerate(words)]})
    dump(pkg / files["speakers"], {**head, "speakers": speakers, "turns": turns})
    dump(pkg / files["chapters"], {**head, "model": meta["models"].get("chapters"), "chapters": chapters})
    write_captions(pkg, stem, cues(words, turns, labels))
    meta.update(files=files, counts={"words": sum(1 for w in words if not is_event(w)), "turns": len(turns),
                                     "speakers": len(speakers), "chapters": len(chapters)})
    write_markdown(pkg, stem, meta, speakers, turns, chapters)
    dump(pkg / "manifest.json", meta)
    return meta


# --- main --------------------------------------------------------------------

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def parse_names(s):
    out = {}
    for part in filter(None, (s or "").split(",")):
        if "=" not in part:
            die(f"--speakers expects S1=Name,S2=Name; got {part!r}")
        k, v = part.split("=", 1)
        out[k.strip().upper()] = v.strip()
    return out


def summary(pkg, meta, skipped=False):
    print(json.dumps({"package_dir": str(pkg), "skipped_existing": skipped,
                      "files": {k: str(pkg / v) for k, v in meta["files"].items()},
                      "duration_s": meta["source"]["duration_s"], **meta["counts"],
                      "cost_usd": meta["cost"]["usd"], "warnings": meta.get("warnings", [])}))


def major(version):
    return str(version or "").split(".")[0]


def make_client(cfg):
    key = load_key(cfg)
    return OpenRouter(key) if cfg.provider == "openrouter" else Gemini(key)


def audio_format(cfg):
    if cfg.provider == "gemini":
        return "flac"   # the Files API path is built and tested around FLAC
    name = str(cfg.get("AUDIO_FORMAT")).strip().lower()
    if name not in AUDIO_FORMATS:
        die(f"MEDIA_TRANSCRIPTION_OPENROUTER_AUDIO_FORMAT must be one of {', '.join(AUDIO_FORMATS)}, not {name!r}")
    return name


def transcribe_openrouter(client, cfg, model, part, fmt, lang, state, warnings):
    """One part through /audio/transcriptions. state['diarize'] drops to False if the model refuses it."""
    b64 = base64.b64encode(part.read_bytes()).decode()
    if len(b64) > UPLOAD_MAX_BYTES:
        die(f"a part is {len(b64) / 1e6:.1f} MB after base64, over OpenRouter's 25 MB limit. "
            "Lower MEDIA_TRANSCRIPTION_OPENROUTER_CHUNK_SECONDS or set the audio format to opus.")
    while True:
        body = openrouter_transcribe_body(cfg, model, b64, AUDIO_FORMATS[fmt][2], lang, state["diarize"])
        try:
            return client.post("/audio/transcriptions", body, allow=(400,) if state["diarize"] else ())
        except ApiError as e:
            if "diariz" not in str(e).lower():
                die(f"HTTP {e.code} from {OPENROUTER_API}/audio/transcriptions: {e}")
            state["diarize"] = False
            warnings.append(f"{model} can't label speakers through OpenRouter, so every word is under S1. "
                            "Use a model with diarization (e.g. elevenlabs/scribe-v2) to get speakers.")
            log(f"{model} does not support diarization; retrying without speaker labels")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("media", help="local audio or video file")
    ap.add_argument("-o", "--out", help="package directory (default: <media dir>/<stem>.transcript/)")
    ap.add_argument("-l", "--lang", action="append", default=[],
                    help="BCP-47 language hint, repeatable (default: auto-detect; OpenRouter uses the first only)")
    ap.add_argument("--speakers", help="name speakers, e.g. 'S1=Maya Chen,S2=Sam Ortiz'")
    ap.add_argument("--no-chapters", action="store_true", help="skip the chapter model call")
    ap.add_argument("--rerender", action="store_true",
                    help="rebuild files from the saved raw response (no transcription cost); use with --speakers")
    ap.add_argument("--rechapter", action="store_true", help="with --rerender, also regenerate chapters")
    ap.add_argument("--force", action="store_true", help="re-transcribe even if a package already exists")
    ap.add_argument("--dry-run", action="store_true", help="print the transcribe request body; no API calls")
    args = ap.parse_args()

    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            die(f"{tool} is not installed (Arch: sudo pacman -S ffmpeg; macOS: brew install ffmpeg)")
    src = Path(args.media).expanduser().resolve()
    if not src.is_file():
        die(f"no such file: {src}")
    stem = src.stem
    pkg = Path(args.out).expanduser().resolve() if args.out else src.parent / f"{stem}.transcript"
    cfg = Config()
    provider = cfg.provider
    model, ch_model = cfg.get("MODEL"), cfg.get("CHAPTER_MODEL")
    names = parse_names(args.speakers)
    manifest_path = pkg / "manifest.json"

    if args.dry_run:
        if provider == "openrouter":
            fmt = audio_format(cfg)
            body = openrouter_transcribe_body(cfg, model, f"<base64 {fmt} audio>", AUDIO_FORMATS[fmt][2],
                                              openrouter_language(args.lang, []), True)
            print(json.dumps({"POST": f"{OPENROUTER_API}/audio/transcriptions", "body": body}, indent=2))
        else:
            print(json.dumps(gemini_transcribe_body(model, "<uploaded-file-uri>", args.lang), indent=2))
        return

    if args.rerender:
        if not manifest_path.exists():
            die(f"nothing to rerender: {manifest_path} does not exist")
        meta = json.loads(manifest_path.read_text())
        words = []
        for ch in meta["chunks"]:
            resp = json.loads((pkg / ch["raw"]).read_text())
            words += words_from_response(resp, ch["start"], ch["i"], ch.get("provider", "gemini"))[0]
        old = {s["id"]: s for s in json.loads((pkg / meta["files"]["speakers"]).read_text())["speakers"]}
        names = {**{k: v["name"] for k, v in old.items() if v.get("name")}, **names}
        chapters = json.loads((pkg / meta["files"]["chapters"]).read_text())["chapters"]
        if args.rechapter:
            client = make_client(cfg)
            tmp = [{**w} for w in words]
            assign_speakers(tmp, names)
            chapters, resp, _ = make_chapters(client, cfg, ch_model, build_turns(tmp), meta["source"]["duration_s"])
            dump(pkg / "_raw" / "chapters.json", resp)
            meta["models"]["chapters"] = ch_model
        summary(pkg, render(pkg, stem, meta, words, chapters, names))
        return

    digest = sha256(src)
    if manifest_path.exists() and not args.force:
        meta = json.loads(manifest_path.read_text())
        if (meta.get("source", {}).get("sha256") == digest
                and major(meta.get("schema_version")) == major(SCHEMA_VERSION)):
            log(f"already transcribed (same file hash): {pkg}. Use --force to redo, --rerender to rebuild.")
            summary(pkg, meta, skipped=True)
            return

    duration, has_video = probe(src)
    client = make_client(cfg)
    fmt = audio_format(cfg)
    target = float(cfg.get("CHUNK_SECONDS"))
    pkg.mkdir(parents=True, exist_ok=True)
    (pkg / "_raw").mkdir(exist_ok=True)
    t0 = time.time()
    warnings, words, chunks, usage_in, usage_out, cost = [], [], [], 0, 0, 0.0
    lang = openrouter_language(args.lang, warnings) if provider == "openrouter" else None
    state = {"diarize": True}
    detected = None

    with tempfile.TemporaryDirectory(prefix="media-transcription-") as tmpd:
        tmp = Path(tmpd)
        full = tmp / "audio.flac"
        log(("extracting audio track from video" if has_video else "normalizing audio") + f" ({hms(duration)})")
        extract_audio(src, full)
        bounds = chunk_bounds(full, duration, target)
        if len(bounds) > 1:
            warnings.append(f"Audio was transcribed in {len(bounds)} parts of about {round(target / 60, 1):g} min; "
                            "speaker labels are matched across parts by the API's label and may swap at "
                            + ", ".join(hms(s) for s, _ in bounds[1:]) + ". Spot-check speakers there.")
        codec, ext, _ = AUDIO_FORMATS[fmt]
        for i, (start, length) in enumerate(bounds):
            part = full
            if len(bounds) > 1 or fmt != "flac":
                part = tmp / f"part{i}.{ext}"
                if len(bounds) > 1:
                    extract_audio(full, part, start, length, codec)
                else:
                    extract_audio(full, part, codec=codec)
            log(f"transcribing part {i + 1}/{len(bounds)} with {model}" if len(bounds) > 1
                else f"transcribing with {model}")
            if provider == "openrouter":
                resp = transcribe_openrouter(client, cfg, model, part, fmt, lang, state, warnings)
                u = resp.get("usage") or {}
                cost += float(u.get("cost") or 0)
                usage_in += int(u.get("input_tokens") or 0)
                usage_out += int(u.get("output_tokens") or 0)
                detected = detected or resp.get("language")
            else:
                f = client.upload(part, "audio/flac")
                try:
                    resp = client.interact(gemini_transcribe_body(model, f["uri"], args.lang))
                finally:
                    client.delete(f["name"])
                u = resp.get("usage", {})
                usage_in += u.get("total_input_tokens", 0)
                usage_out += u.get("total_output_tokens", 0) + u.get("total_thought_tokens", 0)
            raw_name = f"_raw/transcribe-{i:02d}.json"
            dump(pkg / raw_name, resp)
            w, text = words_from_response(resp, start, i, provider)
            if not w and text.strip():
                warnings.append(f"Part {i + 1} returned text but no word timestamps.")
            words += w
            chunks.append({"i": i, "start": round(start, 3), "duration_s": round(length, 3), "raw": raw_name,
                           "provider": provider})

    if not words:
        die(f"the API returned no words (silent or non-speech audio?). Raw response: {pkg / '_raw'}")

    if provider == "gemini":
        cost = (usage_in * float(cfg.get("PRICE_IN")) + usage_out * float(cfg.get("PRICE_OUT"))) / 1e6
    meta = {"schema_version": SCHEMA_VERSION, "package": "media-transcription",
            "created": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
            "source": {"path": str(src), "sha256": digest, "size_bytes": src.stat().st_size,
                       "duration_s": round(duration, 3), "had_video": has_video},
            "provider": provider,
            "models": {"transcribe": model, "chapters": None},
            "settings": {"mode": "verbatim" if provider == "gemini" else "provider default",
                         "diarization": state["diarize"], "word_timestamps": True,
                         "language_codes": args.lang, "language_sent": lang, "detected_language": detected,
                         "audio_format": fmt},
            "chunks": chunks, "warnings": warnings}

    chapters = None
    if not args.no_chapters:
        log(f"writing chapters with {ch_model}")
        tmpw = [{**w} for w in words]
        assign_speakers(tmpw, names)
        try:
            chapters, resp, ch_cost = make_chapters(client, cfg, ch_model, build_turns(tmpw), duration)
            dump(pkg / "_raw" / "chapters.json", resp)
            meta["models"]["chapters"] = ch_model
            cost += ch_cost
        except (RuntimeError, SystemExit) as e:
            warnings.append(f"Chapter generation failed ({e}); wrote one chapter covering the whole recording. "
                            "Retry with --rerender --rechapter.")
    meta["cost"] = {"usd": round(cost, 4), "is_estimate": provider == "gemini",
                    "transcribe_tokens": {"input": usage_in, "output": usage_out}}
    meta["seconds"] = round(time.time() - t0, 1)
    summary(pkg, render(pkg, stem, meta, words, chapters, names))


if __name__ == "__main__":
    main()
