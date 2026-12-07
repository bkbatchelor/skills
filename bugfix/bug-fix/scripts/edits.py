#!/usr/bin/env python3
"""Keep a copy of each file before editing it, so a stopped run can be undone.

    edits.py <state folder> keep <file>...   before the first edit or creation
    edits.py <state folder> list             the files kept so far
    edits.py <state folder> undo             put every kept file back

`undo` first saves what it removes: full copies under <state folder>/abandoned/,
at their original paths, and <state folder>/abandoned.diff, which
`patch -p1 -d / -i abandoned.diff` can apply again. Binary files are only in
abandoned/. It never calls git.
"""
import difflib
import json
import pathlib
import re
import shutil
import sys


def load(state):
    manifest = state / "manifest.json"
    return json.loads(manifest.read_text()) if manifest.is_file() else {"files": {}, "dirs": []}


def save(state, data):
    (state / "manifest.json").write_text(json.dumps(data, indent=2))


def keep(state, paths):
    state.mkdir(parents=True, exist_ok=True)
    data = load(state)
    for given in paths:
        path = pathlib.Path(given).resolve()
        if path.is_dir():
            raise SystemExit(f"{path} is a folder; name each file")
        if str(path) in data["files"]:
            continue  # the first copy is the one from before the run
        if path.is_file():
            copy = state / "before" / str(len(data["files"]))
            copy.parent.mkdir(exist_ok=True)
            shutil.copy2(path, copy)
            data["files"][str(path)] = str(copy)
        else:
            data["files"][str(path)] = None
            for parent in path.parents:
                if parent.exists():
                    break
                data["dirs"].append(str(parent))
        save(state, data)
        print(("kept: " if data["files"][str(path)] else "new: ") + str(path))


def lines(path):
    """The file's lines as they are, or None if it is not text."""
    if path is None or not path.is_file():
        return []
    data = path.read_bytes()
    if b"\0" in data:
        return None
    try:
        return re.findall(r"[^\n]*\n|[^\n]+$", data.decode())
    except UnicodeDecodeError:
        return None


def patch_text(name, before, after):
    old, new = lines(before), lines(after)
    if old is None or new is None:
        return f"Binary file {name} differs; see abandoned/\n"
    out = difflib.unified_diff(
        old, new,
        f"a{name}" if before and before.is_file() else "/dev/null",
        f"b{name}" if after.is_file() else "/dev/null")
    return "".join(line if line.endswith("\n") else line + "\n\\ No newline at end of file\n"
                   for line in out)


def undo(state):
    if not (state / "manifest.json").is_file():
        print("nothing kept, nothing to undo")
        return
    data = load(state)
    diff = []
    for name, copy in data["files"].items():
        path = pathlib.Path(name)
        copy = pathlib.Path(copy) if copy else None
        if copy is None and not path.is_file():
            continue
        if copy and path.is_file() and path.read_bytes() == copy.read_bytes():
            continue
        diff.append(patch_text(name, copy, path))
        if path.is_file():
            saved = state / "abandoned" / path.relative_to(path.anchor)
            saved.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, saved)
        if copy:
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(copy, path)
            print(f"restored: {name}")
        else:
            path.unlink()
            print(f"removed: {name}")
    for folder in sorted(set(data["dirs"]), key=len, reverse=True):
        folder = pathlib.Path(folder)
        if folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()
    if diff:
        (state / "abandoned.diff").write_bytes("".join(diff).encode())
        print(f"saved: {state / 'abandoned.diff'}")


def main(argv):
    if len(argv) >= 3 and argv[1] == "keep":
        keep(pathlib.Path(argv[0]), argv[2:])
    elif len(argv) == 2 and argv[1] == "list":
        print("\n".join(load(pathlib.Path(argv[0]))["files"]))
    elif len(argv) == 2 and argv[1] == "undo":
        undo(pathlib.Path(argv[0]))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
