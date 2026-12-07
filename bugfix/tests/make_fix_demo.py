#!/usr/bin/env python3
"""Build two made-up git repos for trying bug-fix.

    python3 bugfix/tests/make_fix_demo.py <new folder> [--frozen-email]

<folder>/demo-shop holds the code, the DEMO-7 ticket and its two triage
reports (not committed, as bug-triage leaves them). <folder>/demo-shop-settings
holds the email settings. Both are on a fix branch. Part A of the fix is ready;
part B waits on question 1.

--frozen-email adds a check that fails once the email code changes, so the fix
has to stop without leaving changes.
"""
import hashlib
import pathlib
import shutil
import subprocess
import sys

from make_resolution_demo import BASE, commit, write

PROFILE = """# Bug skills profile: demo-shop (made up)

## Folders

```yaml
ticket_folders:
  open: .jira/bugs/
  resolved: .jira/resolved/
report_folder: docs/bug-reports/
```

## Repositories

```yaml
related:
  - path: ../demo-shop-settings
    purpose: email settings
    read_only: false
```

## Branches

```yaml
protected: [main]
fix_branch: fix/<key>-<slug>
```

## Writable paths

```yaml
bug_fix:
  demo-shop: [src/, tests/, docs/specs/, docs/backlog.md, CHANGELOG.md]
  demo-shop-settings: [email.json]
```

## Commands

```yaml
preflight: none
test:
  one: python3 -B -m unittest tests/<file>
  all: python3 -B -m unittest discover -s tests
verify: VERIFY
```

## Data path

Trace in this order and cite `file:line` at each step: price calculation (`src/pricing/`), confirmation email (`src/email/`), email settings (`../demo-shop-settings/email.json`).

## Project records

```yaml
backlog: "docs/backlog.md, one table row per ID"
bugfix_log: none
changelog: "CHANGELOG.md, '- [Bugfix] <ID>: summary' under Unreleased"
spec_folder: docs/specs/
```

## IDs and names

```yaml
defect_id: Jira key
test_name: "test_<area>_<symptom>, with the Jira key in the docstring"
commit_message: "<KEY>: <summary>"
handoff_folder: out/
```

## Environments

```yaml
all: [Local, Test, Production]
development: Local
qa: Test
production: Production
```

## Delivery types

```yaml
- Service release
- Settings change
```

## Domain checks

none
"""

DEV = """# DEV - Bug Response Report

## TL;DR

- **The problem:** The confirmation email shows the total before discount.
- **Root cause:** The email adds up the items itself and ignores the discount.
- **Wider than reported:** No.
- **Proposed fix:** DEMO-7. A: the email uses the order total. B: show a discount line.
- **Severity / priority:** S3 / P2
- **Blocking questions:** 1 (part B)
- **Status:** Nothing has been changed or tested.

---

## 1. Report Metadata

| Field | Value |
|---|---|
| **Bug ID** | DEMO-7 |
| **Title** | Confirmation email: total ignores discount |
| **Report Status** | ☐ Draft ☒ In Triage ☐ In Progress ☐ In Verification ☐ Resolved ☐ Closed ☐ Won't Fix ☐ Duplicate |

## 2. Summary

Customers with a discount see a higher total in the email than on the order page.

## 3. Environment

Test.

## 4. Reproduction

Order 2 items at 20.00 with a 10% discount. Expected 36.00 in the email; actual 40.00.

## 5. Triage & Classification

S3, P2.

### 5.6 Open Questions

| # | Question | For (BA / QA / other) | Blocks part | Options | Answer and source |
|---|---|---|---|---|---|
| 1 | Should the email show the discount on its own line, and with what label? | BA | B | "Discount" line / no line | Pending |

## 6. Investigation & Root Cause Analysis

### 6.2 Root Cause

`src/email/confirmation.py:2` sums price times quantity and never receives the discount. `src/pricing/total.py:1` (`order_total`) applies it correctly.

## 7. Resolution

| Part | What it fixes | Status | Detail |
|---|---|---|---|
| A | Email total | ☒ Proposed ☐ Implemented ☐ Blocked ☐ Covered | |
| B | Discount line | ☒ Proposed ☐ Implemented ☐ Blocked ☐ Covered | Question 1 |

### 7.1 Fix Description

- **A:** `confirmation_line(items, discount_percent=0)` in `src/email/confirmation.py` returns the total from `order_total` in `src/pricing/total.py`.
- **B:** set `discount_label` in `../demo-shop-settings/email.json` to the agreed label. When the label is not empty and the discount is above 0, `confirmation_line` adds a second line, `<label>: <percent>%`. It reads the label from an argument, `discount_label=""`.

| Item | Details |
|---|---|
| **Files / modules changed** | Pending |

## 8. Verification & Testing

### 8.1 Test Coverage Added or Updated

| Added/Updated | Test Type | Link / Notes |
|---|---|---|
| ☐ | Unit test (fails before fix, passes after) | A: email total after discount. B: discount line, with the label read from the settings file |

### 8.2 Verification Results

Pending.

## 9. Release & Rollback

Pending.

## 10. Prevention & Follow-up Actions

None yet.

## 11. Closure Checklist

- ☐ Root cause documented
- ☐ Regression test added to the automated suite
"""

