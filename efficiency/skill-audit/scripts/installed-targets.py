#!/usr/bin/env python3
"""Pick skill-audit targets for --installed mode.

Keeps the skills that are (1) listed in the agentic-library catalog with a
source in this repo and (2) installed by agentic-library, globally or in this
project. "Installed" uses the same test as `/agentic-library list`: a folder
named after the skill exists in one of the catalog's default skill folders.

Usage:
  python3 -I installed-targets.py [--library FILE] [--repo DIR] [--source PREFIX]

  --library  catalog file (default: $AGENTIC_LIBRARY_YAML, else
             ~/.agents/skills/agentic-library/library.yaml)
  --repo     repo to audit (default: the git repo this script lives in; when the
             script runs from an installed copy outside any repo, the git repo
             of the current directory)
  --source   source that marks a repo skill: a URL prefix, or owner/repo
             (default: built from the repo's origin remote, e.g.
             https://github.com/<owner>/<repo>/blob/)

Prints one JSON document to stdout: targets (name, path, installed scopes) and
skipped (name or path, reason). Reads files only; never edits anything.
Exit codes: 0 targets found, 1 no targets, 2 usage error, missing catalog, or
a catalog source path with no SKILL.md in the repo.
"""
import json
import os
import re
import subprocess
import sys

DEFAULT_LIBRARY = "~/.agents/skills/agentic-library/library.yaml"


def fail(msg):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(2)


def parse_library(text):
    """Return (skill_dirs, entries) from library.yaml without a YAML library.

    skill_dirs: {"project": str, "global": str} from default_dirs.skills.
    entries: [{"name", "source"}] from agentic-library.skills.
    Only the fixed layout agentic-library writes is supported.
    """
    top = sub = None
    dirs, entries = {}, []
    for raw in text.splitlines():
        line = raw.split(" #", 1)[0].rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r"^(\S[^:]*):", line)
        if m:
            top, sub = m.group(1), None
            continue
        m = re.match(r"^  (\w[\w-]*):", line)
        if m:
            sub = m.group(1)
            continue
        if sub != "skills":
            continue
        val = lambda s: s.strip().strip("\"'")
        if top == "default_dirs":
            m = re.match(r"^\s+-\s*(project|global):\s*(.+)$", line)
            if m:
                dirs[m.group(1)] = val(m.group(2))
        elif top == "agentic-library":
            m = re.match(r"^\s+-\s*name:\s*(.+)$", line)
            if m:
                entries.append({"name": val(m.group(1)), "source": ""})
                continue
            m = re.match(r"^\s+source:\s*(.+)$", line)
            if m and entries:
                entries[-1]["source"] = val(m.group(1))
    return dirs, entries


def origin_prefix(repo):
    try:
        url = subprocess.run(["git", "-C", repo, "remote", "get-url", "origin"],
                             capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None
    m = re.search(r"github\.com[:/]([^/]+)/([^/]+?)(?:\.git)?/?$", url)
    return f"https://github.com/{m.group(1)}/{m.group(2)}/blob/" if m else None


def repo_skill_paths(repo):
    found = set()
    for root, dirs, files in os.walk(repo):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d != "node_modules"]
        if "SKILL.md" in files:
            found.add(os.path.relpath(root, repo))
    return found


def find_repo(start):
    """Nearest folder at or above start that holds .git, else None."""
    d = start
    while True:
        if os.path.exists(os.path.join(d, ".git")):
            return d
        if os.path.dirname(d) == d:
            return None
        d = os.path.dirname(d)


def git_toplevel(cwd):
    try:
        out = subprocess.run(["git", "-C", cwd, "rev-parse", "--show-toplevel"],
                             capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None
    return out or None


def main(argv):
    repo = find_repo(os.path.dirname(os.path.realpath(__file__))) or git_toplevel(os.getcwd())
    library = os.environ.get("AGENTIC_LIBRARY_YAML") or DEFAULT_LIBRARY
    prefix = None
    it = iter(argv)
    for a in it:
        if a in ("-h", "--help"):
            print(__doc__.strip())
            return 0
        if a not in ("--library", "--repo", "--source"):
            fail(f"unknown argument {a}")
        v = next(it, None)
        if not v:
            fail(f"{a} needs a value")
        if a == "--library":
            library = v
        elif a == "--repo":
            repo = os.path.abspath(v)
        else:
            prefix = v
    if not repo:
        fail("this script is not inside a git repo and the current directory is not "
             "one either; run it from the repo or pass --repo")
    if prefix and re.fullmatch(r"[\w.-]+/[\w.-]+", prefix):
        prefix = f"https://github.com/{prefix}/blob/"
    library = os.path.expanduser(library)
    if not os.path.isfile(library):
        fail(f"agentic-library catalog not found at {library}; "
             "install agentic-library or pass --library")
    prefix = prefix or origin_prefix(repo)
    if not prefix:
        fail("cannot tell this repo's GitHub URL from its origin remote; pass --source")

    dirs, entries = parse_library(open(library, encoding="utf-8").read())
    if not dirs:
        fail(f"no default_dirs.skills block in {library}")
    scopes = {}
    if "global" in dirs:
        scopes["global"] = os.path.expanduser(dirs["global"])
    if "project" in dirs:
        scopes["project"] = os.path.join(repo, dirs["project"])

    in_repo = repo_skill_paths(repo)
    targets, skipped, catalog_paths, broken = [], [], set(), []
    for e in entries:
        if not e["source"].startswith(prefix):
            continue
        # <prefix><branch>/<path>/SKILL.md -> <path>
        rest = e["source"][len(prefix):].split("/", 1)
        path = rest[1].rsplit("/SKILL.md", 1)[0] if len(rest) == 2 else ""
        if path not in in_repo:
            broken.append(f"{e['name']} (source path '{path}' has no SKILL.md in {repo})")
            continue
        catalog_paths.add(path)
        installed = [s for s, d in scopes.items() if os.path.isdir(os.path.join(d, e["name"]))]
        if installed:
            targets.append({"name": e["name"], "path": path, "installed": installed})
        else:
            skipped.append({"name": e["name"], "path": path,
                            "reason": "in the catalog, not installed"})
    if broken:
        fail("catalog entries point at missing repo skills: " + "; ".join(broken))
    for path in sorted(in_repo - catalog_paths):
        skipped.append({"name": os.path.basename(path), "path": path,
                        "reason": "in the repo, not in the catalog"})

    print(json.dumps({
        "rule": "catalog skill with a source in this repo, installed globally or in this project",
        "library": library,
        "source_prefix": prefix,
        "install_dirs": scopes,
        "targets": sorted(targets, key=lambda t: t["name"]),
        "skipped": sorted(skipped, key=lambda s: (s["reason"], s["name"])),
    }, indent=2))
    return 0 if targets else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
