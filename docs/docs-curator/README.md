# docs-curator

docs-curator is a Claude Code skill, a set of instructions that Claude follows for one kind of task. This one cleans up a large folder of documents: it curates them and does nothing else. It builds no graph. The skill works with the file types `.pptx .pdf .md .xlsx .txt .docx .xml .json .jsonl .jsonc .csv .yaml .yml`.

The skill finds duplicates and outdated revisions. It flags documents that contradict each other. It writes the documents worth keeping into a separate, tidy folder of Markdown files. Your original folder is never changed. Use that folder however you like, for example as the input to a knowledge graph built with the `graphify` skill.

## Intro video

A 2 minute 20 second introduction with voice-over: what the skill does, how it works and what you get.

https://github.com/user-attachments/assets/41fc722f-7c15-4f33-9a33-988448213a1a

## Blog post

[Clean up a folder of documents without changing the originals](../../blog/docs-curator.md) follows a made-up staff handbook through the cleanup.

## Using the skill

Ask Claude in plain language:

- "Curate the docs in `~/docs`."
- "Dedupe this repo and tell me which files are outdated."
- "Curate `~/handbook`. Put the result in `~/curated/handbook`."

The skill puts everything it makes in `~/curated/<project-name>/` by default. `<project-name>` is the name of the source folder. So `~/docs/handbook` becomes `~/curated/handbook/`. To use another folder, name it in your request. It must be outside the source folder. The working files and the staging folder both go there, so your project folder stays clean. Staging is the folder of cleaned copies of the documents.

Do not use the skill for a single file. Do not use it to build or query a graph. Use `graphify` for that. Do not use it to edit or delete your originals.

## Ways to run it

| Option | How | Good for |
|--------|-----|----------|
| Plain language | "Curate `~/docs` into `~/curated/docs`." | Most runs. Claude loads the skill from the description. |
| Slash command | `/docs-curator` followed by the source and output folders. Or type `/docs-curator` alone and answer Claude's questions. | Forcing the skill when plain language does not start it. |
| Settings up front | Name them in the prompt: "curate `~/docs`, flag near duplicates but don't exclude them, use tfidf" | Runs where you already know the settings. Claude writes `config.yaml`, the settings file, before it analyzes. |
| Continue a capped run | "Continue curating `~/curated/docs`" | Large folders. A run stops at its batch limit, which is called capped. Claude runs the analysis again, reviews the groups left over, and applies the results. Existing reviews are kept. |
| Update after changes | "Update the curation of `~/docs`; I added and edited some files" | A folder that changed after a finished run. Claude reports what was added, changed and removed. It reviews only the affected groups and rebuilds `staging/`. |
| Re-apply after overrides | "I want `policies/travel_2022.docx` kept. Re-apply." | Changing one file's result without repeating the review. |
| Watched delegate | "Delegate the curation of `~/docs` to another session" | Long runs. It uses the `visible-delegation` skill, so you can watch the session in a terminal tab in Orca, an agent workspace app. It needs the Orca app and its command-line tool. |
| Headless | `claude -p "Curate ~/docs into ~/curated/docs"` | Scripts and scheduled jobs. `claude -p` runs Claude once from the command line, with no chat. Nobody is there to answer questions, so name both folders and any settings. |
| Docker | Build the [reference image](docker/Dockerfile) and run Claude inside it | A machine without uv (see Requirements), or an offline run. The embedding model is cached in the image. |

### Slash command examples

Type the skill name exactly: `docs-curator`, with an `s`.

```text
/docs-curator --source ~/docs
/docs-curator --source ~/docs --out ~/curated/docs
/docs-curator --source ~/docs --out ~/curated/docs --near-duplicate-action exclude
/docs-curator --source ~/docs --out ~/curated/docs --embedding-backend tfidf
/docs-curator --source ~/docs --out ~/curated/docs --continue
/docs-curator --source ~/docs --out ~/curated/docs --apply-only
/docs-curator --source ~/docs --out ~/curated/docs --update
```

