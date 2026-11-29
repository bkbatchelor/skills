#!/usr/bin/env python3
"""docs-curator: curate a read-only document folder into a Graphify staging tree.

  curate.py analyze --source SRC --out OUT   deterministic analysis, writes the LLM queue
  curate.py apply   --source SRC --out OUT   applies verdicts, builds OUT/staging, REPORT.md
  curate.py link    --source SRC --out OUT   symlinks SRC/graphify-out and SRC/.docs-curator into OUT

--out defaults to ~/curated/<basename of SRC>. The source is only ever read, except that
`link` creates the graphify-out and .docs-curator symlinks (and a .gitignore entry if asked). Graphify is not run by this script; the skill asks the user before building any graph.
Code is kept 3.10-compatible.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import fnmatch
import hashlib
import itertools
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

EXTRACT_VERSION = 2
WORKDIR = ".docs-curator"
SUPPORTED = {".pptx", ".pdf", ".md", ".xlsx", ".txt", ".docx", ".xml", ".json", ".jsonl", ".jsonc", ".csv", ".yaml", ".yml"}
EXPORT_SOURCE_FORMATS = {"md", "docx", "pptx"}  # formats people export to PDF
FORMAT_RANK = {"md": 0, "docx": 1, "pptx": 2, "xlsx": 3, "pdf": 4, "txt": 5, "xml": 6, "json": 7, "jsonl": 7, "jsonc": 7, "csv": 8, "yaml": 9, "yml": 9}
SKIP_DIRS = {".git", "node_modules", "__pycache__", "graphify-out", ".docs-curator"}
IDENTICAL_TEXT_SIMILARITY = 0.999
MIN_TOKENS = 5
DEFAULT_ID_PATTERN = r"\b[A-Z][A-Z0-9]{1,9}-\d{1,6}\b"

DEFAULTS = {
    "embedding_backend": "fastembed",  # fastembed | tfidf
    "embedding_model": "BAAI/bge-small-en-v1.5",
    "embedding_batch_size": 32,  # documents per fastembed batch; 256 (its default) OOMs a 16 GB container
    "near_duplicate_threshold": 0.90,
    "near_duplicate_action": "flag",  # flag | exclude
    "export_duplicate_threshold": 0.60,  # same-folder, same-name .pdf beside a .md/.pptx/.docx; None turns it off
    "keeper_prefers_descriptive_name": True,
    "similarity_max_tokens": 50000,
    "subsumed_containment": 0.95,
    "subsumed_min_length_ratio": 0.20,
    "low_confidence_threshold": 0.75,
    "revision_chain_scope": "directory",  # directory | corpus
    "max_llm_clusters_per_run": 25,
    "llm_read_words": 6000,
    "report_group_member_limit": 5,
    "cluster_z": 1.0,
    "cluster_floor_fastembed": 0.78,
    "cluster_floor_tfidf": 0.25,
    "identifier_patterns": [DEFAULT_ID_PATTERN],
    "identifier_title_headers": ["id", "ticket", "key", "ref", "number"],
    "adr_globs": [],  # path globs for ADRs, used when front matter has no `type`
    "requirement_globs": [],  # path globs for business requirements
    "cross_type_threshold": None,  # similarity to pair a requirement with an ADR; None = the cluster floor
    "classify_untyped": False,  # queue documents with no type for a cheap classifier pass (requirement | adr | other)
    "classify_model": "haiku",  # model alias the agent should use for the classify batches
    "classify_min_confidence": 0.8,  # a label below this is ignored
    "classify_batch_size": 25,  # documents per classify batch
    "classify_snippet_words": 300,  # words of each document shown to the classifier
    "classify_max_docs_per_run": 500,  # the rest are deferred to the next run
    "review_model_standard": "sonnet",  # model alias for ordinary cluster reviews
    "review_model_deep": "opus",  # model alias for clusters that need the strongest reasoning
    "deep_review_min_members": 6,  # a cluster this large goes to the deep tier
}

STOPWORDS = set(
    "the and for with from that this these those into over under about copy "
    "final latest current draft updated revised version policy document file".split()
)


# --------------------------------------------------------------------------- utils


def die(msg, code=2):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(code)


def load_yaml(path):
    import yaml

    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def load_config(out, explicit=None):
    cfg = dict(DEFAULTS)
    path = Path(explicit) if explicit else Path(out) / "config.yaml"
    if explicit and not path.exists():
        die(f"config file not found: {path}")
    if path.exists():
        user = load_yaml(path)
        if not isinstance(user, dict):
            die(f"{path} must be a mapping")
        unknown = sorted(set(user) - set(DEFAULTS))
        if unknown:
            die(f"unknown config keys in {path}: {', '.join(unknown)}")
        cfg.update(user)
    if cfg["embedding_backend"] not in ("fastembed", "tfidf"):
        die("embedding_backend must be fastembed or tfidf")
    if cfg["near_duplicate_action"] not in ("flag", "exclude"):
        die("near_duplicate_action must be flag or exclude")
    if cfg["revision_chain_scope"] not in ("directory", "corpus"):
        die("revision_chain_scope must be directory or corpus")
    for key in ("adr_globs", "requirement_globs"):
        if not isinstance(cfg[key], list) or not all(isinstance(g, str) for g in cfg[key]):
            die(f"{key} must be a list of path globs")
    for key in ("classify_model", "review_model_standard", "review_model_deep"):
        if not isinstance(cfg[key], str) or not cfg[key].strip():
            die(f"{key} must be a non-empty model alias")
    if not isinstance(cfg["classify_untyped"], bool):
        die("classify_untyped must be true or false")
    if not 0 <= float(cfg["classify_min_confidence"]) <= 1:
        die("classify_min_confidence must be between 0 and 1")
    for key in ("classify_batch_size", "classify_snippet_words", "classify_max_docs_per_run", "deep_review_min_members"):
        if not isinstance(cfg[key], int) or isinstance(cfg[key], bool) or cfg[key] < 1:
            die(f"{key} must be a positive integer")
    return cfg


def load_overrides(out, explicit=None):
    path = Path(explicit) if explicit else Path(out) / "overrides.yaml"
    if explicit and not path.exists():
        die(f"overrides file not found: {path}")
    if not path.exists():
        return {}
    data = load_yaml(path)
    if isinstance(data, dict):
        data = data.get("overrides", [])
    result = {}
    for item in data or []:
        if not isinstance(item, dict) or item.get("action") not in ("include", "exclude") or not item.get("path"):
            die(f"bad overrides entry (need path and action include|exclude): {item!r}")
        result[str(item["path"])] = {"action": item["action"], "note": item.get("note", "")}
    return result


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def resolve_out(args):
    """--out, or ~/curated/<basename of --source> when it is not given."""
    if args.out:
        return Path(args.out).expanduser().resolve()
    return (Path("~/curated").expanduser() / Path(args.source).expanduser().resolve().name).resolve()


def check_paths(source, out):
    if not source.is_dir():
        die(f"source is not a directory: {source}")
    if out == source or source in out.parents:
        die(f"--out must not be inside --source ({out} is inside {source})")
    if out in source.parents:
        die(f"--source must not be inside --out ({source} is inside {out})")


def walk(source):
    for dirpath, dirnames, filenames in os.walk(source):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            full = Path(dirpath) / name
            if full.is_symlink() or not full.is_file():
                continue
            yield full


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------- extraction



RAW_FENCED = ("xml", "json", "jsonl", "jsonc", "csv", "yaml", "yml")


def strip_jsonc(text):
    """Drop // and /* */ comments and trailing commas from JSONC, leaving string contents alone."""
    out, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if c == '"':
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            out.append(text[i:j + 1])
            i = j + 1
        elif text.startswith("//", i):
            while i < n and text[i] != "\n":
                i += 1
        elif text.startswith("/*", i):
            end = text.find("*/", i + 2)
            if end < 0:
                raise ValueError("unterminated /* comment")
            i = end + 2
        else:
            out.append(c)
            i += 1
    return re.sub(r",(\s*[}\]])", r"\1", "".join(out))


def _decode_text(raw):
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass
    return raw.decode("latin-1")


def find_ingest_script():
    """Locate heavy-file-ingestion's ingest.py (required for PDF, Office and deck conversion)."""
    cands = [os.environ.get("HEAVY_FILE_INGESTION_SCRIPT"),
             Path.home() / ".claude/skills/heavy-file-ingestion/scripts/ingest.py",
             Path(__file__).resolve().parents[3] / "research/heavy-file-ingestion/scripts/ingest.py"]
    for c in cands:
        if c and Path(c).is_file():
            return Path(c)
    raise RuntimeError("heavy-file-ingestion skill not found (set HEAVY_FILE_INGESTION_SCRIPT or install it in ~/.claude/skills)")


