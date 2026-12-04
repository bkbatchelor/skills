#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6"]
# ///
"""kg: the repeatable docs-graph + code-graph pipeline around docs-curator, graphify and codegraph.

Deterministic steps only. Steps that need judgment (cluster verdicts, contradiction review,
graphify's LLM extraction, approving force=True or the token cost) stay with the
knowledge-graph skill, which calls these subcommands around them.

  kg init <repo> [--codegraph]   create ~/curated/<repo>/ with kg.yaml, start its git repo
  kg preflight                   check tools, skills, versions, config, symlinks, telemetry
  kg overrides [--dry-run]       regenerate overrides.yaml from git + kg.yaml rules
  kg curate                      snapshot, overrides, docs-curator analyze/update, PHI purge,
                                 verdict carry-forward, stale-verdict archive; stops first when
                                 documents are waiting for classifier labels
  kg review                      list batches waiting for labels, and clusters waiting for a
                                 verdict or a re-check
  kg apply                       docs-curator apply, $HOME symlinks, keeper + PHI checks, related repos
  kg graph prepare               PHI check, snapshot, changed files, cost estimate, big-file list
  kg graph check                 classify node loss of the merged graph against the snapshot
  kg graph labels                carry community labels forward from the snapshot
  kg graph finish                PHI check on the new graph, prune backups, log the run
  kg code                        codegraph sync (any branch)
  kg status                      where the pipeline stands and what to do next
  kg needs <sub>                 goals and questions file (needs.yaml): init, add-goal, approve-goals,
                                 add-question, set, list
  kg external <sub> <name>       goal-scoped curation of another repo: add, inventory, scope, build,
                                 apply, finish, status, prune
  kg restore [<timestamp>]       put a snapshot back (latest by default)
  kg all                         run every scripted step up to the next one that needs a person
                                 (with graph.refresh: on_request, stop after apply and sync the code graph)
  kg install-shim                write ~/.local/bin/kg

The repo is the git toplevel of the current directory unless --repo is given. Docs steps
(curate, apply, graph) run only on the branches in kg.yaml (default main, develop,
develop-*) with a clean tree; --allow-any-branch overrides and is logged.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

MIN_GRAPHIFY = (0, 9, 103)
HOME = Path.home()

EXIT_FAIL = 1        # generic failure / preflight blocked
EXIT_GATE = 2        # branch / clean-tree gate refused
EXIT_REVIEW = 3      # needs a person: unexplained node loss, pending reviews, keeper problems
EXIT_PHI = 4         # PHI found where it must not be

# docs-curator decisions that put content in staging (exclude, not_ingestible, unreadable do not)
STAGED_ACTIONS = {"include", "convert"}

SNAPSHOT_FILES = [  # (label, path relative to the curated dir)
    ("graph", "graphify-out/graph.json"),
    ("graph", "graphify-out/manifest.json"),
    ("graph", "graphify-out/.graphify_build.json"),
    ("graph", "graphify-out/.graphify_labels.json"),
    ("graph", "graphify-out/cost.json"),
    ("graph", "graphify-out/GRAPH_REPORT.md"),
    ("graph", "staging/graphify-out/cache"),
    ("curator", ".docs-curator/state.json"),
    ("curator", ".docs-curator/analysis.json"),
    ("curator", ".docs-curator/decisions.jsonl"),  # per-file outcomes; docs-curator keeps only the latest run
    ("curator", ".docs-curator/work/verdicts"),
    ("curator", ".docs-curator/work/classify/labels"),  # paid-for classifier labels
    ("curator", ".docs-curator/work/verdicts-stale"),
    ("curator", "overrides.yaml"),
]

DEFAULT_KG_YAML = """\
# kg.yaml: knowledge-graph pipeline settings for {name}. Hand-made; tracked in this folder's git repo.
# docs-curator's own settings stay in config.yaml; hand overrides in overrides.manual.yaml.
source: {source}

gating:                      # docs steps (curate, apply, graph) only; codegraph sync runs anywhere
  branches: [main, develop, "develop-*"]
  require_clean: true

# Source-relative fnmatch globs ("*" crosses "/"). Excluded from staging, their extracted text is
# purged after every analyze, and a match in staging, the text cache or graph.json stops the run.
phi_globs: []

overrides:
  tracked_only: true         # stage only git-tracked documents; everything else is excluded
  exclude_groups:            # tracked, but not documentation
    - note: "test fixture"
      globs: ["*/src/test/*", "tests/*"]
    - note: "build/tool config"
      globs: ["pom.xml", "*/pom.xml", "package.json", "*/package.json", "package-lock.json", "*/package-lock.json"]
    - note: "agent tooling (not product docs)"
      enabled: false
      globs: [".claude/*", ".github/prompts/*"]

# Excluded files whose kept_instead is also excluded, already checked and fine.
known_excluded_keepers: []

carry_forward:
  verdict_overlap: 0.8       # Jaccard overlap to copy a verdict to a re-numbered cluster
  label_agreement: 0.5       # share of labelled members that must agree to reuse a community label
  label_min_known: 0.5       # ...and share of all members that must have had a label before
  subset_max_members: 25     # a cluster that only lost members inherits the verdict of an old one this small

graph:
  refresh: always            # always: `kg all` and `kg status` lead on to the docs-graph run after apply.
                             # on_request: a routine refresh stops after apply (and `kg all` syncs the code
                             # graph); run `kg graph prepare` only when someone asks for a docs-graph rebuild.
  cost_cap_tokens: 1500000   # an estimate above this needs a separate explicit yes
  agent_overhead_tokens: 60000  # fixed cost per extraction agent, added to the estimate
  citation_ids: [ADR]        # "ADR-005 ..." cited in one chunk is linked to the ADR-005 file's node (kg graph fixups)
  parsed_content_multiplier: 0.5 # big/long files parsed with a script cost far less per content token
  content_token_multiplier: 1.7  # input tokens per token of file content (agents re-read it as they work);
                             # `kg graph finish` learns the real value from each run and prepare uses that
  big_file_bytes: 400000     # changed files above either limit get their own extraction chunk
  big_file_line_chars: 20000
  # excludes:                # gitignore-style patterns relative to staging/, written to graphify's
  #   - "*.xlsx.md"          # exclude memory on `kg graph prepare`; `!pattern` re-includes. Unset =
  #   - "!/docs/keep.md"     # leave graphify-out/.graphify_build.json as it is.

backups:
  keep: 3

external:                    # goal-scoped curation of other repos (`kg needs`, `kg external`)
  max_files: 50              # files across all questions; more needs a separate explicit yes
  cost_cap_tokens: 1500000   # estimated input tokens; more needs a separate explicit yes

