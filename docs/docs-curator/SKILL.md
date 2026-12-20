---
name: docs-curator
description: >-
  Use to dedupe or curate a large, read-only folder of documents. Curates Office, PDF, Markdown, text, JSON, CSV, YAML and XML files into a deduplicated Markdown tree, dropping duplicates and superseded revisions and flagging contradictions. Needs heavy-file-ingestion. Skip for one file (use heavy-file-ingestion), source code (use code-graph) or building a graph (use graphify).
metadata:
  version: 2.1.5
  author: Brian Batchelor
  tags: [documentation, deduplication, curation]
---

# Docs Curator

Three phases: a script analyzes, you judge the clusters, a script applies. This skill only curates documents. It builds no graph, and code is never staged. The source folder is only ever read.

## Triggers

Run this skill when the user wants a folder of documents deduplicated, cleaned up: "curate these docs", "dedupe this folder", "which of these files are duplicates or outdated".

Skip it for:
- One file or a handful of files: use `heavy-file-ingestion`.
- Querying or building a graph: use `graphify` (or `knowledge-graph` for a repo's repeatable pipeline). This skill never builds a graph.
- Questions about source code (symbols, callers, dependencies): use `code-graph`.
- Editing, moving, or deleting the user's documents. Nothing under `--source` is created, changed, or removed.

## Prerequisites

The runtime needs only this folder's `SKILL.md`, `scripts/`, `references/` and `requirements.txt`. Set `SKILL=~/.claude/skills/docs-curator` (or wherever it is installed; for the plugin, `${CLAUDE_PLUGIN_ROOT}/docs/docs-curator`) and run everything through:

```bash
RUN="uv run --no-project --python 3.12 --with-requirements $SKILL/requirements.txt"
$RUN bash $SKILL/scripts/check_env.sh        # exit 0 means ready; otherwise it names what is missing
```

System: `uv` (it fetches Python 3.12 if needed; a pinned dependency, rapidfuzz, needs 3.11+). The embedding model (`BAAI/bge-small-en-v1.5`) downloads once on first use. If it cannot load, `analyze` stops; the user can set `embedding_backend: tfidf` in `config.yaml`.

**Required: the `heavy-file-ingestion` skill.** `analyze` converts every `.pdf`, `.docx`, `.xlsx` and `.pptx` to Markdown by running that skill's `ingest.py` (found at `$HEAVY_FILE_INGESTION_SCRIPT`, else `${CLAUDE_PLUGIN_ROOT}/research/heavy-file-ingestion/scripts/ingest.py` when `CLAUDE_PLUGIN_ROOT` is set, else the sibling `heavy-file-ingestion/scripts/ingest.py` next to this skill, else `../../research/heavy-file-ingestion/scripts/ingest.py` relative to this skill, else `~/.claude/skills/heavy-file-ingestion/scripts/ingest.py`). Do not convert these files any other way. If the skill is missing, stop and tell the user to install it; those files would otherwise be marked unreadable. It also needs `pdftotext` (poppler) for PDFs.

## Workflow

The output folder defaults to `~/curated/<project-name>/`, where `<project-name>` is the basename of `--source`. Omit `--out` to use it; a different `--out` must still be outside `--source`. Everything generated lives there: `staging/` and `.docs-curator/`. Nothing generated goes in the project folder.

1. **Analyze.** `$RUN python $SKILL/scripts/curate.py analyze --source <src> --out <out>`. It inventories and hashes the files, extracts text (converting binary documents with `heavy-file-ingestion`), groups duplicates, finds revision chains and topic clusters, and writes one queue item per cluster to `<out>/.docs-curator/work/queue/<cluster_id>.json`. Files an override excludes still count for duplicate detection (they can be the keeper of a tracked copy) but are left out of topic clusters, since they can never reach staging. Re-running costs nothing for unchanged files. Pass `--no-extract <glob>` (repeatable, source-relative) for folders whose text must never be read, such as PHI. Matching files are hashed for change detection but never opened, and `apply` excludes them with reason `no_extract`, which no override can rescue. Pass the same globs to `update`.
   - **Classify first, if asked.** Only when `classify_untyped: true` in `config.yaml` (offer it when the user wants requirement-versus-ADR checks but the documents have no `type` front matter and no globs). `analyze` then queues untyped documents in `<out>/.docs-curator/work/classify/queue/`. Label each batch with a subagent on the model named in the batch (`classify_model`, default Haiku), passing it the batch file and the label rules in `references/verdict-schema.md`; it writes `work/classify/labels/<batch_id>.json`. Then run `analyze` again so the labels type the documents and the requirement/ADR clusters form. Do this before any review: typing changes the clusters, so a review written earlier would go stale. Labels are guesses: they are reported as "typed by the classifier", and anything under `classify_min_confidence` is ignored. If `analysis.json` says `classification.deferred` is above 0, repeat until none are left.
2. **Review each queued cluster** (the LLM phase, done by you). **Route by model:** each queue item has `review: {tier, model, reasons}`, and `work/routing.json` lists the queued cluster ids per model. Run each model's clusters in subagents with that model alias (the Agent tool's `model` parameter), several clusters per subagent when they are small. `standard` clusters go to `review_model_standard` (default Sonnet); `deep` ones (a requirement-versus-ADR check, a revision chain the signals could not order, a large cluster) go to `review_model_deep` (default Opus). Put `review_tier` and `model` in every verdict. When the review is done, run `analyze` once more: a `standard` verdict with a conflict, or with a revision below `low_confidence_threshold`, is queued again at the deep tier (`routing.json` lists it under `escalate`). Review those with the deep model, overwrite the verdict with `review_tier: deep`, and apply. If you cannot start subagents, review everything yourself and still write `review_tier` as given. Never route a cluster to a cheaper model than its `review.model`.
   - Read the queue item, then each member's `text_path`. Read the first ~6,000 words by default (`read_words` in the item). For longer members, diff them against the others instead of reading end to end. If you did not read everything, set `partial_read: true`.
   - Decide whether any member **supersedes** another (a later revision, an updated copy) and whether members **contradict** each other on a fact (numbers, dates, limits, owners).
   - Write `<out>/.docs-curator/work/verdicts/<cluster_id>.json` following `references/verdict-schema.md`. Write a file even when you find nothing (`{"cluster_id": "...", "reviewed": true}`) so the cluster counts as reviewed.
   - Quote contradicting statements verbatim; `apply` checks each quote against the document and marks misses `[quote not verified]`.
   - Only claim a supersession you can defend from the text. Give honest `confidence` (0 to 1). Below 0.75 the older file is kept and flagged.
   - Unique content in a superseded file goes in `unique_content`; that file also gets a copy under `_curated/historical/`.
   - If the queue item has `"decision_check": true`, it holds business requirements and ADRs. Check each requirement against the ADRs in the cluster and write `decision_checks[]` (see the schema): `conflict`, `gap`, or `cant_tell`, with verbatim quotes from both sides and the ADR's status. A superseded ADR is not binding. Do not pick a winner; report both sides. If a member has no `doc_type` but is plainly a requirement or an ADR, record it in `doc_type_guesses[]`.
