#!/usr/bin/env python3
"""Copy the shared bug-skill files into each skill's references/ folder.

Edit only bugfix/_shared/ (and jira-comment's own comment template). Run `python3 bugfix/sync.py` after a change, and
`python3 bugfix/sync.py --check` to find copies that differ. A skill folder is
synced only once it has a SKILL.md.
"""
import argparse
import pathlib
import sys

SHARED = pathlib.Path(__file__).resolve().parent / "_shared"
COMMON = ["rules.md", "profile-format.md", "profile-example.md", "report-contract.md"]
# jira-comment owns its comment template; bug-resolution bundles a copy.
COMMENT_TEMPLATE = "../../jira/jira-comment/templates/bug-resolution.md"
SKILLS = {
    "bug-triage": COMMON + ["document-questions.md",
                            "templates/bug-report-template.md",
                            "templates/qa-request-template.md"],
    "bug-resolution": COMMON + ["document-questions.md", COMMENT_TEMPLATE,
                                "templates/resolution-dev-template.md",
                                "templates/resolution-qa-template.md"],
    "bug-fix": COMMON + ["document-questions.md"],
}


def sync(root, check=False):
    """Return the copies that differed (check) or were written."""
    changed = []
    for skill, files in SKILLS.items():
        if not (root / skill / "SKILL.md").is_file():
            continue
        for name in files:
            source = SHARED / name
            copy = root / skill / "references" / source.name
            if copy.is_file() and copy.read_bytes() == source.read_bytes():
                continue
            changed.append(copy)
            if not check:
                copy.parent.mkdir(parents=True, exist_ok=True)
                copy.write_bytes(source.read_bytes())
    return changed


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="report, change nothing")
    parser.add_argument("--root", type=pathlib.Path, default=SHARED.parent)
    args = parser.parse_args()
    changed = sync(args.root, args.check)
    for path in changed:
        print(("differs: " if args.check else "wrote: ") + str(path))
    return 1 if args.check and changed else 0


if __name__ == "__main__":
    sys.exit(main())