related_repos: []
#  - name: corebridge
#    path: ~/Projects/other-repo
#    graph: ~/Projects/other-repo/graphify-out/graph.json   # read-only; never rebuilt from here
#    mapper: map_other_refs.py                              # optional, relative to this folder
"""

GITIGNORE = """\
# generated by docs-curator, graphify and kg; only hand-made inputs are tracked
staging/
.docs-curator/
graphify-out/
graphify-out.*/
backups/
.kg/
overrides.yaml
overrides.yaml.bak-*
*.bak-*
semantic-cache-backup/
corebridge-refs/
*-refs/
__pycache__/
"""


# ----------------------------------------------------------------------------- basics


def die(msg, code=EXIT_FAIL):
    print(f"kg: error: {msg}", file=sys.stderr)
    sys.exit(code)


def warn(msg):
    print(f"kg: warning: {msg}", file=sys.stderr)


def now_ts():
    return dt.datetime.now().strftime("%Y%m%dT%H%M%S")


def run(cmd, cwd=None, check=True, capture=False, env=None):
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, text=True, env=env,
                       capture_output=capture)
    if check and r.returncode != 0:
        detail = (r.stderr or r.stdout or "").strip()[-800:] if capture else ""
        die(f"command failed ({r.returncode}): {' '.join(map(str, cmd))}\n{detail}")
    return r


def git(repo, *args):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def read_json(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def write_json(path, data):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def load_yaml(path):
    import yaml

    return yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}


def matches(path, globs):
    return any(fnmatch.fnmatch(path, g) for g in globs)


def expand(p):
    """Expand ~ and $VARS, keep the result un-resolved (so $HOME stays $HOME)."""
    return Path(os.path.expandvars(os.path.expanduser(str(p))))


def home_form(p):
    """Write a path under $HOME with the literal $HOME prefix, whichever mount it resolves through."""
    p = Path(p)
    try:
        return HOME / p.resolve().relative_to(HOME.resolve())
    except ValueError:
        return p


def skill_dir(name):
    env = os.environ.get(f"KG_SKILL_{name.upper().replace('-', '_')}")
    return Path(env) if env else HOME / ".claude/skills" / name


def curated_root():
    return expand(os.environ.get("KG_CURATED_ROOT", "~/curated"))


# ----------------------------------------------------------------------------- context


class Ctx:
    """Resolved repo, curated folder and kg.yaml settings."""

    def __init__(self, repo_arg=None, need_config=True):
        start = Path(repo_arg).expanduser() if repo_arg else Path.cwd()
        top = git(start, "rev-parse", "--show-toplevel")
        if not top:
            die(f"{start} is not inside a git repository (pass --repo)")
        self.repo = Path(top)
        self.name = self.repo.name
        self.out = curated_root() / self.name
        self.kg_yaml = self.out / "kg.yaml"
        self.kgdir = self.out / ".kg"
        self.work = self.out / ".docs-curator"
        self.cfg = {}
        if need_config:
            if not self.kg_yaml.exists():
                die(f"{self.kg_yaml} not found; run `kg init {self.repo}` first")
            self.cfg = validate_config(load_yaml(self.kg_yaml), self.kg_yaml)
            src = expand(self.cfg["source"])
            if src.resolve() != self.repo.resolve():
                die(f"kg.yaml source {src} is not this repo ({self.repo})")

    def get(self, *keys, default=None):
        node = self.cfg
        for k in keys:
            if not isinstance(node, dict) or k not in node:
                return default
            node = node[k]
        return node

    @property
    def phi_globs(self):
        return list(self.cfg.get("phi_globs") or [])

    def log(self, step, **fields):
        self.kgdir.mkdir(parents=True, exist_ok=True)
        rec = {"at": dt.datetime.now().isoformat(timespec="seconds"), "step": step,
               "branch": git(self.repo, "branch", "--show-current"),
               "head": git(self.repo, "rev-parse", "--short", "HEAD"), **fields}
        with open(self.kgdir / "runs.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


CONFIG_KEYS = {"source", "gating", "phi_globs", "overrides", "known_excluded_keepers",
               "carry_forward", "graph", "backups", "related_repos", "external"}


def validate_config(cfg, path):
    if not isinstance(cfg, dict):
        die(f"{path} must be a mapping")
    unknown = sorted(set(cfg) - CONFIG_KEYS)
    if unknown:
        die(f"unknown keys in {path}: {', '.join(unknown)}")
    if not cfg.get("source"):
        die(f"{path}: `source` is required")
    for key in ("phi_globs", "known_excluded_keepers", "related_repos"):
        if not isinstance(cfg.get(key) or [], list):
            die(f"{path}: `{key}` must be a list")
    for g in cfg.get("overrides", {}).get("exclude_groups", []) or []:
        if not isinstance(g, dict) or not g.get("note") or not isinstance(g.get("globs"), list):
            die(f"{path}: each overrides.exclude_groups entry needs `note` and a `globs` list: {g!r}")
    for r in cfg.get("related_repos") or []:
        if not isinstance(r, dict) or not r.get("name") or not r.get("path"):
            die(f"{path}: each related_repos entry needs `name` and `path`: {r!r}")
    gx = (cfg.get("graph") or {}).get("excludes")
    if gx is not None and (not isinstance(gx, list) or not all(isinstance(x, str) and x.strip() for x in gx)):
        die(f"{path}: graph.excludes must be a list of gitignore-style patterns (relative to staging/)")
    rf = (cfg.get("graph") or {}).get("refresh")
    if rf is not None and rf not in GRAPH_REFRESH:
        die(f"{path}: graph.refresh must be one of: {', '.join(GRAPH_REFRESH)}")
    ci = (cfg.get("graph") or {}).get("citation_ids")
    if ci is not None and (not isinstance(ci, list) or not all(isinstance(x, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9]*", x) for x in ci)):
        die(f"{path}: graph.citation_ids must be a list of identifier prefixes such as ADR or NCCM")
    for k in ("max_files", "cost_cap_tokens"):
        v = (cfg.get("external") or {}).get(k)
        if v is not None and (not isinstance(v, int) or isinstance(v, bool) or v < 1):
            die(f"{path}: external.{k} must be a whole number of at least 1")
    smax = (cfg.get("carry_forward") or {}).get("subset_max_members")
    if smax is not None and (not isinstance(smax, int) or isinstance(smax, bool) or smax < 1):
        die(f"{path}: carry_forward.subset_max_members must be a whole number of at least 1")
    for k in ("verdict_overlap", "label_agreement", "label_min_known"):
        v = (cfg.get("carry_forward") or {}).get(k)
        if v is not None and not (0 < float(v) <= 1):
            die(f"{path}: carry_forward.{k} must be in (0, 1]")
    return cfg


# ----------------------------------------------------------------------------- gating


def gate_state(ctx):
    branch = git(ctx.repo, "branch", "--show-current") or "(detached)"
    dirty = git(ctx.repo, "status", "--porcelain") or ""
    allowed = ctx.get("gating", "branches", default=["main", "develop", "develop-*"])
    ok_branch = any(fnmatch.fnmatchcase(branch, p) for p in allowed)
    need_clean = ctx.get("gating", "require_clean", default=True)
    ok = ok_branch and (not dirty or not need_clean)
    return {"branch": branch, "allowed": allowed, "ok_branch": ok_branch, "dirty": bool(dirty),
            "dirty_lines": dirty.splitlines()[:10], "ok": ok}


def gate(ctx, args, step):
    st = gate_state(ctx)
    if st["ok"]:
        return st
    why = []
    if not st["ok_branch"]:
        why.append(f"branch '{st['branch']}' is not one of {st['allowed']}")
    if st["dirty"]:
        why.append("the working tree has uncommitted or untracked changes:\n    " + "\n    ".join(st["dirty_lines"]))
    if getattr(args, "allow_any_branch", False):
        warn(f"{step}: gate overridden (--allow-any-branch): " + "; ".join(why))
        ctx.log(step, gate_override=why)
        return st
    die(f"{step} refused: " + "; ".join(why) +
        "\nThe docs graph must reflect reviewed, merged content only. Switch branch / commit, "
        "or pass --allow-any-branch if you really mean it.", EXIT_GATE)


# ----------------------------------------------------------------------------- docs-curator glue


def curate_module():
    """Import docs-curator's curate.py for its file rules, so they can never drift from a copy."""
    path = skill_dir("docs-curator") / "scripts/curate.py"
    if not path.is_file():
        die(f"docs-curator not found at {path} (install it with agentic-library)")
    spec = importlib.util.spec_from_file_location("kg_curate", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for attr in ("SUPPORTED", "SKIP_DIRS", "walk", "WORKDIR"):
        if not hasattr(mod, attr):
            die(f"{path} no longer exposes `{attr}`; kg needs it to mirror docs-curator's file walk. "
                "Update kg.py for the new docs-curator before running.")
    return mod


def curate_cmd(ctx, *args):
    dc = skill_dir("docs-curator")
    return ["uv", "run", "--no-project", "--python", "3.12", "--with-requirements", dc / "requirements.txt",
            "python", dc / "scripts/curate.py", *args, "--source", ctx.repo, "--out", ctx.out]


def curator_supports_no_extract():
    path = skill_dir("docs-curator") / "scripts/curate.py"
    return path.is_file() and "--no-extract" in path.read_text(encoding="utf-8")


def run_curate(ctx, *args):
    """Run curate.py. For analyze/update, PHI globs go in as --no-extract so their text never exists
    (docs-curator >= 1.9.0); older versions extract it and `purge_phi` deletes it afterwards."""
    extra = []
    if args and args[0] in ("analyze", "update") and ctx.phi_globs:
        if curator_supports_no_extract():
            for g in ctx.phi_globs:
                extra += ["--no-extract", g]
        else:
            warn("installed docs-curator has no --no-extract; PHI text will be extracted, then purged")
    print(f"kg: docs-curator {' '.join(args)}" + (f" (--no-extract x{len(ctx.phi_globs)})" if extra else ""), flush=True)
    run(curate_cmd(ctx, *args) + extra, cwd=ctx.out)


# ----------------------------------------------------------------------------- overrides


def build_overrides(ctx, cm):
    """Return (entries, stats). entries: path -> (action, note)."""
    tracked_out = subprocess.run(["git", "-C", str(ctx.repo), "ls-files", "-z"], capture_output=True, check=True).stdout
    tracked = {p for p in tracked_out.decode("utf-8", "surrogateescape").split("\0") if p}
    walked = [f.relative_to(ctx.repo).as_posix() for f in cm.walk(ctx.repo)
              if f.suffix.lower() in cm.SUPPORTED]
    tracked_only = ctx.get("overrides", "tracked_only", default=True)
    groups = [("PHI (kg.yaml phi_globs)", ctx.phi_globs)]
    disabled = []
    for g in ctx.get("overrides", "exclude_groups", default=[]) or []:
        (groups if g.get("enabled", True) else disabled).append((g["note"], g["globs"]))

    entries = {}
    for p in walked:
        if matches(p, ctx.phi_globs):
            entries[p] = ("exclude", "PHI (kg.yaml phi_globs)")
            continue
        if tracked_only and p not in tracked:
            entries[p] = ("exclude", "gitignored or untracked")
            continue
        for note, globs in groups[1:]:
            if matches(p, globs):
                entries[p] = ("exclude", note)
                break

    manual_path = ctx.out / "overrides.manual.yaml"
    manual = []
    if manual_path.exists():
        data = load_yaml(manual_path)
        manual = data.get("overrides", []) if isinstance(data, dict) else data
        for it in manual or []:
            if not isinstance(it, dict) or it.get("action") not in ("include", "exclude") or not it.get("path"):
                die(f"bad entry in {manual_path}: {it!r}")
            p = str(it["path"])
            if it["action"] == "include" and matches(p, ctx.phi_globs):
                die(f"{manual_path} includes {p}, which matches phi_globs; PHI can never be included")
            entries[p] = (it["action"], it.get("note", ""))
    walked_set = set(walked)
    stats = {
        "walked": len(walked),
        "tracked": len(tracked & walked_set),
        "manual": len(manual or []),
        "manual_not_found": [str(it["path"]) for it in manual or [] if str(it["path"]) not in walked_set],
        "disabled_groups": {note: sum(1 for p in walked if p in tracked and matches(p, globs))
                            for note, globs in disabled},
    }
    return entries, stats


def cmd_overrides(args, ctx=None):
    ctx = ctx or Ctx(args.repo)
    cm = curate_module()
    entries, stats = build_overrides(ctx, cm)
    from collections import Counter

    counts = Counter(note for act, note in entries.values() if act == "exclude")
    excluded = sum(1 for act, _ in entries.values() if act == "exclude")
    print(f"overrides: {stats['walked']} supported files walked, {stats['tracked']} tracked")
    for note, n in counts.most_common():
        print(f"  exclude {n:5}  {note}")
    print(f"  manual  {stats['manual']:5}  from overrides.manual.yaml"
          + (f"  (not found in tree: {stats['manual_not_found']})" if stats["manual_not_found"] else ""))
    for note, n in stats["disabled_groups"].items():
        print(f"  note: {n} files kept that the disabled group '{note}' would exclude")
    print(f"  -> about {stats['walked'] - excluded} files left for curation")
    if getattr(args, "dry_run", False):
        return
    out = ctx.out / "overrides.yaml"
    branch = git(ctx.repo, "branch", "--show-current")
    lines = [f"# GENERATED by kg overrides on {dt.datetime.now().isoformat(timespec='seconds')} from "
             f"{home_form(ctx.repo)} @ {branch}. Do not edit: change kg.yaml or overrides.manual.yaml.",
             "overrides:"]
    for p in sorted(entries):
        act, note = entries[p]
        lines += [f"  - path: {json.dumps(p)}", f"    action: {act}", f"    note: {json.dumps(note)}"]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {out} ({len(entries)} entries)")


# ----------------------------------------------------------------------------- PHI


def phi_shas(analysis, globs):
    """sha256 values that belong only to PHI paths (a sha shared with a non-PHI file is kept)."""
    if not analysis or not globs:
        return set()
    phi, other = set(), set()
    for f in analysis.get("files", []):
        (phi if matches(f["path"], globs) else other).add(f["sha256"])
    return phi - other


def phi_cache_files(ctx, analysis):
    shas = phi_shas(analysis, ctx.phi_globs)
    found = []
    for sha in shas:
        found += [p for p in ctx.work.glob(f"text/*/{sha}.md")]
        found += [p for p in ctx.work.glob(f"pdf/{sha}.pdf")]
    return sorted(found)


def purge_phi(ctx):
    files = phi_cache_files(ctx, read_json(ctx.work / "analysis.json"))
    for p in files:
        p.unlink()
    print(f"phi: purged {len(files)} extracted-text cache file(s) of PHI paths")
    return len(files)


def phi_scan(ctx, where=("cache", "staging", "graph")):
    """Return a list of human-readable PHI findings. Empty means clean."""
    globs = ctx.phi_globs
    if not globs:
        return []
    hits = []
    if "cache" in where:
        hits += [f"text cache: {p}" for p in phi_cache_files(ctx, read_json(ctx.work / "analysis.json"))]
    if "staging" in where:
        st = ctx.out / "staging"
        if st.is_dir():
            for f in st.rglob("*"):
                if f.is_file() and "graphify-out" not in f.relative_to(st).parts:
                    rel = f.relative_to(st).as_posix()
                    if matches(rel, globs):
                        hits.append(f"staging: {rel}")
        for d in read_jsonl_last_run(ctx.work / "decisions.jsonl"):
            if d.get("action") in STAGED_ACTIONS and matches(d.get("path", ""), globs):
                hits.append(f"decisions.jsonl: {d['path']} is {d.get('action')}")
    if "graph" in where:
        for name in ("graph.json", ".graphify_extract.json"):
            g = read_json(ctx.out / "graphify-out" / name)
            for n in (g or {}).get("nodes", []):
                sf = str(n.get("source_file") or "")
                if sf and matches(rel_to_staging(ctx, sf), globs):
                    hits.append(f"{name}: node {n.get('id')} from {sf}")
    return hits


def phi_gate(ctx, where, step):
    hits = phi_scan(ctx, where)
    if hits:
        ctx.log(step, phi_stop=len(hits))
        die(f"{step} stopped: PHI paths found ({len(hits)}):\n  " + "\n  ".join(hits[:20]) +
            ("\n  ..." if len(hits) > 20 else "") +
            "\nNothing more runs until this is fixed. `kg curate` purges the text cache; staging or graph "
            "hits mean an override or phi_globs entry is wrong.", EXIT_PHI)


def read_jsonl_last_run(path):
    p = Path(path)
    if not p.exists():
        return []
    rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    if not rows:
        return []
    last = max(r.get("run_id", "") for r in rows)
    return [r for r in rows if r.get("run_id", "") == last]


def rel_to_staging(ctx, path):
    s = str(path)
    for base in {str(ctx.out / "staging"), str((ctx.out / "staging").resolve()), str(home_form(ctx.out / "staging"))}:
        if s.startswith(base + "/"):
            return s[len(base) + 1:]
    return s


# ----------------------------------------------------------------------------- snapshots


def tree_digest(ctx):
    """Content hash of everything a snapshot would copy, to skip identical snapshots."""
    import hashlib

    h = hashlib.sha256()
    for _, rel in SNAPSHOT_FILES:
        src = ctx.out / rel
        files = sorted(f for f in src.rglob("*") if f.is_file()) if src.is_dir() else ([src] if src.exists() else [])
        for f in files:
            h.update(str(f.relative_to(ctx.out)).encode())
            with open(f, "rb") as fh:
                for chunk in iter(lambda: fh.read(1 << 20), b""):
                    h.update(chunk)
    return h.hexdigest()


def snapshot(ctx, reason):
    """Copy the restorable state to backups/<ts>/. An unchanged state reuses the latest snapshot,
    so retries cannot push older, different snapshots out of the retention window."""
    digest = tree_digest(ctx)
    snaps = snapshots(ctx)
    if snaps and read_json(snaps[-1] / "SNAPSHOT.json", {}).get("digest") == digest:
        print(f"snapshot: state unchanged since {snaps[-1].name}; reusing it (reason: {reason})")
        return snaps[-1]
    ts = now_ts()
    dest = ctx.out / "backups" / ts
    n = 0
    for _, rel in SNAPSHOT_FILES:
        src = ctx.out / rel
        if not src.exists():
            continue
        tgt = dest / rel
        tgt.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, tgt, symlinks=True)
        else:
            shutil.copy2(src, tgt)
        n += 1
    write_json(dest / "SNAPSHOT.json", {"reason": reason, "at": ts, "items": n, "digest": digest,
                                        "head": git(ctx.repo, "rev-parse", "HEAD")})
    prune_snapshots(ctx)
    print(f"snapshot: {dest} ({n} item(s), reason: {reason})")
    return dest


def snapshots(ctx):
    b = ctx.out / "backups"
    return sorted((p for p in b.iterdir() if (p / "SNAPSHOT.json").exists()), key=lambda p: p.name) if b.is_dir() else []


def prune_snapshots(ctx):
    """Keep the newest backups.keep snapshots, plus the one an unfinished graph run started from
    (that is the last good graph; retries of a failed run must never push it out)."""
    keep = int(ctx.get("backups", "keep", default=3))
    plan = read_json(ctx.kgdir / "graph-plan.json") or {}
    pinned = plan.get("snapshot")
    for old in snapshots(ctx)[:-keep]:
        if old.name == pinned:
            continue
        shutil.rmtree(old)


def cmd_restore(args):
    ctx = Ctx(args.repo)
    snaps = snapshots(ctx)
    if not snaps:
        die("no snapshots in backups/")
    snap = next((s for s in snaps if s.name == args.timestamp), None) if args.timestamp else snaps[-1]
    if not snap:
        die(f"no snapshot {args.timestamp}; have: {', '.join(s.name for s in snaps)}")
    items = [(lbl, rel) for lbl, rel in SNAPSHOT_FILES if (snap / rel).exists()
             and (args.only is None or lbl == args.only)]
    print(f"restore from {snap.name} ({read_json(snap / 'SNAPSHOT.json')['reason']}):")
    for _, rel in items:
        print(f"  {rel}")
    if not args.yes:
        print("dry run; re-run with --yes to restore these")
        return
    for _, rel in items:
        src, tgt = snap / rel, ctx.out / rel
        if tgt.is_dir() and not tgt.is_symlink():
            shutil.rmtree(tgt)
        elif tgt.exists() or tgt.is_symlink():
            tgt.unlink()
        tgt.parent.mkdir(parents=True, exist_ok=True)
        (shutil.copytree(src, tgt, symlinks=True) if src.is_dir() else shutil.copy2(src, tgt))
    ctx.log("restore", snapshot=snap.name, only=args.only)
    print(f"restored {len(items)} item(s)")


# ----------------------------------------------------------------------------- verdict carry-forward


def registry_path(ctx):
    return ctx.kgdir / "clusters.json"


def register_analysis(ctx, analysis):
    """Remember every cluster's membership (path + sha) so a later re-numbered cluster can be matched."""
    if not analysis:
        return
    reg = read_json(registry_path(ctx), {})
    sha = {f["path"]: f["sha256"] for f in analysis.get("files", [])}
    for c in analysis.get("clusters", []):
        reg.setdefault(c["id"], [[m, sha.get(m)] for m in c["members"]])
    write_json(registry_path(ctx), reg)


def jaccard(a, b):
    a, b = set(a), set(b)
    return len(a & b) / len(a | b) if a | b else 0.0


def translate_paths(old_members, cur_paths, cur_by_sha):
    """Map old member paths to current ones: a missing path whose sha now lives at exactly one path moved there."""
    out, moved = [], {}
    for path, sha in old_members:
        if path in cur_paths:
            out.append(path)
        elif sha and len(cur_by_sha.get(sha, ())) == 1:
            new = cur_by_sha[sha][0]
            out.append(new)
            moved[path] = new
        else:
            out.append(path)
    return out, moved


def carry_verdict(verdict, new_id, members, moved, info):
    v = json.loads(json.dumps(verdict))
    v["cluster_id"] = new_id
    v["reviewed"] = True
    mset = set(members)
    dropped = []

    def fix(p):
        return moved.get(p, p)

    revs = []
    for r in v.get("revisions") or []:
        r["superseded"], r["superseded_by"] = fix(r.get("superseded")), fix(r.get("superseded_by"))
        (revs if r["superseded"] in mset and r["superseded_by"] in mset else dropped).append(r)
    v["revisions"] = revs
    confs = []
    for c in v.get("conflicts") or []:
        stmts = []
        for s in c.get("statements") or []:
            s["path"] = fix(s.get("path"))
            if s["path"] in mset:
                stmts.append(s)
        if len(stmts) >= 2:
            c["statements"] = stmts
            confs.append(c)
        else:
            dropped.append(c)
    v["conflicts"] = confs
    v.pop("carried_forward", None)
    v["carried_forward"] = {**info, "moved": moved, "dropped": dropped,
                            "review_done": not info["new_members"]}
    return v