3. **Apply.** `$RUN python $SKILL/scripts/curate.py apply --source <src> --out <out>`. It builds `<out>/staging/`, writes `REPORT.md`, `dashboard.html`, `decisions.jsonl` and `state.json` under `<out>/.docs-curator/`, and prints their paths. `dashboard.html` is the same run as an offline page with a searchable table of every file; the script builds it, so do not write or edit it yourself.
4. **Report to the user:** the totals, the report path, the dashboard path (do not open it unless asked; if `apply` warned that it was not written, say so), the staging path (`<out>/staging`), anything under "Flagged but kept", "Filed under conflicting names", "Identifier collisions", the conflicts found, and the requirement-versus-ADR findings. Mention that code files are not staged. Stop there: the skill does not build a graph. If the user wants one, point to the `graphify` skill (or `knowledge-graph` for a repo they refresh regularly).

For a repository whose graphs are refreshed regularly, the `knowledge-graph` skill wraps this workflow in a repeatable `kg` script (gating, PHI checks, snapshots, verdict carry-forward) and runs the later graph steps. Use it when it is installed and the user is refreshing a repo's graphs.

If the queue was capped (`max_llm_clusters_per_run`, default 25, largest clusters first), `analyze` prints a `deferred:` line, marks those clusters `deferred` in `analysis.json`, and lists them in the report. Tell the user, and run analyze, review, and apply again to pick them up; existing verdicts are kept.

## Scoped curation (`--scope`)

For a repo that is only needed for a few questions, curate just those files. `analyze` and `update` take `--scope <scope.yaml>`:

```yaml
repo_sha: <commit the scope was chosen at>   # optional, recorded only
files:
  - path: docs/contract.md
    questions: [q1]
  - glob: "docs/api/*.md"
    questions: [q2]
```

Files outside the list are never hashed, opened, converted or staged. `--no-extract` still applies inside the scope. `<out>/.docs-curator/scope.json` records each file with its question ids, and any entry that matched nothing. When the list changes, `update` reports the new files as added and dropped ones as removed. The `knowledge-graph` skill builds the scope from questions (`kg external`); use it when the files are chosen to answer a primary repo's questions.

## Updating after the source changed

When files were added, modified or removed after a finished run, use `update` instead of a full re-run: `$RUN python $SKILL/scripts/curate.py update --source <src> --out <out>`. It requires an earlier `analyze`, re-runs it, and writes `<out>/.docs-curator/changes.json` with `added`, `modified`, `removed`, `affected_clusters`, `queued_clusters` and `stale_verdicts`. Only clusters containing a new or modified file get a new id, so only they are queued; every other verdict is kept.

1. Run `update` and tell the user the added, modified and removed counts.
2. Review the queued clusters exactly as in step 2 above, then run `apply` and report as in step 4.
3. `stale_verdicts` are verdicts for clusters that no longer exist (a member changed or was removed). Leave the files in place; `apply` warns about them. Mention them to the user.
4. A removed source file disappears from `staging/` when `apply` rebuilds it.

