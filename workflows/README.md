# Workflows and Plugin Architecture

This folder holds the repository's three workflow orchestrator skills: [`bug-fixing`](bug-fixing/SKILL.md), [`context-management`](context-management/SKILL.md), and [`dev-lifecycle`](dev-lifecycle/SKILL.md). Each workflow coordinates existing domain skills into a repeatable end-to-end process with explicit human approval gates, smart resume, and graceful fallbacks.

For Claude Code users, all 31 skills in this repository are grouped into 6 plugins defined in [`.claude-plugin/marketplace.json`](../.claude-plugin/marketplace.json) and checked by [`scripts/validate-marketplace.py`](../scripts/validate-marketplace.py).

## Plugin Map

Marketplace name: `bkbatchelor-skills`. Every skill in the repository belongs to exactly one plugin (6 plugins, 31 skills, 0 duplicates).

| Plugin | Version | Count | Dependencies | Skills |
|--------|---------|-------|--------------|--------|
| `core` | 1.0.0 | 5 | None | `git/commit-changes`, `docs/code-graph`, `research/heavy-file-ingestion`, `testing/testing-runbook-creator`, `docs/plain-english-docs` |
| `bug-fixing` | 1.0.0 | 6 | `core` | `workflows/bug-fixing`, `jira/jira-archive`, `jira/jira-comment`, `bugfix/bug-triage`, `bugfix/bug-fix`, `bugfix/bug-resolution` |
| `context-management` | 1.0.0 | 6 | `core` | `workflows/context-management`, `efficiency/token-saver`, `efficiency/skill-audit`, `docs/docs-curator`, `docs/knowledge-graph`, `docs/kg-benchmark` |
| `dev-lifecycle` | 1.0.0 | 7 | `core` | `workflows/dev-lifecycle`, `research/current-info-search`, `delegation/goal-prompt-generator`, `delegation/visible-delegation`, `testing/page-testing-memory`, `testing/browser-qa`, `docs/generate-readme` |
| `docs-export` | 1.0.0 | 3 | None | `docs/html-artifacts`, `docs/markdown-pdf`, `docs/mermaid-to-image` |
| `media-content` | 1.0.0 | 4 | None | `media/image-gateway`, `media/media-transcription`, `media/skill-blog-post`, `media/skill-intro-video` |

Run `python3 scripts/validate-marketplace.py` from the repository root to verify that all 31 skills are mapped once, all paths exist, frontmatter names match, and plugin dependencies have no cycles.

## Agent-Agnostic Design Principles

1. **Workflows are standard `SKILL.md` orchestrators.**
   Each workflow is a normal Agent Skill in `workflows/<name>/SKILL.md`, not a harness-specific command or agent wrapper. In Claude Code, installing a workflow plugin makes it invocable as `/<plugin>:<skill>` (for example, `/bug-fixing:bug-fixing`, `/context-management:context-management`, or `/dev-lifecycle:dev-lifecycle`). In `opencode`, Codex, and Antigravity, the exact same `SKILL.md` file loads natively as a skill.

2. **Plugin names and workflow skill names intentionally match.**
   Naming the workflow skill `bug-fixing` inside the `bug-fixing` plugin (and similarly for `context-management` and `dev-lifecycle`) keeps names clean and collision-free in flat harnesses that do not use plugin namespaces, while staying clear in Claude Code's `<plugin>:<skill>` namespace.

3. **Single-owner plugin rule.**
   Each skill is listed in exactly one plugin. Cross-cutting skills shared by multiple workflows (`commit-changes`, `code-graph`, `heavy-file-ingestion`, `testing-runbook-creator`, and `plain-english-docs`) live in `core`, and the three workflow plugins declare `"dependencies": ["core"]`. This avoids loading the same skill twice into session context.

4. **Smart resume and mid-workflow entry.**
   Every workflow checks existing local state before starting (archived tickets, existing reports, curated staging trees, code indexes, `INDEX.md` files, or `git status`). Completed stages are skipped automatically, and users can enter at any stage. Entering mid-workflow never skips downstream human approval gates (such as fix approval, commit confirmation, or Jira comment confirmation).