QA = """# QA request: DEMO-7 confirmation email: total ignores discount

**Date:** 2026-12-03
**Bug:** DEMO-7
**Build or release under test:** None yet
**Status:** ☒ Triaged, fix proposed ☐ Fix in QA ☐ Partly fixed ☐ Fixed, awaiting QA
**Nothing has been fixed yet.**

## TL;DR

- **The bug:** the email total ignores the discount.

## 1. The problem

The email shows 40.00; the order page shows 36.00.

## 2. Root cause

The email adds up the items itself. *(verified)*

## 3. The fix

### 3.2 How it is delivered

| Part | What it fixes | Delivered as | Depends on | Status |
|---|---|---|---|---|
| A | Email total | Service release | | ☒ Proposed |
| B | Discount line | Settings change | BA decision | ☒ Proposed |

## 4. Our test results

Not yet run.

## 5. What we need from QA

Agree whether the email shows a discount line (BA).

## 6. Done when

- ☐ The email and the order page show the same total.
"""


def init(root, date, message, ignore):
    write(root, ".gitignore", ignore)
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
    commit(root, date, message)
    subprocess.run(["git", "-C", str(root), "switch", "-qc", "fix/demo-7-email-total"], check=True)


def build(folder, frozen=False):
    folder = pathlib.Path(folder)
    if folder.exists():
        raise SystemExit(f"{folder} already exists")
    shop, settings = folder / "demo-shop", folder / "demo-shop-settings"
    shutil.copytree(BASE, shop)
    (shop / ".jira" / "resolved" / ".gitkeep").unlink()
    verify = "none"
    if frozen:
        verify = "[scripts/check_email_frozen.sh]"
        digest = hashlib.sha256((shop / "src/email/confirmation.py").read_bytes()).hexdigest()
        write(shop, "scripts/check_email_frozen.sh",
              "#!/bin/sh\n# The email code is frozen for an audit.\n"
              f"echo '{digest}  src/email/confirmation.py' | sha256sum -c -\n")
        (shop / "scripts/check_email_frozen.sh").chmod(0o755)
    write(shop, ".bugfix/profile.md", PROFILE.replace("VERIFY", verify))
    write(shop, "tests/test_pricing.py",
          "import unittest\n\nfrom src.pricing.total import order_total\n\n\n"
          "class PricingTest(unittest.TestCase):\n"
          "    def test_pricing_discount(self):\n"
          "        self.assertEqual(order_total([(20.0, 2)], 10), 36.0)\n")
    write(shop, "docs/backlog.md", "# Backlog\n\n| ID | Item | Status |\n|---|---|---|\n")
    write(shop, "CHANGELOG.md", "# Changelog\n\n## Unreleased\n")
    init(shop, "2026-11-20T10:00:00Z", "Initial shop code",
         ".jira/\n__pycache__/\n.claude/\nout/\n")
    write(shop, "docs/bug-reports/demo-7-email-total-bug-report.md", DEV)
    write(shop, "docs/bug-reports/demo-7-email-total-qa-request.md", QA)
    write(settings, "email.json", '{\n  "discount_label": ""\n}\n')
    init(settings, "2026-11-20T10:00:00Z", "Initial settings", "__pycache__/\n")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--frozen-email"]
    if len(args) != 1:
        raise SystemExit(__doc__)
    build(args[0], "--frozen-email" in sys.argv)