If nothing changed, `update` says so and `staging/` is already current.

## Settings and overrides

Both files are optional and live in `<out>/`. Missing means defaults. The settings in effect are written to `state.json`.

- `config.yaml`: for example `near_duplicate_action: exclude`, `near_duplicate_threshold: 0.90`, `export_duplicate_threshold: 0.60` (a `.pdf` beside a `.md`/`.pptx`/`.docx` of the same name in the same folder counts as its export at this similarity; `null` turns it off), `low_confidence_threshold: 0.75`, `max_llm_clusters_per_run: 25`, `revision_chain_scope: directory|corpus`, `embedding_backend: fastembed|tfidf`, `embedding_batch_size: 32` (lower it if analyze is killed for memory), `classify_untyped: false`, `classify_model: haiku`, `classify_min_confidence: 0.8`, `classify_batch_size: 25`, `review_model_standard: sonnet`, `review_model_deep: opus`, `deep_review_min_members: 6`. Unknown keys are rejected. Defaults and names are in `scripts/curate.py` (`DEFAULTS`).
- `overrides.yaml`: a list of `{path, action: include|exclude, note}` keyed by source-relative path. An override wins over every rule except unreadable and not-ingestible files. Offer this when the user disagrees with one file's fate, then re-run `apply`.

`near_duplicate_action` defaults to `flag` (kept and reported). Near-identical text is not proof of duplication when identity lives in an identifier, as in form libraries. Suggest `exclude` only for prose corpora where near-identical text really is redundant, and ask first.

## Requirements versus ADRs

The curator can check business requirements against ADRs. It only runs when it can tell which documents are which: a `type: requirement` or `type: adr` field in the front matter (which wins), path globs in `config.yaml`, or, with `classify_untyped: true`, a classifier label (`adr_globs`, `requirement_globs`, for example `["adr/*", "docs/adr/*"]`). Ids make exact pairs: an ADR lists `satisfies: REQ-12`, or a requirement lists `decided_by: ADR-7`, with the documents' own `id:` fields. Beyond ids, each requirement is also put in one review cluster with its most similar ADR when similarity reaches `cross_type_threshold` (default: the cluster floor), whatever the usual cluster cut says.

Reviewed clusters produce conflicts (in `_curated/CONFLICTS.md`, tagged `[requirement vs ADR]`), and gaps and "can't tell" findings in the report's "Requirements and ADRs" section. The "Unlinked" list there names requirements with no ADR in their cluster and ADRs with no requirement; those are gaps, not conflicts, and appear only when the corpus has both types. The check only reports. It never picks a winner and never changes a document. Tell the user the thresholds are untuned on real data.

## Front matter

A Markdown document's own front matter is kept, whole, under `source_front_matter` in the staged file. The curator never interprets fields other than `type`, `id`, `satisfies` and `decided_by`, and never checks them against code. Other skills (for example `code-graph`, which reads `applies_to`) use what is kept.

## What staging looks like

- Every staged text file ends with a newline, so line counters (`wc -l`) read it in full.
- Every kept document becomes Markdown named `<source path>.md` (a source `.md` keeps its name), with front matter: `source_path`, `source_format`, `sha256`, `status`, `description`. Text only: layout, images and formatting of PDF, Word and Excel files are not carried over; XML, JSON, CSV and YAML are kept verbatim in a fenced block (structure preserved).
- A kept `.pptx` becomes one Markdown file, `<name>.pptx.md`, holding the slide text and the speaker notes.
- `_curated/CONFLICTS.md` lists contradictions; `_curated/historical/` holds superseded files that had unique content.
- Text-free documents (scans) are staged with an empty body and listed under "Flagged but kept"; there is no OCR. Corrupt or password-protected files are `unreadable`; other extensions are `not_ingestible`.

## Hard rules

- Never write anything under `--source`. Never pass an `--out` inside it. The source documents are not yours to change.
- Never build a graph of any kind (docs or code). Graphs belong to `graphify`, `code-graph` and `knowledge-graph`.
- If `apply` says the source changed since analyze, run analyze again; do not edit the analysis files.
- Stop and ask if: the embedding model will not load and the user has not chosen tfidf, or a requirement is ambiguous in a way that would change which documents reach staging.
- Thresholds were tuned on a synthetic corpus only. After the first real run, suggest the user spot-check "Flagged but kept" and the superseded list.

## Clean up after the merge

Do this when the user says the work this run fed into was merged, or when you merged it at their request. Do not ask again.

Remove only what this run made and can name. No wildcards, no guesses: if you cannot tell whether this run made something, keep it. Never use force. Skip anything with unsaved or unmerged work and say why.

- **Remove:** scratch notes this run wrote outside the output folder.
- **Keep:** the whole output folder (`staging/` and `.docs-curator/`), because later `update` runs read it.
- **Branches and worktrees:** This skill creates no branch or worktree, so it deletes none. Leave the user's branches and worktrees alone. If the merge changed the source documents, tell the user that `update` refreshes the output, and do not run it unasked.

Finish with one short list of what you removed, kept and skipped. A step with nothing to do is not a warning.