def carry_forward(ctx, analysis):
    """Copy verdicts to queued clusters that are re-numbered versions of a judged cluster."""
    threshold = float(ctx.get("carry_forward", "verdict_overlap", default=0.8))
    subset_max = int(ctx.get("carry_forward", "subset_max_members", default=25))
    vdir, sdir = ctx.work / "work/verdicts", ctx.work / "work/verdicts-stale"
    vdir.mkdir(parents=True, exist_ok=True)
    reg = read_json(registry_path(ctx), {})
    cur_paths = {f["path"] for f in analysis["files"]}
    cur_by_sha = {}
    for f in analysis["files"]:
        cur_by_sha.setdefault(f["sha256"], []).append(f["path"])
    clusters = {c["id"]: c for c in analysis["clusters"]}
    queued = sorted(q.stem for q in (ctx.work / "work/queue").glob("*.json"))
    pending = [q for q in queued if not (vdir / f"{q}.json").exists()]
    sources = {}
    for d in (vdir, sdir):
        for f in d.glob("*.json") if d.exists() else []:
            if f.stem in reg and f.stem not in clusters:
                sources[f.stem] = f
    carried, restored, below = [], [], []
    for q in pending:
        if (sdir / f"{q}.json").exists():  # same id re-queued (e.g. an ignored member changed)
            shutil.move(sdir / f"{q}.json", vdir / f"{q}.json")
            restored.append(q)
            continue
        members = clusters[q]["members"] if q in clusters else []
        best = (0.0, None, None, None)
        for vid, vfile in sources.items():
            old, moved = translate_paths(reg[vid], cur_paths, cur_by_sha)
            score = jaccard(old, members)
            if score > best[0]:
                best = (score, vid, vfile, (old, moved))
        score, vid, vfile, tm = best
        # A cluster that only lost members (it is a subset of a judged cluster) is still fully covered
        # by that verdict, however low the overlap ratio; e.g. PHI copies dropping out of a form cluster.
        # Only a thorough review is passed down: a small old cluster (a reviewer could read every
        # member) whose verdict was not a partial read. A large cluster's shallow review would
        # otherwise be inherited by every piece it splits into.
        subset = None
        for vid2, vfile2 in sources.items():
            old2, moved2 = translate_paths(reg[vid2], cur_paths, cur_by_sha)
            if not members or not set(members) <= set(old2) or len(old2) > subset_max:
                continue
            if (read_json(vfile2) or {}).get("partial_read"):
                continue
            if subset is None or len(old2) < len(subset[2][0]):
                subset = (vid2, vfile2, (old2, moved2))
        if subset and (vid is None or score < threshold):
            vid, vfile, tm = subset
            score = jaccard(tm[0], members)
        elif vid is None:
            continue
        elif score < threshold:
            below.append({"cluster": q, "best": vid, "overlap": round(score, 3)})
            continue
        old, moved = tm
        info = {"from": vid, "overlap": round(score, 4), "at": now_ts(),
                "new_members": sorted(set(members) - set(old)),
                "removed_members": sorted(set(old) - set(members))}
        verdict = read_json(vfile)
        write_json(vdir / f"{q}.json", carry_verdict(verdict, q, members, moved, info))
        carried.append(info | {"cluster": q})
    return {"carried": carried, "restored": restored, "below_threshold": below}


def overrides_excluded(ctx):
    path = ctx.out / "overrides.yaml"
    if not path.exists():
        return set()
    data = load_yaml(path)
    items = data.get("overrides", []) if isinstance(data, dict) else data
    return {str(i["path"]) for i in items or [] if i.get("action") == "exclude"}


def reopen_auto(ctx, analysis):
    """Delete auto-closed verdicts whose cluster now has two or more members that can reach staging.

    A cluster id depends only on its members, not on overrides, so including a previously excluded
    file would otherwise leave the cluster closed for good. Hand-written verdicts are never touched.
    """
    vdir = ctx.work / "work/verdicts"
    excluded = overrides_excluded(ctx)
    clusters = {c["id"]: c for c in (analysis or {}).get("clusters", [])}
    reopened = []
    for f in sorted(vdir.glob("*.json")) if vdir.exists() else []:
        v = read_json(f) or {}
        if "kg_auto" not in v or f.stem not in clusters:
            continue
        live = [m for m in clusters[f.stem]["members"] if m not in excluded and not matches(m, ctx.phi_globs)]
        if len(live) >= 2:
            f.unlink()
            reopened.append(f.stem)
    if reopened:
        print(f"verdicts: reopened {len(reopened)} auto-closed cluster(s) that now have two or more "
              f"members that can reach staging: {', '.join(reopened)}")
    return reopened


def auto_close(ctx, analysis):
    """Write a no-finding verdict for pending clusters where fewer than two members can reach staging.

    docs-curator clusters every file, including override-excluded ones; a verdict on such a cluster
    cannot change staging, so asking a person for it is wasted work. The verdict says why.
    """
    vdir = ctx.work / "work/verdicts"
    reopen_auto(ctx, analysis)
    excluded = overrides_excluded(ctx)
    clusters = {c["id"]: c for c in analysis.get("clusters", [])}
    closed = []
    for q in sorted(p.stem for p in (ctx.work / "work/queue").glob("*.json")):
        if (vdir / f"{q}.json").exists() or q not in clusters:
            continue
        live = [m for m in clusters[q]["members"] if m not in excluded and not matches(m, ctx.phi_globs)]
        if len(live) < 2:
            write_json(vdir / f"{q}.json", {"cluster_id": q, "reviewed": True,
                                            "kg_auto": f"{len(live)} member(s) can reach staging; nothing to judge"})
            closed.append(q)
    if closed:
        print(f"verdicts: auto-closed {len(closed)} cluster(s) with fewer than two members that can reach staging")
    return closed


def archive_stale(ctx):
    analysis = read_json(ctx.work / "analysis.json")
    if not analysis:
        return []
    known = {c["id"] for c in analysis["clusters"]}
    vdir, sdir = ctx.work / "work/verdicts", ctx.work / "work/verdicts-stale"
    moved = []
    for f in sorted(vdir.glob("*.json")) if vdir.exists() else []:
        if f.stem not in known:
            sdir.mkdir(parents=True, exist_ok=True)
            shutil.move(f, sdir / f.name)
            moved.append(f.stem)
    if moved:
        print(f"verdicts: archived {len(moved)} stale verdict(s) to work/verdicts-stale/")
    return moved


def classify_state(ctx):
    """Classifier batches docs-curator queued (`classify_untyped: true`): (waiting for labels, labelled but not applied).

    The queue is rebuilt by every analyze and holds only unlabelled documents, so a batch with a labels file is
    waiting for the next `kg curate` to apply it.
    """
    qdir, ldir = ctx.work / "work/classify/queue", ctx.work / "work/classify/labels"
    batches = sorted(q.stem for q in qdir.glob("*.json")) if qdir.exists() else []
    waiting = [b for b in batches if not (ldir / f"{b}.json").exists()]
    return waiting, [b for b in batches if b not in waiting]


def review_state(ctx):
    vdir = ctx.work / "work/verdicts"
    queued = sorted(q.stem for q in (ctx.work / "work/queue").glob("*.json"))
    needs_labels, labels_unapplied = classify_state(ctx)
    missing = [q for q in queued if not (vdir / f"{q}.json").exists()]
    if needs_labels or labels_unapplied:
        # Typing changes cluster membership and ids, so a verdict written now would go stale. Label first.
        missing = []
    escalate = []  # a standard-tier review found something: docs-curator queued it again for the deep model
    for q in queued:
        reasons = ((read_json(ctx.work / f"work/queue/{q}.json", {}) or {}).get("review") or {}).get("reasons") or []
        why = next((r[len("escalated_"):] for r in reasons if r.startswith("escalated_")), None)
        if why and (read_json(vdir / f"{q}.json", {}) or {}).get("review_tier") != "deep":
            escalate.append({"cluster": q, "reason": why})
    if needs_labels or labels_unapplied:
        escalate = []
    recheck = []
    for f in sorted(vdir.glob("*.json")) if vdir.exists() else []:
        cf = (read_json(f) or {}).get("carried_forward")
        if cf and not cf.get("review_done"):
            recheck.append({"cluster": f.stem, "from": cf["from"], "overlap": cf["overlap"],
                            "new_members": cf["new_members"]})
    # Clusters docs-curator held back because max_llm_clusters_per_run was used up. They need a review
    # too, but only the next `kg curate` queues them.
    analysis = read_json(ctx.work / "analysis.json", {}) or {}
    deferred = sorted(c["id"] for c in analysis.get("clusters", []) if c.get("deferred"))
    return {"queued": len(queued), "needs_labels": needs_labels, "labels_unapplied": labels_unapplied,
            "needs_verdict": missing, "needs_escalation": escalate, "needs_recheck": recheck,
            "deferred": deferred}


def cmd_review(args):
    ctx = Ctx(args.repo)
    st = review_state(ctx)
    write_json(ctx.kgdir / "review.json", st)
    print(f"review: {len(st['needs_labels'])} classifier batch(es) need labels, "
          f"{len(st['needs_verdict'])} cluster(s) need a verdict, "
          f"{len(st['needs_escalation'])} need a deeper re-review, "
          f"{len(st['needs_recheck'])} carried verdict(s) need their new members checked")
    if st["deferred"]:
        print(f"  deferred: {len(st['deferred'])} more cluster(s) need a review but max_llm_clusters_per_run is used up; "
              "after the reviews above, `kg curate` queues them (or raise the cap in config.yaml)")
    for b in st["needs_labels"]:
        item = read_json(ctx.work / f"work/classify/queue/{b}.json", {})
        print(f"  label: work/classify/queue/{b}.json ({len(item.get('docs', []))} document(s), model {item.get('model')})")
    if st["labels_unapplied"]:
        print(f"  labelled: {len(st['labels_unapplied'])} batch(es) await `kg curate` to take effect; verdicts wait until then")
    for q in st["needs_verdict"]:
        print(f"  verdict: work/queue/{q}.json")
    for e in st["needs_escalation"]:
        print(f"  escalate: work/queue/{e['cluster']}.json ({e['reason']}): redo with the deep model, write review_tier: deep")
    for r in st["needs_recheck"]:
        print(f"  recheck: work/verdicts/{r['cluster']}.json (from {r['from']}, overlap {r['overlap']}): "
              f"{len(r['new_members'])} new member(s)")
    print(f"details: {ctx.kgdir / 'review.json'}")
    return st


# ----------------------------------------------------------------------------- curate / apply


def cmd_curate(args, ctx=None):
    ctx = ctx or Ctx(args.repo)
    st = gate(ctx, args, "curate")
    snapshot(ctx, "before curate")
    cmd_overrides(argparse.Namespace(repo=args.repo, dry_run=False), ctx)
    register_analysis(ctx, read_json(ctx.work / "analysis.json"))
    first = not (ctx.work / "analysis.json").exists()
    run_curate(ctx, "analyze" if first else "update")
    analysis = read_json(ctx.work / "analysis.json")
    purged = purge_phi(ctx)
    needs_labels, _ = classify_state(ctx)
    if needs_labels:
        # Stop before the cluster bookkeeping: once the labels are applied, requirements and ADRs are merged
        # into clusters, so these clusters are about to be re-numbered and must not be registered, carried
        # onto, auto-closed or have verdicts archived as stale.
        write_json(ctx.kgdir / "state.json", {**read_json(ctx.kgdir / "state.json", {}),
                                              "curated_head": git(ctx.repo, "rev-parse", "HEAD"), "curated_at": now_ts()})
        ctx.log("curate", branch_ok=st["ok"], phi_purged=purged, classify_batches=len(needs_labels))
        cmd_review(args)
        print("next: label the batches above (knowledge-graph skill), then run `kg curate` again to apply the labels")
        return EXIT_REVIEW
    register_analysis(ctx, analysis)
    cf = carry_forward(ctx, analysis)
    for c in cf["carried"]:
        print(f"verdicts: carried {c['from']} -> {c['cluster']} (overlap {c['overlap']}, "
              f"{len(c['new_members'])} new, {len(c['removed_members'])} removed member(s))")
    for c in cf["restored"]:
        print(f"verdicts: restored {c} from verdicts-stale (same cluster id re-queued)")
    for c in cf["below_threshold"]:
        print(f"verdicts: {c['cluster']} best match {c['best']} overlaps only {c['overlap']}: full review")
    closed = auto_close(ctx, analysis)
    stale = archive_stale(ctx)
    write_json(ctx.kgdir / "state.json", {**read_json(ctx.kgdir / "state.json", {}),
                                          "curated_head": git(ctx.repo, "rev-parse", "HEAD"),
                                          "curated_at": now_ts()})
    ctx.log("curate", branch_ok=st["ok"], phi_purged=purged, carried=len(cf["carried"]),
            restored=len(cf["restored"]), auto_closed=len(closed), stale_archived=len(stale))
    rs = cmd_review(args)
    if rs["needs_verdict"] or rs["needs_escalation"] or rs["needs_recheck"]:
        then = "`kg curate` again to queue the deferred clusters" if rs["deferred"] else "`kg apply`"
        print(f"next: review the clusters above (knowledge-graph skill), then {then}")
        return EXIT_REVIEW
    if rs["deferred"]:
        print("next: `kg curate` again to queue the deferred clusters")
        return EXIT_REVIEW
    print("next: `kg apply`")
    return 0


def place_link(link, target):
    target = home_form(target)
    if link.is_symlink():
        cur = os.readlink(link)
        if cur == str(target):
            return f"ok        {link} -> {target}"
        if Path(cur).expanduser().resolve() == target.resolve():
            link.unlink()
            link.symlink_to(target, target_is_directory=True)
            return f"rewritten {link} -> {target} (was {cur})"
        die(f"{link} points at {cur}, not {target}; repoint it yourself if that is intended")
    if link.exists():
        die(f"{link} exists and is not a symlink; move it aside and re-run")
    link.symlink_to(target, target_is_directory=True)
    return f"created   {link} -> {target}"


def link_state(ctx):
    out = []
    for name in ("graphify-out", ".docs-curator"):
        link, target = ctx.repo / name, home_form(ctx.out / name)
        if not link.is_symlink():
            out.append((name, "missing" if not link.exists() else "not a symlink", None))
        else:
            cur = os.readlink(link)
            state = "ok" if cur == str(target) else \
                ("non-$HOME form" if Path(cur).resolve() == target.resolve() else "wrong target")
            if state != "wrong target" and not link.exists():
                state = "target missing"  # right link, but the folder it points at is gone (`kg apply` recreates it)
            out.append((name, state, cur))
    return out


def keeper_problems(ctx):
    """Excluded files whose keeper chain (kept_instead -> kept_instead ...) ends in an excluded file.

    A duplicate whose keeper was superseded by a staged revision is fine; one whose chain ends at an
    override-excluded copy (e.g. gitignored build output) means the content silently left staging.
    """
    rows = read_jsonl_last_run(ctx.work / "decisions.jsonl")
    by = {r["path"]: r for r in rows}
    known = set(ctx.get("known_excluded_keepers", default=[]) or [])
    staged_shas = {r.get("sha256") for r in rows if r.get("action") in STAGED_ACTIONS and r.get("sha256")}
    probs = []
    for r in rows:
        if r.get("action") != "exclude" or not r.get("kept_instead") or r["path"] in known:
            continue
        if r.get("sha256") in staged_shas:  # the same bytes are staged under another path
            continue
        if matches(r["path"], ctx.phi_globs):
            continue
        seen, cur = {r["path"]}, r["kept_instead"]
        while cur in by and by[cur].get("action") == "exclude" and by[cur].get("kept_instead") and cur not in seen:
            seen.add(cur)
            cur = by[cur]["kept_instead"]
        end = by.get(cur, {})
        if end.get("action") == "exclude":
            probs.append({"path": r["path"], "reason": r.get("reason"), "kept_instead": r["kept_instead"],
                          "chain_ends": cur, "end_reason": end.get("reason")})
    return probs


