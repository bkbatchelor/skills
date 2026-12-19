---
name: dev-lifecycle
description: >-
  Guides a feature, enhancement, or development task through the software
  development lifecycle (SDLC): Research, Plan checkpoint, Implement (with
  opt-in Delegation), Verify/QA, Self-Review, Documentation, and user-triggered
  Commit. Use when building a feature, making a multi-file change, or resuming
  mid-workflow at any phase. Skip for pure Q&A, trivial one-line typos, or Jira
  bug workflows (use bug-triage, bug-fix, or bug-resolution instead).
metadata:
  version: 1.0.0
  author: Brian Batchelor
  tags: [workflow, sdlc, lifecycle, development]
---

# Dev Lifecycle Workflow

A portable, agent-agnostic orchestrator for taking a development task from
research to verified code, documentation, and an optional user-triggered commit.
It coordinates existing domain skills without modifying them and degrades
gracefully when any companion skill is not installed.

## Phase Overview

| Phase | Name | Runs when | Companion skills | Gate / Output |
|---|---|---|---|---|
| 1 | Research & Impact | Always (scaled to task) | `code-graph` (core), `current-info-search`, `heavy-file-ingestion` (core) | Affected files, callers, external facts, ingested specs |
| 2 | Plan Checkpoint | Always (pause is conditional) | Built-in | Written plan + user sign-off when pause threshold triggers |
| 3 | Implement / Delegation | Always for code changes (delegation is opt-in) | `goal-prompt-generator`, `visible-delegation` (opt-in only) | Scoped code changes (or verified delegate output) |
| 4 | Verify & QA | Always (UI QA only for rendered web/UI) | `testing-runbook-creator` (core), `page-testing-memory`, `browser-qa` | Passing commands / browser evidence + updated runbook |
| 5 | Self-Review Checkpoint | Always before finishing | Built-in (+ advisory `code-graph` ADR check) | Clean diff, requirements check, ADR verdict |
| 6 | Documentation | Conditional: user-facing behavior or setup changed | `generate-readme`, `plain-english-docs` (core) | Updated README / user docs |
| 7 | Commit | Strictly user-triggered | `commit-changes` (core) | Local Conventional Commit (no push, no PR) |

## Smart Resume & Mid-Workflow Entry

