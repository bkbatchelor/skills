# knowledge-graph

Runs a repeatable process that keeps two knowledge graphs for a repository (repo). A knowledge graph is a searchable map. It has nodes, which are things such as a document or a function, and links between the nodes. The repo has two graphs:

- **The docs graph:** built from your documents. [docs-curator](../docs-curator/README.md) cleans up the documents first. Then Graphify builds the graph from them.
- **The code graph:** built from your code by [codegraph](https://github.com/colbymchenry/codegraph). You use it through the [code-graph](../code-graph/README.md) skill.

`kg` is a script that runs every routine step. It includes the workarounds that people used to do by hand. The skill handles the steps that need judgment. It always asks you before it spends tokens, the units of text that AI models read and write. You pay for them.

## Blog post

A longer plain-English write-up of what the skill does, with a made-up worked example: [Keep your repo's knowledge graphs up to date, safely](../../blog/knowledge-graph.md).

## Intro video

A 2 minute 26 second introduction with voice-over: what the skill does, how it works and what you get.

https://github.com/user-attachments/assets/cfc93a89-3abd-4e2c-ad64-08316ed950a2

## What kg does for you

kg turns a repository's documents and code into two searchable knowledge graphs. It keeps them up to date as the repo changes. Each point below says what you get, then how kg delivers it.

### Trust and safety

- **Only reviewed content goes in.** The docs steps run only on the branches `main`, `develop` and `develop-*`, which means any branch whose name starts with `develop-`. They run only when the working tree is clean. A clean working tree has no unsaved changes. So the graph never shows unfinished or unmerged work. The `--allow-any-branch` option overrides this. kg logs every override.
- **Sensitive data stays out.** Paths listed in `phi_globs` are always excluded. PHI means protected health information, such as patient records. kg deletes their extracted text after every analyze step. If any trace of those paths appears in the text cache, the staging folder or the graph, the run stops with exit code 4. An exit code is the number a script returns when it ends. This is a hard stop, not a warning. The text cache is a stored copy of extracted text.
- **A bad run can be undone.** Before each curate step and each graph run, kg saves a snapshot. A snapshot is a saved copy of the graph, graphify's cache, the docs-curator state, the per-file decisions and the verdicts. kg keeps the last 3 snapshots. Run `kg restore` to put one back. A retry cannot remove the last good graph.
- **Spend is visible before it happens.** Before each graph run, kg shows a token-cost estimate built from the size of the files to extract plus a fixed cost per extraction agent. After each run kg compares the estimate with what the run really used and adjusts the next one. If the estimate passes the cap, kg stops and asks for a separate, explicit yes. Lost nodes, which are graph nodes that disappeared, are sorted into "from changed files" and "unexplained". This happens before anything is forced through.

### Cost and effort

- **Cheap work stays cheap.** If `classify_untyped` is on, kg waits before it clusters. It waits until a small model has labelled the untyped documents. A cluster is a group of related documents. kg clusters again after labelling, so it does not write a verdict for a cluster that is about to change. A verdict is the review result for a cluster. Cluster reviews go to a standard model or a deep model. A standard review that finds a conflict is redone once by the deep model. `kg apply` does not run until that is done.
- **Review effort is spent once.** When a cluster is renumbered because one of its members changed, its old verdict carries over. That happens if the old and new member sets overlap by at least 80%. Moved files are followed. Reviewers see only the new members, not the whole cluster again. A cluster with fewer than two members that can reach staging closes automatically (`kg_auto`). It reopens if an override gives it a second member.
- **Incremental runs cost less.** Manifests written by older versions are updated to the current format. A manifest is the record of which files were processed. So `--update` reads again only the files that changed.
- **Naming stays stable.** A community is a group of linked nodes in the graph. Its label carries forward wherever at least 50% of its labelled members agree. So the graph's vocabulary does not change from run to run.
- **The docs graph can wait until it is asked for.** With `graph.refresh: on_request`, a routine refresh curates, applies and syncs the code graph, and stops. A benchmark found the curated text gave the gain and the docs graph built on it added nothing, so this skips its cost until someone wants it.
- **Nothing is lost silently.** The keeper check catches documents that left staging. They left because the duplicate they were grouped with had its keeper excluded too. A keeper is the copy kept from a set of duplicates.

### Control and repeatability

- **Overrides are generated, not hand-maintained.** `overrides.yaml` is built from three sources: git, the exclude groups in `kg.yaml`, and your own decisions in `overrides.manual.yaml`. Only git-tracked files are staged. The file rules come from docs-curator's `curate.py`, so the two always match.
- **Graph excludes are declarative.** You list the rules, and kg applies them. `graph.excludes` in `kg.yaml` holds patterns in gitignore style, the same pattern format as `.gitignore`. Examples are `*.xlsx.md` and `!/specs/api/openapi.yaml.md`. A leading `!` keeps a file that an earlier rule excluded. Before each run, kg writes these patterns into graphify's exclude file. So new files follow the rules too. kg also removes the nodes of files that the rules newly exclude.
- **Hand corrections survive re-extraction.** Re-extraction means rebuilding the graph's nodes from the source files. `graph-fixups.yaml`, which sits next to `kg.yaml`, lists fixes you reviewed. They include links to add and duplicate nodes to merge. kg applies them after every run. kg always drops self-loop edges, which are links from a node back to itself.
- **Oversized files are planned for.** A graph run lists the files that need their own extraction chunk. A chunk is one piece of a larger job. This way the run does not fail halfway.
- **Code graph in one command.** `kg code` runs `codegraph sync` on any branch. It also turns off codegraph's telemetry, which is its usage reporting.
- **Portable setup.** The repo's `graphify-out` and `.docs-curator` links are written with `$HOME` paths. A path that starts with `$HOME` points to your home folder. So the links work on other computers.

## Best practice: docs-curator, the docs graph and the code graph

This section says which of the three sources to use for which job, how to keep them current, and when the docs graph is worth building. It is based on a benchmark on a real repo, described at the end of the section.

The three sources:

- **The curated text** is the staging folder, `~/curated/<repo>/staging/`, that docs-curator writes. It holds every kept document as Markdown. Word, Excel, PDF and PowerPoint files become searchable text, duplicates are removed, and replaced versions are left out.
- **The docs graph** is the Graphify graph built from the curated text.
- **The code graph** is the codegraph index of the source code. It knows which functions call which, and how classes depend on each other.

### Which source to use

| Question | Use | Why |
|---|---|---|
| What does a requirement, decision record or form say? Which version is current? | The curated text and the repo files | A text search returns the exact line. It also finds text inside Office and PDF files, which a search of the repo alone cannot. |
| What calls this function? What breaks if I change it? | The code graph, then the files it lists | It answers in one step what a text search needs many steps for. |
| How do these documents connect? Which ones cite this one? | The docs graph, then the files it names | Links between documents are what a graph adds over text search. |
| Does X exist? | A text search for the exact name, in the repo and the curated text | A graph leaves things out and never says what it left out. |

### Keep them current (how-to)

Do this after each merge to a branch the gate allows (`main`, `develop` or `develop-*`):

1. Run `kg status` to see what changed.
2. Run `kg curate`. If it stops with exit code 3, review the clusters it lists (the skill does this), then run `kg curate` again.
3. Run `kg apply`. If it stops with exit code 3 and lists `keeper:` lines, decide for each one whether to include the file or to record it as known.
4. Run `kg code`. If it says the repo is not indexed, run `kg init <repo> --codegraph` once.

If a step stops with exit code 2, the branch or working tree failed the gate. Switch to an allowed branch with no uncommitted changes, then start again.

Rebuild the docs graph only when you want one: run `kg graph prepare` and follow the skill. To make this the default, set `graph.refresh: on_request` in `kg.yaml`. A routine `kg all` then stops after `kg apply` and syncs the code graph.

### Point your agent at the right source

An agent uses what its instructions file names, such as `CLAUDE.md`. Name the sources and the order to use them in. An example to adapt:

```markdown
- For questions about documents, search ~/curated/<repo>/staging/ alongside the repo files.
  Give the staging folder itself as the search path. When the staging copy and the repo
  disagree, the repo file is current.
- For questions about callers, dependencies or the effect of a change, run
  `codegraph explore "<question>"` or `codegraph node <Symbol>` from the repo root,
  then read the files it lists.
- A graph result is a pointer, not evidence. Open the file it names and cite the line.
  Never conclude something does not exist because a graph lacks it.
- Do not query the graphs by default.
```

Do not tell the agent to query the graphs first. In the benchmark, that instruction cost about a quarter more tokens than plain search and produced the most false claims.

### Reading results

- Cite the file and line, never the graph. A graph summary can be linked to the wrong document.
- Check a document's status (proposed, accepted or replaced) before relying on it.
- When a graph and a file disagree, trust the file. When the curated text and the repo disagree, trust the repo: the curated text reflects the last curation run.

### When the docs graph is worth building

Build or rebuild it when one of these is true:

- Many of your questions are about links between documents.
- The corpus is too large to search well with text search.
- A test on your own questions shows it beats the curated text by a clear margin. The [kg-benchmark](../kg-benchmark/README.md) skill runs that test.

Otherwise, keep curating and keep the code graph synced, and skip the docs graph. Curation and `codegraph sync` cost little; a docs-graph build costs far more in tokens.

### Background: the benchmark (skip if you only need the practice)

The advice above comes from a benchmark of 18 developer questions about one real repo, asked in several setups with three runs each. A separate model graded every answer without knowing the setup, and a second agent rechecked every flagged false claim against the sources.

- Sessions that could search the curated text scored highest. Most of the gain came from Office and PDF files that became searchable text.
- The docs graph built from that same text added no gain. Once the agent's instructions pointed to the curated text, agents stopped using the docs graph and lost no quality.
- An instruction to query the graphs first cost the most tokens and produced the most false claims, because the agent queried the graph and then read the files anyway.
- The code graph helped on questions about callers and change impact, and refreshing it costs no model tokens.

To run the same benchmark on your own repo, use the [kg-benchmark](../kg-benchmark/README.md) skill.

These results come from one repo of moderate size, where text search reaches everything quickly. A larger or less familiar repo, or questions that depend more on links between documents, could change them.

## Curating another repo only as far as you need

Sometimes your repo can only answer a question with facts from another repo. Curating all of that repo costs a lot, so kg does it in a narrow way:

1. kg keeps your repo's goals and questions in `needs.yaml`. You approve the goals first.
2. A question counts as "external-only" only after your own docs and code graphs fail to answer it. kg refuses to record that without the queries that failed.
3. `kg external` lists the other repo's files (names and first headings only) and the agent picks the few that the questions need. You approve that list, with its file count and token estimate, before anything is read. It is capped at 50 files by default.
4. Only those files are curated and graphed. The graph is marked as partial coverage, so a missing fact is not read as "absent".
5. A question that stays unanswered can widen its file list twice. After that it is reported as unanswered.

The other repo must be a clone already on your disk. kg never fetches it, writes into it, or indexes its code (`codegraph` cannot keep its index anywhere else). Each external repo has its own PHI globs, which you give once. Its files live in `~/curated/<repo>/external/<name>/`.

## Layout

This folder is its own git repository. Git tracks only the files you write by hand.

```text
~/curated/<repo>/             # its own git repo; only the hand-made files are tracked
├── kg.yaml                   # pipeline settings (source, gate, phi_globs, exclude groups, thresholds, related repos)
├── config.yaml               # docs-curator settings
├── overrides.manual.yaml     # hand decisions, take precedence over generated rules
├── overrides.yaml            # generated by kg
├── needs.yaml                # goals and questions (kg needs)
├── external/<name>/          # scoped curation of another repo: scope.yaml, staging/, graphify-out/
├── staging/  .docs-curator/  graphify-out/
├── backups/<timestamp>/      # snapshots
└── .kg/                      # run log, cluster registry, review list, graph plan, label proposals
```

## Example kg.yaml

`kg init` writes a starting `kg.yaml`, the settings file for the pipeline. The example below shows one. Every key except `source` is optional. If you leave a key out, kg uses the default shown. Globs are file patterns, such as `data/*`. They follow `fnmatch` rules, a standard matching method. In these rules, `*` also matches `/`. Globs are relative to the repo root. The exception is `graph.excludes`. Its patterns use gitignore style and are relative to `staging/`. kg rejects keys it does not know.

```yaml
source: ~/Projects/my-repo           # the repo this folder curates; must match where kg runs

gating:                              # docs steps only (curate, apply, graph); codegraph sync runs anywhere
  branches: [main, develop, "develop-*"]
  require_clean: true

phi_globs:                           # never extracted or staged; any trace stops the run (exit 4)
  - "data/customer-exports/*"
  - "build/uploads/*/applications/*"

overrides:
  tracked_only: true                 # stage only git-tracked documents
  exclude_groups:                    # tracked, but not documentation
    - note: "test fixture"
      globs: ["*/src/test/*", "tests/*"]
    - note: "build/tool config"
      globs: ["pom.xml", "*/pom.xml", "package.json", "*/package.json"]
    - note: "agent tooling (not product docs)"
      enabled: false                 # listed but off; `kg overrides --dry-run` shows what it would drop
      globs: [".claude/*", ".github/prompts/*"]

known_excluded_keepers: []           # excluded files whose keeper is also excluded, already checked

carry_forward:
  verdict_overlap: 0.8               # copy a verdict to a re-numbered cluster at this member overlap
  label_agreement: 0.5               # reuse a community label when this share of members agrees
  label_min_known: 0.5               # ...and at least this share of all members had a label before
  subset_max_members: 25             # a cluster that only lost members keeps the verdict of an old one this small

graph:
  refresh: always                    # or on_request: routine runs stop after apply; docs graph only when asked
  cost_cap_tokens: 1500000           # an estimate above this needs a separate, explicit yes
  agent_overhead_tokens: 60000       # fixed cost per extraction agent, added to the estimate
  content_token_multiplier: 1.7      # input tokens per token of read file content; kg learns it from recent runs
  parsed_content_multiplier: 0.5     # big/long files are parsed with a script and cost far less
  citation_ids: [ADR]                # "ADR-005 ..." cited in one extraction chunk is linked to the ADR-005 file's node
  big_file_bytes: 400000             # changed files over either limit get their own chunk
  big_file_line_chars: 20000
  excludes:                          # which staged files reach the graph; last match wins
    - "*.xlsx.md"                    # spreadsheets: mostly rows, costly
    - "*.json.md"
    - "*.pptx.md"                    # decks (slide text and speaker notes); leave out if too costly
    - "/docs/form-library/**/*.pdf.md"
    - "!/specs/api/openapi.yaml.md"  # but the API contract does go in

backups:
  keep: 3                            # newest snapshots kept, plus the pre-run one of an unfinished graph run

related_repos:                       # other repos whose graphs are read-only from here
  - name: config-repo
    path: ~/Projects/config-repo
    graph: ~/Projects/config-repo/graphify-out/graph.json
    mapper: map_config_refs.py       # optional script in this folder; run by `kg apply`
```

A mapper gets four `KG_*` variables. Of your other environment variables it gets only `PATH`, `HOME`, `TMPDIR` and the locale ones (`LANG`, `LANGUAGE`, `LC_*`). It is not sandboxed: it can read and write whatever your user account can.

## Usage

Run these commands in a terminal:

```bash
kg init ~/Projects/my-repo        # run once, then fill in phi_globs in kg.yaml
kg preflight --fix                # checks the setup; --fix applies the fixes it can make
kg status                         # shows where things stand and the next step
kg all                            # runs the scripted steps up to the next one that needs a person
kg review                         # lists batches waiting for labels, clusters waiting for a verdict, a deeper re-review or a re-check
kg graph prepare                  # before the graphify run: shows the cost estimate and the plan
kg graph check | labels | finish  # around graphify's merge (combining results) and labelling steps
kg code                           # runs codegraph sync, which updates the code index
kg restore [<timestamp>] --yes    # restores a saved snapshot; the timestamp in brackets is optional
```

Ask Claude to "refresh the knowledge graphs". The skill runs these commands. It stops to ask you when it needs your input.

## Files

- `SKILL.md`: the workflow Claude follows, the gates, exit codes and hard rules
- `references/`: detail Claude reads only when it needs it: `graphify-run.md` for a docs-graph run, `docs-graph-value.md` for the benchmark behind the docs-graph rules, and `external-repos.md` for curating another repo
- `scripts/kg.py`: the pipeline script. It is one Python file that lists its own packages at the top (the PEP 723 format). Run it with `uv run --python 3.12 --script`.
- `tests/test_kg.py`: a pytest suite (automated tests run with pytest). It covers gating, overrides, PHI, carry-forward, classifier batches and escalation, the node-loss check, labels, snapshots, links and manifest re-keying.

## Requirements

- `uv`, a Python tool runner, and Python 3.12. uv downloads Python 3.12 for you.
- The docs-curator, heavy-file-ingestion, code-graph and graphify skills.
- The `graphify` command-line tool, version 0.9.103 or newer.
- `codegraph`.

kg never installs any of these.

## Tests

Run this in a terminal from the root of this repo:

```bash
uv run --no-project --python 3.12 --with pytest --with pyyaml pytest docs/knowledge-graph/tests
```
