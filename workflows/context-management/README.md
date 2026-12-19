# context-management

A portable workflow orchestrator that routes context-management work across three tracks: indexing a repository's documents and code, keeping in-session token spend low on heavy inputs, and auditing skill and harness context cost.

A **context window** is the amount of text an AI model can read in one request. **Tokens** are the small units of text models read, write, and bill against. A **harness** is the program that runs your coding agent and loads its skills (for example Claude Code, `opencode`, Codex, or Antigravity).

This skill is pure Markdown with no scripts of its own. It coordinates the existing skills in this repository, checks what is already built on disk so you can resume or jump in mid-workflow, and preserves every underlying safety rule.

## Track Routing

| Track | Use when you want to... | Skills used | Key outputs |
|---|---|---|---|
| **A — Repo Onboarding & Knowledge Indexing** | Curate a repo's docs, build or refresh its docs and code graphs, ask symbol/caller/blast-radius questions, check code changes against ADRs, or benchmark whether graphs pay off | `knowledge-graph`, `docs-curator`, `code-graph` (core), `kg-benchmark` | `~/curated/<repo>/staging/`, `graphify-out/graph.json`, `<repo>/.codegraph/`, benchmark `report.md` |
| **B — In-Session Token Discipline & Heavy Inputs** | Read or analyze PDFs, Office decks/spreadsheets/docs, or large CSV/JSON/log/text files (> ~200 KB or ~2,000 lines); keep a long or multi-turn job cheap | `heavy-file-ingestion` (core), `token-saver` | `<dir>/_ingested/<stem>/INDEX.md` + chunks, single per-job `accepted.md` |
| **C — Harness & Skill-Listing Context Audit** | Audit skills for loading, broken links, duplicates, and startup token cost, or inspect harness settings, hooks, MCP servers, and instruction files | `skill-audit` | Read-only offline HTML report in `../skills-reports/` |

### Common Chains

- **Repo onboarding to verification (Track A):** `knowledge-graph` → `code-graph` → optional `kg-benchmark`. For a one-off or non-git document folder, use `docs-curator` alone.
- **Large document analysis (Track B):** `heavy-file-ingestion` → `token-saver` (convert first, then run bounded searches over the converted chunks).
- **Lean startup before a big job (Track C → A/B):** `skill-audit` first to find bloated skill descriptions or instruction files, then run your Track A or Track B job.

## Smart Resume & Mid-Workflow Entry

Before starting from scratch, the orchestrator checks for existing outputs:

- **Curated repo (`~/curated/<repo>/kg.yaml`):** runs `kg status` and picks up at the next pending step (`curate`, `review`, `apply`, `graph prepare`, or `code`).
- **Standalone curation (`~/curated/<repo>/.docs-curator/state.json`):** runs `update`, pending cluster reviews, or `apply` instead of re-analyzing unchanged files.
- **Existing code index (`<repo>/.codegraph/`):** skips `codegraph init`, syncs if needed, and goes straight to `code-graph` queries or ADR checks.
- **Converted heavy files (`_ingested/<stem>/INDEX.md` with matching `sha256`):** reuses the existing chunks instead of reconverting the source file.
- **Saved `token-saver` draft (`accepted.md`):** revises from the last accepted result instead of re-reading the whole conversation.

You can also jump straight into any track or step (for example, running only an ADR check or only a skill audit). Skipping earlier steps never skips the guardrails of the step you enter.

## Prerequisites

You only need the companion skills and tools for the tracks you actually run. If a companion skill is not installed in your harness, the orchestrator falls back to manual equivalents and tells you what was skipped.

| Track | Companion skills | External tools (installed by you; never auto-installed by Track A/C) |
|---|---|---|
| **A** | `knowledge-graph`, `docs-curator`, `code-graph`, `heavy-file-ingestion`, optional `kg-benchmark` | `uv`, `codegraph`, `graphify` (0.9.103+), `pdftotext` (poppler); `kg-benchmark` also needs its headless runner |
| **B** | `heavy-file-ingestion`, `token-saver` | `python3`, `uv`; optional `markitdown`, `pdftotext`, `libreoffice`, `tesseract`, `duckdb` for heavy file conversion |
| **C** | `skill-audit` (and `html-artifacts` for screenshot verification) | `python3`, `skillevaluator[tier2,security]`; optional OpenRouter API key for duplicate and repeated-content checks |

## Usage

### How to invoke

- **Claude Code:** `/context-management:context-management` (or describe your context-management goal in plain language).
- **`opencode`, Codex, Antigravity, and other harnesses:** install or link `workflows/context-management/` into your harness's skills directory and invoke `context-management` natively.

### Examples

- **Onboard a repository (Track A):**
  > "Set up context management for this repo — curate the docs and index the code so we can check changes against ADRs."
- **Resume an interrupted repo refresh (Track A mid-workflow):**
  > "Check where our knowledge graph pipeline left off and finish the pending steps."
- **Analyze a large PDF or CSV cheaply (Track B chain):**
  > "Convert `quarterly-report.pdf` and extract the revenue and risk sections without blowing our context budget."
- **Audit startup context cost (Track C):**
  > "Audit our installed skills and harness config to see what is inflating session-start tokens."

## Key Guardrails

- **Explicit approvals:** asks before `codegraph init`, before setting or confirming `phi_globs`, before any `graphify` docs-graph spend (with a token-cost estimate), and before any `kg-benchmark` run or judge spend.
- **PHI hard stop:** exit code 4 from `knowledge-graph` stops immediately; PHI paths are never staged, extracted, or graphed.
- **No surprise commits:** never commits to your repositories or to `~/curated/<repo>/`.
- **Read-only audit:** `skill-audit` never modifies a skill or config file; it writes only its HTML report outside the repo.
- **Convert before reading:** `heavy-file-ingestion` converts binary and oversized files to chunked text before analysis.
- **Scoped cleanup:** after a merge, `token-saver` removes only the finished job's own state folder; curated repos, graphs, snapshots, ingested chunks, and audit reports are kept.

## Known Gap

Cross-session compaction and persistent handoff memory beyond `token-saver`'s single per-job `accepted.md` is a known gap and is not invented by this orchestrator.

## Files

```text
workflows/context-management/
├── SKILL.md    # Agent-agnostic orchestrator instructions
└── README.md   # This overview
```
