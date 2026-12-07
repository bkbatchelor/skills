# Report contract

`bug-fix` edits what `bug-triage` writes, so names, section numbers and status values are fixed here. The project profile cannot change them.

## Files

All are in the profile's `report_folder`. `<key>` is the lower-case Jira key, `<slug>` a short kebab-case name for the symptom.

| File | Written by | Edited by | Template |
|---|---|---|---|
| `<key>-<slug>-bug-report.md` (DEV) | `bug-triage` | `bug-fix` | `bug-report-template.md` |
| `<key>-<slug>-qa-request.md` | `bug-triage` | `bug-fix` | `qa-request-template.md` |
| `<key>-<slug>-resolution-dev.md` | `bug-resolution` | `bug-resolution` | `resolution-dev-template.md` |
| `<key>-<slug>-resolution-qa.md` | `bug-resolution` | `bug-resolution` | `resolution-qa-template.md` |

Templates are bundled only with the skill that writes the report.

Keep every section and its number. Remove guidance blockquotes. Mark an unused section "N/A: <reason>". Mark selected boxes ☒ and leave the rest ☐. Use absolute dates.

A later run that changes a report adds a line under the title: `*Revised YYYY-MM-DD (/<skill>): <what changed>.*`

## DEV bug report sections

| Section | Holds | At triage | After `bug-fix` |
|---|---|---|---|
| TL;DR | Summary and status line | Filled | Fix and status updated |
| 1 | Metadata, Report Status | In Triage | In Progress |
| 2, 3 | Summary, environment | Filled | |
| 4 | Reproduction; 4.6 attachment inventory, ticket snapshot date, evidence line | Filled | |
| 5 | Severity, priority, impact, decision; 5.6 open questions | Filled | Answers and sources in 5.6 |
| 6 | Investigation; 6.2 root cause | Filled | |
| 7 | Part table; 7.1 fix, 7.2 risk, 7.3 mitigation | Proposed | Status per part |
| 8 | 8.1 tests, 8.2 results, 8.3 exit criteria | 8.1 proposed, unchecked; 8.2 Pending | Only what was run |
| 9 | Release and rollback | Pending | Rollback plan |
| 10 | Follow-up actions | Filled | New items added |
| 11 | Closure checklist | Unchecked | Only what is true |

## QA request sections

Header and TL;DR, then 1 problem, 2 root cause (technical detail is in DEV Section 6), 3 fix (3.2 delivery parts), 4 test results, 5 requests to QA, 6 done when.

## Resolution report sections

DEV: 1 metadata, 2 summary, 3 evidence inventory (followed by the evidence line and ticket snapshot date), 4 root cause, 5 changes, 6 how the fix works, 7 impact, 8 validation (8.3 is only what was re-run during the analysis), 9 caveats, 10 contradictions, 11 gaps.

QA: header and TL;DR, then 1 what changed, 2 already checked, 3 before you start, 4 test scenarios, 5 regression checks, 6 limitations, 7 done when.

## Status values

**DEV bug report, Report Status:** Draft, In Triage, In Progress, In Verification, Resolved, Closed, Won't Fix, Duplicate. `bug-fix` never sets a value past In Progress.

**DEV bug report, Section 7, per part:**

| DEV status | Meaning | QA request status (3.2) |
|---|---|---|
| Proposed | Not implemented | Proposed |
| Implemented | Changed in the working tree or a commit | In progress until deployed to the QA environment, then In QA |
| Blocked | Waiting on a question in 5.6 | Blocked |
| Covered | Another ticket's commit already does it | In progress until confirmed in the QA environment |

Done is set only when QA has confirmed the part.

**QA request, header Status:** Triaged, fix proposed; Fix in QA; Partly fixed; Fixed, awaiting QA.

**Resolution status (resolution DEV Section 1):** Implemented and validated; Implemented, validation incomplete; Implementation not confirmed; Contradictory evidence.
