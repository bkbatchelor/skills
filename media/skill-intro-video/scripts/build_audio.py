#!/usr/bin/env python3
"""
Synthesize local Kokoro ONNX narration (af_heart), build SRT/VTT captions,
synthesize a subtle procedural ambient music bed + soft UI transition cues,
and export audio/timeline.json + audio/master.wav (48kHz stereo).

Usage:
  build_audio.py <video-folder> --models-dir <models-dir> [--voice af_heart] [--speed 0.98]
  build_audio.py <video-folder> --estimate
"""

from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
from pathlib import Path

SR = 48000
FPS = 30
DEFAULT_VOICE = "af_heart"
DEFAULT_SPEED = 0.98


def parse_script(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    scenes: list[dict] = []
    current: dict | None = None
    body_lines: list[str] = []

    def flush():
        nonlocal current, body_lines
        if current is not None:
            raw = " ".join(
                line.strip()
                for line in body_lines
                if line.strip() and not line.strip().startswith(">")
            )
            current["raw"] = raw
            scenes.append(current)
        current = None
        body_lines = []

    for line in text.splitlines():
        m = re.match(r"^##\s+([a-zA-Z0-9_-]+)(?:\s+\{([^}]+)\})?\s*$", line.strip())
        if m:
            flush()
            name = m.group(1)
            hints_str = m.group(2) or ""
            hints: dict[str, str] = {}
            for tok in hints_str.split():
                if "=" in tok:
                    k, v = tok.split("=", 1)
                    hints[k.strip()] = v.strip()
            current = {"name": name, "hints": hints}
        elif current is not None:
            body_lines.append(line)
    flush()
    return scenes


def split_segments(raw: str) -> list[dict]:
    if not raw.strip():
        return []
    parts = re.split(r"(\[#[a-zA-Z0-9_-]+\])", raw)
    segments: list[dict] = []
    pending_marker: str | None = None
    for part in parts:
        part = part.strip()
        if not part:
            continue
        mm = re.match(r"^\[#([a-zA-Z0-9_-]+)\]$", part)
        if mm:
            pending_marker = mm.group(1)
        else:
            display = re.sub(r"\{([^|{}]+)\|([^|{}]+)\}", r"\1", part)
            spoken = re.sub(r"\{([^|{}]+)\|([^|{}]+)\}", r"\2", part)
            display = re.sub(r"\s+", " ", display).strip()
            spoken = re.sub(r"\s+", " ", spoken).strip()
            segments.append(
                {
                    "marker": pending_marker,
                    "display": display,
                    "spoken": spoken,
                }
            )
            pending_marker = None
    return segments


def estimate_script(script_path: Path, speed: float = DEFAULT_SPEED) -> None:
    scenes = parse_script(script_path)
    total_words = 0
    total_sec = 0.0
    wpm = 152.0 * speed
    for idx, sc in enumerate(scenes):
        segs = split_segments(sc["raw"])
        hints = sc["hints"]
        if not segs:
            dur = max(float(hints.get("min", "4")), 4.4)
            words = 0
        else:
            words = sum(len(seg["spoken"].split()) for seg in segs)
            lead = 0.45 if idx == 0 else 0.38
            gaps = 0.22 * max(0, len(segs) - 1)
            tail = 0.65 + float(hints.get("hold", "0"))
            dur = lead + gaps + (words / wpm) * 60.0 + tail
        total_words += words
        total_sec += dur
        print(f"  {sc['name']:12s} {words:3d} words  ~{dur:5.1f}s")
    mins, secs = divmod(int(round(total_sec)), 60)
    print(f"Total: {total_words} words, estimated ~{mins}:{secs:02d} ({total_sec:.1f}s)")


def resample_linear(samples, src_sr: int, dst_sr: int):
    import numpy as np

    if src_sr == dst_sr or len(samples) == 0:
        return samples.astype(np.float32)
    n_out = int(round(len(samples) * dst_sr / src_sr))
    x_old = np.linspace(0.0, 1.0, len(samples), endpoint=False)
    x_new = np.linspace(0.0, 1.0, n_out, endpoint=False)
    return np.interp(x_new, x_old, samples).astype(np.float32)


def trim_silence(samples, sr: int, thresh: float = 0.004, pad_sec: float = 0.04):
    import numpy as np

    if len(samples) == 0:
        return samples
    above = np.where(np.abs(samples) > thresh)[0]
    if len(above) == 0:
        return samples
    pad = int(pad_sec * sr)
    start = max(0, int(above[0]) - pad)
    end = min(len(samples), int(above[-1]) + pad)
    return samples[start:end]


def fade_edges(samples, sr: int, ms: float = 8.0):
    import numpy as np

    n = min(int(sr * ms / 1000.0), len(samples) // 2)
    if n <= 1:
        return samples
    out = samples.copy()
    ramp = np.linspace(0.0, 1.0, n, dtype=np.float32)
    out[:n] *= ramp
    out[-n:] *= ramp[::-1]
    return out


def split_caption_lines(text: str, max_chars: int = 76) -> list[str]:
    if len(text) <= max_chars:
        return [text]
    sentences = re.split(r"(?<=[.!?])\s+", text)
    chunks: list[str] = []
    buf = ""
    for s in sentences:
        if not buf:
            buf = s
        elif len(buf) + 1 + len(s) <= max_chars:
            buf = f"{buf} {s}"
        else:
            chunks.append(buf)
            buf = s
    if buf:
        chunks.append(buf)

    final: list[str] = []
    for c in chunks:
        if len(c) <= max_chars:
            final.append(c)
        else:
            words = c.split()
            mid = len(c) // 2
            best_i = len(words) // 2
            best_dist = 9999
            acc = 0
            for i, w in enumerate(words[:-1], 1):
                acc += len(w) + (1 if i > 1 else 0)
                dist = abs(acc - mid) - (10 if w.endswith(",") else 0)
                if dist < best_dist:
                    best_dist = dist
                    best_i = i
            final.append(" ".join(words[:best_i]))
            final.append(" ".join(words[best_i:]))
    return final


def fmt_srt_time(t: float) -> str:
    ms = int(round(max(0.0, t) * 1000))
    h, rem = divmod(ms, 3600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def fmt_vtt_time(t: float) -> str:
    return fmt_srt_time(t).replace(",", ".")


def synthesize_ambient_bed(total_samples: int, sr: int):
    import numpy as np

    t = np.arange(total_samples, dtype=np.float64) / sr
    chords = [
        [130.81, 155.56, 196.00, 233.08, 293.66],  # Cm9
        [103.83, 155.56, 196.00, 246.94, 311.13],  # Abmaj7
        [155.56, 196.00, 233.08, 293.66, 349.23],  # Ebmaj7
        [116.54, 174.61, 233.08, 261.63, 293.66],  # Bbadd9
    ]
    chord_dur = 12.0
    left = np.zeros(total_samples, dtype=np.float64)
    right = np.zeros(total_samples, dtype=np.float64)

    n_chords = int(math.ceil((total_samples / sr) / chord_dur)) + 1
    for ci in range(n_chords):
        c_start = ci * chord_dur
        c_end = (ci + 1) * chord_dur
        s0 = max(0, int((c_start - 1.25) * sr))
        s1 = min(total_samples, int((c_end + 1.25) * sr))
        if s1 <= s0:
            continue
        seg_t = t[s0:s1]
        u = np.clip((seg_t - (c_start - 1.25)) / (chord_dur + 2.5), 0.0, 1.0)
        env = np.sin(np.pi * u) ** 1.35

        freqs = chords[ci % len(chords)]
        seg_l = np.zeros(s1 - s0, dtype=np.float64)
        seg_r = np.zeros(s1 - s0, dtype=np.float64)
        for fi, f in enumerate(freqs):
            detune = 0.0022 * (1 if fi % 2 == 0 else -1)
            lfo = 0.85 + 0.15 * np.sin(2.0 * np.pi * (0.09 + 0.02 * fi) * seg_t + fi)
            amp = (0.34 if fi == 0 else 0.16) * lfo
            seg_l += amp * (
                np.sin(2.0 * np.pi * f * (1.0 - detune) * seg_t)
                + 0.18 * np.sin(2.0 * np.pi * (f * 2.0) * (1.0 - detune) * seg_t)
            )
            seg_r += amp * (
                np.sin(2.0 * np.pi * f * (1.0 + detune) * seg_t)
                + 0.18 * np.sin(2.0 * np.pi * (f * 2.0) * (1.0 + detune) * seg_t)
            )
        left[s0:s1] += seg_l * env
        right[s0:s1] += seg_r * env

    sub = 0.12 * np.sin(2.0 * np.pi * 65.41 * t) * (0.7 + 0.3 * np.sin(2.0 * np.pi * 0.05 * t))
    left += sub
    right += sub

    stereo = np.stack([left, right], axis=1)
    peak = np.max(np.abs(stereo)) + 1e-9
    stereo = (stereo / peak).astype(np.float32)

    fi_n = min(int(1.5 * sr), total_samples // 4)
    fo_n = min(int(2.5 * sr), total_samples // 4)
    stereo[:fi_n] *= np.linspace(0.0, 1.0, fi_n, dtype=np.float32)[:, None]
    stereo[-fo_n:] *= np.linspace(1.0, 0.0, fo_n, dtype=np.float32)[:, None]
    return stereo


def add_soft_chime(buf, time_sec: float, sr: int, freq: float = 523.25, gain: float = 0.055):
    import numpy as np

    dur = 0.55
    s0 = int(time_sec * sr)
    n = int(dur * sr)
    s1 = min(len(buf), s0 + n)
    if s1 <= s0 or s0 < 0:
        return
    t = np.arange(s1 - s0, dtype=np.float32) / sr
    attack = np.minimum(1.0, t / 0.015)
    decay = np.exp(-t * 7.5)
    env = attack * decay
    sig_l = env * (0.75 * np.sin(2.0 * np.pi * freq * t) + 0.25 * np.sin(2.0 * np.pi * (freq * 1.5) * t))
    sig_r = env * (0.75 * np.sin(2.0 * np.pi * (freq * 1.003) * t) + 0.25 * np.sin(2.0 * np.pi * (freq * 1.503) * t))
    buf[s0:s1, 0] += gain * sig_l
    buf[s0:s1, 1] += gain * sig_r


def extract_title(script_path: Path) -> str:
    for line in script_path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^#\s+(.+?)\s*$", line.strip())
        if m:
            return m.group(1)
    return script_path.parent.name


def build_audio(root: Path, models_dir: Path, voice: str, speed: float) -> None:
    import numpy as np
    import soundfile as sf
    from kokoro_onnx import Kokoro

    script_path = root / "script.md"
    audio_dir = root / "audio"
    out_dir = root / "out"
    audio_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    print("Loading Kokoro ONNX model...")
    kokoro = Kokoro(
        str(models_dir / "kokoro-v1.0.onnx"),
        str(models_dir / "voices-v1.0.bin"),
    )

    scenes = parse_script(script_path)
    timeline_scenes: list[dict] = []
    voice_chunks: list[np.ndarray] = []
    cursor = 0.0

    for idx, scene in enumerate(scenes):
        name = scene["name"]
        hints = scene["hints"]
        segs = split_segments(scene["raw"])

        scene_start = cursor
        markers_rel: dict[str, float] = {}
        markers_abs: dict[str, float] = {}
        seg_records: list[dict] = []

        if not segs:
            min_dur = float(hints.get("min", "4"))
            dur = max(min_dur, 4.4)
            voice_chunks.append(np.zeros(int(round(dur * SR)), dtype=np.float32))
            cursor += dur
        else:
            lead = 0.45 if idx == 0 else 0.38
            voice_chunks.append(np.zeros(int(round(lead * SR)), dtype=np.float32))
            cursor += lead

            for si, seg in enumerate(segs):
                if si > 0:
                    prev_text = segs[si - 1]["display"]
                    gap = 0.14 if prev_text.endswith(",") else 0.24
                    voice_chunks.append(np.zeros(int(round(gap * SR)), dtype=np.float32))
                    cursor += gap

                seg_start = cursor
                if seg["marker"]:
                    markers_abs[seg["marker"]] = round(seg_start, 3)
                    markers_rel[seg["marker"]] = round(seg_start - scene_start, 3)

                print(f"  TTS [{name}:{seg['marker'] or 'start'}]: {seg['spoken']}")
                samples, src_sr = kokoro.create(seg["spoken"], voice=voice, speed=speed, lang="en-us")
                samples = resample_linear(np.asarray(samples, dtype=np.float32), src_sr, SR)
                samples = trim_silence(samples, SR)
                samples = fade_edges(samples, SR, ms=8.0)

                voice_chunks.append(samples)
                cursor += len(samples) / SR
                seg_end = cursor

                seg_records.append(
                    {
                        "marker": seg["marker"],
                        "display": seg["display"],
                        "spoken": seg["spoken"],
                        "start": round(seg_start, 3),
                        "end": round(seg_end, 3),
                    }
                )

            hold_extra = float(hints.get("hold", "0"))
            tail = 0.65 + hold_extra
            voice_chunks.append(np.zeros(int(round(tail * SR)), dtype=np.float32))
            cursor += tail

        scene_end = cursor
        timeline_scenes.append(
            {
                "name": name,
                "start": round(scene_start, 3),
                "end": round(scene_end, 3),
                "duration": round(scene_end - scene_start, 3),
                "transition": hints.get("transition", "fade"),
                "markers": markers_rel,
                "global_markers": markers_abs,
                "segments": seg_records,
            }
        )

    voice_mono = np.concatenate(voice_chunks).astype(np.float32)
    total_samples = len(voice_mono)
    total_duration = total_samples / SR
    total_frames = int(math.ceil(total_duration * FPS))

    v_peak = float(np.max(np.abs(voice_mono)) + 1e-9)
    voice_mono = voice_mono * (0.78 / v_peak)
    voice_stereo = np.stack([voice_mono, voice_mono], axis=1)

    abs_v = np.abs(voice_mono)
    ds = 480
    n_ds = int(math.ceil(total_samples / ds))
    padded = np.pad(abs_v, (0, n_ds * ds - total_samples))
    env_ds = padded.reshape(n_ds, ds).max(axis=1)
    k_ds = np.ones(45, dtype=np.float32) / 45.0
    env_smooth = np.convolve(env_ds, k_ds, mode="same")
    env_full = np.interp(
        np.arange(total_samples, dtype=np.float32),
        np.arange(n_ds, dtype=np.float32) * ds,
        env_smooth,
    ).astype(np.float32)
    speech_presence = np.clip(env_full / 0.08, 0.0, 1.0)

    print("Synthesizing subtle procedural ambient bed & UI cues...")
    ambient = synthesize_ambient_bed(total_samples, SR)
    duck_gain = (0.075 - 0.033 * speech_presence)[:, None]
    mix = voice_stereo + ambient * duck_gain

    chime_notes = [392.00, 440.00, 493.88, 523.25, 587.33]
    for si, sc in enumerate(timeline_scenes):
        if sc["name"] not in ("hook", "end"):
            add_soft_chime(mix, sc["start"] + 0.05, SR, freq=chime_notes[si % len(chime_notes)], gain=0.032)

    mix = np.tanh(mix * 1.05) * 0.92

    raw_wav = audio_dir / "mix_raw.wav"
    master_wav = audio_dir / "master.wav"
    sf.write(str(raw_wav), mix, SR, subtype="PCM_24")

    print("Normalizing master audio with ffmpeg under flock /tmp/explainroo.lock...")
    cmd = [
        "flock",
        "/tmp/explainroo.lock",
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-i",
        str(raw_wav),
        "-af",
        "loudnorm=I=-15:TP=-1.5:LRA=11",
        "-ar",
        str(SR),
        "-ac",
        "2",
        "-c:a",
        "pcm_s16le",
        str(master_wav),
    ]
    subprocess.run(cmd, check=True)

    srt_lines: list[str] = []
    vtt_lines: list[str] = ["WEBVTT", ""]
    cue_idx = 1
    for sc in timeline_scenes:
        for seg in sc["segments"]:
            chunks = split_caption_lines(seg["display"], max_chars=76)
            total_chars = sum(len(c) for c in chunks) or 1
            seg_dur = seg["end"] - seg["start"]
            t_cur = seg["start"]
            for ci, ch in enumerate(chunks):
                frac = len(ch) / total_chars
                t_next = seg["end"] if ci == len(chunks) - 1 else t_cur + seg_dur * frac
                srt_lines.append(str(cue_idx))
                srt_lines.append(f"{fmt_srt_time(t_cur)} --> {fmt_srt_time(t_next)}")
                srt_lines.append(ch)
                srt_lines.append("")

                vtt_lines.append(f"{fmt_vtt_time(t_cur)} --> {fmt_vtt_time(t_next)}")
                vtt_lines.append(ch)
                vtt_lines.append("")

                cue_idx += 1
                t_cur = t_next

    (out_dir / "video.srt").write_text("\n".join(srt_lines), encoding="utf-8")
    (out_dir / "video.vtt").write_text("\n".join(vtt_lines), encoding="utf-8")

    timeline = {
        "title": extract_title(script_path),
        "fps": FPS,
        "sample_rate": SR,
        "total_duration": round(total_duration, 3),
        "total_frames": total_frames,
        "voice": voice,
        "scenes": timeline_scenes,
    }
    (audio_dir / "timeline.json").write_text(json.dumps(timeline, indent=2), encoding="utf-8")

    print(f"Done! Total duration: {total_duration:.2f}s ({total_frames} frames @ {FPS}fps)")
    for sc in timeline_scenes:
        print(f"  {sc['name']:10s} {sc['start']:6.2f}s -> {sc['end']:6.2f}s ({sc['duration']:5.2f}s) markers={sc['markers']}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path, help="Path to the video folder containing script.md")
    parser.add_argument("--models-dir", type=Path, help="Directory holding kokoro-v1.0.onnx and voices-v1.0.bin")
    parser.add_argument("--voice", default=DEFAULT_VOICE)
    parser.add_argument("--speed", type=float, default=DEFAULT_SPEED)
    parser.add_argument("--estimate", action="store_true", help="Estimate narration duration without rendering")
    args = parser.parse_args()

    root = args.folder.resolve()
    script_path = root / "script.md"
    if not script_path.is_file():
        raise SystemExit(f"FAIL: {script_path} not found")

    if args.estimate:
        estimate_script(script_path, speed=args.speed)
        return

    models_dir = (args.models_dir or (root / "models")).resolve()
    build_audio(root, models_dir, voice=args.voice, speed=args.speed)


if __name__ == "__main__":
    main()
