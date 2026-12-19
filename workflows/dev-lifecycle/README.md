# dev-lifecycle

Guides a coding task from first lookup to tested code, updated docs, and an optional commit. This is an orchestrator skill, which means it coordinates existing domain skills in order instead of replacing them.

It works in Claude Code, opencode, Codex, and Antigravity. It does not depend on features that exist in only one coding agent.

## Phases

Each phase runs in order. Some phases run only when the task needs them or when you ask for them.

| Phase | Name | When it runs | Skills used | Result |
|---|---|---|---|---|
| 1 | Research & Impact | Always, sized to the task | `code-graph`, `current-info-search`, `heavy-file-ingestion` | List of affected files, callers, current external facts, and converted spec files |
| 2 | Plan Checkpoint | Always (pauses when the task is large, risky, or unclear) | Built-in | Short written plan and your sign-off before code edits start |
| 3 | Implement / Delegation | Always for code changes (delegation runs only if you ask) | `goal-prompt-generator`, `visible-delegation` | Code changes in your workspace, or checked output from a second agent |
| 4 | Verify & QA | Always (browser QA runs only for web pages) | `testing-runbook-creator`, `page-testing-memory`, `browser-qa` | Passing test output or browser screenshots, plus an updated testing runbook |
| 5 | Self-Review Checkpoint | Always before finishing | Built-in, plus `code-graph` change check | Diff check, requirement check, and design-rule check |
| 6 | Documentation | Only when user-facing behavior or setup changed | `generate-readme`, `plain-english-docs` | Updated README or user guide |
| 7 | Commit | Only when you ask to commit | `commit-changes` | Local git commit with a standard message (never pushes or opens a pull request) |

## Key rules

- **Plan pause threshold:** The workflow skips the plan pause only for clear edits to 1 or 2 files that make no changes to architecture, public APIs (interfaces other code calls), data schemas (stored data shapes), or dependencies (external packages). For any other change, it writes a short plan and waits for your approval before editing files.
- **Mid-workflow entry:** You can start at any phase when earlier steps are already done. The workflow detects where you are, skips finished earlier phases, and still enforces every gate from that phase onward.
- **No surprise delegation:** The workflow never starts a second agent unless you ask to delegate or run work in parallel.
- **No automatic commits:** The workflow stops after verification, self-review, and documentation. It commits only when you explicitly ask.
- **No browser QA for non-web work:** Command-line tools, APIs, and libraries without a rendered web page skip `browser-qa` and `page-testing-memory`.

## Prerequisites

This skill needs only a coding agent that can read `SKILL.md` files and run commands in your repository (a folder tracked by Git).

Companion skills improve each phase:

- **Core companions:** `code-graph`, `heavy-file-ingestion`, `testing-runbook-creator`, `plain-english-docs`, and `commit-changes`.
- **Optional companions:** `current-info-search`, `goal-prompt-generator`, `visible-delegation`, `page-testing-memory`, `browser-qa`, and `generate-readme`.

If a companion skill is missing in your agent setup, the workflow still runs. It uses built-in fallbacks (such as text search instead of `code-graph`, or running test commands from `README.md` instead of a testing runbook) and tells you what was skipped or not verified.

## Usage examples

### Start a new multi-file feature

Ask your agent to run the full lifecycle:

```text
Use dev-lifecycle to add CSV export to the reports page.
```

The agent inspects the affected code in Phase 1, writes a short plan in Phase 2, and waits for your approval before editing files. After you approve, it implements the feature, runs unit tests and browser QA, self-reviews the diff, updates user docs if needed, and stops without committing.

### Make a small localized fix

Ask for a clear 1-file change:

```text
Use dev-lifecycle to fix the typo in the validation error message in src/forms/email.ts.
```

Because the edit touches 1 file, has a clear spec, and changes no API, schema, or dependency, Phase 2 skips the approval pause. The agent still runs verification and self-review before finishing.

### Resume mid-workflow

Start at Phase 4 when code is already written:

```text
Use dev-lifecycle starting at verification. The API changes are already in the working tree.
```

The agent notes that Phases 1 to 3 are already complete, runs the test suite and updates the testing runbook in Phase 4, runs the Phase 5 self-review, checks whether docs need updates in Phase 6, and stops before committing.

### Delegate a subtask on request

Ask explicitly when you want a second agent to handle a bounded part of Phase 3:

```text
Use dev-lifecycle to build the pagination filter, and delegate the test suite updates to a second agent.
```

Only because you asked, Phase 3 uses `goal-prompt-generator` and `visible-delegation` to launch a supervised delegate and re-checks every verification command before reporting back.

### Commit when you are ready

After reviewing the finished work, trigger Phase 7 directly:

```text
Commit these changes.
```

Phase 7 runs `commit-changes` to create a local Conventional Commit (a commit message with a standard prefix such as `feat:` or `fix:`). It does not push to a remote server or open a pull request.

## Contents

| Path | Purpose |
|---|---|
| `SKILL.md` | Agent instructions for all 7 phases, smart resume, guardrails, and fallbacks |
| `README.md` | Plain-English overview, phase table, prerequisites, and usage examples |