def ingest_to_markdown(full):
    """Convert one binary document to Markdown with the heavy-file-ingestion skill and join its chunks."""
    script = find_ingest_script()
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run([sys.executable, str(script), str(full), "--out", tmp],
                           capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError("heavy-file-ingestion failed: " + (r.stderr or r.stdout).strip()[-500:])
        index = Path(tmp) / "INDEX.md"
        names = re.findall(r"^\| \[([^\]]+)\]\(\1\) \| (?:text|table) \|", index.read_text(encoding="utf-8"), re.M)
        text = "\n\n".join((Path(tmp) / n).read_text(encoding="utf-8").strip("\n") for n in names)
        # a scanned PDF yields only "## Page N" headings; treat that as no text
        return text if re.sub(r"(?m)^## Page \d+\s*$", "", text).strip() else ""


def extract_text(full, fmt):
    """Phase 1 extraction. .md/.txt are read as UTF-8; charset guessing is fallback only."""
    if fmt in RAW_FENCED:
        # keep the structure: validate, then stage the raw text in a fenced block
        raw = full.read_bytes()
        if fmt == "xml":
            # defusedxml rejects entity-expansion and external-entity attacks in untrusted XML.
            from defusedxml import ElementTree as ET

            ET.fromstring(raw)
            enc = re.match(rb'\s*<\?xml[^>]*encoding=["\']([\w.-]+)', raw)
            try:
                body = raw.decode(enc.group(1).decode("ascii") if enc else "utf-8-sig")
            except (LookupError, UnicodeDecodeError):
                body = raw.decode("utf-8", "replace")
        else:
            if b"\0" in raw:
                raise ValueError(f"not a text {fmt} file (contains NUL bytes)")
            body = _decode_text(raw)
            if fmt == "json":
                json.loads(body)
            elif fmt == "jsonc":
                json.loads(strip_jsonc(body.lstrip("\ufeff")))
            elif fmt == "jsonl":
                for n, line in enumerate(body.lstrip("\ufeff").splitlines(), 1):
                    if line.strip():
                        try:
                            json.loads(line)
                        except ValueError as e:
                            raise ValueError(f"line {n} is not valid JSON: {e}") from e
            elif fmt in ("yaml", "yml"):
                import yaml

                list(yaml.safe_load_all(body))  # multi-document files are fine
        body = body.lstrip("\ufeff").strip("\n")
        fence = "```"
        while fence in body:
            fence += "`"
        lang = "yaml" if fmt == "yml" else fmt
        text = f"{fence}{lang}\n{body}\n{fence}"
    elif fmt in ("md", "txt"):
        text = _decode_text(full.read_bytes())
    else:
        # markitdown quietly falls back to plain text on a broken container, so check first
        if fmt in ("docx", "pptx", "xlsx") and not zipfile.is_zipfile(full):
            raise ValueError(f"not a valid {fmt} container")
        if fmt == "pdf" and not full.read_bytes()[:1024].lstrip().startswith(b"%PDF"):
            raise ValueError("not a valid PDF (missing %PDF header)")
        text = ingest_to_markdown(full)
    return text.replace("\r\n", "\n").replace("\r", "\n")


_COMMENT = re.compile(r"<!--.*?-->", re.S)
_NOTES = re.compile(r"###\s*Notes:.*?(?=<!--\s*Slide number|\Z)", re.S | re.I)
_PAGE_LINE = re.compile(r"^\s*(?:#+\s*)?(?:page|slide)\s+\d+(?:\s+of\s+\d+)?\s*$", re.I | re.M)


def normalize(text, fmt=None):
    """Lowercase alphanumeric tokens, with slide/page markers and deck notes removed."""
    if fmt == "pptx":
        text = _NOTES.sub(" ", text)
    text = _COMMENT.sub(" ", text)
    text = _PAGE_LINE.sub(" ", text)
    return re.findall(r"[a-z0-9]+", text.lower())


def core_modified(path):
    if path.suffix.lower() not in (".docx", ".pptx", ".xlsx"):
        return None
    try:
        with zipfile.ZipFile(path) as z:
            xml = z.read("docProps/core.xml").decode("utf-8", "replace")
        m = re.search(r"<dcterms:modified[^>]*>([^<]+)<", xml)
        return m.group(1).strip() if m else None
    except Exception:
        return None


def split_front_matter(text):
    """Return (meta|None, body, ok). ok is False when a front-matter block exists but won't parse."""
    m = re.match(r"\A---[ \t]*\n(.*?)\n---[ \t]*(?:\n|\Z)", text, re.S)
    if not m:
        return None, text, True
    try:
        import yaml

        meta = yaml.safe_load(m.group(1))
    except Exception:
        return None, text, False
    if not isinstance(meta, dict):
        return None, text, False
    return meta, text[m.end():], True


def describe(text, stem, limit=160):
    """Deterministic description: first H1/H2, else first non-empty line, else filename stem."""
    text = _COMMENT.sub("", text)
    chosen = None
    lines = [ln.strip() for ln in text.splitlines()]
    for ln in lines:
        m = re.match(r"^#{1,2}\s+(.+?)\s*#*$", ln)
        if m:
            chosen = m.group(1)
            break
    if chosen is None:
        for ln in lines:
            if ln and not re.fullmatch(r"[-=*_|\s]+", ln):
                chosen = ln
                break
    if chosen is None:
        return stem
    chosen = re.sub(r"[*_`]+", "", chosen)
    chosen = re.sub(r"^[#>\-\s|]+", "", chosen)
    chosen = " ".join(chosen.split())
    if not chosen:
        return stem
    if len(chosen) > limit:
        chosen = chosen[: limit - 1].rstrip() + "…"
    return chosen


# --------------------------------------------------------------- filename analysis

_AMBIGUOUS = {"final": 1, "latest": 1, "current": 1, "draft": -1}
_STRICT = {"updated", "revised", "update", "revision"}
_VERSION_WORDS = {"v", "ver", "version", "rev", "r"}


def parse_name(stem):
    """Split a filename stem into a normalized stem plus revision markers.

    Markers are read anywhere in the stem (both ends), not just at the end.
    """
    tokens = re.findall(r"[a-z]+|\d+(?:\.\d+)*", stem.lower())
    keep, version, strict, amb, markers = [], None, 0, 0, 0
    i = 0
    while i < len(tokens):
        t = tokens[i]
        nxt = tokens[i + 1] if i + 1 < len(tokens) else None
        if t in _VERSION_WORDS and nxt and re.fullmatch(r"\d+(?:\.\d+)*", nxt):
            version = tuple(int(x) for x in nxt.split("."))
            markers += 1
            i += 2
            continue
        if t == "copy" and nxt == "of":
            strict += 1
            markers += 1
            i += 2
            continue
        if t == "copy" and i == len(tokens) - 1 and len(tokens) > 1:
            strict += 1
            markers += 1
            i += 1
            continue
        if t in _STRICT:
            strict += 1
            markers += 1
            i += 1
            continue
        if t in _AMBIGUOUS:
            amb += _AMBIGUOUS[t]
            markers += 1
            i += 1
            continue
        keep.append(t)
        i += 1
    return {"stem": "-".join(keep), "version": version, "strict": strict, "ambiguous": amb, "markers": markers}


_TEXT_VERSION = re.compile(
    r"^\W*(?:document\s+)?(?:version|revision|rev|ver)\W{0,4}v?(\d+(?:\.\d+)*)", re.I | re.M
)
_TEXT_DATE = re.compile(
    r"^\W*(?:last\s+)?(?:updated|revised|modified|date|effective(?:\s+date)?)\W{0,4}(\d{4})[-/](\d{2})[-/](\d{2})",
    re.I | re.M,
)


def text_signals(text):
    head = "\n".join(text.splitlines()[:60])
    v = _TEXT_VERSION.search(head)
    d = _TEXT_DATE.search(head)
    return {
        "text_version": [int(x) for x in v.group(1).split(".")] if v else None,
        "text_date": f"{d.group(1)}-{d.group(2)}-{d.group(3)}" if d else None,
    }


def descriptive_score(stem_tokens, text_tokens):
    words = {w for w in stem_tokens if len(w) >= 4 and w.isalpha() and w not in STOPWORDS}
    return len(words & set(text_tokens[:300]))


# ------------------------------------------------------------------- similarity


def dice(a, b):
    ca, cb = collections.Counter(a), collections.Counter(b)
    total = sum(ca.values()) + sum(cb.values())
    if not total:
        return 0.0
    return 2.0 * sum((ca & cb).values()) / total


def similarity(ta, tb, max_tokens):
    if not ta or not tb:
        return 0.0
    if len(ta) > max_tokens or len(tb) > max_tokens:
        return dice(ta, tb)  # multiset stand-in; reads lower, so it fails open
    from rapidfuzz.distance import Indel

    return Indel.normalized_similarity(ta, tb)


def shingle_set(tokens, n=2):
    if len(tokens) < n:
        return {int.from_bytes(hashlib.blake2b(" ".join(tokens).encode(), digest_size=8).digest(), "big")}
    return {
        int.from_bytes(hashlib.blake2b(" ".join(tokens[i : i + n]).encode(), digest_size=8).digest(), "big")
        for i in range(len(tokens) - n + 1)
    }


def candidate_pairs(shingles):
    """MinHash/LSH candidate pairs among {key: shingle set}."""
    from datasketch import MinHash, MinHashLSH

    lsh = MinHashLSH(threshold=0.35, num_perm=128)
    sigs = {}
    for key in sorted(shingles):
        m = MinHash(num_perm=128, seed=1)
        m.update_batch([h.to_bytes(8, "big") for h in shingles[key]])
        sigs[key] = m
        lsh.insert(key, m)
    pairs = set()
    for key, m in sigs.items():
        for other in lsh.query(m):
            if other != key:
                pairs.add(tuple(sorted((key, other))))
    return sorted(pairs)


def find_subsumed(docs, containment, min_ratio):
    """docs: {key: (tokens, shingle set)}. Returns {key: [(container, containment)]}."""
    index = collections.defaultdict(list)
    for k, (_, sh) in docs.items():
        for h in sh:
            index[h].append(k)
    found = {}
    for a, (ta, sha_) in sorted(docs.items()):
        if len(ta) < 20 or not sha_:
            continue
        sample = sorted(sha_)[:64]
        votes = collections.Counter()
        for h in sample:
            for k in index[h]:
                if k != a:
                    votes[k] += 1
        for b, n in sorted(votes.items()):
            tb, shb = docs[b]
            if n < 0.8 * len(sample) or len(ta) > (1 - min_ratio) * len(tb):
                continue
            c = len(sha_ & shb) / len(sha_)
            if c >= containment:
                found.setdefault(a, []).append((b, round(c, 4)))
    return found


def embed_matrix(texts, cfg):
    import numpy as np

    if cfg["embedding_backend"] == "tfidf":
        from sklearn.feature_extraction.text import TfidfVectorizer

        mat = TfidfVectorizer(sublinear_tf=True, stop_words="english").fit_transform(texts).toarray()
    else:
        try:
            from fastembed import TextEmbedding

            model = TextEmbedding(cfg["embedding_model"])
            mat = np.array(list(model.embed(texts, batch_size=int(cfg["embedding_batch_size"]))))
        except Exception as exc:  # model missing offline, no network, bad name
            die(
                f"fastembed could not load {cfg['embedding_model']!r}: {exc}\n"
                "Set 'embedding_backend: tfidf' in config.yaml to use the TF-IDF fallback."
            )
    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return mat / norms


def cluster_documents(keys, texts, cfg):
    """Topic clusters over keys. Returns (clusters as lists of keys, cut)."""
    import numpy as np

    if len(keys) < 2:
        return [], None
    mat = embed_matrix(texts, cfg)
    sims = mat @ mat.T
    iu = np.triu_indices(len(keys), 1)
    vals = sims[iu]
    floor = cfg["cluster_floor_" + cfg["embedding_backend"]]
    cut = max(floor, float(vals.mean() + cfg["cluster_z"] * vals.std()))
    parent = list(range(len(keys)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i, j in zip(*iu):
        if sims[i, j] >= cut:
            parent[find(int(i))] = find(int(j))
    groups = collections.defaultdict(list)
    for i, k in enumerate(keys):
        groups[find(i)].append(k)
    return [sorted(g) for g in groups.values() if len(g) >= 2], cut


_DOC_TYPES = {"requirement": "requirement", "requirements": "requirement", "req": "requirement",
              "adr": "adr", "decision": "adr"}


def _as_list(v):
    if v is None:
        return []
    return [str(x) for x in (v if isinstance(v, list) else [v])]


def _glob_match(path, globs):
    return any(fnmatch.fnmatch(path, g) or (g.startswith("**/") and fnmatch.fnmatch(path, g[3:])) for g in globs)


def load_scope(path):
    """Read a --scope file: {repo_sha, files: [path | {path|glob, questions}]}. Returns (repo_sha, entries)."""
    sp = Path(path).expanduser()
    if not sp.is_file():
        die(f"scope file not found: {sp}")
    data = load_yaml(sp)
    raw = data.get("files") if isinstance(data, dict) else None
    if not raw or not isinstance(raw, list):
        die("scope file needs a non-empty 'files' list")
    entries = []
    for item in raw:
        if isinstance(item, str):
            item = {"path": item}
        pat = item.get("path") or item.get("glob") if isinstance(item, dict) else None
        if not pat:
            die(f"scope entry needs 'path' or 'glob': {item!r}")
        entries.append({"pattern": str(pat), "questions": _as_list(item.get("questions"))})
    return (str(data["repo_sha"]) if data.get("repo_sha") else None), entries


def scope_questions(rel, entries):
    """Question ids that pull `rel` into scope, or None when no entry matches."""
    hit = [e for e in entries if rel == e["pattern"] or _glob_match(rel, [e["pattern"]])]
    if not hit:
        return None
    return sorted({q for e in hit for q in e["questions"]})


def classify_doc(path, text, fmt, cfg):
    """Business requirement or ADR? Front matter `type` wins, then the path globs; otherwise type is None.

    Also reads `id`, `status`, and the links `satisfies` / `decided_by` (ids of documents of the other type).
    """
    meta = None
    if fmt == "md":
        meta, _, _ = split_front_matter(text)
    meta = meta if isinstance(meta, dict) else {}
    doc_type = _DOC_TYPES.get(str(meta.get("type", "")).strip().lower())
    source = "front_matter" if doc_type else None
    if not doc_type:
        for t, key in (("adr", "adr_globs"), ("requirement", "requirement_globs")):
            if _glob_match(path, cfg[key]):
                doc_type, source = t, "path"
                break
    return {
        "type": doc_type,
        "type_source": source,
        "declared": str(meta.get("type", "")).strip().lower() or None,  # front matter says what it is, whatever that is
        "id": str(meta["id"]) if meta.get("id") else None,
        "status": str(meta["status"]) if meta.get("status") else None,
        "links": _as_list(meta.get("satisfies")) + _as_list(meta.get("decided_by")),
    }


CLASSIFY_LABELS = ("requirement", "adr", "other")


def load_labels(work):
    """Read classifier labels (`work/classify/labels/*.json`) into {sha256: {type, confidence}}.

    Keyed by content hash, so a label survives a rename and stops applying when the file changes. A malformed
    file or entry is skipped with a warning; a missing label just leaves the document untyped.
    """
    labels, warnings = {}, []
    ldir = work / "work" / "classify" / "labels"
    for lf in sorted(ldir.glob("*.json")) if ldir.exists() else []:
        try:
            data = json.loads(lf.read_text(encoding="utf-8"))
            entries = data["labels"] if isinstance(data, dict) else data
            if not isinstance(entries, list):
                raise ValueError("no labels list")
        except Exception as exc:
            warnings.append(f"classify labels {lf.name} ignored: {exc}")
            continue
        for e in entries:
            try:
                sha, typ, conf = str(e["sha256"]), str(e["type"]).strip().lower(), float(e["confidence"])
                if typ not in CLASSIFY_LABELS or not 0 <= conf <= 1:
                    raise ValueError("bad type or confidence")
                labels[sha] = {"type": typ, "confidence": conf}
            except Exception:
                warnings.append(f"classify labels {lf.name}: entry ignored ({e!r:.80})")
    return labels, warnings


def apply_labels(alive, byp, doctypes, labels, cfg):
    """Type documents the front matter and path globs left untyped, from classifier labels. Returns how many."""
    applied = 0
    for p in alive:
        d = doctypes[p]
        lab = labels.get(byp[p]["sha256"])
        if d["type"] or d["declared"] or not lab:
            continue
        if lab["type"] in ("requirement", "adr") and lab["confidence"] >= cfg["classify_min_confidence"]:
            d["type"], d["type_source"], d["confidence"] = lab["type"], "classifier", lab["confidence"]
            applied += 1
    return applied


def write_classify_queue(work, alive, byp, texts, doctypes, labels, cfg, skip=frozenset()):
    """Queue untyped, unlabelled documents for the classifier, in batches. Returns (docs queued, deferred).

    `skip` holds paths an override excludes: they never reach staging, so spending tokens on them is waste.
    """
    qdir = work / "work" / "classify" / "queue"
    if qdir.exists():
        shutil.rmtree(qdir)
    if not cfg["classify_untyped"]:
        return 0, 0
    qdir.mkdir(parents=True)
    todo = [p for p in alive if not doctypes[p]["type"] and not doctypes[p]["declared"] and byp[p]["sha256"] not in labels and p not in skip]
    deferred = max(0, len(todo) - cfg["classify_max_docs_per_run"])
    todo = todo[: cfg["classify_max_docs_per_run"]]
    size = cfg["classify_batch_size"]
    for i in range(0, len(todo), size):
        batch = todo[i : i + size]
        docs = []
        for p in batch:
            words = re.findall(r"\S+", _COMMENT.sub(" ", texts[p]))
            docs.append({
                "path": p,
                "sha256": byp[p]["sha256"],
                "format": byp[p]["format"],
                "title": describe(texts[p], Path(p).stem),
                "snippet": " ".join(words[: cfg["classify_snippet_words"]]),
            })
        batch_id = cluster_id([d["sha256"] for d in docs])
        write_json(qdir / f"{batch_id}.json", {"batch_id": batch_id, "model": cfg["classify_model"], "labels": list(CLASSIFY_LABELS), "docs": docs})
    return len(todo), deferred


def merge_cross_type(groups, alive, snippets, doctypes, cfg):
    """Put requirements and ADRs that belong together into one review cluster.

    Pairs come from explicit ids (`satisfies` / `decided_by`) and from similarity: each requirement is paired with
    its most similar ADR when the similarity reaches `cross_type_threshold` (default: the cluster floor).
    Returns the topic groups, merged where a pair spans two of them.
    """
    import numpy as np

    reqs = [p for p in alive if doctypes[p]["type"] == "requirement"]
    adrs = [p for p in alive if doctypes[p]["type"] == "adr"]
    if not reqs or not adrs:
        return groups
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        parent[find(a)] = find(b)

    for g in groups:
        for m in g:
            union(g[0], m)
    by_id = {doctypes[p]["id"]: p for p in reqs + adrs if doctypes[p]["id"]}
    for p in reqs + adrs:
        for ref in doctypes[p]["links"]:
            q = by_id.get(ref)
            if q and doctypes[q]["type"] != doctypes[p]["type"]:
                union(p, q)
    idx = {p: snippets[alive.index(p)] for p in reqs + adrs}
    mat = embed_matrix([idx[p] for p in reqs + adrs], cfg)
    sims = mat[: len(reqs)] @ mat[len(reqs):].T
    thr = cfg["cross_type_threshold"]
    if thr is None:
        thr = cfg["cluster_floor_" + cfg["embedding_backend"]]
    for i, r in enumerate(reqs):
        j = int(np.argmax(sims[i]))
        if sims[i, j] >= thr:
            union(r, adrs[j])
    merged = collections.defaultdict(list)
    for m in list(parent):
        merged[find(m)].append(m)
    return [sorted(g) for g in merged.values() if len(g) >= 2]


def cluster_id(shas):
    return hashlib.sha256("\n".join(sorted(shas)).encode()).hexdigest()[:16]


# ---------------------------------------------------------------- revision chains


def _order(keys_by_member):
    members = sorted(keys_by_member)
    keys = [keys_by_member[m] for m in members]
    if any(k is None for k in keys) or len(set(map(repr, keys))) < len(keys):
        return None
    return [m for _, m in sorted(zip(keys, members), key=lambda t: (t[0], t[1]))]


def analyze_chain(members, info):
    """Order chain members oldest -> newest from independent signals."""
    members = sorted(members)
    names = {m: info[m]["name"] for m in members}
    has_marker = any(n["version"] or n["strict"] for n in names.values())
    fname = _order({m: (names[m]["version"] or (0,), names[m]["strict"]) for m in members}) if has_marker else None
    amb = _order({m: names[m]["ambiguous"] for m in members})
    tver = _order({m: (tuple(info[m]["text_version"]) if info[m]["text_version"] else None) for m in members})
    tdate = _order({m: info[m]["text_date"] for m in members})
    core = _order({m: info[m]["core_modified"] for m in members})
    mtime = _order({m: info[m]["mtime"] for m in members})
    text_orders = [o for o in (tver, tdate) if o]
    amb_counts = amb is not None and any(o == amb for o in text_orders)
    candidates = [("filename_marker", fname), ("text_version", tver), ("text_date", tdate), ("core_modified", core)]
    if amb_counts:
        candidates.insert(1, ("ambiguous_marker", amb))
    voting = [(n, o) for n, o in candidates if o is not None]
    if voting:
        chosen = voting[0][1]
    else:
        chosen = mtime
    agreeing = [n for n, o in voting if o == chosen]
    contradicting = [n for n, o in voting if o != chosen]
    return {
        "stem": names[members[0]]["stem"],
        "members": members,
        "order": chosen,
        "agreeing": agreeing,
        "contradicting": contradicting,
        "mtime_agrees": mtime is not None and mtime == chosen,
        "ambiguous_ignored": amb is not None and not amb_counts,
        "deterministic": bool(chosen) and len(agreeing) >= 2 and not contradicting,
    }


# ----------------------------------------------------------- identifier collisions


def id_sites(path, text, cfg):
    pats = [re.compile(p) for p in cfg["identifier_patterns"]]
    sites = []
    stem = Path(path).stem.replace("_", " ")  # \b does not fire before an underscore
    for p in pats:
        m = p.match(stem)
        if m:
            sites.append((m.group(0), "filename", stem[m.end():]))
    vocab = {h.lower() for h in cfg["identifier_title_headers"]}
    lines = text.splitlines()
    key_idx = None
    in_table = False
    for idx, ln in enumerate(lines):
        hm = re.match(r"^\s{0,3}#{1,6}\s+(.*)$", ln)
        if hm:
            for p in pats:
                m = p.match(hm.group(1))
                if m:
                    sites.append((m.group(0), "heading", hm.group(1)[m.end():]))
        if ln.lstrip().startswith("|"):
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            nxt = lines[idx + 1] if idx + 1 < len(lines) else ""
            if not in_table and re.match(r"^\s*\|[\s:\-|]+\|\s*$", nxt):
                key_idx = next((i for i, c in enumerate(cells) if c.lower() in vocab), None)
                in_table = key_idx is not None
                continue
            if in_table and key_idx is not None and key_idx < len(cells) and not re.match(r"^[\s:\-|]+$", ln.strip()):
                for p in pats:
                    m = p.fullmatch(cells[key_idx])
                    if m:
                        rest = " ".join(c for i, c in enumerate(cells) if i != key_idx)
                        sites.append((m.group(0), "index_table", rest))
        else:
            in_table = False
            key_idx = None
    return sites


def _title_words(title):
    return {w for w in re.findall(r"[a-z]{3,}", title.lower()) if w not in STOPWORDS}


def find_collisions(site_map):
    """site_map: {path: [(id, site, title)]}. Report ids bound to disjoint titles in different files."""
    by_id = collections.defaultdict(list)
    for path, sites in site_map.items():
        for ident, site, title in sites:
            by_id[ident].append({"path": path, "site": site, "title": title.strip(" -:_.")})
    out = []
    for ident, entries in sorted(by_id.items()):
        if len({e["path"] for e in entries}) < 2:
            continue
        conflict = False
        for i, a in enumerate(entries):
            for b in entries[i + 1:]:
                if a["path"] == b["path"]:
                    continue
                wa, wb = _title_words(a["title"]), _title_words(b["title"])
                if wa and wb and len(wa & wb) / len(wa | wb) < 0.2:
                    conflict = True
        if conflict:
            out.append({"id": ident, "sites": entries})
    return out


# ------------------------------------------------------------------------ analyze


def escalation_reason(verdict, cfg):
    """Why a verdict written at the standard tier should be re-reviewed at the deep tier, or None.

    Only verdicts that say `review_tier: standard` are escalated, once: the deep re-review overwrites the verdict
    with `review_tier: deep`. Escalate when the cheaper review found a contradiction or made a revision claim it was
    not confident about.
    """
    if not isinstance(verdict, dict) or verdict.get("review_tier") != "standard":
        return None
    if verdict.get("conflicts"):
        return "conflict_found"
    for r in verdict.get("revisions") or []:
        try:
            if float(r.get("confidence", 1)) < cfg["low_confidence_threshold"]:
                return "low_confidence_revision"
        except (TypeError, ValueError, AttributeError):
            return "low_confidence_revision"
    return None


def route_review(cluster, chains, decision_check, escalated, cfg):
    """Pick the review tier and model alias for one cluster from deterministic signals.

    Deep: a requirement-vs-ADR check, a revision chain the signals could not order, or a large cluster (more
    contradictions to find), or an escalation from a standard review. Everything else is standard.
    """
    reasons = []
    if decision_check:
        reasons.append("requirement_vs_adr")
    if any(not ch.get("deterministic") for ch in chains):
        reasons.append("ambiguous_revision_chain")
    if len(cluster["members"]) >= cfg["deep_review_min_members"]:
        reasons.append("large_cluster")
    if escalated:
        reasons.append("escalated_" + escalated)
    tier = "deep" if reasons else "standard"
    return {"tier": tier, "model": cfg["review_model_deep" if reasons else "review_model_standard"], "reasons": reasons}


def write_routing(work, ranked, cfg, classify_queued, classify_deferred):
    """Group the queued work by model, so the agent can fan it out: `work/routing.json`."""
    by_model = collections.defaultdict(list)
    escalate = []
    for c in ranked:
        if not c.get("queued"):
            continue
        by_model[c["review"]["model"]].append(c["id"])
        if any(r.startswith("escalated_") for r in c["review"]["reasons"]):
            escalate.append({"cluster_id": c["id"], "reason": c["review"]["reasons"][-1][len("escalated_"):]})
    cdir = work / "work" / "classify" / "queue"
    routing = {
        "classify": {"model": cfg["classify_model"], "batches": sorted(f.stem for f in cdir.glob("*.json")) if cdir.exists() else [],
                     "documents": classify_queued, "deferred": classify_deferred},
        "review": {m: sorted(ids) for m, ids in sorted(by_model.items())},
        "escalate": escalate,
    }
    write_json(work / "work" / "routing.json", routing)
    return routing


def cmd_analyze(args):
    source = Path(args.source).expanduser().resolve()
    out = resolve_out(args)
    check_paths(source, out)
    cfg = load_config(out, args.config)
    work = out / WORKDIR
    tdir = work / "text" / f"v{EXTRACT_VERSION}"
    tdir.mkdir(parents=True, exist_ok=True)

    files, texts, new_or_changed = [], {}, 0
    no_extract = list(getattr(args, "no_extract", None) or [])
    scope_path = getattr(args, "scope", None)
    scope_sha, scope_entries = load_scope(scope_path) if scope_path else (None, [])
    in_scope = {}
    for full in walk(source):
        rel = full.relative_to(source).as_posix()
        if scope_path:
            qs = scope_questions(rel, scope_entries)
            if qs is None:
                continue  # out of scope: never hashed, opened or converted
            in_scope[rel] = qs
        ext = full.suffix.lower()
        st = full.stat()
        rec = {
            "path": rel,
            "ext": ext,
            "format": ext.lstrip("."),
            "size": st.st_size,
            "mtime": st.st_mtime,
            "mtime_ns": st.st_mtime_ns,
            "sha256": sha256_file(full),
            "status": "ok",
            "error": None,
        }
        if ext not in SUPPORTED:
            rec["status"] = "not_ingestible"
            files.append(rec)
            continue
        if no_extract and _glob_match(rel, no_extract):
            rec["status"] = "skipped"  # hashed for change detection, never opened for text
            files.append(rec)
            continue
        cache, err = tdir / f"{rec['sha256']}.md", tdir / f"{rec['sha256']}.err"
        if not cache.exists() and not err.exists():
            new_or_changed += 1
            try:
                cache.write_text(extract_text(full, rec["format"]), encoding="utf-8")
            except Exception as exc:
                err.write_text(f"{type(exc).__name__}: {exc}", encoding="utf-8")
        if err.exists() and not cache.exists():
            rec["status"] = "unreadable"
            rec["error"] = err.read_text(encoding="utf-8")
        else:
            texts[rel] = cache.read_text(encoding="utf-8")
            rec["core_modified"] = core_modified(full)
        files.append(rec)

    if scope_path:
        write_json(work / "scope.json", {
            "repo_sha": scope_sha,
            "files": {p: {"questions": q} for p, q in sorted(in_scope.items())},
            "unmatched_entries": sorted(e["pattern"] for e in scope_entries
                                        if not any(rel == e["pattern"] or _glob_match(rel, [e["pattern"]]) for rel in in_scope)),
        })
        print(f"scope: {len(in_scope)} file(s) in scope of {len(scope_entries)} entr(ies); everything else was not read")
    byp = {f["path"]: f for f in files}
    tokens = {}
    for p, t in texts.items():
        tokens[p] = normalize(t, byp[p]["format"])
        byp[p]["tokens"] = len(tokens[p])
        if not tokens[p]:
            byp[p]["status"] = "text_free"

    # exact groups and keeper choice -------------------------------------------
    def rank_key(p):
        f, name = byp[p], parse_name(Path(p).stem)
        desc = descriptive_score(name["stem"].split("-"), tokens.get(p, [])) if cfg["keeper_prefers_descriptive_name"] else 0
        return (FORMAT_RANK[f["format"]], -f.get("tokens", 0), -desc, name["markers"], p)

    by_sha = collections.defaultdict(list)
    for f in files:
        if f["path"] in texts:
            by_sha[f["sha256"]].append(f["path"])
    reps = {sha: min(ps, key=rank_key) for sha, ps in by_sha.items()}
    exact_groups = {sha: sorted(ps) for sha, ps in by_sha.items() if len(ps) > 1}

    # duplicate edges among representatives ------------------------------------
    comparable = {sha: p for sha, p in reps.items() if byp[p].get("tokens", 0) >= MIN_TOKENS}
    shingles = {sha: shingle_set(tokens[p]) for sha, p in comparable.items()}
    edges = []
    for a, b in candidate_pairs(shingles):
        pa, pb = comparable[a], comparable[b]
        sim = similarity(tokens[pa], tokens[pb], cfg["similarity_max_tokens"])
        if sim >= cfg["near_duplicate_threshold"]:
            kind = "cross" if byp[pa]["format"] != byp[pb]["format"] else "near"
            edges.append({"a": pa, "b": pb, "sim": round(sim, 4), "kind": kind})
    # A PDF exported from a .md/.pptx/.docx beside it, under the same name, is the same document even
    # when extraction mangles its tables enough to fall below near_duplicate_threshold (0.67-0.90 on a
    # real corpus, against <= 0.27 for unrelated same-name files). Same folder and stem only.
    seen_pairs = {frozenset((e["a"], e["b"])) for e in edges}  # LSH pairs come in either order
    export_threshold = cfg["export_duplicate_threshold"]
    by_stem = collections.defaultdict(list)
    for p in comparable.values():
        by_stem[(str(Path(p).parent), Path(p).stem)].append(p)
    for ps in by_stem.values():
        for pa, pb in itertools.combinations(sorted(ps), 2):
            fa, fb = byp[pa]["format"], byp[pb]["format"]
            if fa == fb or "pdf" not in (fa, fb) or not ({fa, fb} - {"pdf"}) <= EXPORT_SOURCE_FORMATS:
                continue
            if frozenset((pa, pb)) in seen_pairs or export_threshold is None:
                continue
            sim = similarity(tokens[pa], tokens[pb], cfg["similarity_max_tokens"])
            if sim >= export_threshold:
                edges.append({"a": pa, "b": pb, "sim": round(sim, 4), "kind": "cross", "rule": "pdf_export"})
    edges.sort(key=lambda e: (e["a"], e["b"]))

    parent = {p: p for p in comparable.values()}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for e in edges:
        parent[find(e["a"])] = find(e["b"])
    grp = collections.defaultdict(list)
    for p in parent:
        grp[find(p)].append(p)
    dup_groups = []
    for members in grp.values():
        if len(members) > 1:
            members = sorted(members)
            dup_groups.append({"keeper": min(members, key=rank_key), "members": members})
    dup_groups.sort(key=lambda g: g["keeper"])

    # documents that remain after exact and cross-format removal ------------------
    cross_excluded = set()
    for g in dup_groups:
        for m in g["members"]:
            if m != g["keeper"] and byp[m]["format"] != byp[g["keeper"]]["format"]:
                cross_excluded.add(m)
    alive = sorted(p for p in comparable.values() if p not in cross_excluded)

    # subsumption ---------------------------------------------------------------
    docs = {p: (tokens[p], shingle_set(tokens[p])) for p in alive}
    subsumed = []
    for a, containers in find_subsumed(docs, cfg["subsumed_containment"], cfg["subsumed_min_length_ratio"]).items():
        subsumed.append({"path": a, "containers": [{"path": b, "containment": c} for b, c in containers]})

    # topic clusters and revision chains ----------------------------------------
    cut = None
    clusters = []
    doctypes = {p: classify_doc(p, texts[p], byp[p]["format"], cfg) for p in alive}
    labels, label_warnings = load_labels(work)
    for w in label_warnings:
        print(f"warning: {w}", file=sys.stderr)
    labelled = apply_labels(alive, byp, doctypes, labels, cfg) if cfg["classify_untyped"] else 0
    overridden = {p for p, o in load_overrides(out, getattr(args, "overrides", None)).items() if o["action"] == "exclude"}
    classify_queued, classify_deferred = write_classify_queue(work, alive, byp, texts, doctypes, labels, cfg, overridden)
    # A file an override excludes (gitignored build output, PHI, ...) can never reach staging, so it
    # only pads review clusters. It still takes part in the exact and cross-format checks above,
    # where it can be the keeper of a tracked copy.
    clusterable = [p for p in alive if p not in overridden]
    if len(clusterable) >= 2:
        snippets = [" ".join(re.findall(r"\S+", _COMMENT.sub(" ", texts[p]))[:400]) for p in clusterable]
        groups, cut = cluster_documents(clusterable, snippets, cfg)
        groups = merge_cross_type(groups, clusterable, snippets, doctypes, cfg)
        for members in groups:
            clusters.append({"id": cluster_id([byp[m]["sha256"] for m in members]), "members": members})
    cluster_of = {m: c["id"] for c in clusters for m in c["members"]}
    typed = {p: d for p, d in doctypes.items() if d["type"]}
    unlinked = []
    if {d["type"] for d in typed.values()} == {"requirement", "adr"}:
        members_of = {c["id"]: c["members"] for c in clusters}
        for p, d in sorted(typed.items()):
            other = "adr" if d["type"] == "requirement" else "requirement"
            peers = members_of.get(cluster_of.get(p), [])
            if not any(typed.get(m, {}).get("type") == other for m in peers):
                unlinked.append({"path": p, "type": d["type"], "type_source": d["type_source"]})

    info = {}
    for p in alive:
        name = parse_name(Path(p).stem)
        sig = text_signals(texts[p])
        info[p] = {
            "name": name,
            "text_version": sig["text_version"],
            "text_date": sig["text_date"],
            "core_modified": byp[p].get("core_modified"),
            "mtime": byp[p]["mtime"],
        }
    chain_groups = collections.defaultdict(list)
    for p in alive:
        if p in cluster_of and info[p]["name"]["stem"]:
            directory = str(Path(p).parent) if cfg["revision_chain_scope"] == "directory" else ""
            chain_groups[(directory, info[p]["name"]["stem"], cluster_of[p])].append(p)
    chains = [analyze_chain(ms, info) for _, ms in sorted(chain_groups.items()) if len(ms) > 1]
    for c in chains:
        c["signals"] = {m: {k: info[m][k] for k in ("text_version", "text_date", "core_modified", "mtime")} for m in c["members"]}
        c["name_markers"] = {
            m: {k: info[m]["name"][k] for k in ("version", "strict", "ambiguous")} for m in c["members"]
        }

    # identifier collisions and naming anomalies ------------------------------------
    collisions = find_collisions({p: id_sites(p, texts[p], cfg) for p in sorted(reps.values()) if p in texts})
    anomalies = []
    for sha, ps in sorted(exact_groups.items()):
        if len({parse_name(Path(p).stem)["stem"] for p in ps}) > 1:
            anomalies.append({"kind": "exact", "kept": reps[sha], "paths": ps})
    for e in edges:
        if e["sim"] >= IDENTICAL_TEXT_SIMILARITY and parse_name(Path(e["a"]).stem)["stem"] != parse_name(Path(e["b"]).stem)["stem"]:
            anomalies.append({"kind": "text_identical", "kept": min((e["a"], e["b"]), key=rank_key), "paths": [e["a"], e["b"]]})

    # LLM queue -------------------------------------------------------------------
    verdict_dir = work / "work" / "verdicts"
    verdict_dir.mkdir(parents=True, exist_ok=True)
    reviewed, escalate = set(), {}
    if verdict_dir.exists():
        for vf in verdict_dir.glob("*.json"):
            try:
                v = json.loads(vf.read_text(encoding="utf-8"))
                cid = v.get("cluster_id", vf.stem)
                reviewed.add(cid)
                why = escalation_reason(v, cfg)
                if why:
                    escalate[cid] = why
            except Exception:
                pass
    queue_dir = work / "work" / "queue"
    if queue_dir.exists():
        shutil.rmtree(queue_dir)
    queue_dir.mkdir(parents=True)
    ranked = sorted(clusters, key=lambda c: (-len(c["members"]), c["id"]))
    slots = cfg["max_llm_clusters_per_run"]
    for c in ranked:
        c["reviewed"] = c["id"] in reviewed
        c["queued"] = False
        c["deferred"] = False
        if c["reviewed"] and c["id"] not in escalate:
            continue
        if slots <= 0:
            c["deferred"] = True  # needs a review, but the cap is used up: queued by a later run
            continue
        slots -= 1
        c["queued"] = True
        c_chains = [ch for ch in chains if ch["members"][0] in c["members"]]
        decision_check = {doctypes[m]["type"] for m in c["members"]} >= {"requirement", "adr"}
        review = route_review(c, c_chains, decision_check, escalate.get(c["id"]), cfg)
        c["review"] = review
        item = {
            "cluster_id": c["id"],
            "read_words": cfg["llm_read_words"],
            "review": review,
            "members": [
                {
                    "path": m,
                    "also_at": [x for x in exact_groups.get(byp[m]["sha256"], []) if x != m],
                    "format": byp[m]["format"],
                    "text_path": str(tdir / f"{byp[m]['sha256']}.md"),
                    "size_bytes": byp[m]["size"],
                    "tokens": byp[m]["tokens"],
                    "revision_signals": info[m]["name"] | {k: info[m][k] for k in ("text_version", "text_date", "core_modified", "mtime")},
                    **({"doc_type": doctypes[m]["type"], "type_source": doctypes[m]["type_source"], "doc_id": doctypes[m]["id"],
                        "doc_status": doctypes[m]["status"]} if doctypes[m]["type"] else {}),
                    **({"type_confidence": doctypes[m]["confidence"]} if "confidence" in doctypes[m] else {}),
                }
                for m in c["members"]
            ],
            "chains": c_chains,
            "near_duplicate_pairs": [e for e in edges if e["a"] in c["members"] and e["b"] in c["members"]],
            "decision_check": decision_check,
        }
        write_json(queue_dir / f"{c['id']}.json", item)
    routing = write_routing(work, ranked, cfg, classify_queued, classify_deferred)

    analysis = {
        "analysis_version": 1,
        "extract_version": EXTRACT_VERSION,
        "source": str(source),
        "files": files,
        "reps": reps,
        "exact_groups": exact_groups,
        "edges": edges,
        "dup_groups": dup_groups,
        "subsumed": subsumed,
        "chains": chains,
        "clusters": ranked,
        "cluster_cut": cut,
        "collisions": collisions,
        "anomalies": anomalies,
        "doc_types": typed,
        "classification": {"enabled": cfg["classify_untyped"], "labels_applied": labelled, "queued": classify_queued, "deferred": classify_deferred},
        "routing": routing,
        "unlinked": unlinked,
        "backend": cfg["embedding_backend"],
        "model": cfg["embedding_model"] if cfg["embedding_backend"] == "fastembed" else None,
    }
    write_json(work / "analysis.json", analysis)
    queued = sum(c["queued"] for c in ranked)
    deferred = sum(c.get("deferred", False) for c in ranked)
    write_state(work, cfg, {"analyze": {"files": len(files), "new_or_changed": new_or_changed, "clusters": len(clusters),
                                        "queued": queued, "deferred": deferred}})
    print(f"analyzed {len(files)} files ({new_or_changed} new or changed); {len(clusters)} clusters, {queued} queued for review")
    if deferred:
        print(f"deferred: {deferred} cluster(s) also need a review but max_llm_clusters_per_run ({cfg['max_llm_clusters_per_run']}) "
              "is used up; review the queue, then run analyze/update again to queue them (or raise the cap)")
    print(f"queue: {queue_dir}")
    if cfg["classify_untyped"]:
        print(f"classify: {classify_queued} document(s) to label with {cfg['classify_model']} ({classify_deferred} deferred); {labelled} typed by earlier labels")
    for model, ids in routing["review"].items():
        print(f"review routing: {len(ids)} cluster(s) -> {model}")
    for e in routing["escalate"]:
        print(f"escalated: {e['cluster_id']} ({e['reason']})")


def cmd_update(args):
    """Re-analyze after the source changed and report what was added, modified or removed."""
    out = resolve_out(args)
    work = out / WORKDIR
    ap = work / "analysis.json"
    if not ap.exists():
        die("no earlier analysis found; run 'analyze' first")
    old = {f["path"]: f["sha256"] for f in json.loads(ap.read_text(encoding="utf-8"))["files"]}
    cmd_analyze(args)
    an = json.loads(ap.read_text(encoding="utf-8"))
    new = {f["path"]: f["sha256"] for f in an["files"]}
    added = sorted(p for p in new if p not in old)
    modified = sorted(p for p in new if p in old and new[p] != old[p])
    removed = sorted(p for p in old if p not in new)
    touched = set(added) | set(modified)
    affected = [c["id"] for c in an["clusters"] if touched & set(c["members"])]
    queue = sorted(q.stem for q in (work / "work" / "queue").glob("*.json"))
    known = {c["id"] for c in an["clusters"]}
    vdir = work / "work" / "verdicts"
    stale = sorted(v.stem for v in vdir.glob("*.json") if v.stem not in known) if vdir.exists() else []
    changes = {
        "added": added,
        "modified": modified,
        "removed": removed,
        "unchanged": len(new) - len(added) - len(modified),
        "affected_clusters": affected,
        "queued_clusters": queue,
        "stale_verdicts": stale,
    }
    write_json(work / "changes.json", changes)
    write_state(work, load_config(out, args.config), {"update": {k: (len(v) if isinstance(v, list) else v) for k, v in changes.items()}})
    print(f"update: {len(added)} added, {len(modified)} modified, {len(removed)} removed, {changes['unchanged']} unchanged")
    for label, items in (("added", added), ("modified", modified), ("removed", removed)):
        for item in items[:20]:
            print(f"  {label}: {item}")
        if len(items) > 20:
            print(f"  ... {len(items) - 20} more {label}")
    print(f"{len(queue)} cluster(s) need review ({len(affected)} contain a new or modified file); {len(stale)} stale verdict(s) match no current cluster")
    print(f"changes: {work / 'changes.json'}")
    if not (added or modified or removed):
        print("nothing changed; staging is current")
    else:
        print("next: review the queued clusters, then run 'apply'")


def write_state(work, cfg, extra):
    path = work / "state.json"
    state = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    state.update(extra)
    state["config"] = cfg
    state["updated"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    write_json(path, state)


# -------------------------------------------------------------------------- decide


def load_verdicts(work):
    """Read verdict files. Malformed ones are skipped with a warning (missing verdict = keep)."""
    verdicts, warnings = [], []
    vdir = work / "work" / "verdicts"
    for vf in sorted(vdir.glob("*.json")) if vdir.exists() else []:
        try:
            v = json.loads(vf.read_text(encoding="utf-8"))
            if not isinstance(v, dict):
                raise ValueError("not an object")
            v.setdefault("cluster_id", vf.stem)
            v["revisions"] = list(v.get("revisions") or [])
            v["conflicts"] = list(v.get("conflicts") or [])
            v["decision_checks"] = list(v.get("decision_checks") or [])
            v["doc_type_guesses"] = list(v.get("doc_type_guesses") or [])
            verdicts.append(v)
        except Exception as exc:
            warnings.append(f"verdict {vf.name} ignored: {exc}")
    return verdicts, warnings


def decide(an, cfg, overrides, verdicts):
    """Resolve an action/reason per file. Precedence:
    overrides -> exact -> cross-format -> near-duplicate (if exclude) -> superseded
    -> low_confidence -> near_duplicate_flag -> subsumed.
    Returns (decisions by path, warnings).
    """
    files = {f["path"]: f for f in an["files"]}
    dec, warnings = {}, []
    thr = cfg["low_confidence_threshold"]

    def put(path, action, reason, kept=None, evidence=None, confidence=None):
        dec[path] = {"action": action, "reason": reason, "kept_instead": kept, "evidence": evidence or {}, "confidence": confidence}

    for p, f in files.items():
        if f["status"] == "not_ingestible":
            put(p, "not_ingestible", "not_ingestible", evidence={"extension": f["ext"]})
        elif f["status"] == "unreadable":
            put(p, "unreadable", "unreadable", evidence={"error": f["error"]})
        elif f["status"] == "skipped":
            put(p, "exclude", "no_extract", evidence={"note": "matched --no-extract; never opened"})

    reps = an["reps"]
    rep_paths = set(reps.values())
    for p, f in files.items():
        if p in dec or p in rep_paths:
            continue
        put(p, "exclude", "exact_duplicate", kept=reps[f["sha256"]], evidence={"sha256": f["sha256"]})

    edge_sim = {}
    for e in an["edges"]:
        edge_sim[(e["a"], e["b"])] = edge_sim[(e["b"], e["a"])] = e["sim"]
    flagged = {}
    for g in an["dup_groups"]:
        keeper = g["keeper"]
        for m in g["members"]:
            if m == keeper:
                continue
            sims = [edge_sim[(m, o)] for o in g["members"] if (m, o) in edge_sim]
            ev = {"similarity": max(sims) if sims else None, "to_keeper": edge_sim.get((m, keeper))}
            if files[m]["format"] != files[keeper]["format"]:
                put(m, "exclude", "format_duplicate", kept=keeper, evidence=ev)
            elif cfg["near_duplicate_action"] == "exclude":
                put(m, "exclude", "near_duplicate", kept=keeper, evidence=ev)
            else:
                flagged[m] = (keeper, ev)

    # exact copies of an excluded representative point at the final keeper
    for p, d in list(dec.items()):
        if d["reason"] == "exact_duplicate":
            r = reps[files[p]["sha256"]]
            if r in dec and dec[r]["action"] == "exclude":
                d["kept_instead"] = dec[r]["kept_instead"]

    def alive(p):
        return p in files and p not in dec

    # revisions -----------------------------------------------------------------
    verdict_rev = {}
    for v in verdicts:
        for r in v["revisions"]:
            try:
                sup, by = r["superseded"], r["superseded_by"]
                conf = float(r.get("confidence", 0))
            except (KeyError, TypeError, ValueError):
                warnings.append(f"verdict {v['cluster_id']}: malformed revision entry ignored")
                continue
            if sup not in files or by not in files or sup == by:
                warnings.append(f"verdict {v['cluster_id']}: revision names unknown paths ({sup} / {by})")
                continue
            verdict_rev[sup] = {"by": by, "confidence": conf, "rationale": r.get("rationale", ""), "unique_content": list(r.get("unique_content") or [])}
    handled = set()
    for ch in an["chains"]:
        if not ch["order"]:
            continue
        newest = ch["order"][-1]
        for p in ch["order"][:-1]:
            if not alive(p):
                continue
            handled.add(p)
            ev = {"agreeing": ch["agreeing"], "contradicting": ch["contradicting"], "mtime_agrees": ch["mtime_agrees"]}
            vr = verdict_rev.get(p)
            if ch["deterministic"]:
                if vr and vr["by"] != newest:
                    warnings.append(f"{p}: verdict says superseded by {vr['by']}, but signals say {newest}; signals kept")
                put(p, "exclude", "superseded", kept=newest, evidence=ev | {"verdict": bool(vr)}, confidence=vr["confidence"] if vr else None)
            elif vr and vr["confidence"] >= thr:
                put(p, "exclude", "superseded", kept=vr["by"], evidence=ev | {"rationale": vr["rationale"]}, confidence=vr["confidence"])
            else:
                put(p, "include", "low_confidence_keep", kept=newest, evidence=ev | {"verdict": bool(vr)}, confidence=vr["confidence"] if vr else None)
    for p, vr in sorted(verdict_rev.items()):
        if p in handled or not alive(p):
            continue
        if vr["confidence"] >= thr:
            put(p, "exclude", "superseded", kept=vr["by"], evidence={"rationale": vr["rationale"]}, confidence=vr["confidence"])
        else:
            put(p, "include", "low_confidence_keep", kept=vr["by"], evidence={"rationale": vr["rationale"]}, confidence=vr["confidence"])

    for p, (keeper, ev) in sorted(flagged.items()):
        # a flag that points at an excluded file would send the reader nowhere
        if p not in dec and dec.get(keeper, {}).get("action") != "exclude":
            put(p, "include", "near_duplicate_flag", kept=keeper, evidence=ev)
    for s in an["subsumed"]:
        p = s["path"]
        if p in dec:
            continue
        for c in s["containers"]:
            if alive(c["path"]) or (c["path"] in dec and dec[c["path"]]["action"] != "exclude"):
                put(p, "include", "subsumed_flag", kept=c["path"], evidence={"containment": c["containment"]})
                break

    for p, f in files.items():
        if p not in dec:
            ev = {"text_free": True} if f["status"] == "text_free" else {}
            put(p, "include", "unique", evidence=ev)

    # overrides win over everything except unreadable / not_ingestible --------------
    for p, o in overrides.items():
        if p not in files:
            warnings.append(f"override for unknown path ignored: {p}")
            continue
        if dec[p]["action"] in ("unreadable", "not_ingestible") or dec[p]["reason"] == "no_extract":
            warnings.append(f"override cannot rescue {dec[p]['reason']} file: {p}")
            continue
        put(p, "include" if o["action"] == "include" else "exclude", f"override_{o['action']}", evidence={"note": o["note"]})

    for p, d in dec.items():
        if d["action"] == "include" and files[p]["format"] == "pptx":
            d["action"] = "convert"
    return dec, warnings, verdict_rev


# --------------------------------------------------------------------------- apply


def staged_name(rel):
    return rel if rel.lower().endswith(".md") else rel + ".md"


def front_matter(fields):
    import yaml

    body = yaml.safe_dump(fields, sort_keys=False, allow_unicode=True, width=10000, default_flow_style=False)
    return f"---\n{body}---\n"


def make_doc(rel, fmt, sha, status, text, warnings):
    """Staged Markdown for one document, with front matter."""
    meta, body, ok = None, text, True
    if fmt == "md":
        meta, body, ok = split_front_matter(text)
        if not ok:
            warnings.append(f"{rel}: front matter did not parse; left in the body")
    fields = {
        "source_path": rel,
        "source_format": fmt,
        "sha256": sha,
        "status": status,
        "description": describe("" if fmt in RAW_FENCED else body, Path(rel).stem),
    }
    if meta:
        fields["source_front_matter"] = meta
    return front_matter(fields) + ("\n" + body.lstrip("\n") if body.strip() else "")


def pptx_notes(path):
    from pptx import Presentation

    prs = Presentation(str(path))
    parts = []
    for i, slide in enumerate(prs.slides, 1):
        if slide.has_notes_slide:
            t = slide.notes_slide.notes_text_frame.text.strip() if slide.notes_slide.notes_text_frame else ""
            if t:
                parts.append(f"## Slide {i}\n\n{t}\n")
    return "\n".join(parts)


def convert_pptx(src, dest):
    """Convert one deck to PDF with LibreOffice. Serial, private profile, works on a copy."""
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        raise RuntimeError("soffice not found")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        copy = tmp / "deck.pptx"
        shutil.copyfile(src, copy)
        outdir = tmp / "out"
        outdir.mkdir()
        proc = subprocess.run(
            [soffice, "--headless", f"-env:UserInstallation=file://{tmp / 'profile'}", "--convert-to", "pdf", "--outdir", str(outdir), str(copy)],
            capture_output=True, text=True, timeout=300,
        )
        pdf = outdir / "deck.pdf"
        if proc.returncode != 0 or not pdf.exists():
            raise RuntimeError((proc.stderr or proc.stdout or "no output").strip()[:300])
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(pdf, dest)


def norm_ws(s):
    return " ".join(s.lower().split())


def cmd_apply(args):
    source = Path(args.source).expanduser().resolve()
    out = resolve_out(args)
    check_paths(source, out)
    cfg = load_config(out, args.config)
    overrides = load_overrides(out, args.overrides)
    work = out / WORKDIR
    ap = work / "analysis.json"
    if not ap.exists():
        die("no analysis found; run 'analyze' first")
    an = json.loads(ap.read_text(encoding="utf-8"))
    files = {f["path"]: f for f in an["files"]}
    for p, f in files.items():
        full = source / p
        if not full.exists() or full.stat().st_size != f["size"] or full.stat().st_mtime_ns != f["mtime_ns"]:
            die(f"source changed since analyze ({p}); run 'analyze' again")
    tdir = work / "text" / f"v{an['extract_version']}"

    verdicts, warnings = load_verdicts(work)
    dec, dwarn, verdict_rev = decide(an, cfg, overrides, verdicts)
    warnings += dwarn
    known_clusters = {c["id"] for c in an["clusters"]}
    for v in verdicts:
        if v["cluster_id"] not in known_clusters:
            warnings.append(f"verdict for cluster {v['cluster_id']} matches no current cluster (stale?)")
        if v.get("partial_read"):
            warnings.append(f"verdict {v['cluster_id']} was written from a partial read")

    def text_of(p):
        return (tdir / f"{files[p]['sha256']}.md").read_text(encoding="utf-8")

    staging = out / "staging"
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)
    pdf_cache = work / "pdf"
    written, sidecars, used = {}, [], set()

    def claim(rel, sha):
        name = rel
        if name in used:
            stem, dot, ext = rel.rpartition(".")
            name = f"{stem}.dup-{sha[:8]}.{ext}"
            warnings.append(f"staged name collision for {rel}; wrote {name}")
        used.add(name)
        return name

    def emit(rel, content):
        dest = staging / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if content and not content.endswith("\n"):
            content += "\n"  # line counters (wc -l, graphify coverage) miss an unterminated last line
        dest.write_text(content, encoding="utf-8")

    for p in sorted(files):
        d, f = dec[p], files[p]
        if d["action"] not in ("include", "convert"):
            continue
        status = "unique" if d["reason"] == "unique" else d["reason"]
        if f["format"] == "pptx":
            pdf = pdf_cache / f"{f['sha256']}.pdf"
            try:
                if not pdf.exists():
                    convert_pptx(source / p, pdf)
            except Exception as exc:
                d.update(action="unreadable", reason="conversion_failed", evidence={"error": str(exc)})
                continue
            shutil.copyfile(pdf, _prep(staging / claim(p + ".pdf", f["sha256"])))
            try:
                notes = pptx_notes(source / p)
            except Exception as exc:
                notes = ""
                warnings.append(f"{p}: speaker notes unreadable ({exc})")
            desc = describe(text_of(p), Path(p).stem)
            fm = front_matter({"source_path": p, "source_format": "pptx", "sha256": f["sha256"], "status": status, "description": desc})
            emit(claim(p + ".notes.md", f["sha256"]), fm + ("\n" + notes if notes else "\nNo speaker notes.\n"))
            written[p] = p + ".pdf"
            continue
        rel = claim(staged_name(p), f["sha256"])
        emit(rel, make_doc(p, f["format"], f["sha256"], status, text_of(p), warnings))
        written[p] = rel

    # curated sidecars --------------------------------------------------------------
    for sup, vr in sorted(verdict_rev.items()):
        if dec.get(sup, {}).get("reason") == "superseded" and vr["unique_content"]:
            rel = f"_curated/historical/{staged_name(sup)}"
            emit(rel, make_doc(sup, files[sup]["format"], files[sup]["sha256"], "superseded", text_of(sup), warnings))
            sidecars.append(rel)

    conflicts = []
    for v in verdicts:
        for c in v["conflicts"]:
            stmts = []
            for s in c.get("statements") or []:
                path, quote = s.get("path"), s.get("quote", "")
                if path not in files:
                    warnings.append(f"conflict '{c.get('topic')}': unknown path {path}")
                    continue
                cached = tdir / f"{files[path]['sha256']}.md"
                verified = bool(quote) and cached.exists() and norm_ws(quote) in norm_ws(cached.read_text(encoding="utf-8"))
                if not verified:
                    warnings.append(f"conflict '{c.get('topic')}': quote not found verbatim in {path}")
                stmts.append({"path": path, "quote": quote, "location": s.get("location", ""), "verified": verified})
            conflicts.append({"topic": c.get("topic", ""), "statements": stmts, "rationale": c.get("rationale", ""), "cluster_id": v["cluster_id"]})
    def verified_side(side, label, topic):
        side = side or {}
        path, quote = side.get("path"), side.get("quote", "")
        if path not in files:
            warnings.append(f"decision check '{topic}': unknown {label} path {path}")
            return None
        if not quote:
            return {"path": path, "quote": "", "location": side.get("location", ""), "verified": True}
        cached = tdir / f"{files[path]['sha256']}.md"
        ok = cached.exists() and norm_ws(quote) in norm_ws(cached.read_text(encoding="utf-8"))
        if not ok:
            warnings.append(f"decision check '{topic}': quote not found verbatim in {path}")
        return {"path": path, "quote": quote, "location": side.get("location", ""), "verified": ok}

    checks = []
    for v in verdicts:
        for c in v["decision_checks"]:
            kind = c.get("kind") if c.get("kind") in ("conflict", "gap", "cant_tell") else "cant_tell"
            topic = c.get("topic", "")
            req, adr = verified_side(c.get("requirement"), "requirement", topic), verified_side(c.get("adr"), "adr", topic)
            row = {"kind": kind, "topic": topic, "requirement": req, "adr": adr, "rationale": c.get("rationale", ""),
                   "requirement_version": c.get("requirement_version", ""), "adr_status": c.get("adr_status", ""),
                   "cluster_id": v["cluster_id"]}
            if kind == "conflict" and req and adr:
                conflicts.append({"topic": f"[requirement vs ADR] {topic}", "statements": [req, adr],
                                  "rationale": " ".join(x for x in (
                                      f"ADR status: {row['adr_status']}." if row["adr_status"] else "",
                                      f"Requirement version: {row['requirement_version']}." if row["requirement_version"] else "",
                                      row["rationale"]) if x),
                                  "cluster_id": v["cluster_id"]})
            else:
                checks.append(row)
    write_json(work / "decision_checks.json", {"checks": checks, "unlinked": an.get("unlinked", [])})
    if conflicts:
        body = ["# Conflicts between documents", ""]
        for i, c in enumerate(conflicts, 1):
            body += [f"## {i}. {c['topic']}", ""]
            for s in c["statements"]:
                loc = f" ({s['location']})" if s["location"] else ""
                flag = "" if s["verified"] else " [quote not verified]"
                body += [f"- `{s['path']}`{loc}: \"{s['quote']}\"{flag}"]
            if c["rationale"]:
                body += ["", c["rationale"]]
            body.append("")
        text = "\n".join(body)
        fm = front_matter({
            "source_path": "_curated/CONFLICTS.md", "source_format": "generated", "sha256": sha256_text(text),
            "status": "generated", "description": f"{len(conflicts)} conflict(s) found between documents in the corpus",
        })
        emit("_curated/CONFLICTS.md", fm + "\n" + text)
        sidecars.append("_curated/CONFLICTS.md")
    write_json(work / "conflicts.json", conflicts)

    # outputs -----------------------------------------------------------------------
    run_id = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    with open(work / "decisions.jsonl", "w", encoding="utf-8") as fh:
        for p in sorted(files):
            d = dec[p]
            row = {"run_id": run_id, "path": p, "sha256": files[p]["sha256"], **{k: d[k] for k in ("action", "reason", "kept_instead", "evidence", "confidence")}}
            fh.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
    report = build_report(an, cfg, dec, files, verdicts, conflicts, sidecars, warnings, out, source, checks)
    (work / "REPORT.md").write_text(report, encoding="utf-8")
    counts = collections.Counter(d["action"] for d in dec.values())
    write_state(work, cfg, {"apply": {"run_id": run_id, "counts": dict(counts), "overrides": len(overrides), "warnings": len(warnings)}})
    print(f"apply complete: {counts.get('include', 0) + counts.get('convert', 0)} staged, {counts.get('exclude', 0)} excluded, "
          f"{counts.get('unreadable', 0)} unreadable, {counts.get('not_ingestible', 0)} not ingestible")
    print(f"report: {work / 'REPORT.md'}")
    print(f"next: curate.py link --source {source} --out {out}   (graphify-out/ then lands in {out}, not the project)")
    print(f"then: cd {source} && /graphify {staging}")


def cmd_link(args):
    """Point <source>/graphify-out at <out>/graphify-out so Graphify's output stays out of the project.

    This is the only write the skill makes under --source: one symlink.
    """
    source = Path(args.source).expanduser().resolve()
    out = resolve_out(args)
    check_paths(source, out)
    target = out / "graphify-out"
    target.mkdir(parents=True, exist_ok=True)
    _symlink(source / "graphify-out", target)
    _symlink(source / ".docs-curator", out / ".docs-curator")
    if args.gitignore:
        _gitignore(source, args.gitignore)
    print(f"next: cd {source} && /graphify {out / 'staging'}")


def _symlink(link, target):
    target.mkdir(parents=True, exist_ok=True)
    if link.is_symlink():
        if Path(os.readlink(link)).resolve() == target.resolve():
            print(f"link already in place: {link} -> {target}")
            return
        die(f"{link} is a symlink to {os.readlink(link)}; remove it yourself if you want it repointed")
    if link.exists():
        die(f"{link} already exists and is not a symlink; move it aside (it may be an earlier graph) and re-run")
    link.symlink_to(target, target_is_directory=True)
    print(f"linked: {link} -> {target}")


def _gitignore(source, scope):
    """Add `.docs-curator` to the project's .gitignore or to the global git excludes file.

    No trailing slash: git treats a symlink as a file, so `.docs-curator/` would not match it.
    """
    entry = ".docs-curator"
    if scope == "project":
        path = source / ".gitignore"
    else:
        res = subprocess.run(["git", "config", "--global", "core.excludesFile"], capture_output=True, text=True)
        configured = res.stdout.strip()
        if configured:
            path = Path(configured).expanduser()
        else:
            path = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "git" / "ignore"
    lines = path.read_text().splitlines() if path.exists() else []
    if entry in (ln.strip().rstrip("/") for ln in lines):
        print(f"gitignore already lists {entry}: {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    text = path.read_text() if path.exists() else ""
    path.write_text(text + ("" if not text or text.endswith("\n") else "\n") + entry + "\n")
    print(f"added {entry} to {path}")


def _prep(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def cap(items, limit):
    items = list(items)
    shown = ", ".join(f"`{x}`" for x in items[:limit])
    return shown + (f" (+{len(items) - limit} more)" if len(items) > limit else "")


CODE_EXTS = {".py", ".java", ".kt", ".kts", ".scala", ".go", ".rs", ".js", ".jsx", ".ts", ".tsx", ".rb", ".php",
             ".cs", ".cpp", ".cc", ".cxx", ".c", ".h", ".hpp", ".swift", ".lua", ".sh"}


def linked_code_lines(dec, files, source):
    """Report kept Markdown docs whose source front matter has `applies_to` (code paths or symbols).

    A value that looks like a path (has a '/' or a code extension) and does not exist under the source is flagged.
    Symbols are listed as-is; they are checked by the code-graph skill, not here.
    """
    rows = []
    for p in sorted(dec):
        if dec[p]["action"] not in ("include", "convert") or files[p].get("format") != "md":
            continue
        try:
            meta, _, ok = split_front_matter((Path(source) / p).read_text(encoding="utf-8", errors="replace"))
        except OSError:
            continue
        targets = (meta or {}).get("applies_to") if ok else None
        if isinstance(targets, str):
            targets = [targets]
        if not isinstance(targets, list):
            continue
        for t in map(str, targets):
            pathlike = "/" in t or Path(t).suffix.lower() in CODE_EXTS
            missing = pathlike and not (Path(source) / t.split("::")[0]).exists()
            rows.append(f"- `{p}` -> `{t}`" + (" **[path not found in source]**" if missing else ""))
    return rows


def build_report(an, cfg, dec, files, verdicts, conflicts, sidecars, warnings, out, source, checks=()):
    lim = cfg["report_group_member_limit"]
    by_reason = collections.defaultdict(list)
    for p, d in sorted(dec.items()):
        by_reason[d["reason"]].append(p)
    totals = collections.Counter(d["action"] for d in dec.values())
    L = ["# docs-curator report", "", f"Source: `{source}`  ", f"Output: `{out}`", "", "## Totals", ""]
    L += [f"- Files scanned: {len(files)}"] + [f"- {a}: {n}" for a, n in sorted(totals.items())]
    L += [f"- Embedding backend: {an['backend']}" + (f" ({an['model']})" if an.get("model") else ""), ""]

    L += ["## Excluded duplicates", ""]
    dups = [p for r in ("exact_duplicate", "format_duplicate", "near_duplicate") for p in by_reason.get(r, [])]
    groups = collections.defaultdict(list)
    for p in dups:
        groups[(dec[p]["kept_instead"], dec[p]["reason"])].append(p)
    for (kept, reason), ms in sorted(groups.items(), key=lambda kv: (str(kv[0][0]), kv[0][1])):
        L.append(f"- `{kept}` kept; {reason}: {cap(ms, lim)}")
    L += ["- none"] if not groups else []
    L.append("")

    L += ["## Filed under conflicting names", ""]
    for a in an["anomalies"]:
        L.append(f"- ({a['kind']}) kept `{a['kept']}`; also: {cap([p for p in a['paths'] if p != a['kept']], lim)}")
    L += ["- none"] if not an["anomalies"] else []
    L.append("")

    L += ["## Identifier collisions", ""]
    for c in an["collisions"]:
        sites = "; ".join(f"`{s['path']}` ({s['site']}: {s['title'] or '-'})" for s in c["sites"][:lim])
        L.append(f"- **{c['id']}**: {sites}")
    L += ["- none"] if not an["collisions"] else []
    L.append("")

    L += ["## Superseded", ""]
    for p in by_reason.get("superseded", []):
        L.append(f"- `{p}` superseded by `{dec[p]['kept_instead']}`" + (" (historical copy written)" if any(s.endswith(staged_name(p)) for s in sidecars) else ""))
    L += ["- none"] if not by_reason.get("superseded") else []
    L.append("")

    L += ["## Other exclusions", ""]
    others = [p for p, d in sorted(dec.items()) if d["action"] == "exclude" and d["reason"] not in ("exact_duplicate", "format_duplicate", "near_duplicate", "superseded")]
    L += [f"- `{p}`: {dec[p]['reason']}" for p in others] or ["- none"]
    L.append("")

    L += ["## Flagged but kept", ""]
    for r in ("near_duplicate_flag", "subsumed_flag", "low_confidence_keep"):
        for p in by_reason.get(r, []):
            L.append(f"- `{p}`: {r}, see `{dec[p]['kept_instead']}`")
    for p, f in sorted(files.items()):
        if f["status"] == "text_free":
            L.append(f"- `{p}`: text-free document (staged with an empty body, no OCR)")
    flagged_any = any(by_reason.get(r) for r in ("near_duplicate_flag", "subsumed_flag", "low_confidence_keep")) or any(f["status"] == "text_free" for f in files.values())
    L += ["- none"] if not flagged_any else []
    L.append("")

    L += ["## Unreadable", ""]
    L += [f"- `{p}`: {dec[p]['reason']} ({str(dec[p]['evidence'].get('error', ''))[:120]})" for p in by_reason.get("unreadable", []) + by_reason.get("conversion_failed", [])] or ["- none"]
    L += ["", "## Not ingestible", ""]
    L += [f"- `{p}`" for p in by_reason.get("not_ingestible", [])] or ["- none"]
    code_skipped = [p for p in by_reason.get("not_ingestible", []) if Path(p).suffix.lower() in CODE_EXTS]
    L += ["", f"Code files are never staged; {len(code_skipped)} of the files above are source code. Map code with the `code-graph` skill.", ""]
    L += ["## Linked code (applies_to)", ""]
    L += linked_code_lines(dec, files, source) or ["- none"]
    L += ["", "## Requirements and ADRs", ""]
    typed = an.get("doc_types", {})
    by_src = collections.Counter(d.get("type_source") for d in typed.values())
    L += [f"- Requirements: {sum(d['type'] == 'requirement' for d in typed.values())}; ADRs: {sum(d['type'] == 'adr' for d in typed.values())}; "
          f"typed by front matter ({by_src['front_matter']}), path globs ({by_src['path']}) or the classifier ({by_src['classifier']})."]
    cl = an.get("classification") or {}
    if cl.get("enabled"):
        L.append(f"- Classifier: {cl.get('labels_applied', 0)} document(s) typed from labels; {cl.get('queued', 0)} still waiting for labels"
                 + (f"; {cl['deferred']} deferred past classify_max_docs_per_run." if cl.get("deferred") else "."))
    for v in verdicts:
        for g in v["doc_type_guesses"]:
            L.append(f"- guessed by the reviewer (no front matter or glob matched): `{g.get('path')}` as {g.get('type')}")
    n_conf = sum(1 for c in conflicts if c["topic"].startswith("[requirement vs ADR]"))
    L += [f"- Requirement-vs-ADR conflicts (also in `_curated/CONFLICTS.md`): {n_conf}"]
    for c in checks:
        sides = " | ".join(f"`{x['path']}`" + ("" if x["verified"] else " [quote not verified]") for x in (c["requirement"], c["adr"]) if x)
        L.append(f"- {c['kind']}: {c['topic']} ({sides})" + (f" - {c['rationale']}" if c["rationale"] else ""))
    L += ["", "### Unlinked", "", "Gaps, not conflicts: a requirement with no ADR in its cluster, or an ADR with no requirement.", ""]
    L += [f"- {u['type']} `{u['path']}`" for u in an.get("unlinked", [])] or ["- none"]
    L += ["", "## Sidecars written into staging", ""]
    L += [f"- `{s}`" for s in sidecars] or ["- none"]

    pending = [c for c in an["clusters"] if not c["reviewed"] and c["id"] not in {v["cluster_id"] for v in verdicts}]
    L += ["", "## LLM queue", ""]
    L.append(f"- Clusters: {len(an['clusters'])}; reviewed (verdict present): {len(an['clusters']) - len(pending)}; pending: {len(pending)}")
    for c in pending:
        L.append(f"  - `{c['id']}` {'(queued)' if c.get('queued') else '(deferred past max_llm_clusters_per_run)'}: {cap(c['members'], lim)}")
    L += ["- conflicts recorded: %d" % len(conflicts)]
    if warnings:
        L += ["", "## Warnings", ""] + [f"- {w}" for w in warnings]
    L += ["", "## Staging method", "",
          "Generated. Markdown is written from the Phase 1 cached extraction, with front matter. Kept `.pptx` decks are converted to PDF with LibreOffice (serial, private profile) and paired with a `.notes.md` sidecar. Nothing is copied or linked from the source.",
          "", "## Next step", "", f"Build the docs graph (the skill asks for approval first): `cd {source} && /graphify {out / 'staging'}`. For code, use the `code-graph` skill.", ""]
    return "\n".join(L)


# ----------------------------------------------------------------------------- cli


def build_parser():
    ap = argparse.ArgumentParser(prog="curate.py", description="Curate a read-only document folder into a Graphify staging tree.")
    sub = ap.add_subparsers(dest="command", required=True)
    for name, fn, help_ in (
        ("analyze", cmd_analyze, "inventory, extract, group duplicates, find revision chains and clusters, write the LLM queue"),
        ("update", cmd_update, "re-analyze after files were added, modified or removed; report the changes and queue only the affected clusters"),
        ("apply", cmd_apply, "apply verdicts and overrides, build staging/, REPORT.md and decisions.jsonl"),
        ("link", cmd_link, "symlink <source>/graphify-out and <source>/.docs-curator into <out> (the only writes under --source, plus .gitignore if asked)"),
    ):
        p = sub.add_parser(name, help=help_, description=help_)
        p.add_argument("--source", required=True, help="read-only source folder")
        p.add_argument("--out", help="output folder, outside --source (default: ~/curated/<basename of --source>)")
        p.add_argument("--config", help="config.yaml (default: <out>/config.yaml)")
        p.add_argument("--overrides", help="overrides.yaml (default: <out>/overrides.yaml)")
        if name in ("analyze", "update"):
            p.add_argument("--scope", metavar="FILE",
                           help="scope.yaml listing the only files to curate ({repo_sha, files: [path|{path|glob, questions}]}); other files are never hashed, opened or staged")
            p.add_argument("--no-extract", action="append", metavar="GLOB",
                           help="source-relative glob (repeatable); matching files are hashed but never opened or staged, e.g. PHI folders")
        if name == "link":
            p.add_argument("--gitignore", choices=("project", "global"), help="also add .docs-curator to <source>/.gitignore or to the global git excludes file")
        p.set_defaults(fn=fn)
    return ap


def main(argv=None):
    args = build_parser().parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()