A user does not need to start at Phase 1. Before acting, inspect the current
state (conversation history, existing plan files, `git status` / `git diff`,
test results, and the user's wording) to pick the right entry phase:

- **Start at Phase 1** for a new task, unfamiliar code, or unverified specs.
- **Start at Phase 2** when research is done and the user wants a plan.
- **Start at Phase 3** when an approved plan already exists (or the task qualifies to skip the Phase 2 pause).
- **Start at Phase 4** when code is already written and the user asks to test, verify, or QA it.
- **Start at Phase 5** when checks are already passing and the user asks for a final review before wrap-up.
- **Start at Phase 6** when code and verification are done and only user-facing docs remain.
- **Start at Phase 7** ONLY when the user explicitly asks to commit.

State the detected entry phase (and which earlier phases are already satisfied)
in one short line before proceeding.

**Downstream gate rule:** Entering mid-workflow never skips gates in the current
or later phases. For example, entering at Phase 3 still requires Phase 4
verification and Phase 5 self-review, and still never triggers Phase 7 commit
automatically. If an entry point is missing a prerequisite (such as entering at
Phase 3 on an ambiguous multi-file feature with no agreed plan), step back to
the missing checkpoint first.

---

## Phase 1: Research & Impact

Understand the code, blast radius, design constraints, and external facts before
planning or editing. Run only the sub-steps that apply to the task:

1. **Map affected code and blast radius (`code-graph`, core):**
   Use `docs/code-graph/SKILL.md` for code questions ("how does X work", "what
   calls Y", "what breaks if I change Z") before falling back to text search.
   Respect its prerequisite rule: never install `codegraph` or run
   `codegraph init` without asking the user first.
2. **Verify recent or fast-changing facts (`current-info-search`):**
   Use `research/current-info-search/SKILL.md` when the task depends on recent
   library or runtime versions, API changes, deprecations, pricing, or security
   advisories. Skip for local code and timeless facts.
3. **Ingest large or binary documents (`heavy-file-ingestion`, core):**
   Use `research/heavy-file-ingestion/SKILL.md` before reading any binary
   document (`.pdf`, `.pptx`, `.xlsx`, `.docx`, legacy Office) or any
   text/CSV/JSON/log file over ~200 KB or ~2,000 lines. Convert first, read
   `INDEX.md`, and analyze only the converted artifacts.

Keep Phase 1 concise: capture the files involved, key call paths, constraints,
and any open questions that affect the plan.

---

## Phase 2: Plan Checkpoint

This checkpoint is built into the workflow and is completely agent-agnostic. Do
not rely on any harness-specific planning command or mode.

### Pause Threshold

- **Skip the pause and go straight to Phase 3** ONLY when ALL of the following
  are true:
  1. The change is localized to **1-2 files**.
  2. Requirements and expected behavior are clear and unambiguous.
  3. There are **no** architectural, public API, data/database schema, or
     dependency changes.
- **Pause for a written plan and explicit user sign-off before editing code**
  when ANY of the following is true:
  1. The task touches **3 or more files** (multi-file feature or refactor).
  2. It changes architecture, public APIs, schemas, or dependencies.
  3. Requirements are ambiguous, conflicting, or leave design choices open.

### Plan Format

When pausing (or when the user asks for a plan), write a concise checkpoint:

- **Files to touch:** exact paths to edit or create, plus anything explicitly out of scope.
- **Approach:** short summary of the design and key trade-offs.
- **Verification commands:** exact commands (unit/integration tests, lint, typecheck, or QA steps) that will prove the change works.
- **Open questions:** decisions the user needs to confirm before edits begin.

Wait for explicit user sign-off before modifying any files.

---

## Phase 3: Implement (with Opt-in Delegation)

- **Default (direct implementation):** Implement the approved plan directly in
  the current session. Keep edits tight and limited to the planned scope.
- **Opt-in Delegation (strictly user-requested):**
  **HARD GUARDRAIL: Never launch a delegate unasked.** Invoke delegation if and
  ONLY if the user explicitly asks to delegate, hand off a subtask for
  supervised execution, or parallelize work with another agent.
  1. Use `delegation/goal-prompt-generator/SKILL.md` to write a bounded,
     self-contained goal prompt (Objective, Background, Definition of Done, Repo
     Constraints, Verification Gates, Stop Conditions, Completion Report).
  2. Use `delegation/visible-delegation/SKILL.md` to launch the supervised
     delegate in a visible terminal tab, respond to supervision wakes, re-run
     every verification gate yourself after `worker_done`, and close the
     delegate tab when finished.

---

## Phase 4: Verify & QA

Verify the change with real command output or browser evidence. Never claim a
check passed without running it.

1. **Read and maintain the testing runbook (`testing-runbook-creator`, core):**
   Follow `testing/testing-runbook-creator/SKILL.md`. Read the repo's existing
   testing runbook first before running checks. Update it immediately when a
   command differs from reality or when you discover a reusable setup, seed,
   cleanup, or verification recipe. Never write secrets into the runbook, and
   never run destructive actions without user approval.
2. **CLI, API, or library changes (no rendered page):**
   Run the exact unit, integration, typecheck, build, and lint commands from the
   testing runbook (or repo manifests/CI config).
   **HARD GUARDRAIL:** Skip `browser-qa` and `page-testing-memory` for API-only,
   CLI, or library work with no rendered web page.
3. **Rendered web or UI changes (conditional):**
   - Use `testing/page-testing-memory/SKILL.md` for the QA process (empty,
     loaded, error, and loading states; valid, invalid, and edge form inputs;
     auth boundaries; responsive breakpoints; screenshot evidence) and record
     page-specific facts in the repo's testing runbook.
   - Use `testing/browser-qa/SKILL.md` to verify layout screenshots, overflow,
     Core Web Vitals traces (LCP, INP, CLS), and console-error / failed-request
     walkthroughs in a real browser. Every finding must include concrete
     evidence; anything unreachable is reported as *not verified*.

---

## Phase 5: Self-Review Checkpoint

Before wrapping up or moving to documentation, run this built-in checklist:

1. **Diff & scope:** Run `git status --short` and `git diff --stat` and inspect
   the diff. Confirm every modified file is in scope, no secrets or debug
   artifacts were left behind, and unrelated files were not touched.
2. **Requirements coverage:** Check every acceptance criterion from Phase 1-2
   against the diff and Phase 4 verification outputs.
3. **ADR & design check:** If `code-graph` is available, run its advisory
   change-against-docs check to flag any `possibly conflicting` ADRs or design
   docs (read both sides before reporting a conflict). If `code-graph` is
   absent, search the repo's ADR/design folders for affected files and symbols.
4. **Test cleanup:** Confirm any dev servers, seed records, or scratch files
   created during Phase 4 were cleaned up per the testing runbook, and note any
   runbook updates in your summary.

---

## Phase 6: Documentation (Conditional)

Run Phase 6 ONLY when user-facing behavior, configuration, CLI flags, setup
steps, or project structure changed. Skip for purely internal refactors or
test-only changes that do not affect user-facing docs.

1. **README updates (`generate-readme`):**
   Use `docs/generate-readme/SKILL.md` when creating, refreshing, or rewriting
   `README.md` (at BASIC, STANDARD, or ADVANCE fidelity). Every path, script,
   and diagram must come from real files read in the repo. For a small
   one-section update, edit that section directly rather than rewriting the
   whole file.
2. **Plain-English pass (`plain-english-docs`, core):**
   Use `docs/plain-english-docs/SKILL.md` for user-facing READMEs, setup guides,
   how-to instructions, and error messages (one mode per section, define terms
   at first use, write steps as commands, zero em dashes, no banned filler
   words, cover failure modes, run the self-check). Do not apply it to code
   comments, commit messages, or agent files (`SKILL.md`, `CLAUDE.md`, prompts).

After Phase 5 (and Phase 6 if applicable), present a concise summary of what
changed, what was verified, and any runbook or doc updates — then **stop**.

---

## Phase 7: Commit (Strictly User-Triggered Gate)

**HARD GUARDRAIL: Never trigger Phase 7 proactively or automatically after
finishing work.** Wait until the user explicitly asks to commit (for example:
"commit this", "commit my changes", "commit what I've staged", or "split this
into commits").

- Use `git/commit-changes/SKILL.md` (`commit-changes`, core) to commit all
  changes, `--staged`, or `--split` (after user approval of the split plan) with
  Conventional Commits (`<Type>(<Scope>): <Summary>`).
- `commit-changes` checks for conflicts, unfinished rebases/merges, partial
  stages, secrets, and unexpected large/binary files.
- **Out of scope:** Pushing to a remote, amending commits, and opening pull
  requests are outside `commit-changes`. Do not push or open a PR unless the
  user explicitly asks for it separately.

---

## Graceful Fallbacks

When running in a harness where some companion skills are not installed, keep
the same 7-phase flow and gates using these fallbacks:

| Missing skill | Fallback behavior |
|---|---|
| `code-graph` (core) | Use `grep`/ripgrep and direct file reads to trace callers, dependencies, and blast radius; search ADR/design doc folders directly during Phase 5. |
| `current-info-search` | Use available web search or official docs tools, citing primary sources and dates, or flag unverified version/API assumptions to the user. |
| `heavy-file-ingestion` (core) | Convert binary or large files locally (`pdftotext`, `markitdown`, or a small script) into chunked text before reading instead of loading raw files into context. |
| `goal-prompt-generator` / `visible-delegation` | Inform the user that supervised visible delegation is unavailable in this harness; offer to write a standalone goal prompt in chat or implement directly. |
| `testing-runbook-creator` (core) | Check `README.md`, `TESTING.md`, build manifests, and CI workflows for verification commands; run them and report exact commands and outputs. |
| `page-testing-memory` / `browser-qa` | Run repo browser tests (such as Playwright) or document manual verification steps; mark anything not checked in a real browser as *not verified*. |
| `generate-readme` | Edit the relevant README sections directly, confirming every path and command against the repository. |
| `plain-english-docs` (core) | Write short, direct sentences; define technical terms on first use; use imperative verbs for steps; avoid filler words and em dashes. |
| `commit-changes` (core) | Only on explicit user commit request: inspect `git status` and `git diff`, check for secrets or unwanted files, stage intended files, and commit locally with a Conventional Commit message without pushing or amending. |

---

## Hard Guardrails

1. **No unasked delegation:** Never launch `visible-delegation` or any delegate agent unless the user explicitly asks to delegate or parallelize.
2. **No proactive commits:** Never invoke `commit-changes` or run `git commit` automatically after finishing implementation, QA, or docs.
3. **No UI QA on non-UI work:** Skip `browser-qa` and `page-testing-memory` for API-only, CLI, or library changes with no rendered web page.
4. **Enforce the Phase 2 pause threshold:** Always pause for a written plan and user sign-off on 3+ file changes, architectural/API/schema/dependency changes, or ambiguous requirements.
5. **Enforce downstream gates on resume:** Mid-workflow entry skips completed earlier phases only; it never bypasses current or later gates.
6. **Stay agent-agnostic:** Do not depend on harness-specific commands, tool wrappers, or local config directories.

---

## Clean up after the merge

Do this when the user says the work this run fed into was merged, or when you
merged it at their request. Do not ask again.

Remove only what this run made and can name. No wildcards, no guesses: if you
cannot tell whether this run made something, keep it. Never use force. Skip
anything with unsaved or unmerged work and say why.

- **Remove:** scratch files, temporary test data, and dev servers or browser pages started during this run (and close any delegate opened via `visible-delegation`).
- **Keep:** committed code, documentation, testing runbook entries, and any saved QA evidence folders.
- **Branches and worktrees:** This orchestrator creates no branch or worktree on its own; only remove a worktree or local branch that a delegated step created and that is clean and merged.

Finish with one short list of what you removed, kept, and skipped. A step with
nothing to do is not a warning.
