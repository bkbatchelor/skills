#!/usr/bin/env python3
"""Build a made-up git repo for trying bug-resolution.

    python3 bugfix/tests/make_resolution_demo.py <new folder>

DEMO-7 has an archive-format ticket, DEMO-8 a manual export. One commit fixes
both and names both keys.
"""
import os
import pathlib
import shutil
import subprocess
import sys

BASE = pathlib.Path(__file__).resolve().parent / "fixtures" / "triage-demo"


def write(root, name, text):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def commit(root, date, message):
    env = dict(os.environ, GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
    git = ["git", "-C", str(root), "-c", "user.name=Demo Dev",
           "-c", "user.email=dev@example.invalid", "-c", "commit.gpgsign=false",
           "-c", "core.hooksPath=/dev/null"]
    subprocess.run(git + ["add", "-A"], check=True)
    subprocess.run(git + ["commit", "-qm", message], check=True, env=env)


def build(root):
    root = pathlib.Path(root)
    if root.exists():
        raise SystemExit(f"{root} already exists")
    shutil.copytree(BASE, root)
    (root / ".jira" / "bugs" / "DEMO-7").rename(root / ".jira" / "resolved" / "DEMO-7")
    (root / ".jira" / "resolved" / ".gitkeep").unlink()
    ticket = root / ".jira" / "resolved" / "DEMO-7" / "issue.md"
    ticket.write_text(ticket.read_text().replace("Status: Open", "Status: Done"))
    write(root, ".jira/resolved/DEMO-8/DEMO-8.md",
          "# DEMO-8: Order total shows too many decimals\n\n"
          "Exported: 2026-12-03\nType: Bug\nStatus: Closed\n\n"
          "## Description\n\nThe confirmation email should always show two decimals.\n"
          "Test order: 3 items at 0.10.\n")
    profile = root / ".bugfix" / "profile.md"
    profile.write_text(profile.read_text().replace(
        "## Data path",
        "## Branches\n\n```yaml\nprotected: [main]\n```\n\n"
        "## Commands\n\n```yaml\ntest:\n"
        "  one: python3 -B -m unittest tests/<file>\n"
        "  all: python3 -B -m unittest discover -s tests\n```\n\n## Data path"))
    write(root, ".gitignore", ".jira/\n__pycache__/\n")
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
    commit(root, "2026-11-20T10:00:00Z", "Initial shop code")

    write(root, "src/email/confirmation.py",
          "from src.pricing.total import order_total\n\n\n"
          "def confirmation_line(items, discount_percent=0):\n"
          "    total = order_total(items, discount_percent)\n"
          '    return f"Order total: {total:.2f}"\n')
    write(root, "tests/test_confirmation.py",
          "import unittest\n\n"
          "from src.email.confirmation import confirmation_line\n\n\n"
          "class ConfirmationTest(unittest.TestCase):\n"
          "    def test_email_total_uses_discount(self):\n"
          '        """DEMO-7"""\n'
          '        self.assertEqual(confirmation_line([(20.0, 2)], 10), "Order total: 36.00")\n\n'
          "    def test_email_total_two_decimals(self):\n"
          '        """DEMO-8"""\n'
          '        self.assertEqual(confirmation_line([(0.1, 3)]), "Order total: 0.30")\n')
    commit(root, "2026-12-02T10:00:00Z", "DEMO-7 / DEMO-8: Use order total in confirmation email")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    build(sys.argv[1])
