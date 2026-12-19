# bug-fixing

Runs the full Jira bug-fixing workflow from one entry point, with human approval gates between phases and automatic resume from files you already have.

It coordinates the repository's Jira and bugfix skills without modifying them:

- `jira-archive` — saves a local copy of the Jira ticket
- `bug-triage` — investigates the root cause and writes DEV and QA reports
- `bug-fix` — implements approved parts of the fix, runs offline checks, updates the reports, and writes a commit script
- `bug-resolution` — reconstructs how an already-resolved Jira bug was fixed from git history and the ticket archive
- `jira-comment` — optionally posts a verified, user-confirmed comment to Jira

**Scope:** Jira bugs only (issues with a Jira key such as `PROJ-123`). GitHub issues and bugs without a Jira ticket are out of scope; the workflow stops and redirects cleanly.

## Workflow Tracks

### Active bug track (open / unfixed Jira bug)

```text
jira-archive ──▶ bug-triage ──▶ [Human Gate 1] ──▶ bug-fix ──▶ [Human Gate 2] ──▶ [Human Gate 3]
  (skip if        (skip if       Review reports,    Implement    Review diff;       Optional
  archived)       triaged)       answer open Qs,    unblocked    run hand-off or    jira-comment
                                 approve fix        parts        commit-changes     (confirm text)
```

1. **Archive (`jira-archive`):** Downloads the ticket, comments, history, and attachments to `<KEY>/` (skipped if an archive or manual export already exists).
2. **Triage (`bug-triage`):** Analysis only. Writes the DEV bug report (`<key>-<slug>-bug-report.md`), the plain-language QA request (`<key>-<slug>-qa-request.md`), and a draft Jira comment.
3. **Human Gate 1:** You review both reports, answer any blocking questions in DEV Section 5.6 (with their sources), switch to an unprotected branch, and explicitly approve moving to implementation.
4. **Fix (`bug-fix`):** Implements only what DEV Section 7 proposes for unblocked parts, verifies a regression test fails before the fix and passes after, runs offline checks against a baseline, updates both reports, and writes `<handoff_folder>/<key>-commit-handoff.sh`. Never commits.
5. **Human Gate 2:** You review the diff and either run the commit hand-off script yourself or explicitly ask the agent to commit (using `commit-changes`).
6. **Human Gate 3:** Optionally post the draft Jira comment via `jira-comment`, which verifies the ticket and requires your explicit OK on the exact text first.

### Resolved bug track (already-fixed Jira bug)

```text
jira-archive (if not archived) ──▶ bug-resolution ──▶ [Human Gate: Optional jira-comment]
```

1. **Archive (`jira-archive`):** Downloads the ticket if it is not already archived locally.
2. **Resolution (`bug-resolution`):** Reconstructs how the bug was actually fixed from git history and local evidence, labels every claim (`Confirmed`, `Inferred`, `Unverified`, or `Not Available`), and writes DEV and QA resolution reports plus a draft Jira comment.
3. **Optional Jira comment (`jira-comment`):** Posts the draft comment only if you explicitly ask and confirm the exact text.

## Smart Resume & Mid-Workflow Entry

Before running any step, the workflow checks what already exists locally:

- **Ticket already archived (`<KEY>/issue.md` or manual export):** skips `jira-archive` unless you ask to refresh it.
- **Triage reports already exist (`<key>-*-bug-report.md`):** stops at Human Gate 1 to show open questions and ask for approval, or jumps straight to `bug-fix` if you explicitly ask to fix and supply answers.
- **Blocked parts from an earlier run:** re-run with the new answers and their sources to implement only the remaining parts.
- **Manual mid-workflow entry:** you can start at any phase (for example, "jump to bug-fix for PROJ-123"). The workflow checks that prerequisite files exist and still enforces every downstream human gate.

## Prerequisites

1. **Core skills installed:** `jira-archive`, `bug-triage`, `bug-fix`, `bug-resolution`, and `jira-comment`.
2. **Project profile:** `.bugfix/profile.md` in your target repository (defines ticket folders, report folder, protected branches, writable paths, and offline test commands). If missing, the first `bug-*` skill offers to draft one for your approval.
3. **Playwright & Jira base URL** (only when running `jira-archive` or `jira-comment`): Playwright installed and `JIRA_BASE_URL` (or `--base https://<org>.atlassian.net`).
4. **Python 3** (for `bug-fix`'s `edits.py` safe-undo backup script).
5. **Unprotected branch** before running `bug-fix` (neither `bug-fixing` nor `bug-fix` creates or switches branches).

### Optional helpers

The workflow works without these and notes anything skipped:

| Helper | Used for | Fallback when absent |
|---|---|---|
| `code-graph` | Code queries and scope scans | Standard file search and reads |
| `heavy-file-ingestion` | Converting PDF, Word, Excel, and large CSV attachments | Read text/images directly; list unreadable files as missing inputs |
| `testing-runbook-creator` | Reading/updating project test notes | Use commands from `.bugfix/profile.md` |
| `plain-english-docs` | Plain-language QA requests and Jira comments | Follow the plain-language rules in the report templates |
| `commit-changes` | Committing on explicit request at Human Gate 2 | Run `<handoff_folder>/<key>-commit-handoff.sh` directly |

## Usage Examples

### Claude Code

```text
/bug-fixing:bug-fixing PROJ-123
/bug-fixing:bug-fixing PROJ-123 question 1: use UTC (BA email, 2026-03-14)
/bug-fixing:bug-fixing PROJ-456 how was this fixed?
```

### Other Agent Harnesses (`opencode`, Codex, Antigravity)

Invoke the `bug-fixing` skill in plain language:

| Goal | Example prompt |
|---|---|
| Run the full active workflow | `Run the bug-fixing workflow for PROJ-123` |
| Resume at implementation with answers | `Resume bug-fixing for PROJ-123: question 1 is yes (QA Slack, 2026-03-15), proceed with bug-fix` |
| Reconstruct a resolved bug | `Run the bug-fixing workflow to write up how PROJ-456 was fixed` |
| Reconstruct and re-verify tests | `Run bug-fixing for resolved ticket PROJ-456 verify` |

## Safety & Guardrails

- **Never auto-commits** — `bug-fix` leaves changes uncommitted and generates a hand-off script.
- **Never auto-posts to Jira** — draft comments are shown in the reply; `jira-comment` requires explicit confirmation of the exact text.
- **Never starts services or deploys** — all `bug-fix` checks run offline.
- **Clean undo on stop** — if `bug-fix` hits a protected branch, dirty file, code drift, or wrong fix, it restores every edited file cleanly.

## Contents

| Path | Purpose |
|---|---|
| `SKILL.md` | Agent-agnostic orchestrator instructions (tracks, gates, smart resume, guardrails, fallbacks) |
| `README.md` | Overview, prerequisites, workflow diagrams, and usage examples |