| Argument | Meaning |
|----------|---------|
| `--source <dir>` | The folder of documents to curate. Claude only reads it. |
| `--out <dir>` | The output folder, outside `--source`. The default is `~/curated/<project-name>/`. |
| `--near-duplicate-action flag\|exclude` | Saved in `config.yaml`. The default is `flag`. |
| `--embedding-backend fastembed\|tfidf` | Saved in `config.yaml`. `tfidf`, a simple word-based method, skips the model download. |
| `--continue` | Continues with groups left over from an earlier run that stopped at its batch limit. |
| `--update` | The source gained, changed or lost files since the last run. Claude runs the update step, reviews only the affected groups, then applies the results. |
| `--apply-only` | Skips analyze and review. Rebuilds `staging/` from the existing reviews and `overrides.yaml` (see [Adjusting the result](#adjusting-the-result)). |

No code reads these options. Claude reads the text after `/docs-curator` and follows it, so plain sentences work too, for example `/docs-curator ~/docs into ~/curated/docs`. Only `--source` is required. You can pass any other `config.yaml` setting the same way. Use dashes where the setting name has underscores.

Whichever way you run it, Claude needs the source folder. If you leave it out, Claude asks for it.

## What happens

The run has four steps:

1. **Analyze.** Claude scans the folder and reads every file. It groups files that look alike. A group can hold exact duplicates, copies in different formats (a deck and its PDF export), near-identical text, revision chains (such as `v1`, `v2`, `final`, or dated copies), and files on related topics.
2. **Classify (optional).** Turn this on with `classify_untyped`. A small, low-cost model labels each document that has no type. The label is requirement, ADR or other. Claude then runs the analysis again, so those documents join the requirement-versus-ADR check. Labels with less than 0.8 confidence are ignored.
3. **Review.** Claude reads each group. It decides whether one document replaces another, which is called superseding it. It also decides whether any documents contradict each other. Each contradiction is quoted word for word, and the quotes are checked against the documents afterwards. Claude marks a file as superseded only when the text supports it.
4. **Apply.** Claude builds the curated folder, a report and a [dashboard](#the-dashboard), then gives you a summary with their locations. The skill stops there.

> **Background (skip if you only need to run it).** The review step sends each group to a model that fits its difficulty. Sonnet and Opus are Claude models. Sonnet reviews ordinary groups. Opus reviews the harder ones: requirement-versus-ADR checks, revision chains whose order the file signals could not work out, and large groups. If a Sonnet review finds a contradiction or an unsure supersession, Opus reviews that group again. Haiku, a smaller model, is the default for the optional classify step. You can change these model names in `config.yaml`.
>
> The skill compares documents with embeddings. An embedding is a numeric fingerprint of a document's meaning. Documents with similar meanings get similar fingerprints. The default embedding model is `BAAI/bge-small-en-v1.5`.

When the folder changes, ask Claude for an update. Claude lists the files it added, changed and removed. The list is saved in `.docs-curator/changes.json`. Claude reviews only the groups that contain a new or changed file, and it rebuilds `staging/`. Reviews of untouched groups are kept. Reviews of changed groups are listed as stale and left in place. Stale means the review was written before the files changed.

Running the skill again on an unchanged folder is cheap, and earlier reviews are kept. Very large folders are processed in batches of 25 groups. If groups are left over, Claude tells you. Ask it to continue.

## What you get

```text
<out>/                       # default ~/curated/<project-name>/
├── staging/                 # the curated tree
│   ├── <original path>.md   # each kept document, as Markdown with front matter (decks include speaker notes)
│   └── _curated/
│       ├── CONFLICTS.md     # contradictions between documents
│       └── historical/      # superseded files that had unique content
└── .docs-curator/           # working files; REPORT.md and dashboard.html are the ones to read
```

Front matter is the block of settings at the top of a Markdown file. `<out>` is the output folder you chose.

Read `<out>/.docs-curator/REPORT.md` first. Pay the most attention to these sections:

- **Flagged but kept:** possible duplicates or outdated files that the skill was not sure enough about to exclude.
- **Filed under conflicting names:** documents whose filename does not match their content.
- **Identifier collisions:** near-identical files that differ only in an ID, such as form templates.
- **Conflicts:** the contradictions found, with quotes.
- **Requirements and ADRs:** business requirements that conflict with an ADR, gaps, and unlinked items (see below).

The Markdown files hold text only. Layout, images and formatting in PDF, Word and Excel files are not kept. Scanned documents with no text are kept with an empty body, and the report lists them. The skill has no OCR (optical character recognition, which reads text from a picture), so it cannot read them.

## The dashboard

The dashboard shows the same results as the report, as a web page. Every apply run writes it to `<out>/.docs-curator/dashboard.html`.

To open it:

1. Find the dashboard path in Claude's summary.
2. Open that file in your web browser. It works without an internet connection.

The page has these parts, from top to bottom:

| Part | What it shows |
|------|---------------|
| Totals | How many files were scanned, staged (kept), excluded, unreadable, and not ingestible (a file type the skill does not read) |
| Needs attention | Contradictions with their quotes, requirement and ADR findings, flagged files, ID collisions, conflicting names, unreadable files, groups still waiting for review, and warnings |
| Removed files | Duplicates, outdated files and other exclusions, with the file kept instead where there is one |
| Reasons | How many files have each reason, for kept and excluded files, with a total |
| All files | Every file with its action, reason, the file kept instead, and Claude's confidence where there is one |
| Run details | Counts for the run, files that were not ingestible, and extra files written into `staging/` |

In the All files table you can search, filter by action or reason, and sort by selecting a column heading. It shows 50 files to a page. If JavaScript is turned off, or you print the page, it shows every file.

Keep these points in mind:

- The dashboard shows the latest run only. The next apply run replaces it.
- Unlike the report, it does not cut long lists short.
- It holds quotes from your documents. Share it with the same care as the documents.
- If the dashboard cannot be built, the run still finishes. You get a warning, and any older dashboard is deleted.

## Requirements versus ADRs

An ADR is an architecture decision record. It is a short document that records a design choice and the reason for it. If your folder holds business requirements and ADRs, the skill can check one against the other. The skill needs to know which document is which. Do one of these:

- Add `type: requirement` or `type: adr` to the document's front matter.
- Or list path patterns, called globs, in `config.yaml`. A glob such as `adr/*` matches every file in the `adr` folder.

```yaml
adr_globs: ["adr/*", "docs/adr/*"]
requirement_globs: ["requirements/*"]
```

If your documents have neither, set `classify_untyped: true`. A small model then guesses the type of each document (see [Adjusting the result](#adjusting-the-result)). The report lists these guesses as "typed by the classifier".

To pair documents exactly, give each one an `id` and link them. Add `satisfies: REQ-12` to an ADR, or `decided_by: ADR-7` to a requirement. The skill also pairs each requirement with its most similar ADR on its own. The cut-off that decides how similar is similar enough is `cross_type_threshold`. It has not been tuned yet, so expect some pairs to be missed or wrong.

The skill gives you these results:

- A requirement and an ADR that cannot both hold go in `_curated/CONFLICTS.md`, marked `[requirement vs ADR]`. The entry has a verbatim quote from each side and the ADR's status. A superseded ADR, one that a newer decision replaced, does not count.
- Gaps and "can't tell" findings go in the report's "Requirements and ADRs" section. That section has an "Unlinked" list. It names requirements with no ADR, and ADRs with no requirement. Those are gaps, not conflicts.
- The skill never picks a winner and never edits a document. The people who own the documents decide.

## After curation

The skill makes no graph. `staging/` is plain Markdown, so you can read it, search it, or hand it to another tool. To build a knowledge graph from it, ask Claude to use the `graphify` skill on `<out>/staging`, or use the `knowledge-graph` skill if you refresh a repo's graphs regularly.

Code files are never staged. The report counts how many were skipped. Use the `code-graph` skill for code questions.

A Markdown document's own front matter is kept, whole, under `source_front_matter` in the staged file. For example, the `code-graph` skill reads an `applies_to` list there to check a code change against the ADRs that limit it. The curator does not check those fields.

## Curating only some files

Pass `--scope scope.yaml` to `analyze` or `update` to curate a short list of files and leave the rest of the folder unread. The file lists `files:`, each a `path` or a `glob`, with the `questions` it serves. Files outside the list are not hashed, opened or staged. The run writes `.docs-curator/scope.json`, which records why each file is in. Use this when you need a few documents from a repo you do not own. The knowledge-graph skill writes the scope for you from a list of questions.

## Adjusting the result

Both files below are optional. They go in the output folder. Ask Claude to create them, or write them yourself. Then ask Claude to run apply again. Apply is the step that builds the curated folder from the reviews.

- **`overrides.yaml`:** forces one file in or out when you disagree with the skill's decision.

  ```yaml
  - path: policies/travel_2022.docx   # relative to the source folder
    action: include                   # or exclude
    note: still in force for contractors
  ```

- **`config.yaml`:** changes how the skill behaves. For example:

  ```yaml
  near_duplicate_action: exclude   # default is flag (keep and report)
  low_confidence_threshold: 0.75   # below this, older files are kept and flagged
  embedding_backend: tfidf         # skip the model download
  classify_untyped: true           # have a small model label untyped documents (default false)
  classify_min_confidence: 0.8     # ignore labels below this
  review_model_standard: sonnet    # model for ordinary groups
  review_model_deep: opus          # model for hard groups
  deep_review_min_members: 6       # groups this large count as hard
  ```

  The model names are aliases. Claude passes them to the subagents (helper sessions) it starts. You can change the cheap and strong models here without editing the skill.

  If you use a setting name that the skill does not know, the skill rejects it. Leave `near_duplicate_action` on `flag` unless your folder holds prose, where near-identical text is really redundant. Near-identical forms can still be different documents.

The thresholds were tuned only on a synthetic test set, which means made-up documents. They were not tuned on real files. After your first real run, check the "Flagged but kept" list and the superseded list by hand.

## Requirements

- The [heavy-file-ingestion](https://github.com/bkbatchelor/skills/tree/main/research/heavy-file-ingestion) skill, installed next to this one, at `../../research/heavy-file-ingestion` (such as a Claude Code plugin cache or monorepo checkout), or in `~/.claude/skills/`. Or set `HEAVY_FILE_INGESTION_SCRIPT` to the path of its `ingest.py`. That skill converts PDF, Word, Excel and PowerPoint files to Markdown. For PDFs it needs `pdftotext`, which comes from poppler (a set of PDF tools).
- `uv`, a Python tool runner, and Python 3.11 or newer. Run the skill with `--python 3.12`, and uv downloads that version for you.
- The embedding model, `BAAI/bge-small-en-v1.5`. It downloads the first time it is used. If the download fails, Claude asks whether to switch to `tfidf`.
- The skill linked into Claude Code. Run this from the root of this repo:

  ```bash
  ln -s "$(pwd)/docs/docs-curator" ~/.claude/skills/docs-curator
  ```

Claude checks the environment before it starts, and it names anything missing. A reference Docker image (a sealed, ready-made copy of the full setup) bundles everything. Docker is a tool for running software in such packages.

## Files

| File | Purpose |
|------|---------|
| [SKILL.md](SKILL.md) | The instructions Claude follows: triggers, workflow, hard rules |
| [references/verdict-schema.md](references/verdict-schema.md) | The format of Claude's review result for each group |
| [docs/How docs-curator works.md](<docs/How docs-curator works.md>) | A technical walkthrough of how `curate.py` works, with an architecture diagram |
| `scripts/`, `requirements.txt`, `docker/`, `tests/` | The code, its dependencies, the reference image, and tests for developers |

For contributors: branch off `main`, use Conventional Commits (a standard format for commit messages), and update the repository's top-level `README.md` when this skill changes.