5. **Graceful fallback when companion skills are absent.**
   Because harnesses outside Claude Code do not read `.claude-plugin/marketplace.json`, a user may install a workflow skill without installing every companion skill. Each workflow documents explicit fallback behavior when a companion skill is missing, instead of failing silently or inventing unsupported behavior.

## Gaps, Assumptions, and Misconceptions

1. **Misconception: Duplicate skills across plugins.**
   Listing a shared skill in two Claude Code plugins loads it twice under separate `<plugin>:<skill>` namespaces, which inflates startup token cost and creates ambiguity. This repository avoids that by putting shared skills in `core` and declaring `"dependencies": ["core"]` on each workflow plugin.

2. **Misconception: Workflows require Claude-only `commands/` or `agents/` files.**
   Skills in standard skill directories are already slash-invocable in Claude Code. Keeping workflows as `SKILL.md` files avoids maintaining duplicate Claude-only wrappers and keeps them portable to `opencode`, Codex, and Antigravity.

3. **Assumption: Non-Claude agents and plugin dependencies.**
   `opencode`, Codex, and Antigravity ignore `.claude-plugin/marketplace.json` and load skills by directory path. They do not resolve `"dependencies": ["core"]` automatically, so workflows assume companion skills might be missing and degrade gracefully when they are absent.

4. **Gap: `docs-curator` to `heavy-file-ingestion` plugin-cache path quirk (tracked in [#401](https://github.com/bkbatchelor/skills/issues/401)).**
   `docs/docs-curator` looks for `heavy-file-ingestion/scripts/ingest.py` as a sibling directory or under `~/.claude/skills/`. Inside a Claude Code plugin cache, `heavy-file-ingestion` lives at `research/heavy-file-ingestion/scripts/ingest.py`, so the default lookup misses it.
   **Workaround until [#401](https://github.com/bkbatchelor/skills/issues/401) is fixed:** set `HEAVY_FILE_INGESTION_SCRIPT` to the full path of `ingest.py` before running `docs-curator` or `knowledge-graph`:
   ```bash
   export HEAVY_FILE_INGESTION_SCRIPT="/path/to/skills/research/heavy-file-ingestion/scripts/ingest.py"
   ```

5. **Gap: Existing Claude-specific leaks (left untouched, tracked in [#402](https://github.com/bkbatchelor/skills/issues/402)).**
   A few existing domain skills still contain harness-specific references:
   - `efficiency/token-saver/SKILL.md` references `~/.claude/state/token-saver/`, `ToolSearch`, and `model: haiku`.
   - `bugfix/bug-fix/SKILL.md` and `bugfix/bug-triage/SKILL.md` use Claude tool names in `allowed-tools`.
   - `delegation/visible-delegation/SKILL.md` requires the Orca CLI.

6. **Gap: Missing workflow skills.**
   - `bug-fixing` handles Jira tickets only; there is no GitHub-issue or ticketless bug workflow skill.
   - `dev-lifecycle` has no dedicated planning or design skill, no code-review or pull-request skill (`commit-changes` intentionally excludes pushing and PRs), and its testing skills focus on web and UI QA rather than backend or unit test authoring.
   - `context-management` has no cross-session compaction or handoff memory skill beyond `token-saver`'s single per-job `accepted.md`.

7. **Gap: Plugin versioning.**
   `scripts/bump-version.sh` automatically bumps `metadata.version` in `SKILL.md` files (including `workflows/*/SKILL.md`) via `.githooks/post-commit`, but plugin versions in `.claude-plugin/marketplace.json` remain manual for now.

8. **Constraint: Marketplace caching.**
   Setting `"source": "./"` in `.claude-plugin/marketplace.json` keeps the existing `<domain>/<skill>/` layout with zero file duplication, at the trade-off that Claude Code caches from the repository root when installing a plugin.