def cmd_apply(args, ctx=None):
    ctx = ctx or Ctx(args.repo)
    gate(ctx, args, "apply")
    reopen_auto(ctx, read_json(ctx.work / "analysis.json"))
    rs = review_state(ctx)
    if (rs["needs_labels"] or rs["labels_unapplied"]) and not args.allow_unreviewed:
        die(f"apply refused: {len(rs['needs_labels'])} classifier batch(es) without labels and "
            f"{len(rs['labels_unapplied'])} labelled but not applied (`kg review`, then `kg curate`). "
            "Pass --allow-unreviewed to apply anyway (untyped documents skip the requirement-vs-ADR check).", EXIT_REVIEW)
    if (rs["needs_verdict"] or rs["needs_escalation"] or rs["needs_recheck"] or rs["deferred"]) and not args.allow_unreviewed:
        die(f"apply refused: {len(rs['needs_verdict'])} cluster(s) without a verdict, "
            f"{len(rs['needs_escalation'])} awaiting a deeper re-review, "
            f"{len(rs['needs_recheck'])} carried verdict(s) not re-checked and "
            f"{len(rs['deferred'])} deferred past max_llm_clusters_per_run (`kg review`, then `kg curate`). "
            "Pass --allow-unreviewed to apply anyway (unreviewed clusters keep every member).", EXIT_REVIEW)
    archive_stale(ctx)
    run_curate(ctx, "apply")
    (ctx.out / "graphify-out").mkdir(exist_ok=True)
    for name in ("graphify-out", ".docs-curator"):
        print("link: " + place_link(ctx.repo / name, ctx.out / name))
    phi_gate(ctx, ("cache", "staging"), "apply")
    probs = keeper_problems(ctx)
    for p in probs:
        print(f"keeper: {p['path']} excluded ({p['reason']}); its keeper chain ends at {p['chain_ends']}, "
              f"which is excluded too ({p['end_reason']})")
    if probs:
        print("  fix with an include in overrides.manual.yaml, or list the path in kg.yaml known_excluded_keepers")
    for r in ctx.get("related_repos", default=[]) or []:
        run_mapper(ctx, r, skip=args.skip_related)
    ctx.log("apply", keeper_problems=len(probs))
    if probs:
        return EXIT_REVIEW
    print("next: `kg graph prepare`, then ask the user before running graphify")
    return 0


# The only variables a mapper inherits (plus LC_* and the KG_* ones), so API keys are not passed on.
MAPPER_ENV = ("PATH", "HOME", "LANG", "LANGUAGE", "TMPDIR")


def run_mapper(ctx, repo, skip=False):
    if not repo.get("mapper"):
        return
    script = ctx.out / repo["mapper"]
    if skip:
        print(f"related: skipped {repo['name']} mapper (--skip-related)")
        return
    if not script.is_file():
        warn(f"related repo {repo['name']}: mapper {script} not found")
        return
    rpath = expand(repo["path"])
    if not rpath.is_dir():
        warn(f"related repo {repo['name']}: {rpath} not found; mapper skipped")
        return
    env = {k: v for k, v in os.environ.items() if k in MAPPER_ENV or k.startswith("LC_")}
    env.update(KG_SOURCE=str(ctx.repo), KG_RELATED_NAME=repo["name"],
               KG_RELATED_PATH=str(rpath), KG_OUT=str(ctx.out))
    print(f"related: running {script.name} for {repo['name']} (reduced environment, not sandboxed)")
    run([sys.executable, "-I", script], cwd=ctx.out, env=env)


# ----------------------------------------------------------------------------- graph


def graphify_python(ctx):
    p = ctx.out / "graphify-out/.graphify_python"
    if p.exists():
        py = Path(p.read_text(encoding="utf-8").strip())
        if py.exists():
            return py
    exe = shutil.which("graphify")
    if exe:
        cand = Path(os.path.realpath(exe)).parent / "python"
        if cand.exists():
            return cand
    die("cannot find graphify's Python (graphify-out/.graphify_python or the graphify tool env)")


DETECT_SNIPPET = r"""
import json, sys
from pathlib import Path
from graphify.detect import detect_incremental
from graphify.paths import out_path
from graphify.watch import _read_build_excludes, _read_build_gitignore
r = detect_incremental(Path(sys.argv[1]), extra_excludes=_read_build_excludes(out_path()),
                       gitignore=_read_build_gitignore(out_path()))
print(json.dumps({"new_files": r.get("new_files", {}), "deleted": list(r.get("deleted_files", [])),
                  "files": sorted({f for fl in r.get("files", {}).values() for f in fl}),
                  "total_files": r.get("total_files"), "new_total": r.get("new_total", 0)}))
"""


DEFAULT_CONTENT_MULTIPLIER = 1.7  # 2026-11-18 full build: 318 files, 15 agents, 2.61M tokens -> 1.72


def content_tokens(paths):
    """Rough token count of the files themselves (4 bytes per token)."""
    total = 0
    for f in paths:
        try:
            total += os.path.getsize(f)
        except OSError:
            pass
    return total // 4


PARSED_CONTENT_MULTIPLIER = 0.5  # big/long files are parsed with a script, so little of their text enters context
LEARN_MIN_READ_TOKENS = 5_000     # learn only from runs that read at least this much content the normal way
LEARN_WINDOW = 3                  # average the multiplier over the last few measured runs


def learned_multiplier(ctx):
    """Mean content multiplier of the last LEARN_WINDOW measured graph runs (see cmd_graph_finish), or None.

    Only records with `multiplier_basis: "read"` count: older records also priced script-parsed big files at
    the read rate, and one such run could drag the estimate down to a quarter of the real cost.
    """
    path = ctx.kgdir / "runs.jsonl"
    if not path.exists():
        return None
    seen = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if rec.get("step") == "graph finish" and rec.get("content_multiplier") and rec.get("multiplier_basis") == "read":
            seen.append(float(rec["content_multiplier"]))
    recent = seen[-LEARN_WINDOW:]
    return round(sum(recent) / len(recent), 2) if recent else None


def avg_tokens_per_file(cost):
    runs = [r for r in (cost or {}).get("runs", []) if r.get("files")]
    files = sum(r["files"] for r in runs)
    return (sum(r.get("input_tokens", 0) for r in runs) / files) if files else None


def line_count(path):
    try:
        with open(path, "rb") as fh:
            return sum(1 for _ in fh)
    except OSError:
        return 0


def pending_extraction(ctx, rels):
    """Planned files whose content does not match graphify's manifest, i.e. not extracted yet."""
    import hashlib

    m = read_json(ctx.out / "graphify-out/manifest.json") or {}
    pending = []
    for rel in rels:
        f = ctx.out / "staging" / rel
        if not f.is_file():
            continue
        row = m.get("staging/" + rel) or m.get(rel) or {}
        if row.get("semantic_hash") != hashlib.md5(f.read_bytes(), usedforsecurity=False).hexdigest():
            pending.append(rel)
    return pending


def big_file(path, max_bytes, max_line):
    p = Path(path)
    try:
        size = p.stat().st_size
        if size > max_bytes:
            return f"{size // 1024} KB"
        with open(p, encoding="utf-8", errors="replace") as fh:
            longest = max((len(l) for l in fh), default=0)
        if longest > max_line:
            return f"lines up to {longest} chars"
    except OSError:
        return None
    return None


def fix_manifest_anchor(ctx):
    """Re-key a staging-relative graphify manifest to the anchor graphify >= 0.9.103 uses.

    graphify anchors relative manifest keys at the folder above graphify-out/ when the input is a
    subfolder of it (#3785). Here that is the curated folder, with the input at staging/, so keys
    written relative to staging/ by older versions never match and every --update re-extracts the
    whole corpus. Rewrites `k` -> `staging/k` when that is what the key names. Returns the count.
    """
    mp = ctx.out / "graphify-out/manifest.json"
    m = read_json(mp)
    if not isinstance(m, dict) or not m:
        return 0
    staging = ctx.out / "staging"
    fixed, out = 0, {}
    for k, v in m.items():
        if (not k.startswith("/") and not k.startswith("staging/")
                and (staging / k).exists() and not (ctx.out / k).exists()):
            out["staging/" + k] = v
            fixed += 1
        else:
            out[k] = v
    if fixed:
        mp.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"manifest: re-keyed {fixed} of {len(m)} entries to graphify's anchor (staging/...); "
              "without this every --update re-extracts the whole corpus")
    return fixed


