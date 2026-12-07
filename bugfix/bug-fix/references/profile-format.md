# Project profile format

The bug skills hold no project details. Each target repo supplies them in one Markdown file, `.bugfix/profile.md`. `profile-example.md` is a complete made-up example.

## Layout

Use these headings, in this order. Paths, branch names and commands go in a `yaml` block under the heading; explanations are plain prose. All paths are relative to the repo root.

| Heading | Field | Class | Meaning |
|---|---|---|---|
| `## Folders` | `ticket_folders` | Safety | Open tickets and resolved tickets. Input only. |
| | `report_folder` | Safety | Where reports are written. |
| `## Repositories` | `related` | Optional | Other repos: path, purpose, `read_only` (true or false), graph file. |
| `## Branches` | `protected` | Safety | Branch names or patterns where `bug-fix` stops. |
| | `fix_branch` | Optional | Suggested name for a fix branch. |
| `## Writable paths` | `bug_fix` | Safety | Paths `bug-fix` may change, in each repo. |
| `## Commands` | `preflight` | Safety | Run before a fix. |
| | `test` | Safety | Run one test, and run all offline tests. |
| | `verify` | Safety | Other offline checks, such as content checks. |
| `## Data path` | prose | Ask | The checkpoints to trace, from input to what the user sees. |
| `## Project records` | `backlog`, `bugfix_log`, `changelog`, `spec_folder` | Optional | Files to update, with their row or entry format. |
| `## IDs and names` | `defect_id` | Optional | Default: the Jira key. |
| | `test_name` | Optional | How a regression test is named and tagged. |
| | `commit_message` | Optional | Format used in the commit hand-off. |
| | `handoff_folder` | Safety | Git-ignored folder for the hand-off script. |
| `## Environments` | `all`, `development`, `qa`, `production` | Ask | Names used in report tables and checkboxes. |
| `## Delivery types` | list | Ask | Ways a change reaches users, for the QA request. |
| `## Domain checks` | prose | Optional | Extra things to collect, compare or retest, including the QA retest checklist. |

## Missing or incomplete profile

**No profile file.** Say so and offer to draft one by reading the repo. Mark anything you could not find as not filled in. Show the draft and write it only after the user approves it. Writing the profile is the one exception to the skill's write limits.

**A field is absent or empty** ("not filled in"). This is different from the value `none`, which means the user has decided there is nothing.

| Class | When not filled in | When `none` |
|---|---|---|
| Safety | Ask. Stop if there is no answer. | Valid only if the user wrote it: do not run or write anything for that field. |
| Ask | Ask. If unanswered, mark the affected report section "Not Available". | Mark the section "N/A". |
| Optional | Ask. If unanswered, skip the step and say so in the reply. | Skip the step. |

Ask only for fields the running skill needs. Never infer a value and carry on.