def restamp_newline_only(ctx):
    """Mark files unchanged in graphify's manifest when the only change is an added final newline.

    docs-curator >= 1.9.0 ends every staged file with a newline. graphify's manifest hashes are MD5s
    of file content, so a file whose old hash equals MD5(content without the final newline) is
    proven identical apart from that byte; re-extracting it would cost tokens for nothing.
    """
    import hashlib

    mp = ctx.out / "graphify-out/manifest.json"
    m = read_json(mp)
    if not isinstance(m, dict) or not m:
        return []
    fixed = []
    for key, row in m.items():
        if not isinstance(row, dict) or not key.startswith("staging/"):
            continue
        f = ctx.out / key
        if not f.is_file():
            continue
        data = f.read_bytes()
        if not data.endswith(b"\n"):
            continue
        full, trimmed = hashlib.md5(data, usedforsecurity=False).hexdigest(), hashlib.md5(data[:-1], usedforsecurity=False).hexdigest()
        hashes = {k: row.get(k) for k in ("ast_hash", "semantic_hash") if row.get(k)}
        if hashes and all(v == trimmed for v in hashes.values()) and full != trimmed:
            for k in hashes:
                row[k] = full
            row["mtime"] = f.stat().st_mtime
            fixed.append(key[len("staging/"):])
    if fixed:
        mp.write_text(json.dumps(m, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"manifest: {len(fixed)} file(s) changed only by an added final newline; marked unchanged "
              "(no re-extraction)")
    return fixed


def sync_graph_excludes(ctx):
    """Write kg.yaml graph.excludes into graphify's .graphify_build.json (its --exclude memory).

    graphify reads these as gitignore-style patterns anchored at staging/, `!` re-includes, last
    match wins. Without graph.excludes in kg.yaml the file is left alone. Returns True if it changed.
    """
    pats = ctx.get("graph", "excludes")
    if pats is None:
        return False
    path = ctx.out / "graphify-out/.graphify_build.json"
    cur = read_json(path, {}) or {}
    if cur.get("excludes") == list(pats):
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({**cur, "excludes": list(pats)}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"graph: wrote {len(pats)} exclude rule(s) from kg.yaml to graphify-out/.graphify_build.json "
          f"(was {len(cur.get('excludes') or [])} entries)")
    return True


def newly_excluded_sources(ctx, scanned_rel):
    """Graph source files that are no longer scanned: excluded by the rules, or gone from staging.

    graphify's update flow prunes only files its manifest knows were deleted. Nodes of a file that
    became excluded, or of a file that left staging without ever being stamped in the manifest
    (e.g. one flagged partial), would stay in the graph for good; these go into prune_sources too.
    """
    graph = read_json(ctx.out / "graphify-out/graph.json") or {}
    scanned = set(scanned_rel)
    out = set()
    for n in graph.get("nodes", []):
        sf = rel_to_staging(ctx, n.get("source_file") or "")
        if sf and not sf.startswith("/") and sf not in scanned:
            out.add(sf)
    return sorted(out)


def cmd_graph_prepare(args):
    ctx = Ctx(args.repo)
    gate(ctx, args, "graph prepare")
    if not (ctx.repo / "graphify-out").is_symlink():
        die("graphify-out symlink missing in the repo; run `kg apply` first")
    # Staging and the text cache must be clean before any graph run. PHI already *in the graph*
    # (a folder just declared PHI) cannot block the run that removes it: those sources are no
    # longer staged, so they land in prune_sources, and `kg graph finish` re-checks the graph.
    phi_gate(ctx, ("cache", "staging"), "graph prepare")
    phi_in_graph = sorted({h.split(" from ", 1)[1] for h in phi_scan(ctx, ("graph",)) if " from " in h})
    open_plan = read_json(ctx.kgdir / "graph-plan.json")
    if open_plan and (ctx.out / "backups" / open_plan.get("snapshot", "-")).is_dir():
        # An earlier graph run never reached `kg graph finish`: the graph on disk may be half-written.
        # Keep the snapshot that run started from as the restore point instead of snapshotting again.
        snap = ctx.out / "backups" / open_plan["snapshot"]
        warn(f"an earlier graph run did not finish; keeping its pre-run snapshot {snap.name} as the restore point. "
             f"If that run left a broken graph, `kg restore {snap.name} --only graph --yes` before retrying.")
    else:
        snap = snapshot(ctx, "before graph")
    rekeyed = fix_manifest_anchor(ctx)
    excludes_changed = sync_graph_excludes(ctx)
    restamped = restamp_newline_only(ctx)
    staging = ctx.out / "staging"
    r = run([graphify_python(ctx), "-c", DETECT_SNIPPET, staging], cwd=ctx.repo, capture=True)
    det = json.loads(r.stdout.strip().splitlines()[-1])
    changed = sorted({f for fl in det["new_files"].values() for f in fl})
    rel_changed = [rel_to_staging(ctx, f) for f in changed]
    rel_deleted = [rel_to_staging(ctx, f) for f in det["deleted"]]
    rel_excluded = [f for f in newly_excluded_sources(ctx, [rel_to_staging(ctx, f) for f in det.get("files", [])])
                    if f not in set(rel_deleted)]  # graphify already prunes what it sees as deleted
    cost = read_json(ctx.out / "graphify-out/cost.json")
    per_file = avg_tokens_per_file(cost)  # history only; the estimate below is built from the files themselves
    # Each extraction agent costs a fixed ~60k (spec + reading graph.json to reuse IDs) however few
    # files it gets, plus the file content, which agents read and then carry through every later turn
    # (content x multiplier). An average from cost.json cannot do this: it is empty after a wipe and
    # blind to how big this run's files are. Chunks follow graphify's ~22 files.
    overhead = int(ctx.get("graph", "agent_overhead_tokens", default=60_000))
    mb, ml = int(ctx.get("graph", "big_file_bytes", default=400_000)), int(ctx.get("graph", "big_file_line_chars", default=20_000))
    big = [{"path": rel_to_staging(ctx, f), "why": w} for f in changed if (w := big_file(f, mb, ml))]
    big_set = {b["path"] for b in big}
    # graphify gives any file over 2000 lines a chunk of its own (Read's single-call cap), big or not
    long_files = [rel_to_staging(ctx, f) for f in changed
                  if rel_to_staging(ctx, f) not in big_set and line_count(f) > 2000]
    rest = len(changed) - len(big) - len(long_files)
    chunks = (-(-rest // 22) if rest else 0) + len(big) + len(long_files)  # one agent per big or long file
    # Files read with the Read tool are carried through every later turn (content x multiplier). Big and
    # long files are parsed with a script instead, so most of their text never enters context.
    parsed_rel = big_set | set(long_files)
    parsed = content_tokens([f for f in changed if rel_to_staging(ctx, f) in parsed_rel])
    read = content_tokens(changed) - parsed
    content = read + parsed
    learned = learned_multiplier(ctx)
    multiplier = learned or float(ctx.get("graph", "content_token_multiplier", default=DEFAULT_CONTENT_MULTIPLIER))
    parsed_mult = float(ctx.get("graph", "parsed_content_multiplier", default=PARSED_CONTENT_MULTIPLIER))
    estimate = int(read * multiplier + parsed * parsed_mult + overhead * chunks)  # 0 for a prune-only run
    cap = int(ctx.get("graph", "cost_cap_tokens", default=1_500_000))
    has_graph = (ctx.out / "graphify-out/graph.json").exists()
    plan = {
        "at": now_ts(), "snapshot": snap.name, "staging": str(home_form(staging)),
        "mode": "update" if has_graph else "full", "changed": rel_changed, "deleted": rel_deleted,
        "excluded": rel_excluded,
        "phi_pruned": [rel_to_staging(ctx, f) for f in phi_in_graph],
        "prune_sources": [str(staging / f) for f in rel_deleted + rel_excluded],
        "total_files": det["total_files"], "tokens_per_file": round(per_file) if per_file else None,
        "content_tokens": content, "read_content_tokens": read, "parsed_content_tokens": parsed,
        "content_multiplier": round(multiplier, 2), "parsed_content_multiplier": parsed_mult,
        "multiplier_source": "learned from the last run" if learned else "kg.yaml / default",
        "agent_overhead_tokens": overhead, "cost_runs_before": len((cost or {}).get("runs", [])),
        "estimated_input_tokens": estimate, "estimated_chunks": chunks, "cost_cap_tokens": cap,
        "over_cap": bool(estimate and estimate > cap), "big_files": big, "long_files": long_files,
        "graphify_command": f"cd {home_form(ctx.repo)} && /graphify {home_form(staging)}" + (" --update" if has_graph else ""),
    }
    write_json(ctx.kgdir / "graph-plan.json", plan)
    ctx.log("graph prepare", changed=len(changed), deleted=len(rel_deleted), excluded=len(rel_excluded),
            phi_pruned=len(plan["phi_pruned"]),
            estimate=estimate, manifest_rekeyed=rekeyed, excludes_changed=excludes_changed,
            newline_restamped=len(restamped))
    print(f"graph: {len(changed)} changed, {len(rel_deleted)} deleted, {len(rel_excluded)} newly excluded "
          f"of {det['total_files']} scanned files ({plan['mode']} run)")
    for f in rel_excluded:
        print(f"  excluded now (its nodes must be pruned): {f}")
    missing = sorted(set(plan["phi_pruned"]) - set(rel_excluded) - set(rel_deleted))
    if plan["phi_pruned"]:
        print(f"phi: {len(plan['phi_pruned'])} PHI source(s) are in the graph and will be pruned by this run; "
              "`kg graph finish` fails if any remain")
    if missing:
        die(f"PHI sources in the graph are not in the prune list: {missing}", EXIT_PHI)
    if not changed and not rel_deleted and not rel_excluded:
        print("graph: nothing changed since the last build; no graphify run needed")
        return 0
    est = (f"~{estimate:,} input tokens ({len(changed)} files: ~{read:,} read content tokens x {multiplier:.2f} "
           f"({plan['multiplier_source']})" + (f" + ~{parsed:,} script-parsed x {parsed_mult:.2f}" if parsed else "")
           + f" + {chunks} agent(s) x {overhead:,} overhead, "
           f"{len(big) + len(long_files)} of them for big or 2000+-line files)") if changed else \
        "no extraction agents (prune only), ~0 input tokens"
    print(f"cost: {est}; cap {cap:,}" + ("  ** OVER CAP: needs a separate explicit yes **" if plan["over_cap"] else ""))
    for b in big:
        print(f"big file (own chunk, parse with python3 -I, not Read): {b['path']} ({b['why']})")
    print(f"plan: {ctx.kgdir / 'graph-plan.json'}")
    print(f"next: ask the user (cost above), then run {plan['graphify_command']}; "
          "run `kg graph check` after graphify's merge step and before writing graph.json")
    if rel_excluded:
        print("prune: pass plan['prune_sources'] (deleted + newly excluded) to build_merge as prune_sources; "
              "if nothing changed, still run the merge with an empty extraction")
    return 0


def load_fixups(ctx):
    """~/curated/<repo>/graph-fixups.yaml: hand-reviewed corrections kg re-applies after every run.

      links: [{source, target, relation, note}]   edges to add (skipped if an endpoint is missing)
      merge: [{drop, into, note}]                 fold a duplicate node into the one to keep
    Self-loop edges are always dropped.
    """
    path = ctx.out / "graph-fixups.yaml"
    if not path.exists():
        return {"links": [], "merge": []}
    data = load_yaml(path) or {}
    unknown = sorted(set(data) - {"links", "merge"})
    if unknown:
        die(f"unknown keys in {path}: {', '.join(unknown)}")
    for item in data.get("links") or []:
        if not isinstance(item, dict) or not item.get("source") or not item.get("target"):
            die(f"{path}: each link needs source and target: {item!r}")
    for item in data.get("merge") or []:
        if not isinstance(item, dict) or not item.get("drop") or not item.get("into") or item["drop"] == item["into"]:
            die(f"{path}: each merge needs distinct drop and into: {item!r}")
    return {"links": list(data.get("links") or []), "merge": list(data.get("merge") or [])}


def apply_fixups(graph, fixups):
    """Apply fixups to a graphify graph dict (nodes plus links or edges). Idempotent. Returns counts."""
    ekey = "links" if "links" in graph else "edges"
    nodes = {n["id"]: n for n in graph.get("nodes", [])}
    stats = {"merged": 0, "merge_skipped": [], "linked": 0, "link_skipped": [], "self_loops": 0, "dup_edges": 0}
    rename = {}
    for m in fixups.get("merge", []):
        drop, into = m["drop"], m["into"]
        if drop not in nodes:
            continue  # already merged, or not extracted this time
        if into not in nodes:
            stats["merge_skipped"].append(f"{drop} -> {into} (target missing)")
            continue
        keep = nodes[into]
        keep["aliases"] = sorted(set(keep.get("aliases") or []) | {drop} | set(nodes[drop].get("aliases") or []))
        rename[drop] = into
        del nodes[drop]
        stats["merged"] += 1
    def res(x):
        seen = set()
        while x in rename and x not in seen:
            seen.add(x)
            x = rename[x]
        return x
    directed = bool(graph.get("directed"))
    # graphify builds a simple graph: one edge per node pair (per direction when directed). Merging can
    # leave two edges between the same pair; keep the strongest so nothing collapses silently.
    pair = (lambda a, b: (a, b)) if directed else (lambda a, b: tuple(sorted((a, b))))
    best = {}
    for e in graph.get(ekey, []):
        e = dict(e)
        e["source"], e["target"] = res(e["source"]), res(e["target"])
        if e["source"] == e["target"]:
            stats["self_loops"] += 1
            continue
        k = pair(e["source"], e["target"])
        if k in best:
            stats["dup_edges"] += 1
            if float(e.get("confidence_score") or 0) > float(best[k].get("confidence_score") or 0):
                best[k] = e
            continue
        best[k] = e
    edges = list(best.values())
    seen_edges = {(e["source"], e["target"], e.get("relation")) for e in edges} | set(best)
    for l in fixups.get("links", []):
        src, tgt = l["source"], l["target"]
        if src not in nodes or tgt not in nodes:
            stats["link_skipped"].append(f"{src} -> {tgt}")
            continue
        k = (src, tgt, l.get("relation", "references"))
        if pair(src, tgt) in best:
            continue  # the pair is already connected
        best[pair(src, tgt)] = True
        seen_edges.add(k)
        edges.append({"source": src, "target": tgt, "relation": k[2], "confidence": "INFERRED",
                      "confidence_score": float(l.get("confidence_score", 0.95)), "weight": 1.0,
                      "source_file": nodes[src].get("source_file"), "source_location": None,
                      "_origin": "kg_fixup", "note": l.get("note", "")})
        stats["linked"] += 1
    for h in graph.get("hyperedges", []) or []:
        h["nodes"] = list(dict.fromkeys(res(x) for x in h.get("nodes", [])))
    graph["nodes"] = list(nodes.values())
    graph[ekey] = edges
    return stats


CITATION_STOPWORDS = set("the and for with from that this into over under about amended proposed accepted "
                         "superseded section".split())


def link_citations(graph, staging, prefixes=("ADR",), min_overlap=0.5):
    """Link nodes that cite a document by identifier to that document's own node, across extraction chunks.

    Extraction agents only see their own chunk, so "ADR-005 ..." cited from one chunk ends up as a local
    node with no edge to specs/adrs/ADR-005-*.md, extracted by another. A node whose label *starts* with
    an identifier is linked to the home node of the one source file whose name carries that identifier,
    but only when the rest of its label reads like that file (at least min_overlap of its words occur in
    the file's staged text). That guard keeps a second numbering scheme (e.g. an older code/ccm ADR-008)
    from being tied to the wrong document. Adds `references` edges only. Idempotent. Returns the count.
    """
    if not prefixes:
        return 0
    pat = re.compile(r"\b(" + "|".join(re.escape(x) for x in prefixes) + r")-0*(\d{1,6})\b", re.I)
    ekey = "links" if "links" in graph else "edges"
    nodes = graph.get("nodes", [])
    key = lambda m: f"{m.group(1).upper()}-{int(m.group(2))}"

    def staged(sf):
        p = Path(sf)
        return p if p.is_absolute() else Path(staging) / sf

    files = {}
    for n in nodes:
        sf = n.get("source_file") or ""
        m = pat.search(Path(sf).name)
        if m:
            files.setdefault(key(m), set()).add(sf)
    home, words_in = {}, {}
    for k, sfs in files.items():
        if len(sfs) != 1:
            continue  # two files claim the identifier: no safe target
        sf = next(iter(sfs))
        own = [n for n in nodes if n.get("source_file") == sf]
        named = [n for n in own if (m := pat.match((n.get("label") or "").strip())) and key(m) == k]
        home[k] = (named or [n for n in own if n.get("file_type") == "document"] or own)[0]["id"]
        try:
            words_in[k] = set(re.findall(r"[a-z0-9]+", staged(sf).read_text(encoding="utf-8", errors="replace").lower()))
        except OSError:
            words_in[k] = None
    directed = bool(graph.get("directed"))
    pair = (lambda a, b: (a, b)) if directed else (lambda a, b: tuple(sorted((a, b))))
    linked = {pair(e["source"], e["target"]) for e in graph.get(ekey, [])}
    added = 0
    for n in nodes:
        label = (n.get("label") or "").strip()
        m = pat.match(label)
        if not m or key(m) not in home:
            continue
        k, h = key(m), home[key(m)]
        if h == n["id"] or n.get("source_file") in files[k] or pair(n["id"], h) in linked:
            continue
        rest = [w for w in re.findall(r"[a-z0-9]+", label[m.end():].lower())
                if len(w) >= 4 and not w.isdigit() and w not in CITATION_STOPWORDS]
        if rest:
            if words_in[k] is None or sum(w in words_in[k] for w in rest) / len(rest) < min_overlap:
                continue
        graph.setdefault(ekey, []).append({
            "source": n["id"], "target": h, "relation": "references", "confidence": "INFERRED",
            "confidence_score": 0.95, "weight": 1.0, "source_file": n.get("source_file"),
            "source_location": None, "_origin": "kg_citation", "note": f"cites {k}"})
        linked.add(pair(n["id"], h))
        added += 1
    return added


def citations(ctx, graph):
    return link_citations(graph, ctx.out / "staging",
                          prefixes=tuple(ctx.get("graph", "citation_ids", default=["ADR"]) or ()),
                          min_overlap=float(ctx.get("graph", "citation_min_overlap", default=0.5)))


def fixups_summary(stats):
    return (f"merged {stats['merged']}, linked {stats['linked']}, dropped {stats['self_loops']} self-loop(s) "
            f"and {stats['dup_edges']} duplicate edge(s)"
            + (f"; {len(stats['merge_skipped'])} merge(s) skipped" if stats["merge_skipped"] else "")
            + (f"; {len(stats['link_skipped'])} link(s) skipped (endpoint missing)" if stats["link_skipped"] else ""))


def cmd_graph_fixups(args):
    """Apply graph-fixups.yaml to the merged extraction (before graphify builds and clusters)."""
    ctx = Ctx(args.repo)
    gdir = ctx.out / "graphify-out"
    target = Path(args.file) if args.file else (gdir / ".graphify_extract.json" if (gdir / ".graphify_extract.json").exists() else gdir / "graph.json")
    data = read_json(target)
    if data is None:
        die(f"{target} not found")
    stats = apply_fixups(data, load_fixups(ctx))
    cited = citations(ctx, data)
    target.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    ctx.log("graph fixups", file=target.name, cited=cited,
            **{k: (len(v) if isinstance(v, list) else v) for k, v in stats.items()})
    print(f"fixups ({target.name}): {fixups_summary(stats)}; linked {cited} cross-chunk citation(s)")
    for x in stats["merge_skipped"] + stats["link_skipped"]:
        print(f"  skipped: {x}")
    return 0


def plan_or_die(ctx):
    plan = read_json(ctx.kgdir / "graph-plan.json")
    if not plan:
        die("no graph plan; run `kg graph prepare` first")
    return plan


def node_index(graph):
    return {n["id"]: n for n in (graph or {}).get("nodes", [])}


def cmd_graph_check(args):
    ctx = Ctx(args.repo)
    plan = plan_or_die(ctx)
    old = read_json(ctx.out / "backups" / plan["snapshot"] / "graphify-out/graph.json")
    if old is None:
        print("check: no earlier graph in the snapshot (first build); nothing can be lost")
        return 0
    gdir = ctx.out / "graphify-out"
    new_path = Path(args.new) if args.new else (gdir / ".graphify_extract.json" if (gdir / ".graphify_extract.json").exists() else gdir / "graph.json")
    new = read_json(new_path)
    if new is None:
        die(f"{new_path} not found")
    on, nn = node_index(old), node_index(new)
    lost = sorted(set(on) - set(nn))
    touched = set(plan["changed"]) | set(plan["deleted"]) | set(plan.get("excluded", []))
    merged_away = {m["drop"] for m in load_fixups(ctx)["merge"]}  # folded into another node on purpose
    explained, unexplained = [], []
    for nid in lost:
        if nid in merged_away:
            explained.append({"id": nid, "source_file": on[nid].get("source_file"), "label": on[nid].get("label"),
                              "why": "merged by graph-fixups.yaml"})
            continue
        sf = rel_to_staging(ctx, on[nid].get("source_file") or "")
        (explained if sf in touched else unexplained).append({"id": nid, "source_file": sf,
                                                               "label": on[nid].get("label")})
    result = {"old_nodes": len(on), "new_nodes": len(nn), "lost": len(lost),
              "explained": len(explained), "unexplained": unexplained, "checked": str(new_path)}
    write_json(ctx.kgdir / "graph-check.json", result | {"explained_nodes": explained})
    print(f"check: {len(on)} -> {len(nn)} nodes; {len(lost)} lost: {len(explained)} from changed/deleted files, "
          f"{len(unexplained)} unexplained")
    by_file = {}
    for u in unexplained:
        by_file.setdefault(u["source_file"], []).append(u["id"])
    for f, ids in sorted(by_file.items()):
        print(f"  unexplained: {f or '(no source_file)'}: {len(ids)} node(s), e.g. {ids[0]}")
    ctx.log("graph check", lost=len(lost), unexplained=len(unexplained))
    if unexplained:
        print("needs the user: approve force=True only after they accept the unexplained losses above")
        return EXIT_REVIEW
    print("ok: every lost node comes from a changed or deleted file; force=True is safe if graphify's shrink guard trips")
    return 0


def cmd_graph_labels(args):
    ctx = Ctx(args.repo)
    plan = plan_or_die(ctx)
    gdir = ctx.out / "graphify-out"
    analysis = read_json(gdir / ".graphify_analysis.json")
    if not analysis:
        die("graphify-out/.graphify_analysis.json not found; run this after graphify's Step 4")
    old = read_json(ctx.out / "backups" / plan["snapshot"] / "graphify-out/graph.json") or {}
    old_name = {n["id"]: n.get("community_name") for n in old.get("nodes", [])
                if n.get("community_name") and not str(n.get("community_name")).startswith("Community ")}
    new_nodes = node_index(read_json(gdir / ".graphify_extract.json") or read_json(gdir / "graph.json"))
    agree = float(ctx.get("carry_forward", "label_agreement", default=0.5))
    known_min = float(ctx.get("carry_forward", "label_min_known", default=0.5))
    carried, todo = {}, {}
    from collections import Counter

    for cid, members in sorted(analysis["communities"].items(), key=lambda kv: -len(kv[1])):
        votes = Counter(old_name[m] for m in members if m in old_name)
        labelled = sum(votes.values())
        # New nodes have no old name and so no vote: a community made mostly of new nodes would
        # otherwise inherit the name of its few old members. Require enough of it to be known.
        if labelled and labelled / len(members) >= known_min and votes.most_common(1)[0][1] / labelled >= agree:
            carried[cid] = votes.most_common(1)[0][0]
        else:
            todo[cid] = [new_nodes.get(m, {}).get("label", m) for m in members[:12]]
    # Largest community keeps the plain label; the rest get the next free " (n)" suffix. Old labels
    # may already carry suffixes, so check against every label handed out, not a per-base counter.
    used = set()
    for cid in sorted(carried, key=lambda c: -len(analysis["communities"][c])):
        base = re.sub(r" \(\d+\)$", "", carried[cid])
        name, n = base, 1
        while name in used:
            n += 1
            name = f"{base} ({n})"
        carried[cid] = name
        used.add(name)
    out = {"carried": carried, "needs_name": todo}
    write_json(ctx.kgdir / "labels-proposed.json", out)
    print(f"labels: carried {len(carried)} of {len(analysis['communities'])} communities; "
          f"{len(todo)} need a name (sample node labels in {ctx.kgdir / 'labels-proposed.json'})")
    ctx.log("graph labels", carried=len(carried), todo=len(todo))
    return 0


def measured_multiplier(ctx, plan):
    """What this run's extraction really cost per content token, from the runs graphify appended to
    cost.json since `kg graph prepare`. None when there was nothing to extract or nothing was recorded."""
    if not plan.get("content_tokens") or "cost_runs_before" not in plan:
        return None
    runs = ((read_json(ctx.out / "graphify-out/cost.json") or {}).get("runs") or [])[plan["cost_runs_before"]:]
    used = sum(r.get("input_tokens", 0) for r in runs)
    if not used:
        return None
    out = {"input_tokens": used}
    # Learn only from the normally read part. A run with little read content, or more script-parsed than
    # read content, says nothing reliable about it: parsed files cost anywhere from ~0 to ~1.4x content.
    read = plan.get("read_content_tokens")
    if read is None or read < LEARN_MIN_READ_TOKENS or (plan.get("parsed_content_tokens") or 0) > read:
        return out
    agents = (plan.get("estimated_chunks") or 0) * (plan.get("agent_overhead_tokens") or 0)
    parsed = (plan.get("parsed_content_tokens") or 0) * (plan.get("parsed_content_multiplier") or PARSED_CONTENT_MULTIPLIER)
    out["multiplier"] = round(min(max((used - agents - parsed) / read, 0.5), 5.0), 2)
    return out


def cmd_graph_finish(args):
    ctx = Ctx(args.repo)
    phi_gate(ctx, ("graph",), "graph finish")
    gpath = ctx.out / "graphify-out/graph.json"
    g = read_json(gpath) or {}
    stats = apply_fixups(g, load_fixups(ctx))  # no-op when `kg graph fixups` already ran
    stats["cited"] = citations(ctx, g)
    if stats["merged"] or stats["linked"] or stats["self_loops"] or stats["dup_edges"] or stats["cited"]:
        gpath.write_text(json.dumps(g, ensure_ascii=False, indent=2), encoding="utf-8")
        warn(f"graph fixups were not applied before the build; applied to graph.json now ({fixups_summary(stats)}; "
             f"{stats['cited']} citation link(s)). "
             "Run `kg graph fixups` before graphify's Step 4 next time so communities reflect them.")
    plan = read_json(ctx.kgdir / "graph-plan.json") or {}
    # A prune-only pass (or a run that skipped files) leaves planned files unextracted; remember them
    # so `kg status` does not report the graph as up to date while they are still queued.
    pending = pending_extraction(ctx, plan.get("changed", []))
    write_json(ctx.kgdir / "state.json", {**read_json(ctx.kgdir / "state.json", {}),
                                          "graphed_head": git(ctx.repo, "rev-parse", "HEAD"),
                                          "graphed_at": now_ts(), "graph_pending": pending})
    if pending:
        print(f"graph: {len(pending)} planned file(s) were not extracted and stay queued; "
              "`kg graph prepare` picks them up next")
    for name in ("graph-plan.json",):
        p = ctx.kgdir / name
        if p.exists():
            p.rename(ctx.kgdir / f"last-{name}")
    prune_snapshots(ctx)
    measured = measured_multiplier(ctx, plan)
    if measured:
        learned = f"; read-content multiplier {measured['multiplier']:.2f} (averaged into the next estimates)" \
            if "multiplier" in measured else "; too little normally read content to learn a multiplier from"
        print(f"cost: this run took {measured['input_tokens']:,} input tokens against an estimate of "
              f"{plan.get('estimated_input_tokens') or 0:,}{learned}")
    ctx.log("graph finish", nodes=len(g.get("nodes", [])), edges=len(g.get("links", [])),
            **({"input_tokens": measured["input_tokens"]} if measured else {}),
            **({"content_multiplier": measured["multiplier"], "multiplier_basis": "read"}
               if measured and "multiplier" in measured else {}))
    print(f"graph: {len(g.get('nodes', []))} nodes, {len(g.get('links', []))} edges; "
          f"query with: graphify query \"<q>\" --graph {home_form(ctx.out / 'graphify-out/graph.json')}")
    return 0


# ----------------------------------------------------------------------------- code


def codegraph_telemetry():
    if not shutil.which("codegraph"):
        return None
    r = run(["codegraph", "telemetry", "status"], check=False, capture=True)
    line = next((l for l in (r.stdout or "").splitlines() if l.strip().lower().startswith("telemetry:")), "")
    if not line:
        return "unknown"
    return "disabled" if re.search(r"\b(disabled|off)\b", line.lower()) else "enabled"


def cmd_code(args):
    ctx = Ctx(args.repo, need_config=False)
    if not shutil.which("codegraph"):
        die("codegraph is not installed (kg never installs it)")
    if codegraph_telemetry() == "enabled":
        run(["codegraph", "telemetry", "off"], capture=True)
        warn("codegraph telemetry was on again; turned it off")
    if not (ctx.repo / ".codegraph").is_dir():
        die(f"{ctx.repo} is not indexed; ask the user, then run `kg init {ctx.repo} --codegraph`", EXIT_REVIEW)
    run(["codegraph", "sync", ctx.repo])
    if (ctx.kg_yaml).exists():
        ctx.log("code sync")
    return 0


# ----------------------------------------------------------------------------- init / preflight / status


# ----------------------------------------------------------------------------- needs (goals and questions)

NEEDS_STATUSES = ["proposed", "answered-internally", "external-only", "answered-externally",
                  "unanswered", "retired"]
MAX_WIDEN_ROUNDS = 2


def needs_path(ctx):
    return ctx.out / "needs.yaml"


def load_needs(ctx):
    p = needs_path(ctx)
    if not p.exists():
        die(f"{p} not found; run `kg needs init` first")
    d = load_yaml(p)
    d.setdefault("goals", [])
    d.setdefault("questions", [])
    d.setdefault("goals_approved", False)
    return d


def save_needs(ctx, d):
    import yaml

    needs_path(ctx).write_text(yaml.safe_dump(d, sort_keys=False, allow_unicode=True, width=100), encoding="utf-8")


def find_question(d, qid):
    for q in d["questions"]:
        if q["id"] == qid:
            return q
    die(f"no question {qid} in needs.yaml")


def cmd_needs(args):
    ctx = Ctx(args.repo)
    sub = args.ncmd
    if sub == "init":
        if needs_path(ctx).exists():
            print(f"needs: {needs_path(ctx)} already exists; nothing overwritten")
            return 0
        save_needs(ctx, {"goals": [], "goals_approved": False, "questions": []})
        print(f"needs: created {needs_path(ctx)}\nnext: propose goals with `kg needs add-goal \"<text>\"`, then ask the user to approve them")
        return 0
    d = load_needs(ctx)
    if sub == "add-goal":
        if d["goals_approved"]:
            d["goals_approved"] = False
            warn("goals changed; they need the user's approval again")
        gid = f"g{len(d['goals']) + 1}"
        d["goals"].append({"id": gid, "text": args.text})
        save_needs(ctx, d)
        print(f"needs: added goal {gid}")
    elif sub == "approve-goals":
        if not d["goals"]:
            die("no goals to approve")
        d["goals_approved"] = True
        save_needs(ctx, d)
        ctx.log("needs-approve-goals", goals=len(d["goals"]))
        print(f"needs: {len(d['goals'])} goal(s) approved")
    elif sub == "add-question":
        if not d["goals_approved"]:
            die("approve the goals first (the user's yes, then `kg needs approve-goals`)", EXIT_REVIEW)
        if args.goal not in {g["id"] for g in d["goals"]}:
            die(f"unknown goal {args.goal}")
        qid = f"q{len(d['questions']) + 1}"
        d["questions"].append({"id": qid, "goal": args.goal, "text": args.text, "expects": args.expects or "",
                               "status": "proposed", "widen_rounds": 0})
        save_needs(ctx, d)
        print(f"needs: added {qid}; next: query the primary docs and code graphs, then `kg needs set {qid} --status ...`")
    elif sub == "set":
        q = find_question(d, args.qid)
        st = args.status
        if st == "external-only":
            if not d["goals_approved"]:
                die("goals are not approved yet", EXIT_REVIEW)
            if not args.evidence:
                die("--evidence is required: say which primary graph queries (docs and code) failed to answer it")
        if st in ("answered-internally", "answered-externally"):
            if not (args.answer and args.source):
                die(f"{st} needs --answer and --source (a path or graph node to cite)")
        if st == "answered-externally" and q["status"] != "external-only":
            die("only an external-only question can be answered externally")
        q["status"] = st
        for key in ("evidence", "answer", "source"):
            if getattr(args, key, None):
                q[key] = getattr(args, key)
        save_needs(ctx, d)
        print(f"needs: {q['id']} -> {st}")
    elif sub == "list":
        counts = {}
        for q in d["questions"]:
            counts[q["status"]] = counts.get(q["status"], 0) + 1
        print(f"goals: {len(d['goals'])} ({'approved' if d['goals_approved'] else 'NOT approved'})")
        for g in d["goals"]:
            print(f"  {g['id']}: {g['text']}")
        for q in d["questions"]:
            print(f"  {q['id']} [{q['status']}] ({q['goal']}) {q['text']}")
        print("totals: " + (", ".join(f"{n} {k}" for k, n in sorted(counts.items())) or "no questions"))
    return 0


# ----------------------------------------------------------------------------- external repos (scoped, read-only)


def ext_dir(ctx, name):
    if not name or "/" in name or name.startswith("."):
        die(f"bad external repo name: {name!r}")
    return ctx.out / "external" / name


def load_ext(ctx, name):
    d = ext_dir(ctx, name)
    meta = d / "external.yaml"
    if not meta.exists():
        die(f"{name} is not registered; run `kg external add {name} --path <clone> ...`")
    m = load_yaml(meta)
    return d, m


def save_ext(d, m):
    import yaml

    (d / "external.yaml").write_text(yaml.safe_dump(m, sort_keys=False), encoding="utf-8")


def ext_curate(ctx, d, m, *args):
    dc = skill_dir("docs-curator")
    extra = []
    if args[0] in ("analyze", "update"):
        extra += ["--scope", d / "scope.yaml"]
        for g in m.get("phi_globs") or []:
            extra += ["--no-extract", g]
    cmd = ["uv", "run", "--no-project", "--python", "3.12", "--with-requirements", dc / "requirements.txt",
           "python", dc / "scripts/curate.py", *args, "--source", expand(m["path"]), "--out", d, *extra]
    print(f"kg: docs-curator {' '.join(args)} (external {m['name']}, scoped)", flush=True)
    run(cmd, cwd=d)


def ext_phi_hits(m, rels):
    return sorted(r for r in rels if matches(r, m.get("phi_globs") or []))


def ext_snapshot(ctx, d, reason):
    ts = now_ts()
    dest = d / "backups" / ts
    n = 0
    for rel in ("scope.yaml", "scope.approved.json", "graphify-out/graph.json", ".docs-curator/work/verdicts",
                ".docs-curator/analysis.json"):
        src = d / rel
        if not src.exists():
            continue
        tgt = dest / rel
        tgt.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(src, tgt, symlinks=True) if src.is_dir() else shutil.copy2(src, tgt)
        n += 1
    if n:
        write_json(dest / "SNAPSHOT.json", {"reason": reason, "at": ts, "items": n})
        old = sorted(p for p in (d / "backups").iterdir() if p.is_dir())
        for p in old[:-ctx.get("backups", "keep", default=3)]:
            shutil.rmtree(p)
        print(f"snapshot: {dest} ({n} item(s), reason: {reason})")


def ext_title(path):
    if path.suffix.lower() not in (".md", ".txt"):
        return ""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip().lstrip("#").strip()
                if line and line != "---":
                    return line[:120]
    except OSError:
        pass
    return ""


def cmd_external(args):
    ctx = Ctx(args.repo)
    sub, name = args.xcmd, args.name
    if sub == "add":
        path = expand(args.path)
        if not path.is_dir() or not git(path, "rev-parse", "--show-toplevel"):
            die(f"{path} must be an existing local git clone (kg never clones or fetches)")
        if path.resolve() == ctx.repo.resolve():
            die("the external repo is the primary repo")
        if not args.phi_glob and not args.no_phi:
            die("say which paths are PHI: --phi-glob <glob> (repeatable), or --no-phi once the user confirms there are none", EXIT_REVIEW)
        d = ext_dir(ctx, name)
        if (d / "external.yaml").exists():
            die(f"{name} is already registered ({d / 'external.yaml'}); edit it by hand to change it")
        d.mkdir(parents=True, exist_ok=True)
        save_ext(d, {"name": name, "path": home_form(path).as_posix(), "phi_globs": args.phi_glob or [],
                     "phi_confirmed": True})
        print(f"external: registered {name} at {path}\nnext: `kg external inventory {name}`")
        return 0
    d, m = load_ext(ctx, name)
    repo = expand(m["path"])
    if not repo.is_dir():
        die(f"{repo} not found")
    if sub == "inventory":
        cm = curate_module()
        rows = []
        for full in cm.walk(repo):
            rel = full.relative_to(repo).as_posix()
            if full.suffix.lower() not in cm.SUPPORTED or matches(rel, m["phi_globs"]):
                continue  # PHI paths are not even opened for a title
            rows.append({"path": rel, "size": full.stat().st_size, "title": ext_title(full)})
        write_json(d / "inventory.json", {"files": rows, "repo_sha": git(repo, "rev-parse", "HEAD")})
        print(f"external: inventory of {name}: {len(rows)} candidate file(s) (paths, sizes, first heading only)\n"
              f"next: pick files per external-only question and write {d / 'scope.yaml'}, then `kg external scope {name}`")
        return 0
    if sub == "scope":
        return ext_scope(ctx, d, m, repo, args)
    if sub == "build":
        return ext_build(ctx, d, m, repo)
    if sub == "apply":
        ext_curate(ctx, d, m, "apply")
        hits = ext_phi_hits(m, (p.relative_to(d / "staging").as_posix() for p in (d / "staging").rglob("*") if p.is_file()))
        if hits:
            die("PHI paths in staging: " + ", ".join(hits[:10]), EXIT_PHI)
        print(f"external: staged. next: ask the user to approve the graph run, then run graphify from {d} on staging/")
        return 0
    if sub == "finish":
        return ext_finish(ctx, d, m)
    if sub == "status":
        return ext_status(ctx, d, m, repo)
    if sub == "prune":
        return ext_prune(ctx, d, m, args)
    return 0


def ext_scope(ctx, d, m, repo, args):
    cm = curate_module()
    if not hasattr(cm, "load_scope"):
        die("installed docs-curator has no --scope; update it")
    inv = read_json(d / "inventory.json")
    if not inv:
        die(f"run `kg external inventory {m['name']}` first")
    if not (d / "scope.yaml").exists():
        die(f"write {d / 'scope.yaml'} first")
    sha, entries = cm.load_scope(d / "scope.yaml")
    needs = load_needs(ctx)
    qstatus = {q["id"]: q for q in needs["questions"]}
    sizes = {r["path"]: r["size"] for r in inv["files"]}
    by_q, files, unmatched = {}, {}, []
    for e in entries:
        hit = [p for p in sizes if p == e["pattern"] or cm._glob_match(p, [e["pattern"]])]
        if not hit:
            unmatched.append(e["pattern"])
        for p in hit:
            files[p] = sorted(set(files.get(p, [])) | set(e["questions"]))
    phi = ext_phi_hits(m, [e["pattern"] for e in entries])
    if phi:
        die("scope entries name PHI paths: " + ", ".join(phi), EXIT_PHI)
    for p, qs in files.items():
        if not qs:
            die(f"{p} has no question; every scoped file must serve an external-only question", EXIT_REVIEW)
        for q in qs:
            if q not in qstatus or qstatus[q]["status"] != "external-only":
                die(f"{p}: question {q} is not an external-only question in needs.yaml", EXIT_REVIEW)
            by_q.setdefault(q, set()).add(p)
    nbytes = sum(sizes[p] for p in files)
    est = nbytes // 4
    max_files = ctx.get("external", "max_files", default=50)
    cap = ctx.get("external", "cost_cap_tokens", default=ctx.get("graph", "cost_cap_tokens", default=1500000))
    over = len(files) > max_files or est > cap
    plan = {"files": len(files), "estimated_input_tokens": est, "max_files": max_files, "cost_cap_tokens": cap,
            "over_cap": over, "by_question": {q: sorted(v) for q, v in sorted(by_q.items())},
            "unmatched_entries": unmatched}
    write_json(d / "scope.plan.json", plan)
    print(f"scope: {len(files)} file(s), about {est} input tokens, for {len(by_q)} question(s)")
    for u in unmatched:
        warn(f"scope entry matches nothing in the inventory: {u}")
    if over:
        print(f"scope: OVER the cap (max {max_files} files, {cap} tokens): needs a separate, explicit yes")
    if not args.approve:
        print("next: ask the user to approve this scope (one yes/no, with the file count and token estimate), "
              f"then rerun with --approve{' --accept-over-cap' if over else ''}")
        return 0
    if over and not args.accept_over_cap:
        die("over the cap; get the user's separate yes, then pass --accept-over-cap", EXIT_REVIEW)
    prev = read_json(d / "scope.approved.json")
    if prev:
        for q, paths in by_q.items():
            added = set(paths) - set(prev["by_question"].get(q, []))
            if added:
                if qstatus[q].get("widen_rounds", 0) + 1 > MAX_WIDEN_ROUNDS:
                    die(f"{q} was already widened {MAX_WIDEN_ROUNDS} times; mark it unanswered "
                        f"(`kg needs set {q} --status unanswered`) instead of widening again", EXIT_REVIEW)
                qstatus[q]["widen_rounds"] = qstatus[q].get("widen_rounds", 0) + 1
        save_needs(ctx, needs)
    import hashlib

    digest = hashlib.sha256((d / "scope.yaml").read_bytes()).hexdigest()
    write_json(d / "scope.approved.json", {"scope_sha256": digest, "files": sorted(files),
                                           "by_question": {q: sorted(v) for q, v in by_q.items()},
                                           "repo_sha": git(repo, "rev-parse", "HEAD"), "over_cap_accepted": over,
                                           "approved_at": now_ts()})
    ctx.log("external-scope-approve", external=m["name"], files=len(files), estimated_tokens=est, over_cap=over)
    print(f"scope: approved. next: `kg external build {m['name']}`")
    return 0


def ext_build(ctx, d, m, repo):
    ap = read_json(d / "scope.approved.json")
    if not ap:
        die("no approved scope; run `kg external scope --approve` after the user's yes", EXIT_REVIEW)
    import hashlib

    if hashlib.sha256((d / "scope.yaml").read_bytes()).hexdigest() != ap["scope_sha256"]:
        die("scope.yaml changed since it was approved; run `kg external scope` again", EXIT_REVIEW)
    if git(repo, "status", "--porcelain"):
        warn(f"{repo} has uncommitted changes (not ours to clean); in-scope files are read as they are")
    head = git(repo, "rev-parse", "HEAD")
    if head != ap["repo_sha"]:
        warn(f"external repo moved from {ap['repo_sha'][:8]} to {head[:8]} since the scope was approved")
    ext_snapshot(ctx, d, "before external build")
    first = not (d / ".docs-curator/analysis.json").exists()
    ext_curate(ctx, d, m, "analyze" if first else "update")
    m["pinned_sha"] = head
    m["built_at"] = now_ts()
    save_ext(d, m)
    ctx.log("external-build", external=m["name"], sha=head, files=len(ap["files"]))
    queued = len(list((d / ".docs-curator/work/queue").glob("*.json"))) if (d / ".docs-curator/work/queue").exists() else 0
    print(f"external: built {m['name']} at {head[:8]}; {queued} cluster(s) queued\n"
          f"next: review them as docs-curator step 2 describes (work dir {d / '.docs-curator'}), then `kg external apply {m['name']}`")
    return 0


def ext_finish(ctx, d, m):
    gpath = d / "graphify-out/graph.json"
    if not gpath.exists():
        die(f"{gpath} not found; run graphify from {d} on staging/ first")
    g = read_json(gpath, {})
    srcs = {n.get("source_file") for n in g.get("nodes", []) if n.get("source_file")}
    bad = ext_phi_hits(m, (str(s).split("staging/", 1)[-1] for s in srcs))
    if bad:
        die("PHI sources in the external graph: " + ", ".join(bad[:10]), EXIT_PHI)
    ap = read_json(d / "scope.approved.json", {})
    write_json(d / "graph-meta.json", {"coverage": "partial", "repo_sha": m.get("pinned_sha"),
                                       "scoped_files": len(ap.get("files", [])), "graph": str(gpath),
                                       "questions": sorted(ap.get("by_question", {}))})
    ctx.log("external-finish", external=m["name"], nodes=len(g.get("nodes", [])))
    print(f"external: {m['name']} graph has {len(g.get('nodes', []))} node(s), PARTIAL coverage ({len(ap.get('files', []))} scoped files)\n"
          f"query: graphify query \"<q>\" --graph {gpath}   (cite as: scoped graph, partial coverage)\n"
          "then record each answer: kg needs set <qid> --status answered-externally --answer ... --source <path>")
    return 0


def ext_status(ctx, d, m, repo):
    ap = read_json(d / "scope.approved.json", {})
    pinned, head = m.get("pinned_sha"), git(repo, "rev-parse", "HEAD")
    print(f"external {m['name']}: {len(ap.get('files', []))} scoped file(s), pinned {str(pinned)[:8]}, now {str(head)[:8]}")
    if not pinned:
        print("  not built yet")
        return 0
    if pinned == head:
        print("  no drift")
        return 0
    changed = (git(repo, "diff", "--name-only", pinned, head) or "").splitlines()
    mine = sorted(set(changed) & set(ap.get("files", [])))
    print(f"  {len(changed)} file(s) changed upstream, {len(mine)} in scope" + (" (out-of-scope drift is ignored)" if not mine else ""))
    for f in mine:
        print(f"  changed in scope: {f}")
    if mine:
        print(f"next: `kg external build {m['name']}` re-curates only the changed in-scope files")
    return 0


def ext_prune(ctx, d, m, args):
    needs = load_needs(ctx)
    live = {q["id"] for q in needs["questions"] if q["status"] not in ("retired",)}
    ap = read_json(d / "scope.approved.json")
    if not ap:
        die("no approved scope")
    keep, drop = {}, []
    by_file = {}
    for q, paths in ap["by_question"].items():
        for p in paths:
            by_file.setdefault(p, []).append(q)
    for p, qs in sorted(by_file.items()):
        alive = [q for q in qs if q in live]
        (keep.__setitem__(p, alive) if alive else drop.append(p))
    print(f"prune: {len(drop)} scoped file(s) serve only retired questions")
    for p in drop:
        print(f"  {p}")
    if not drop or not args.yes:
        if drop:
            print("rerun with --yes after the user agrees")
        return 0
    import yaml

    ext_snapshot(ctx, d, "before external prune")
    (d / "scope.yaml").write_text(yaml.safe_dump({"repo_sha": ap.get("repo_sha"),
                                                  "files": [{"path": p, "questions": q} for p, q in keep.items()]},
                                                 sort_keys=False), encoding="utf-8")
    (d / "scope.approved.json").unlink()
    print(f"prune: scope.yaml rewritten; run `kg external scope {m['name']} --approve` then build to drop them from staging")
    return 0


def cmd_init(args):
    repo = Path(args.path).expanduser()
    top = git(repo, "rev-parse", "--show-toplevel")
    if not top:
        die(f"{repo} is not a git repository")
    repo = Path(top)
    out = curated_root() / repo.name
    out.mkdir(parents=True, exist_ok=True)
    made = []
    kg_yaml = out / "kg.yaml"
    if not kg_yaml.exists():
        kg_yaml.write_text(DEFAULT_KG_YAML.format(name=repo.name, source=home_form(repo)), encoding="utf-8")
        made.append("kg.yaml")
    config_body = (f"# docs-curator settings for {repo.name}; keys: docs-curator's curate.py DEFAULTS\n"
                   "# classify_untyped: true   # have the skill label untyped documents (requirement / ADR / other) before review\n")
    for name, body in (("config.yaml", config_body),
                       ("overrides.manual.yaml", "# hand-made docs-curator decisions; win over generated rules\noverrides: []\n"),
                       (".gitignore", GITIGNORE)):
        if not (out / name).exists():
            (out / name).write_text(body, encoding="utf-8")
            made.append(name)
    if not (out / ".git").exists():
        run(["git", "init", "-q", out])
        made.append(".git")
    print(f"init: {out}: " + (", ".join(made) + " created" if made else "already set up; nothing overwritten"))
    if args.codegraph:
        if (repo / ".codegraph").is_dir():
            print("codegraph: already indexed")
        elif not shutil.which("codegraph"):
            die("codegraph is not installed (kg never installs it)")
        else:
            run(["codegraph", "init", repo])
    print(f"next: edit {kg_yaml} (phi_globs, exclude groups, related repos), then `kg preflight`")
    return 0


def version_tuple(s):
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", s or "")
    return tuple(int(x) for x in m.groups()) if m else None


def cmd_preflight(args):
    ctx = Ctx(args.repo, need_config=False)
    problems, notes = [], []

    def check(ok, label, fix=None, blocking=True, bad=None):
        """label describes the passing state; bad (if given) is printed instead when the check fails."""
        shown = label if ok or not bad else bad
        print(f"  [{'ok' if ok else ('FAIL' if blocking else 'warn')}] {shown}")
        if not ok:
            (problems if blocking else notes).append(f"{shown}" + (f": {fix}" if fix else ""))

    print("tools:")
    check(bool(shutil.which("uv")), "uv on PATH", "install uv")
    py = run(["uv", "python", "find", "3.12"], check=False, capture=True) if shutil.which("uv") else None
    check(bool(py and py.returncode == 0), "Python 3.12 available to uv", "uv python install 3.12")
    gv = version_tuple(run(["graphify", "--version"], check=False, capture=True).stdout) if shutil.which("graphify") else None
    check(bool(gv and gv >= MIN_GRAPHIFY), f"graphify CLI >= {'.'.join(map(str, MIN_GRAPHIFY))} (found {'.'.join(map(str, gv)) if gv else 'none'})",
          "uv tool upgrade graphifyy")
    check(bool(shutil.which("codegraph")), "codegraph on PATH", "install codegraph (kg never installs it)")
    check(bool(shutil.which("pdftotext")), "pdftotext (poppler) for PDFs", blocking=False)
    tel = codegraph_telemetry()
    if tel == "enabled":
        if args.fix:
            run(["codegraph", "telemetry", "off"], capture=True)
            tel = codegraph_telemetry()
        check(tel != "enabled", "codegraph telemetry off", "run `kg preflight --fix` or `codegraph telemetry off`")
    elif tel:
        check(tel == "disabled", f"codegraph telemetry off ({tel})", "check `codegraph telemetry status`",
              blocking=False)

    print("skills:")
    for s in ("docs-curator", "heavy-file-ingestion", "code-graph", "graphify"):
        check((skill_dir(s) / "SKILL.md").is_file(), f"{s} skill at {skill_dir(s)}", "install with agentic-library"
              if s != "graphify" else "graphify install --platform claude")
    gsv = skill_dir("graphify") / ".graphify_version"
    if gsv.exists() and gv:
        check(version_tuple(gsv.read_text()) == gv, f"graphify skill version matches the CLI ({gsv.read_text().strip()})",
              "graphify install --platform claude", blocking=False)
    if (skill_dir("graphify") / "SKILL.md.bak").exists():
        check(False, "no leftover graphify SKILL.md.bak", f"rm {skill_dir('graphify') / 'SKILL.md.bak'}", blocking=False)
    if (skill_dir("docs-curator") / "scripts/curate.py").is_file():
        curate_module()
        check(True, "docs-curator curate.py exposes SUPPORTED, SKIP_DIRS, walk")

    print(f"config ({ctx.out}):")
    have_cfg = ctx.kg_yaml.exists()
    check(have_cfg, "kg.yaml present", f"kg init {ctx.repo}")
    if have_cfg:
        ctx = Ctx(args.repo)
        check(True, "kg.yaml valid, source matches this repo")
        check((ctx.out / ".git").exists(), "curated folder is a git repo", f"git init {ctx.out}", blocking=False)
        if (ctx.out / ".git").exists():
            dirty = git(ctx.out, "status", "--porcelain")
            check(not dirty, "curated folder's hand-made files are committed", f"commit in {ctx.out}", blocking=False,
                  bad="curated folder has uncommitted changes")
        check(bool(ctx.phi_globs), "phi_globs set", "list the repo's PHI folders in kg.yaml (or confirm there are none)",
              blocking=False, bad="phi_globs not set")
        print("repo:")
        for name, state, cur in link_state(ctx):
            check(state == "ok", f"{name} symlink {state}" + (f" ({cur})" if cur and state != "ok" else ""),
                  "`kg apply` rewrites it in $HOME form" if state != "target missing" else "`kg apply` recreates the folder",
                  blocking=state not in ("ok", "non-$HOME form", "missing", "target missing"))
        check((ctx.repo / ".codegraph").is_dir(), "codegraph index present", f"ask, then kg init {ctx.repo} --codegraph",
              blocking=False, bad="codegraph index missing")
        st = gate_state(ctx)
        check(st["ok"], f"docs gate: branch '{st['branch']}'" + (", dirty tree" if st["dirty"] else ", clean tree"),
              "docs steps will refuse to run", blocking=False)
        leftovers = [p.name for p in list(ctx.out.glob("*.bak-*")) + list((ctx.out / "graphify-out").glob("*.bak-*"))
                     + list(ctx.out.glob("graphify-out.stale-*")) + list(ctx.out.glob("semantic-cache-backup"))]
        leftover_list = ", ".join(leftovers)
        check(not leftovers, "no ad-hoc .bak/.stale copies", f"after the first kg snapshot, remove: {leftover_list}",
              blocking=False)
        cache = phi_scan(ctx, ("cache",))
        check(not cache, f"no PHI in the extracted-text cache ({len(cache)} found)", "`kg curate` purges it",
              blocking=False)
        phi = phi_scan(ctx, ("staging", "graph"))
        check(not phi, f"no PHI in staging or the graph ({len(phi)} found)",
              "fix phi_globs / overrides, then kg apply; restore a snapshot if the graph has it")
    if args.install_shim:
        cmd_install_shim(args)
    print()
    for n in notes:
        print(f"warn: {n}")
    for p in problems:
        print(f"FAIL: {p}")
    print("preflight: " + ("ready" if not problems else f"{len(problems)} blocking problem(s)"))
    return EXIT_FAIL if problems else 0


SHIM = """#!/bin/sh
# kg launcher, written by `kg install-shim` (knowledge-graph skill)
exec uv run --quiet --python 3.12 --script "{script}" "$@"
"""


def cmd_install_shim(args):
    target = expand(getattr(args, "shim_path", None) or "~/.local/bin/kg")
    script = home_form(Path(__file__).resolve())
    if (skill_dir("knowledge-graph") / "scripts/kg.py").exists():
        script = skill_dir("knowledge-graph") / "scripts/kg.py"
    body = SHIM.format(script=script)
    if target.exists() and target.read_text(encoding="utf-8", errors="replace") != body:
        if "knowledge-graph skill" not in target.read_text(encoding="utf-8", errors="replace"):
            die(f"{target} exists and was not written by kg; not overwriting")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(body, encoding="utf-8")
    target.chmod(0o755)
    print(f"shim: {target} -> {script}")
    return 0


GRAPH_REFRESH = ("always", "on_request")


def graph_on_request(ctx):
    """True when kg.yaml says the docs graph is rebuilt only when someone asks (graph.refresh: on_request)."""
    return ctx.get("graph", "refresh", default="always") == "on_request"


def next_step(ctx):
    """What the pipeline needs next, as (who, what)."""
    st = read_json(ctx.kgdir / "state.json", {})
    head = git(ctx.repo, "rev-parse", "HEAD")
    if not (ctx.work / "analysis.json").exists() or st.get("curated_head") != head:
        return ("kg", "curate")
    rs = review_state(ctx)
    if rs["needs_labels"]:
        return ("skill", "label untyped documents (kg review)")
    if rs["labels_unapplied"]:
        return ("kg", "curate")  # apply the labels; this re-clusters
    if rs["needs_verdict"] or rs["needs_escalation"] or rs["needs_recheck"]:
        return ("skill", "review clusters (kg review)")
    if rs["deferred"]:
        return ("kg", f"curate ({len(rs['deferred'])} cluster(s) deferred past max_llm_clusters_per_run)")
    an_m = (ctx.work / "analysis.json").stat().st_mtime
    staged = (ctx.out / "staging").exists() and (ctx.work / "decisions.jsonl").exists() \
        and (ctx.work / "decisions.jsonl").stat().st_mtime >= an_m
    if not staged:
        return ("kg", "apply")
    if (ctx.kgdir / "graph-plan.json").exists():
        return ("skill", "graphify run in progress (plan exists): ask, run graphify, kg graph check/labels/finish")
    if graph_on_request(ctx) and (st.get("graphed_head") != head or st.get("graph_pending")):
        return ("none", "up to date (docs graph on request: run `kg graph prepare` only when asked)")
    if st.get("graphed_head") != head:
        return ("kg", "graph prepare")
    if st.get("graph_pending"):
        return ("kg", f"graph prepare ({len(st['graph_pending'])} changed file(s) still queued for extraction)")
    return ("none", "up to date")


def cmd_status(args):
    ctx = Ctx(args.repo)
    st = gate_state(ctx)
    print(f"repo     {ctx.repo} [{st['branch']}{', dirty' if st['dirty'] else ''}] docs gate: {'open' if st['ok'] else 'closed'}")
    print(f"curated  {ctx.out}")
    kst = read_json(ctx.kgdir / "state.json", {})
    head = git(ctx.repo, "rev-parse", "HEAD")
    for label, key in (("curated", "curated_head"), ("graphed", "graphed_head")):
        h = kst.get(key)
        drift = "" if h == head else (f" ({len((git(ctx.repo, 'log', '--oneline', f'{h}..HEAD') or '').splitlines())} commit(s) behind)"
                                      if h else " (never by kg)")
        print(f"{label:8} {(h or '-')[:10]} at {kst.get(key.replace('head', 'at'), '-')}{drift}")
    if kst.get("graph_pending"):
        print(f"queued   {len(kst['graph_pending'])} changed file(s) not yet extracted into the graph")
    if graph_on_request(ctx):
        print("refresh  docs graph on request (graph.refresh: on_request); routine runs stop after apply")
    rs = review_state(ctx)
    if rs["needs_labels"] or rs["labels_unapplied"]:
        print(f"classify {len(rs['needs_labels'])} batch(es) need labels, {len(rs['labels_unapplied'])} labelled and not yet applied")
    print(f"review   {len(rs['needs_verdict'])} need a verdict, {len(rs['needs_escalation'])} need a deeper re-review, "
          f"{len(rs['needs_recheck'])} carried need a re-check"
          + (f", {len(rs['deferred'])} deferred past max_llm_clusters_per_run" if rs["deferred"] else ""))
    for name, state, cur in link_state(ctx):
        print(f"link     {name}: {state}")
    print(f"codegraph {'indexed' if (ctx.repo / '.codegraph').is_dir() else 'not indexed'}; telemetry {codegraph_telemetry()}")
    phi = phi_scan(ctx)
    print(f"phi      {'clean' if not phi else f'{len(phi)} finding(s): run kg curate / kg preflight'}")
    print(f"backups  {', '.join(s.name for s in snapshots(ctx)) or 'none'}")
    who, what = next_step(ctx)
    print(f"next     {what}" + (" (needs the knowledge-graph skill / a person)" if who == "skill" else ""))
    return 0


def cmd_all(args):
    ctx = Ctx(args.repo)
    if cmd_preflight(argparse.Namespace(repo=args.repo, fix=False, install_shim=False)) != 0:
        die("preflight failed; fix the problems above first")
    for _ in range(4):
        who, what = next_step(ctx)
        if who == "none" and graph_on_request(ctx) and not args.dry_run and (ctx.repo / ".codegraph").is_dir():
            print("all: docs graph is on request; syncing the code graph instead")
            rc = cmd_code(args)
            if rc:
                return rc
        if who != "kg":
            print(f"all: stopping before '{what}'" + (" (needs a person)" if who == "skill" else ""))
            return 0 if who == "none" else EXIT_REVIEW
        if args.dry_run:
            print(f"all: would run kg {what}, then stop at the next step that needs a person")
            return 0
        if what == "curate":
            rc = cmd_curate(args, ctx)
        elif what == "apply":
            rc = cmd_apply(args, ctx)
        else:
            return cmd_graph_prepare(args)
        if rc:
            return rc
    return 0


# ----------------------------------------------------------------------------- CLI


def build_parser():
    ap = argparse.ArgumentParser(prog="kg", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name, fn, help_, gated=False):
        p = sub.add_parser(name, help=help_, description=help_)
        p.add_argument("--repo", help="repository (default: git toplevel of the current directory)")
        if gated:
            p.add_argument("--allow-any-branch", action="store_true",
                           help="run the docs steps off the allowed branches or with a dirty tree (logged)")
        p.set_defaults(fn=fn)
        return p

    p = sub.add_parser("init", help="create ~/curated/<repo>/ with kg.yaml and start its git repo")
    p.add_argument("path")
    p.add_argument("--codegraph", action="store_true", help="also run `codegraph init` (only after the user agreed)")
    p.set_defaults(fn=cmd_init)
    p = add("preflight", cmd_preflight, "check tools, skills, config, symlinks, telemetry, PHI")
    p.add_argument("--fix", action="store_true", help="turn codegraph telemetry off if it is on")
    p.add_argument("--install-shim", action="store_true", help="also write ~/.local/bin/kg")
    p = add("overrides", cmd_overrides, "regenerate overrides.yaml")
    p.add_argument("--dry-run", action="store_true")
    add("curate", cmd_curate, "snapshot, overrides, docs-curator analyze/update, PHI purge, carry-forward", gated=True)
    add("review", cmd_review, "list clusters needing a verdict or a re-check")
    p = add("apply", cmd_apply, "docs-curator apply, symlinks, keeper and PHI checks, related repos", gated=True)
    p.add_argument("--allow-unreviewed", action="store_true")
    p.add_argument("--skip-related", action="store_true")
    g = sub.add_parser("graph", help="steps around the graphify skill's run").add_subparsers(dest="gcmd", required=True)
    for name, fn, help_ in (("prepare", cmd_graph_prepare, "PHI check, snapshot, changed files, cost estimate"),
                            ("check", cmd_graph_check, "classify node loss against the snapshot"),
                            ("labels", cmd_graph_labels, "carry community labels forward"),
                            ("fixups", cmd_graph_fixups, "apply graph-fixups.yaml (merges, links, no self-loops)"),
                            ("finish", cmd_graph_finish, "PHI check the new graph, prune, log")):
        p = g.add_parser(name, help=help_, description=help_)
        p.add_argument("--repo")
        if name == "prepare":
            p.add_argument("--allow-any-branch", action="store_true")
        if name == "check":
            p.add_argument("--new", help="graph to compare (default .graphify_extract.json, else graph.json)")
        if name == "fixups":
            p.add_argument("--file", help="graph file to fix (default .graphify_extract.json, else graph.json)")
        p.set_defaults(fn=fn)
    nd = sub.add_parser("needs", help="goals and questions file (needs.yaml)").add_subparsers(dest="ncmd", required=True)
    for name, help_ in (("init", "create needs.yaml"), ("add-goal", "add a proposed goal"),
                        ("approve-goals", "record the user's approval of the goals"),
                        ("add-question", "add a goal-oriented question"), ("set", "set a question's status"),
                        ("list", "show goals and questions")):
        p = nd.add_parser(name, help=help_, description=help_)
        p.add_argument("--repo")
        if name == "add-goal":
            p.add_argument("text")
        if name == "add-question":
            p.add_argument("text")
            p.add_argument("--goal", required=True)
            p.add_argument("--expects", help="the kind of external fact expected (contract, API, policy...)")
        if name == "set":
            p.add_argument("qid")
            p.add_argument("--status", required=True, choices=NEEDS_STATUSES)
            p.add_argument("--evidence", help="the primary-graph queries that failed (required for external-only)")
            p.add_argument("--answer")
            p.add_argument("--source", help="path or graph node cited for the answer")
        p.set_defaults(fn=cmd_needs)
    xd = sub.add_parser("external", help="goal-scoped curation of another repo").add_subparsers(dest="xcmd", required=True)
    for name, help_ in (("add", "register a local clone"), ("inventory", "cheap listing of candidate files"),
                        ("scope", "validate scope.yaml, estimate cost, record approval"),
                        ("build", "docs-curator analyze/update, scoped"), ("apply", "docs-curator apply, scoped"),
                        ("finish", "check the scoped graph and record its partial coverage"),
                        ("status", "drift in scoped files only"), ("prune", "drop files serving only retired questions")):
        p = xd.add_parser(name, help=help_, description=help_)
        p.add_argument("name")
        p.add_argument("--repo")
        if name == "add":
            p.add_argument("--path", required=True)
            p.add_argument("--phi-glob", action="append")
            p.add_argument("--no-phi", action="store_true", help="the user confirmed this repo has no PHI paths")
        if name == "scope":
            p.add_argument("--approve", action="store_true", help="only after the user's yes for this scope")
            p.add_argument("--accept-over-cap", action="store_true", help="only after a separate yes for the overage")
        if name == "prune":
            p.add_argument("--yes", action="store_true")
        p.set_defaults(fn=cmd_external)
    add("code", cmd_code, "codegraph sync (any branch)")
    add("status", cmd_status, "pipeline state and next step")
    p = add("restore", cmd_restore, "restore a snapshot (dry run unless --yes)")
    p.add_argument("timestamp", nargs="?")
    p.add_argument("--only", choices=["graph", "curator"])
    p.add_argument("--yes", action="store_true")
    p = add("all", cmd_all, "run scripted steps up to the next one that needs a person", gated=True)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--allow-unreviewed", action="store_true")
    p.add_argument("--skip-related", action="store_true")
    p = sub.add_parser("install-shim", help="write ~/.local/bin/kg")
    p.add_argument("--shim-path")
    p.set_defaults(fn=cmd_install_shim)
    return ap


def main(argv=None):
    args = build_parser().parse_args(argv)
    rc = args.fn(args)
    return rc or 0


if __name__ == "__main__":
    sys.exit(main())
