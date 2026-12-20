# Skills

A collection of skills for AI coding agents. A skill is a folder with a `SKILL.md` file. The file tells the agent when to use the skill and what steps to follow.

## Tech Stack

| Category | Technology |
|----------|------------|
| Format | Markdown (`SKILL.md` plus references) |
| Helper scripts | Python 3 (several run through `uv`), Bash, Node.js |
| Version Control | Git, with shared hooks in `.githooks/` |

## Installation

You need Git, which is a tool that tracks changes to files. Check that you have it by running `git --version`. If the command is not found, install Git first.

1. Clone the repository. This downloads a copy of it:
   ```bash
   git clone git@github.com:bkbatchelor/skills.git
   cd skills
   ```
   If you see `Permission denied (publickey)`, Git cannot find an SSH key (a file that proves who you are to GitHub) for your account. Use the HTTPS address instead: `git clone https://github.com/bkbatchelor/skills.git`.

2. Add the skills you want. Pick one of these:

   - **Claude Code (plugin marketplace, recommended).** Register the marketplace defined in [`.claude-plugin/marketplace.json`](.claude-plugin/marketplace.json) and install the plugins you need (see [`workflows/README.md`](workflows/README.md) for the full 6-plugin map):
     ```text
     /plugin marketplace add bkbatchelor/skills
     /plugin install core@bkbatchelor-skills
     /plugin install bug-fixing@bkbatchelor-skills
     /plugin install context-management@bkbatchelor-skills
     /plugin install dev-lifecycle@bkbatchelor-skills
     /plugin install docs-export@bkbatchelor-skills
     /plugin install media-content@bkbatchelor-skills
     ```
     Workflow plugins (`bug-fixing`, `context-management`, `dev-lifecycle`) depend on `core`. After installing, invoke workflow skills with `/bug-fixing:bug-fixing`, `/context-management:context-management`, or `/dev-lifecycle:dev-lifecycle`.

   - **Claude Code (manual symlink).** Link one skill into your skills folder:
     ```bash
     mkdir -p ~/.claude/skills
     ln -s "$PWD/docs/generate-readme" ~/.claude/skills/generate-readme
     ```
     Restart Claude Code. If the skill is not listed, run `ls -l ~/.claude/skills/generate-readme` and check that the link points at a folder with a `SKILL.md` file.

   - **opencode, one project.** Copy a skill into the project:
     ```bash
     mkdir -p /path/to/your/project/.opencode/skills
     cp -r docs/generate-readme /path/to/your/project/.opencode/skills/
     ```

   - **opencode, all projects.** Add the `skills` folder to `~/.config/opencode/opencode.json`:
     ```json
     {
       "skills": {
         "paths": ["/path/to/skills"]
       }
     }
     ```
     If opencode ignores the setting, check that the file is valid JSON and that the path is absolute.

Each skill's own `README.md` lists anything else it needs, such as extra programs or an API key.

---

## Project Structure

```text
skills/
├── LICENSE                   # MIT License
├── .gitignore                # Ignores bytecode caches, graphify-out, reports, agent skill installs
├── .claude-plugin/           # Claude Code plugin marketplace manifest
│   └── marketplace.json          # Maps all 31 skills across 6 plugins with zero duplicates
├── .githooks/                # Shared git hooks (enable per clone)
│   ├── commit-msg            # Validates the message, records a pending bump
│   └── post-commit           # Sets skill versions and amends them in
├── orca.yaml                 # Orca setup hook run in each new worktree
├── scripts/
│   ├── bump-version.sh           # Version bump logic and manual bumps
│   ├── orca-issue-in-progress.py # Moves a worktree's GitHub issue to In progress
│   └── validate-marketplace.py   # Validates .claude-plugin/marketplace.json against repo skills
├── blog/                     # Blog posts, one <skill-name>.md per skill (written by skill-blog-post)
│   ├── browser-qa.md             # Post about the browser-qa skill
│   ├── bug-fix.md                # Post about the bug-fix skill
│   ├── bug-resolution.md         # Post about the bug-resolution skill
│   ├── bug-triage.md             # Post about the bug-triage skill
│   ├── commit-changes.md         # Post about the commit-changes skill
│   └── current-info-search.md    # Post about the current-info-search skill
├── security-baselines/       # Reviewed SkillSpector suppressions, one <skill>.yaml per skill
├── git/                      # Git workflow skills
│   └── commit-changes/           # Git commit skill
│       ├── SKILL.md              # Skill definition, with the commit message rules
│       └── README.md             # Install and usage
├── docs/                     # Documentation skills
│   ├── generate-readme/          # README generation skill
│   │   ├── SKILL.md              # Skill definition
│   │   ├── README.md             # Install and usage
│   │   └── references/           # Reference materials
│   │       ├── basic-level-template.md
│   │       ├── standard-level-template.md
│   │       └── advance-level-template.md
│   ├── plain-english-docs/       # Plain-English writing skill
│   │   ├── SKILL.md              # Skill definition
│   │   ├── README.md             # Install and coverage
│   │   ├── banned-words.md       # Agent-English ban list
│   │   └── scripts/
│   │       └── check.py          # Em dash count and ban-list scan
│   ├── code-graph/               # Code knowledge graph skill (codegraph) and code-to-docs change check
│   │   ├── SKILL.md              # Skill definition
│   │   ├── README.md             # Overview, applies_to links, files
│   │   └── scripts/              # Helper scripts
│   │       ├── check_env.sh      # codegraph installed? repo indexed?
│   │       └── diff_links.sh     # Changed files -> documents that constrain them, docs graph freshness
│   ├── docs-curator/             # Document curation skill (deduplicated Markdown tree)
│   │   ├── SKILL.md              # Skill definition
│   │   ├── README.md             # Skill overview, usage, and output layout
│   │   ├── docs/                 # Supporting documentation
│   │   │   └── How docs-curator works.md  # Technical walkthrough of curate.py, with Mermaid architecture diagram
│   │   ├── requirements.txt      # Pinned Python dependencies
│   │   ├── references/           # Reference materials
│   │   │   └── verdict-schema.md
│   │   ├── scripts/              # Helper scripts
│   │   │   ├── curate.py         # analyze, update, apply and link commands
│   │   │   ├── dashboard.py      # Renders the HTML dashboard of an apply run
│   │   │   ├── dashboard_template.html  # Dashboard page template
│   │   │   └── check_env.sh      # Dependency check
│   │   ├── docker/               # Reference image
│   │   │   └── Dockerfile
│   │   └── tests/                # Dev only: corpus, answer key, scorer, pytest suite
│   │       ├── make_corpus.py
│   │       ├── corpus_expected.yaml
│   │       ├── score.py
│   │       ├── conftest.py
│   │       ├── test_units.py
│   │       ├── test_pipeline.py
│   │       ├── test_scope.py
│   │       ├── test_requirement_adr.py
│   │       ├── test_routing.py
│   │       ├── test_dashboard.py
│   │       ├── test_no_extract.py
│   │       ├── test_exports_and_queue.py
│   │       └── fixtures/verdicts/    # Hand-written verdicts, one per cluster
│   ├── knowledge-graph/          # Repeatable docs + code graph pipeline (kg script)
│   │   ├── SKILL.md              # Skill definition: workflow, gates, exit codes, hard rules
│   │   ├── README.md             # What kg automates, layout, usage
│   │   ├── docs/
│   │   │   └── workflows.md      # Explains each workflow, who does each step, stops
│   │   ├── references/
│   │   │   ├── graphify-run.md   # Agent steps for the graphify run (step 6)
│   │   │   ├── docs-graph-value.md  # Benchmark findings behind the docs-graph rules
│   │   │   └── external-repos.md # Goal-scoped curation of an external repo (kg needs, kg external)
│   │   ├── scripts/
│   │   │   └── kg.py             # Pipeline script (PEP 723, uv run --python 3.12 --script)
│   │   └── tests/
│   │       └── test_kg.py        # pytest suite
│   ├── kg-benchmark/             # Benchmark graphs, curated text and instruction changes (bench script)
│   │   ├── SKILL.md              # Skill definition: design, probe, run, grade, audit, report; hard rules
│   │   ├── README.md             # What it measures and how to run one
│   │   ├── references/           # Arm recipes, question and key guide, audit prompt, lessons
│   │   ├── scripts/
│   │   │   └── bench.py          # Benchmark script (PEP 723, uv run --python 3.12 --script)
│   │   └── tests/
│   │       └── test_bench.py     # pytest suite
│   ├── mermaid-to-image/           # Mermaid diagram rendering skill
│   │   ├── SKILL.md              # Skill definition
│   │   ├── README.md             # Install, requirements, usage
│   │   ├── references/           # Reference materials
│   │   │   └── troubleshooting.md
│   │   ├── styles/               # Modern look (Archify-inspired) config files
│   │   │   ├── modern-dark.json
│   │   │   ├── modern-light.json
│   │   │   └── canvases.json
│   │   └── scripts/              # Helper scripts
│   │       └── render.sh
│   ├── markdown-pdf/             # Markdown to PDF, HTML, PNG, JPEG skill
│   │   ├── SKILL.md              # Skill definition
│   │   ├── README.md             # Install, requirements, usage, settings
│   │   ├── package.json          # Pinned npm packages
│   │   ├── package-lock.json
│   │   ├── .gitignore            # Ignores node_modules
│   │   ├── scripts/              # Helper scripts
│   │   │   ├── convert.sh        # Entry point: checks Node, installs packages once
│   │   │   └── convert.mjs       # Converter and command line
│   │   ├── styles/
│   │   │   └── default.css       # Default page styles
│   │   └── tests/                # node --test suite and sample Markdown
│   │       ├── convert.test.mjs
│   │       ├── sample.md
│   │       └── included.md
│   └── html-artifacts/           # HTML artifact skill
│       ├── SKILL.md              # Skill definition
│       ├── README.md             # Install, usage, house style summary
│       ├── references/           # Reference materials
│       │   └── template.html     # Starter page: tokens, components, every layout pattern
│       └── scripts/              # Helper scripts
│           └── verify.sh         # Screenshots in light and dark, console and offline checks
├── media/                    # Image and audio/video skills
│   ├── image-gateway/            # Image generation and editing skill
│   │   ├── SKILL.md              # Skill definition
│   │   ├── README.md             # Install, options, configuration
│   │   ├── config.env            # Saved defaults (provider, models, output dir, key files, privacy)
│   │   ├── references/           # Reference materials
│   │   │   └── api.md
│   │   └── scripts/              # Helper scripts
│   │       └── generate.sh
│   ├── skill-blog-post/          # Skill blog post skill
│   │   ├── SKILL.md              # Skill definition
│   │   ├── README.md             # Install, requirements, usage
│   │   └── references/           # Reference materials
│   │       └── template/         # Blog post template
│   │           └── post.md           # Fixed headings and writer notes
│   ├── skill-intro-video/        # Skill introduction video skill
│   │   ├── SKILL.md              # Skill definition
│   │   ├── README.md             # Install, requirements, usage
│   │   ├── references/           # Reference materials
│   │   │   └── template/         # Dark glassmorphic/neon video template
│   │   │       ├── script.md         # Narration outline
│   │   │       ├── scenes.html       # Starter HTML/CSS scenes and timeline engine
│   │   │       ├── theme.css         # Shared dark glassmorphic/neon styles
│   │   │       └── logo.png          # Transparent borderless neon closing logo
│   │   ├── scripts/              # Video pipeline scripts
│   │   │   ├── video.sh          # CLI wrapper and shared runtime bootstrap
│   │   │   ├── build_audio.py    # Kokoro ONNX TTS, ambient bed, SRT/VTT captions
│   │   │   └── render_video.py   # Playwright CDP 1080p renderer and contact sheet
│   │   └── tests/                # Unit tests for scripts/video.sh
│   │   ├── scripts/              # Helper scripts
│   │   │   └── video.sh          # Create, render, contact sheet, smaller copy, logo badge
│   │   └── tests/
│   │       └── test_video.py
│   └── media-transcription/      # Audio/video transcription skill
│       ├── SKILL.md              # Skill definition
│       ├── README.md             # Install, usage, output package
│       ├── config.env            # Saved defaults (provider, models, key files, part length, privacy)
│       ├── references/           # Reference materials
│       │   ├── api.md
│       │   └── format.md
│       └── scripts/              # Helper scripts
│           └── transcribe.py
├── research/                 # Research and ingestion skills
│   ├── current-info-search/      # Live search for fast-changing facts
│   │   ├── SKILL.md              # Skill definition
│   │   ├── README.md             # Install, requirements, usage
│   │   ├── config.env            # Saved defaults (provider, model, key files, search engine, Gemini Notebook CLI)
│   │   └── scripts/              # Helper scripts
│   │       └── search.py
│   └── heavy-file-ingestion/     # PDF/Office/large text to chunked Markdown
│       ├── SKILL.md              # Skill definition
│       ├── README.md             # Install, requirements, output layout
│       ├── scripts/              # Helper scripts
│       │   └── ingest.py
│       └── tests/
│           └── test_ingest.py
├── efficiency/               # Token and context discipline skills
│   ├── token-saver/              # Token discipline skill
│   │   ├── SKILL.md              # Skill definition
│   │   ├── README.md             # Install, usage, helper commands, state location
│   │   ├── scripts/              # Helper scripts
│   │   │   └── tokensaver.py     # search, count, fields, dates, diff, accept, current
│   │   └── tests/                # Unit tests
│   │       └── test_tokensaver.py # State path resolution and helper tests
│   └── skill-audit/              # Read-only skill and harness config audit with one HTML report
│       ├── SKILL.md              # Skill definition: targets, checks, report layout
│       ├── README.md             # Install, usage, checks, output
│       ├── assets/
│       │   └── report-template.html   # Fixed HTML report layout
│       └── scripts/              # Report builder and SkillEvaluator wrapper scripts
│           ├── build-report.py                        # Fills the report template from JSON
│           ├── installed-targets.py                   # Targets for --installed from the agentic-library catalog
│           ├── lib.sh                                 # Shared helpers the tier-* scripts source
│           ├── local-checks.py                        # Context cost and broken references, no key
│           ├── tier-1-harness-check.sh                # Tier 1 harness check (Claude Code)
│           ├── tier-1-validation-check.sh             # Tier 1 static validation, no LLM
│           ├── tier-2-context-optimization-check.sh   # Tier 2 redundancy check inside each skill (OpenRouter)
│           └── tier-2-similarity-check.sh             # Tier 2 similarity check over all skills (OpenRouter)
├── testing/                  # Testing and verification skills
│   ├── testing-runbook-creator/  # Repo-local testing runbook skill
│   │   ├── SKILL.md              # Skill definition
│   │   └── README.md             # Install, runbook location, entry fields, rules
│   ├── page-testing-memory/      # General web page QA process; page facts stay in repo runbooks
│   │   ├── SKILL.md              # Skill definition
│   │   └── README.md             # Install, usage, knowledge split
│   └── browser-qa/               # Chrome DevTools MCP browser QA with evidence rule
│       ├── SKILL.md              # Skill definition
│       └── README.md             # Install and coverage
├── bugfix/                   # Bug skills and their shared files
│   ├── bug-fix/                  # Implement a triaged fix without committing
│   │   ├── SKILL.md              # Skill definition
│   │   ├── README.md             # Install, usage, stops, helpers
│   │   ├── references/           # Copied from _shared by sync.py
│   │   │   ├── rules.md
│   │   │   ├── profile-format.md
│   │   │   ├── profile-example.md
│   │   │   ├── report-contract.md
│   │   │   └── document-questions.md
│   │   └── scripts/
│   │       └── edits.py          # Keeps copies and undoes a stopped run
│   ├── bug-resolution/           # Reconstruct how a bug was fixed and write two reports
│   │   ├── SKILL.md              # Skill definition
│   │   ├── README.md             # Install, usage, helpers
│   │   └── references/           # Copied by sync.py
│   │       ├── rules.md
│   │       ├── profile-format.md
│   │       ├── profile-example.md
│   │       ├── report-contract.md
│   │       ├── document-questions.md
│   │       ├── resolution-dev-template.md
│   │       ├── resolution-qa-template.md
│   │       └── bug-resolution.md # From jira-comment's templates/
│   ├── bug-triage/               # Analyse one Jira bug and write two reports
│   │   ├── SKILL.md              # Skill definition
│   │   ├── README.md             # Install, usage, helpers
│   │   └── references/           # Copied from _shared by sync.py
│   │       ├── rules.md
│   │       ├── profile-format.md
│   │       ├── profile-example.md
│   │       ├── report-contract.md
│   │       ├── document-questions.md
│   │       ├── bug-report-template.md
│   │       └── qa-request-template.md
│   ├── _shared/                  # The one editable copy
│   │   ├── rules.md                  # Write limits, Jira, untrusted input, evidence labels
│   │   ├── profile-format.md         # .bugfix/profile.md fields and missing-value rules
│   │   ├── profile-example.md        # Made-up profile
│   │   ├── report-contract.md        # Report names, sections and status values
│   │   ├── document-questions.md     # When to trust curated docs and docs graphs
│   │   └── templates/
│   │       ├── bug-report-template.md
│   │       ├── qa-request-template.md
│   │       ├── resolution-dev-template.md
│   │       └── resolution-qa-template.md
│   ├── sync.py                   # Copies _shared into each skill's references/
│   └── tests/
│       ├── test_sync.py
│       ├── test_edits.py
│       ├── make_fix_demo.py      # Builds two made-up repos for trying bug-fix
│       ├── make_resolution_demo.py # Builds a made-up repo for trying bug-resolution
│       └── fixtures/
│           └── triage-demo/      # Made-up project and ticket for trying bug-triage
├── jira/                     # Jira Cloud skills (Playwright, saved browser login)
│   ├── jira-archive/             # Archive an issue to a local folder
│   │   ├── SKILL.md              # Skill definition
│   │   ├── README.md             # Install, usage, output layout
│   │   └── scripts/              # Helper scripts
│   │       └── archive.mjs
│   └── jira-comment/             # Post one confirmed comment to an issue
│       ├── SKILL.md              # Skill definition
│       ├── README.md             # Install, usage, failure handling
│       ├── templates/            # Comment templates
│       │   └── bug-resolution.md
│       └── scripts/              # Helper scripts
│           └── comment.mjs
├── delegation/               # Agent delegation skills
│   ├── goal-prompt-generator/    # Goal prompt generation skill
│   │   ├── SKILL.md              # Skill definition
│   │   ├── README.md             # Install and usage
│   │   └── references/           # Reference materials
│   │       └── goal-prompt-template.md
│   └── visible-delegation/       # Visible agent delegation skill
│       ├── SKILL.md              # Skill definition
│       ├── README.md             # Install, requirements, usage
│       ├── references/           # Reference materials
│       │   ├── delegate-addendum.md
│       │   └── supervision.md
│       └── scripts/              # Helper scripts
│           ├── lib.sh
│           ├── launch.sh
│           ├── status.sh
│           ├── say.sh
│           └── cleanup.sh
└── workflows/                # End-to-end workflow orchestrator skills
    ├── README.md                 # 6-plugin map, agent-agnostic design principles, and known gaps
    ├── bug-fixing/               # Jira bug-fixing workflow orchestrator
    │   ├── SKILL.md              # Skill definition: active and resolved tracks, human gates, smart resume
    │   └── README.md             # Install, usage, and guardrails
    ├── context-management/       # Context and knowledge-graph workflow orchestrator
    │   ├── SKILL.md              # Skill definition: 3 tracks, smart resume, guardrails, fallbacks
    │   └── README.md             # Install, usage, and track guide
    └── dev-lifecycle/            # Software development lifecycle workflow orchestrator
        ├── SKILL.md              # Skill definition: 7-phase SDLC, plan/review checkpoints, fallbacks
        └── README.md             # Install, usage, and phase overview
```

---

## Orca issue board

When Orca creates a worktree for a GitHub issue, `orca.yaml` runs `scripts/orca-issue-in-progress.py`. The script moves that issue to **In progress** on every GitHub project board it is on.

- It moves only issues in Backlog, Ready, Todo or no status. Issues further along stay where they are.
- It needs Python 3, and the GitHub CLI (`gh`) signed in with a token that has the `project` scope.
- A failure is printed in the setup terminal and does not stop the worktree.
- To preview a move without changing anything, run:
  ```bash
  python3 scripts/orca-issue-in-progress.py --issue <number> --dry-run
  ```

---

## Bug skill shared files

The `bugfix/` folder holds [`bug-triage`](#bug-triage), [`bug-fix`](#bug-fix), [`bug-resolution`](#bug-resolution) and the files they share.

- The skills read project details, such as folders and test commands, from a project profile: the file `.bugfix/profile.md` in the project you are working on. See [`bugfix/_shared/profile-format.md`](bugfix/_shared/profile-format.md) and the [made-up example](bugfix/_shared/profile-example.md).
- Edit shared files only in `bugfix/_shared/`, and the Jira comment template only in `jira/jira-comment/templates/`. Then copy them into the skills and run the test:
  ```bash
  python3 bugfix/sync.py
  python3 -m unittest discover -s bugfix/tests
  ```
  The copy script skips any skill folder that has no `SKILL.md` file.
- To try `bug-triage` by hand, copy `bugfix/tests/fixtures/triage-demo/` to a temporary folder, run `git init` there, and ask your agent to triage `DEMO-7`. It should write only two files in `docs/bug-reports/`.
- To try `bug-resolution` by hand, run `python3 bugfix/tests/make_resolution_demo.py <new folder>` and ask your agent how `DEMO-7` and `DEMO-8` were fixed. It should write only two files per ticket in `docs/bug-reports/`.
- To try `bug-fix` by hand, run `python3 bugfix/tests/make_fix_demo.py <new folder>`, open `<new folder>/demo-shop` and ask your agent to fix `DEMO-7`. It should fix part A, leave part B waiting on its question and commit nothing. Add `--frozen-email` to see it stop and leave no changes.

---

## Available Skills

Each skill's `SKILL.md` description and `## Triggers` section define when it activates and when it should be skipped.

| Skill | Version | Description | Key Files |
|-------|---------|-------------|-----------|
| commit-changes | 2.0.5 | Commits all changes, or only staged ones, using conventional commit format, optionally split into several commits | `SKILL.md`, `README.md` |
| generate-readme | 1.1.4 | Generates or updates README files at three fidelity levels, verifying commands and diagrams against the repo | `SKILL.md`, `README.md`, `references/basic-level-template.md`, `references/standard-level-template.md`, `references/advance-level-template.md` |
| goal-prompt-generator | 1.0.11 | Turns a plan or task into a self-contained, verifiable goal prompt | `SKILL.md`, `README.md`, `references/goal-prompt-template.md` |
| current-info-search | 1.1.4 | Answers questions about fast-changing facts from live Google Search (Gemini grounding, through OpenRouter or the Gemini API) and Gemini Notebook web research, with dated, primary-source citations | `SKILL.md`, `README.md`, `config.env`, `scripts/search.py` |
| media-transcription | 1.1.6 | Transcribes audio/video into a Markdown transcript, word timestamps, speakers, chapters, and captions through OpenRouter (ElevenLabs Scribe v2) or the Gemini API | `SKILL.md`, `README.md`, `config.env`, `references/api.md`, `references/format.md`, `scripts/transcribe.py` |
| image-gateway | 1.1.5 | Generates or edits images with Nano Banana Pro through OpenRouter or Google's Gemini API using saved defaults | `SKILL.md`, `README.md`, `config.env`, `references/api.md`, `scripts/generate.sh` |
| skill-blog-post | 1.2.0 | Writes one plain-English blog post for one skill from a fixed template, saved as `blog/<skill-name>.md`, with approval of the draft (or unattended in AFK mode), and can link it from the skill's README in a pull request | `SKILL.md`, `README.md`, `references/template/post.md` |
| skill-intro-video | 1.4.0 | Makes a narrated 1080p introduction video for one skill with Playwright, local Kokoro ONNX voice, and HTML/CSS scenes, with script and video approval (or unattended in AFK mode), and can commit locally, open a pull request, squash-merge, and clean up safely in worktrees | `SKILL.md`, `README.md`, `references/template/`, `scripts/video.sh`, `scripts/build_audio.py`, `scripts/render_video.py`, `tests/test_video.py` |
| heavy-file-ingestion | 1.2.10 | Converts PDFs, Office files, and large CSV/text into chunked Markdown plus an INDEX.md before analysis | `SKILL.md`, `README.md`, `scripts/ingest.py`, `tests/test_ingest.py` |
| html-artifacts | 1.1.8 | Renders dense or visual output as one offline HTML file in a house style, verified by headless screenshots | `SKILL.md`, `README.md`, `references/template.html`, `scripts/verify.sh` |
| code-graph | 1.0.9 | Answers code questions with codegraph (never installs it; `codegraph init` only after approval) and checks a code change against the ADRs and design docs that constrain it, reading the docs graph read-only | `SKILL.md`, `README.md`, `scripts/check_env.sh`, `scripts/diff_links.sh` |
| docs-curator | 2.1.5 | Curates a read-only document folder into a deduplicated Markdown staging tree (curation only, no graph building), with an `update` command for added or modified files: removes duplicates and superseded revisions, flags contradictions and conflicting names, checks business requirements against ADRs, and routes classification and cluster review to different models by difficulty; writes an offline HTML dashboard of each run | `SKILL.md`, `README.md`, `docs/How docs-curator works.md`, `requirements.txt`, `references/verdict-schema.md`, `scripts/curate.py`, `scripts/dashboard.py`, `scripts/dashboard_template.html`, `scripts/check_env.sh`, `docker/Dockerfile`, `tests/test_scope.py`, `tests/test_exports_and_queue.py`, `tests/test_dashboard.py` |
| knowledge-graph | 1.7.15 | Repeatable docs-graph and code-graph pipeline around docs-curator, Graphify and codegraph: one `kg` script with a branch and clean-tree gate, PHI hard stop, snapshots and restore, verdict and community-label carry-forward, a stop for docs-curator's classifier labels and deep re-reviews before `apply`, node-loss check and token-cost estimate, plus goal-scoped curation of an external repo (`kg needs`, `kg external`), and an optional on-request docs graph (`graph.refresh: on_request`) | `SKILL.md`, `README.md`, `docs/workflows.md`, `references/graphify-run.md`, `references/docs-graph-value.md`, `references/external-repos.md`, `scripts/kg.py`, `tests/test_kg.py` |
| kg-benchmark | 1.1.7 | Measures whether a docs graph, code graph, curated text or an agent-instructions change helps an agent answer repository questions: isolated headless runs per setup, blind grading against written keys, an independent audit of flagged false claims, paired bootstrap intervals and a report | `SKILL.md`, `README.md`, `references/arms.md`, `references/questions.md`, `references/audit-prompt.md`, `references/lessons.md`, `scripts/bench.py`, `tests/test_bench.py` |
| mermaid-to-image | 1.2.8 | Renders Mermaid diagrams to validated SVG, PNG, or PDF files, with an optional modern Archify-style look (rounded frame, background canvases), using mermaid-cli | `SKILL.md`, `README.md`, `references/troubleshooting.md`, `scripts/render.sh`, `styles/modern-{dark,light}.json`, `styles/canvases.json` |
| markdown-pdf | 1.0.9 | Converts Markdown to PDF, HTML, PNG or JPEG with the feature set of the VS Code extension Markdown PDF: highlighting, emoji, task lists, containers, includes, KaTeX math, locally drawn Mermaid, front matter, custom CSS, page size, margins, header and footer templates, clip and quality, raw-HTML sanitizing | `SKILL.md`, `README.md`, `package.json`, `package-lock.json`, `scripts/convert.sh`, `scripts/convert.mjs`, `styles/default.css`, `tests/convert.test.mjs` |
| token-saver | 1.1.3 | Keeps the rest of a job cheap: local code before a model, bounded passage search, one accepted result to revise from, minimal tools, answers sized to the request | `SKILL.md`, `README.md`, `scripts/tokensaver.py`, `tests/test_tokensaver.py` |
| skill-audit | 1.4.7 | Read-only audit of one, several, all or agentic-library-installed skills plus harness config (settings, hooks, MCP servers, permissions, CLAUDE.md): loading per harness, validation, broken references, duplicates, repeated content, context cost, ranked fixes, all in one HTML report | `SKILL.md`, `README.md`, `assets/report-template.html`, `scripts/build-report.py`, `scripts/installed-targets.py`, `scripts/lib.sh`, `scripts/local-checks.py`, `scripts/tier-1-harness-check.sh`, `scripts/tier-1-validation-check.sh`, `scripts/tier-2-context-optimization-check.sh`, `scripts/tier-2-similarity-check.sh` |
| testing-runbook-creator | 1.1.3 | Keeps a repo-local testing runbook (`docs/testing-runbook.md` by default): read before any testing, record discoveries as you go, fix the entry when reality differs; entries hold steps, safe vs destructive actions, seed, cleanup and exact verification commands | `SKILL.md`, `README.md` |
| page-testing-memory | 1.1.4 | Teaches the general web page QA process (states, forms, auth boundaries, breakpoints, screenshot evidence) and keeps every page-specific fact in the repo's testing runbook, partnering with testing-runbook-creator | `SKILL.md`, `README.md` |
| browser-qa | 1.0.3 | Drives a real browser via Chrome DevTools MCP: breakpoint screenshots, Core Web Vitals traces against thresholds, console and network checks during a walkthrough; every finding needs evidence; fixed report format; findings feed the repo runbook | `SKILL.md`, `README.md` |
| plain-english-docs | 1.0.6 | Writes human-facing documentation in plain English: one documentation mode per section, terms defined where they first appear, steps as commands, failure coverage, a growing agent-English ban list, and a self-check with a script for em dashes and ban-list hits | `SKILL.md`, `README.md`, `banned-words.md`, `scripts/check.py` |
| visible-delegation | 2.0.5 | Delegates work to another agent session as a supervised Orca worker in a watchable terminal tab, then verifies it | `SKILL.md`, `README.md`, `references/delegate-addendum.md`, `references/supervision.md`, `scripts/lib.sh`, `scripts/launch.sh`, `scripts/status.sh`, `scripts/say.sh`, `scripts/cleanup.sh` |
| jira-archive | 1.0.3 | Archives Jira Cloud issues to local folders (fields, comments, history, raw JSON, validation report, attachments) through Playwright and a saved browser login, with no API token; read-only | `SKILL.md`, `README.md`, `scripts/archive.mjs` |
| jira-comment | 1.0.4 | Posts one comment to a Jira Cloud issue through the jira-archive browser login: verifies the issue, confirms the exact text, posts, then reads it back and compares | `SKILL.md`, `README.md`, `templates/bug-resolution.md`, `scripts/comment.mjs` |
| bug-triage | 1.0.2 | Analyses one archived Jira bug without changing code and writes a DEV bug report and a plain-language QA request, with a draft Jira comment in the reply | `SKILL.md`, `README.md`, `references/rules.md`, `references/profile-format.md`, `references/profile-example.md`, `references/report-contract.md`, `references/document-questions.md`, `references/bug-report-template.md`, `references/qa-request-template.md` |
| bug-fix | 1.0.1 | Implements the fix a triage report proposes, shows a regression test failing then passing, updates both reports and writes a commit hand-off script; never commits, and a stopped run undoes its own changes | `SKILL.md`, `README.md`, `scripts/edits.py`, `references/rules.md`, `references/profile-format.md`, `references/profile-example.md`, `references/report-contract.md`, `references/document-questions.md` |
| bug-resolution | 1.0.1 | Reconstructs how one or more Jira bugs were fixed from the ticket and git history without changing code, labels every claim, and writes a DEV resolution report and a QA resolution request per ticket, with a draft Jira comment in the reply | `SKILL.md`, `README.md`, `references/rules.md`, `references/profile-format.md`, `references/profile-example.md`, `references/report-contract.md`, `references/document-questions.md`, `references/resolution-dev-template.md`, `references/resolution-qa-template.md`, `references/bug-resolution.md` |
| bug-fixing | 1.0.0 | End-to-end orchestrator for the Jira bug-fixing pipeline: sequences `jira-archive`, `bug-triage`, `bug-fix`, `bug-resolution`, and optional `commit-changes` and `jira-comment` with mandatory human approval gates and smart resume | `SKILL.md`, `README.md` |
| context-management | 1.0.0 | Routes context-management work across three tracks (repo knowledge indexing, in-session token discipline and heavy file ingestion, and read-only harness/skill audits) with smart resume and graceful fallbacks | `SKILL.md`, `README.md` |
| dev-lifecycle | 1.0.0 | Guides a feature or multi-file development task through a 7-phase SDLC (research, plan checkpoint, implement with opt-in delegation, verify/QA, self-review, conditional docs, and user-triggered commit) with smart resume and graceful fallbacks | `SKILL.md`, `README.md` |

---

### Skill Details

#### commit-changes

---

Commits all changes using a specific commit message template. Options limit the commit to staged content or split the work into several commits.

**Key Components:**
- `SKILL.md`: Skill definition with the options, commit message rules, commit types, examples and workflow
- `README.md`: Plain-English guide and install steps

**Requirements:** git 2.23 or later

**Features:**
- Enforces Conventional Commits format
- Validates subject line rules (uppercase, imperative mood, no period)
- Asks before overriding a partial stage, or committing likely secrets or large files
- Never pushes, amends or uses `--no-verify`
- Has a [blog post](blog/commit-changes.md) that explains it in plain English
- After a merge, removes nothing and deletes no branch, because it leaves no files, stashes or branches behind

**Usage:**
- `/commit-changes`: one commit with all changes
- `/commit-changes --staged`: only staged changes
- `/commit-changes --split`: several commits, after you approve the plan
- `/commit-changes --staged --split`: several commits from staged content only

#### generate-readme

---

Generates professional README documentation with three fidelity levels. All diagrams use Mermaid chart format.

**Key Components:**
- `SKILL.md`: Skill definition: workflow, verification and diagram rules
- `references/basic-level-template.md`: BASIC level template
- `references/standard-level-template.md`: STANDARD level template
- `references/advance-level-template.md`: ADVANCE level template

**Fidelity Levels:**
- **BASIC**: Project name, tech stack, getting started, usage
- **STANDARD**: BASIC + structure, modules, contributing, license
- **ADVANCE**: STANDARD + architecture diagrams, configuration, API reference, testing, deployment

**Features:**
- Infers the fidelity level from the request and asks only when unclear
- Keeps accurate human-written content when updating an existing README
- Respects `.gitignore` through git's own file listing
- Backs up the old README (`README.n.md`) only when git cannot recover it
- Verifies commands, paths and Mermaid blocks before writing; unverified items are dropped or marked `TODO: verify`
- Draws only diagrams the codebase supports (ADVANCE level)
- Has a [blog post](blog/generate-readme.md) that explains it in plain English
- After the merge, removes scratch files such as diagram previews and keeps `README.md`

#### goal-prompt-generator

---

Turns an implementation plan or task description into a bounded, self-contained goal prompt that a fresh agent session can execute autonomously. The user can then check the result pass/fail without re-deriving the plan.

**Key Components:**
- `SKILL.md`: Skill definition with drafting instructions, quality checks, and worked examples
- `references/goal-prompt-template.md`: Required goal prompt structure

**Features:**
- Required sections: objective, background, definition of done, repo constraints, verification gates, stop conditions, completion report
- Grounds paths, commands, and baseline test state in the actual repository
- Requires every definition-of-done item to be objectively checkable and mapped to a gate
- Self-containment pass removes references to the originating conversation
- Delivers the prompt as a single copyable markdown block without executing the task
- Has a [blog post](blog/goal-prompt-generator.md) that explains it in plain English
- After the merge, removes any scratch copy of the prompt and keeps files the user asked to save

#### current-info-search

---

Looks up fast-changing facts (model releases, pricing, software versions, news, APIs) live instead of answering from training data. A Gemini model with Google Search grounding runs first, through OpenRouter's web plugin by default or the Gemini API directly with `CURRENT_INFO_PROVIDER=gemini`; Gemini Notebook web research runs second for questions that need synthesis across many sources.

**Key Components:**
- `SKILL.md`: Skill definition with trigger conditions, the OpenRouter curl example and Gemini API shape, the `notebooklm` command sequence, and the answering rules
- `config.env`: Saved defaults: provider, and per provider the Gemini model, API key env file, search engine and zero data retention; Gemini Notebook CLI name and timeout
- `scripts/search.py`: `gemini` and `notebook` subcommands (Python standard library only)

**Requirements:**
- `python3`
- An OpenRouter API key as `OPENROUTER_API_KEY`, exported or in `~/.config/openrouter/.env` (shared with image-gateway and media-transcription)
- Only for the `gemini` provider: `GEMINI_API_KEY`, exported or in `~/.config/gemini/.env`
- For the `notebook` subcommand: the `notebooklm` CLI (notebooklm-py), signed in with `notebooklm login`

**Features:**
- Defaults to `google/gemini-3.8-flash` with OpenRouter's `native` engine (Google Search grounding, about $0.014 per search run); `exa` is a cheaper non-Google engine; `--model` overrides the model per call
- Sends `data_collection: deny` and zero data retention on every OpenRouter request, and prints the number of searches and the actual cost
- Resolves Google's grounding redirect links to the real source URLs
- Gemini Notebook runs use a throwaway notebook that is deleted afterward, so existing notebooks are never touched
- Answers must cite dates and primary sources, and search results win over training data
- Has a [blog post](blog/current-info-search.md) that explains it in plain English
- After the merge, removes scratch files and any throwaway notebook it created, never the user's own

#### heavy-file-ingestion

Converts PDFs, Office documents, and large CSV/text files into chunked Markdown plus an `INDEX.md` before any analysis, so the original file is never read directly.

**Key Components:**
- `SKILL.md`: Skill definition with trigger conditions, the ingest command, and the rules for reading the artifacts
- `scripts/ingest.py`: Converts the source and writes the chunked artifacts and `INDEX.md`
- `tests/test_ingest.py`: Checks that ingest never deletes or overwrites other files, and that TSV columns are split on tabs

**Requirements:**
- `uv` and `python3`
- `markitdown` (required) for Office files and as the PDF fallback when poppler is missing, installed with lxml below 6.2 (`--with 'lxml<6.2'`), because lxml 6.2.0 breaks `.docx` conversion
- Recommended: poppler (`pdftotext`, `pdfinfo`, `pdfimages`, `pdftoppm`) for PDFs
- Optional: `libreoffice` for legacy formats; `tesseract` for scanned pages (run by hand, not by the script)

**Features:**
- Splits PDFs, decks, spreadsheets, and text into chunks of about 25k characters or less
- Splits CSV and TSV into chunks of 2,000 rows with a repeated header, plus `profile.md`; TSV is read as tab-separated and its chunks are written as CSV
- Writes output to `_ingested/<source-stem>/` next to the source, or `~/.cache/heavy-file-ingestion/<hash>/` if that folder is not writable
- Skips re-ingesting a source whose SHA-256 is unchanged
- `--out DIR` may point at a folder with other files: re-ingest removes only the previous run's files, and a name clash stops with an error before any change
- `--check` reports which external tools are installed and what each missing one costs; a missing poppler also prints a stderr warning during PDF ingest
- After the merge, removes scratch page images and keeps `_ingested/` for reuse
- Has a [blog post](blog/heavy-file-ingestion.md) that explains it in plain English

#### media-transcription

---

Turns a local audio or video file into a transcription package with one command. By default it goes through [OpenRouter](https://openrouter.ai/docs/guides/overview/multimodal/stt), with ElevenLabs Scribe v2 (`elevenlabs/scribe-v2`) for speech and `google/gemini-3.8-flash` for chapters. Setting `MEDIA_TRANSCRIPTION_PROVIDER=gemini` calls Google's [Gemini 3.5 Transcribe](https://ai.google.dev/gemini-api/docs/transcribe) directly instead. For `talk.mp4`, the package goes in `talk.transcript/` next to the media. The package format is versioned (schema 1.1), so editing and research skills can read it without guessing.

**Key Components:**
- `SKILL.md`: Skill definition with trigger conditions, workflow, limits, and rules for skills that consume the package
- `config.env`: Saved defaults per provider: speech and chapter models, API key env file, part length, upload format, zero data retention, and Gemini prices
- `references/format.md`: Package contract, covering every file's schema, the invariants consumers can rely on, and versioning rules
- `references/api.md`: OpenRouter transcription and chapter requests, live response shapes, limits, model support, prices and test results; the Gemini Files API and Interactions API path; raw curl examples for both
- `scripts/transcribe.py`: Extracts audio with ffmpeg, sends it to the chosen provider, transcribes it, writes chapters, and builds the package (Python standard library only)

**Output Package:**
- `<stem>.transcript.md`: Readable transcript with a chapter list and timestamped speaker turns
- `<stem>.words.json`: Every word with start/end seconds, speaker, turn, and confidence; sound tags such as `[laughs]` marked as events
- `<stem>.speakers.json`: Speakers (`S1`, `S2`, …) and their turns
- `<stem>.chapters.json`: Semantic chapters with title, summary, keywords, and time range
- `<stem>.srt` / `<stem>.vtt`: Captions with speaker names
- `manifest.json` and `_raw/`: Source hash, provider, models, detected language, cost, and the untouched API responses

**Requirements:**
- `python3`, `ffmpeg`, `ffprobe`
- An OpenRouter API key as `OPENROUTER_API_KEY=` in `~/.config/openrouter/.env`
- Only for the `gemini` provider: `GEMINI_API_KEY=` in `~/.config/gemini/.env` (shared with image-gateway)

**Features:**
- Converts any video or audio input to mono 16 kHz audio, sent as Opus 32 kbps (OpenRouter) or FLAC (Gemini)
- Splits long media near silences: about 10-minute parts on OpenRouter (60 s provider timeout, 25 MB body limit), about 25-minute parts on Gemini (30-minute limit)
- Speaker diarization and word-level timestamps, with filler words kept, and chapters from Gemini Flash as structured JSON
- Sends `data_collection: deny` and zero data retention on every OpenRouter request; falls back to unlabeled speakers, with a warning, when a model can't diarize
- Records OpenRouter's reported cost (about $0.004 per minute with Scribe v2); estimates it from token prices on the Gemini path
- `--rerender --speakers 'S1=Name,…'` renames speakers in every file without another API call
- Skips files it has already transcribed (matched by file hash and schema major version); `--rerender` reads packages from both providers
- Walks through a recorded interview in [Turn a recording into a transcript and captions](blog/media-transcription.md)
- After the merge, removes temporary extracted audio and keeps the transcript package

#### image-gateway

---

Generates or edits images with one command, using saved defaults so routine requests need no setup. By default it goes through OpenRouter (`/chat/completions` with image output); `IMAGE_GATEWAY_PROVIDER=gemini` calls Google's Gemini API (Interactions API) directly. Other skills that need an image call this skill instead of writing their own image API code.

**Key Components:**
- `SKILL.md`: Skill definition with trigger conditions, workflow, cost notes, and troubleshooting
- `config.env`: Saved preferences: provider (`openrouter`), output directory (`~/Pictures/ai-generated`), and per provider the default model (`google/gemini-3-pro-image`, Nano Banana Pro), fallback model (`google/gemini-nano-banana-2.1`), the env file that holds the API key, and zero data retention
- `references/api.md`: OpenRouter and Gemini image request and response shapes, model IDs and prices, error meanings, test results, and raw curl examples
- `scripts/generate.sh`: Builds the request, calls the API, saves the image(s), and prints a JSON summary with file paths and estimated cost

**Requirements:**
- `curl`, `jq`, `base64`; ImageMagick or `ffmpeg` for JPEG output on OpenRouter (it always returns PNG)
- An OpenRouter API key with credits, stored as `OPENROUTER_API_KEY=...` in `~/.config/openrouter/.env` (chmod 600). The image models have no free tier.
- Only for the `gemini` provider: a Gemini API key from a billing-enabled Google project, as `GEMINI_API_KEY=...` in `~/.config/gemini/.env`

**Features:**
- Text-to-image and image editing with up to 14 reference images (local files or URLs)
- Aspect ratio, 1K/2K/4K resolution, PNG/JPEG output (converted locally on OpenRouter), and multiple images per run
- Sends `data_collection: deny` and zero data retention on every OpenRouter request
- Reads the key from the env file without sourcing it and keeps it out of the process list; sends it only to the active API host, so an image URL on another host is downloaded without it
- Retries 429/5xx errors with backoff, then falls back once to the cheaper model
- Reports OpenRouter's actual cost (about $0.14 per 1K/2K Pro image; estimated from tokens on the Gemini path) and logs every run to `.image-gateway-log.jsonl`
- `--dry-run` prints the request body without calling the API
- After the merge, removes scratch previews and keeps the generated images and `config.env`
- Has a [blog post](blog/image-gateway.md) that explains it in plain English

**Usage:**
```bash
media/image-gateway/scripts/generate.sh -a 16:9 -o ./assets/hero.png "misty pine forest at sunrise, cinematic"
media/image-gateway/scripts/generate.sh -i ./photo.jpg "remove the person on the left, keep everything else unchanged"
```

#### skill-blog-post

---

Writes one explanatory blog post for one agent skill, for readers who are not technical. The post is Markdown saved in this repo as `blog/<skill-name>.md`; nothing is published outside the repo. It reads the skill and its scripts, asks one round of questions, and waits for approval of the draft. AFK ("away from keyboard") mode, used only when asked for, skips the approval and never commits.

**Key Components:**
- `SKILL.md`: Trigger conditions, workflow, approval gate, result block and rules
- `references/template/post.md`: The fixed post template (front matter, headings in order, writer notes)

**Requirements:**
- `git`; `gh` only to read an issue or open a pull request
- The `plain-english-docs` skill, if available (otherwise the rules in `SKILL.md` apply)

**Features:**
- Same headings in the same order for every post, with the skill's name in bold in the body text
- Ends with GitHub links to the skills repo and the skill's folder, built from the `origin` remote
- Every fact taken from the skill's own files; examples labeled when made up
- Never overwrites an existing post without asking (AFK writes `<skill-name>-v2.md`)
- One post per skill; a list of skills is handled one after another
- Optionally links the post from the skill's README and opens a pull request; merges only when asked
- After the merge, removes the worktree and the merged branch here and on GitHub, and updates local `main`; keeps the post
- Has a [blog post](blog/skill-blog-post.md) that explains it in plain English

**Usage:**
```text
Write a blog post for the token-saver skill.
```

#### skill-intro-video

---

Makes a narrated introduction video of about 2 minutes for one agent skill, in any skills repo. It reads the skill and its scripts, asks one round of questions, and waits for approval of the script and of the finished video. AFK ("away from keyboard") mode, used only when asked for, runs to a finished MP4 without waiting.

**Key Components:**
- `SKILL.md`: Trigger conditions, workflow, approval gates and rules
- `references/template/`: Narration outline (`script.md`), starter HTML/CSS scenes (`scenes.html`), shared dark glassmorphic/neon styles (`theme.css`), and transparent borderless closing logo (`logo.png`)
- `scripts/video.sh`: Creates the video folder, estimates length, bootstraps the shared runtime cache, renders, makes a frame contact sheet, a copy under 10 MB, and the optional logo badge (with `flock /tmp/explainroo.lock`)
- `scripts/build_audio.py`: Local Kokoro ONNX voice (`af_heart`), procedural ambient music bed, UI transition cues, timeline, and external SRT/VTT captions
- `scripts/render_video.py`: Deterministic 1080p 30fps Playwright CDP renderer and labeled contact sheet generator
- `tests/test_video.py`: Tests for the script

**Requirements:**
- Python 3.12+ (or `uv`), `ffmpeg`, `ffprobe`, `flock`, ImageMagick, and Chrome or Chromium (no API key; auto-installs a shared runtime cache under `~/.cache/skill-intro-video/`)
- `gh`, only to read issues, open or merge pull requests, and verify merge and issue closure

**Features:**
- Never reuses a video folder or overwrites a render
- Off by default: an optional round logo badge (cyan ring, lower right, scales with the video) via `video.sh logo <folder> <image>` or `video.sh default-logo <folder>`; writes `video-logo.mp4` and `intro-github-logo.mp4`, keeps the audio unchanged and warns when the corner is busy
- Opt-in AFK mode: assumes recommended answers, never publishes, and saves `afk-report.md` beside the video
- Made-up, labeled example data; asks before an example would cost money, send data or change other files
- Optionally adds or replaces the "Intro video" section, validates, and commits locally on a feature branch; pushes, opens a pull request (via `--body-file` heredoc), and squash-merges (`gh pr merge --squash`, without `--delete-branch`) only when asked
- Worktree-safe post-merge cleanup: verifies merge and linked issue closure, deletes the merged remote branch and only the worktree/local branch/temp files created by the run (leaving user- and Orca-managed worktrees and local branches intact), updates the local default branch when safe, keeps the video folder, and shows a cleanup summary
- Has a [blog post](blog/skill-intro-video.md) that explains it in plain English

**Usage:**
```bash
media/skill-intro-video/scripts/video.sh new token-saver github.com/bkbatchelor/skills
```

#### mermaid-to-image

---

Converts Mermaid diagrams to SVG, PNG, or PDF, optionally in a modern Archify-inspired style, with [mermaid-cli](https://github.com/mermaid-js/mermaid-cli). Takes standalone `.mmd` files, every ```` ```mermaid ```` block in a Markdown file, or diagram text on stdin, and checks that each output is valid before reporting it.

**Key Components:**
- `SKILL.md`: Skill definition with the source, output, render, verify, and fix workflow
- `README.md`: Install, requirements, and usage examples
- `references/troubleshooting.md`: Common Mermaid syntax pitfalls, rendering problems, Chrome/environment fixes, and a Docker fallback
- `scripts/render.sh`: Wraps `mmdc` (pinned version via `npx`), reuses a system Chromium, applies sandbox flags when needed, and validates the SVG and PNG output
- `styles/modern-dark.json`, `styles/modern-light.json`: Mermaid config (`themeVariables` plus `themeCSS`) behind `--style modern`
- `styles/canvases.json`: Background canvases (page colour plus root-element CSS) behind `--canvas`, which `render.sh` injects into the SVG

**Requirements:**
- `node` / `npx`: Runs mermaid-cli
- Chrome or Chromium: Used by mermaid-cli to draw diagrams (downloaded by puppeteer if none is installed). A system Chrome is also needed for PNG and PDF output with `--canvas` patterns

**Features:**
- `--portable` mode draws labels as SVG `<text>` instead of HTML `<foreignObject>`, so they show up in Inkscape, Office, ImageMagick, rsvg, and PDF tools
- `--style modern` applies an Archify-inspired look before rendering: rounded, tinted nodes, dashed rounded groups, slate edges, a JetBrains Mono font stack with system fallbacks (not embedded), and a rounded frame enclosing the whole diagram, with the background clipped to it. `--style-mode dark|light` (default dark) picks the variant and sets the page colour unless `-b` is given; a `-c` config overrides the style
- `--canvas blank|dots|grid|blueprint` (implies `--style modern`, default `blank`) picks the background, each in dark and light: flat, a 20px dot grid, a 40px grid, or a 32px blueprint grid. With a style, PNGs and PDFs are made from the finished SVG with the system Chrome, so `--size` and extra `mmdc` args don't apply to them; non-browser viewers ignore the patterns
- Theme, background, and Mermaid config options, with any other `mmdc` flag passed through
- `--png` writes a PNG beside each SVG (`<stem>-N.png` for Markdown blocks), with `--scale N` (default 2) and `--size N`; PNGs are transparent unless `-b` is given
- PDF output by naming a `.pdf` path, plus a preview step for checking the result visually
- Has a [blog post](blog/mermaid-to-image.md) that explains it in plain English
- Never rewrites the source Markdown in place
- After the merge, removes preview renders and temporary `.mmd` files and keeps the image files

#### markdown-pdf

---

Converts Markdown files to PDF, HTML, PNG or JPEG, reproducing the features of the VS Code extension [Markdown PDF](https://github.com/yzane/vscode-markdown-pdf) as a command line tool with the extension's setting names and defaults.

**Key Components:**
- `SKILL.md`: Skill definition with triggers, the run and verify workflow, the settings table, supported syntax and the security rules
- `README.md`: Install, requirements, usage examples and what is left out
- `scripts/convert.sh`: Checks for Node 20 or newer, runs `npm ci` once into the skill folder, then runs `convert.mjs`
- `scripts/convert.mjs`: markdown-it pipeline, settings loading (`--set`, `.markdown-pdf.json`), sanitizing, Chrome detection and puppeteer-core output
- `styles/default.css`: Default page and container styles
- `package.json`, `package-lock.json`: Pinned dependencies (markdown-it, highlight.js, KaTeX, mermaid, puppeteer-core, sanitize-html and others); an `overrides` entry makes the KaTeX plugin share the top-level KaTeX
- `tests/`: `node --test` suite and sample Markdown

**Requirements:**
- Node.js 20 or newer, and network access on the first run to install packages
- Chrome, Chromium or Edge for PDF, PNG and JPEG (HTML needs none; no browser is downloaded)

**Features:**
- Formats: PDF, HTML with embedded images, PNG, JPEG, several per run, many input files
- Markdown: highlight.js code, emoji, task checkboxes, GitHub-style heading ids, `::: name` containers, `:[label](file.md)` includes, KaTeX math, front matter, `<div class="page"/>` breaks
- Diagrams: Mermaid, drawn locally from a bundled copy (inlined in HTML). PlantUML is deliberately unsupported because it needs a remote server; it stays a code block with a warning
- PDF: paper size, custom width and height, orientation, margins, scale, page ranges, header and footer templates with the extension's placeholders
- PNG and JPEG: clip region, JPEG quality, transparent background
- Raw HTML is sanitized by default (`gfm`, `gfm-allow-style`, `none`)
- Left out: convert on save, VS Code commands, PlantUML, `mermaidServer`, automatic Chromium download
- Has a [blog post](blog/markdown-pdf.md) that explains it in plain English
- After the merge, removes scratch files outside the output folder and keeps the converted files

#### docs-curator

---

Curates a large, read-only folder of documents (`.pptx .pdf .md .xlsx .txt .docx .xml .json .jsonl .jsonc .csv .yaml .yml`) into a deduplicated Markdown staging tree. It does only that: it builds no graph and never writes under the source folder. Use the `graphify` or `knowledge-graph` skill on `staging/` if you want a graph. It removes byte-identical, cross-format, and near duplicates, excludes superseded revisions, and flags contradictions, conflicting filenames, and identifier collisions. Output defaults to `~/curated/<project-name>/`. Code is not staged or mapped here: the [code-graph](#code-graph) skill covers it, and a document's own front matter (for example `applies_to:`) is kept whole under `source_front_matter` for other skills to read.

**Key Components:**
- `SKILL.md`: Skill definition with triggers, the analyze, review, apply workflow, and hard rules
- `README.md`: User-facing guide to invoking the skill, what Claude does at each phase, the output layout (where `.docs-curator/` and `staging/` are written), and how to adjust results
- `docs/How docs-curator works.md`: Technical walkthrough of `curate.py` (analyze, update, decide, apply), with a Mermaid architecture diagram
- `scripts/curate.py`: `analyze` (deterministic inventory, extraction, grouping, clustering, queue), `update` (re-analyze after files were added, modified or removed, report the changes, queue only affected clusters), `apply` (verdicts and overrides to `staging/`, `REPORT.md`, `decisions.jsonl`), and `--scope scope.yaml` on `analyze`/`update` (curate only listed files and write `scope.json`)
- `scripts/dashboard.py` and `scripts/dashboard_template.html`: Render each `apply` run as `.docs-curator/dashboard.html`
- `references/verdict-schema.md`: JSON schema for the per-cluster verdict files the assistant writes between the two phases
- `scripts/check_env.sh`: Exits 0 when provisioned, otherwise names what is missing
- `requirements.txt`: Pinned Python dependencies
- `docker/Dockerfile`: Reference image (Python 3.11, cached embedding model)
- `tests/`: Dev-only synthetic corpus generator with an answer key, `score.py`, fixture verdicts, and a pytest suite, including `test_requirement_adr.py` for the requirement-versus-ADR check and `test_routing.py` for classification and review routing (not needed at runtime)

**Requirements:**
- `uv` and Python 3.11+ (pass `--python 3.12` so uv fetches it); run through `uv run --no-project --python 3.12 --with-requirements requirements.txt python scripts/curate.py ...`
- The `heavy-file-ingestion` skill (required: converts PDF, Word, Excel and PowerPoint files to Markdown during `analyze`) and `pdftotext` (poppler)
- First run downloads the `BAAI/bge-small-en-v1.5` embedding model; `embedding_backend: tfidf` in `config.yaml` avoids it

**Features:**
- Three phases: `analyze`, a per-cluster LLM review that writes verdict files, then `apply`
- Exact, cross-format (for example a deck and its PDF export, caught at a lower similarity when the PDF sits beside its source under the same name), and near-duplicate detection with MinHash and rapidfuzz; near duplicates are flagged and kept unless `near_duplicate_action: exclude`
- Revision chains from filename markers, in-text versions and dates, document properties, and mtime; a file is excluded as superseded only with two agreeing signals or a confident verdict
- Every kept document is staged as Markdown with front matter (`source_path`, `source_format`, `sha256`, `status`, `description`); a deck becomes one `<name>.pptx.md` holding slide text and speaker notes
- `_curated/CONFLICTS.md` for contradictions (quotes are checked against the text) and `_curated/historical/` for superseded files with unique content
- Requirement-versus-ADR check: documents typed by front matter or path globs are paired by id and by similarity; conflicts go to `CONFLICTS.md`, gaps and unlinked items to the report; report only, no winner picked
- Optional classification pre-step (`classify_untyped: true`): untyped documents are queued in batches for a small model (Haiku by default) to label as requirement, ADR or other; labels are keyed by content hash, applied above `classify_min_confidence`, and never override front matter or globs
- Per-cluster review routing: each queue item names a tier and model alias (Sonnet for ordinary clusters; Opus for requirement-vs-ADR checks, unorderable revision chains and large clusters), `work/routing.json` groups them, and a standard-tier verdict that finds a conflict or an unsure supersession is re-queued once at the deep tier. The script only records the aliases; it never calls a model
- A Markdown source's own front matter is kept whole under `source_front_matter` (the curator does not interpret or check it)
- Optional `config.yaml` and `overrides.yaml` in the output folder; a second run on an unchanged corpus processes nothing new
- `--no-extract <glob>` on `analyze`/`update`: matching files (e.g. PHI folders) are hashed but never opened, and excluded in a way no override can undo
- Every staged text file ends with a newline, so line counters read it in full
- `update` handles a corpus that changed after a finished run: it reports added, modified and removed files in `changes.json` and queues only the clusters containing a new or modified file
- `apply` writes an offline `dashboard.html` beside `REPORT.md`: totals, items needing attention, removed files, a file count per reason with a total, and a searchable, sortable table of every file, 50 rows per page; latest run only
- Thresholds are tuned on a synthetic corpus only; spot-check the first real run
- The [blog post](blog/docs-curator.md) shows how the skill cleans up a staff handbook folder while keeping the originals intact
- After the merge, removes scratch notes outside the output folder and keeps the output folder for later `update` runs

**Usage:**
```bash
RUN="uv run --no-project --python 3.12 --with-requirements docs/docs-curator/requirements.txt"
$RUN python docs/docs-curator/scripts/curate.py analyze --source ~/docs --out ~/curated/docs
# review each cluster in ~/curated/docs/.docs-curator/work/queue/, write verdicts, then:
$RUN python docs/docs-curator/scripts/curate.py apply --source ~/docs --out ~/curated/docs
```

#### code-graph

---

Maps source code with [codegraph](https://github.com/colbymchenry/codegraph), a code knowledge graph, and keeps it separate from the document graph that Graphify builds (from documents [docs-curator](#docs-curator) curates). It also checks a code change against the documents that constrain it, such as ADRs, by reading the docs graph read-only. The check is advisory and reports each candidate as consistent, possibly conflicting, or can't tell.

**Key Components:**
- `SKILL.md`: Skill definition with the setup gate, how to answer code questions, the change-check procedure, and hard rules
- `README.md`: Overview, how to link an ADR to code with `applies_to`, and the file list
- `scripts/check_env.sh`: Exits 0 when codegraph is installed and the repo is indexed, 1 when codegraph is missing, 2 when the repo is not indexed
- `scripts/diff_links.sh`: Lists changed files and the Markdown documents that list them under `applies_to` or name them, and reports whether the docs graph is missing, ok, or stale

**Requirements:**
- `codegraph` on the PATH (the skill never installs it)
- For the change check, optionally the `graphify` CLI and a docs graph built by Graphify

**Features:**
- Runs `codegraph init` only after the user approves in that turn; falls back to grep and Read if declined
- Answers from `codegraph explore`, `node`, `context` and `query` before grep or Read, and runs `sync` first when the index is behind
- Change check: exact links from `applies_to` front matter, fuzzy matches from document text, a read-only `graphify query` on the docs graph, and a plain text search of the repo's Markdown when the graph is missing or stale
- Never builds or edits the docs graph; the two graphs are never merged
- Has a [blog post](blog/code-graph.md) that explains it in plain English
- After the merge, removes its scratch files, keeps the graphs, and runs `codegraph sync` before the next code question

**Usage:**
```bash
bash docs/code-graph/scripts/check_env.sh .          # exit 0 ready, 1 codegraph missing, 2 not indexed
bash docs/code-graph/scripts/diff_links.sh --base main .
```

#### knowledge-graph

---

Packages the docs-graph and code-graph process for a repository into one repeatable pipeline. [docs-curator](#docs-curator) curates the documents, Graphify builds the docs graph, and [codegraph](#code-graph) indexes the code. The `kg` script runs every deterministic step and holds the workarounds those tools need. The skill does the steps that need judgment (cluster verdicts, Graphify extraction, naming new communities) and asks before spending tokens.

**Key Components:**
- `SKILL.md`: The run sequence (curate, review, apply, graph prepare, ask, Graphify, finish, code), gating, restore, exit codes, and hard rules
- `references/graphify-run.md`: The agent's steps for a graphify run: big files, node IDs, citations, pruning with the plan's list, `kg graph check`, `kg graph fixups` and community labels. Read before every docs-graph run
- `references/docs-graph-value.md`: The benchmark findings behind the docs-graph rules, for choosing `graph.refresh: always` or `on_request`
- `references/external-repos.md`: The ten steps of goal-scoped curation of an external repo (`kg needs`, `kg external`)
- `README.md`: What kg automates, the `~/curated/<repo>/` layout, and usage
- `docs/workflows.md`: Explains each workflow (setup, refresh run, restore, external repo curation, related repos), who does each step, and where the pipeline stops
- `scripts/kg.py`: Subcommands `init`, `preflight`, `overrides`, `curate`, `review`, `apply`, `graph prepare|check|fixups|labels|finish`, `code`, `status`, `restore`, `all`, `install-shim`, `needs init|add-goal|approve-goals|add-question|set|list` and `external add|inventory|scope|build|apply|finish|status|prune`
- `tests/test_kg.py`: pytest suite (gating, overrides, PHI, needs gate, external scope caps and widening, read-only external build, carry-forward, classifier batches and escalation, node-loss check, labels, snapshots, links, manifest re-keying)

**Requirements:**
- `uv` (Python 3.12 is fetched), the `graphify` CLI 0.9.103 or later with its skill, `codegraph`, and the docs-curator, heavy-file-ingestion and code-graph skills. kg installs none of them

**Features:**
- Per-repo settings in `~/curated/<repo>/kg.yaml`, kept with `config.yaml` and `overrides.manual.yaml` in that folder's own git repo
- Docs steps only run on `main`, `develop` or `develop-*` with a clean tree; `--allow-any-branch` overrides this and is logged. `codegraph sync` runs on any branch
- PHI globs: always excluded, their extracted text purged after every analyze, and any trace in the cache, staging or graph stops the run (exit 4)
- `overrides.yaml` generated from git plus the exclude groups, using file rules imported from docs-curator's `curate.py`
- With docs-curator's `classify_untyped` on, `kg curate` stops (exit 3) before cluster bookkeeping until untyped documents are labelled, then re-clusters; `kg review` lists batches to label and standard-tier verdicts queued for a deeper re-review, and `kg apply` refuses until both are done; labels are snapshotted
- Verdicts carried to re-numbered clusters when membership overlaps by at least 80%, with moved files followed; only the new members go to review
- Clusters where fewer than two members can reach staging are auto-closed (`kg_auto`) and reopened if an override change gives them a second
- Keeper-chain check for documents that silently left staging
- Snapshots before each curate and each graph run (keeps 3) and `kg restore`
- Token-cost estimate from the files to extract (it learns its multiplier from each run) with a cap, clusters deferred by the review cap kept visible until queued, citations (such as `ADR-005`) linked across extraction chunks, a list of oversized files, lost nodes sorted into explained and unexplained before `force=True`, and community labels carried forward at 50% agreement
- Re-keys graphify manifests written by older versions, so `--update` re-extracts only the files that changed
- Graph exclude rules in `kg.yaml` (`graph.excludes`, gitignore-style) written into graphify's exclude file on every run, with nodes of newly excluded files pruned
- `graph-fixups.yaml` per repo: hand-reviewed links and duplicate-node merges re-applied after every graph run (`kg graph fixups`); self-loops always dropped
- Repo symlinks written in `$HOME` form; codegraph telemetry kept off
- Goal-scoped external curation: goals and questions in `needs.yaml`, a question is external-only only after the primary graphs fail it, then a user-approved file list (default cap 50 files) of a local clone is curated and graphed as partial coverage, with its own PHI globs, at most two widening rounds per question, and nothing written to the clone
- Has a [blog post](blog/knowledge-graph.md) that explains it in plain English
- After the merge, keeps snapshots, `~/curated/<repo>/` and both graphs, and offers to refresh them

**Usage:**
```bash
KG="uv run --quiet --python 3.12 --script docs/knowledge-graph/scripts/kg.py"
$KG init ~/Projects/my-repo && $KG preflight --fix
$KG status
$KG all          # stops before the first step that needs a person
```

#### kg-benchmark

---

Measures whether a knowledge graph, curated text or a change to the agent instructions file helps an AI coding agent answer questions about a repository. Each question runs as a fresh headless Claude Code session in several isolated setups (arms); a tool-less session grades every answer blind against a written key; an independent agent audits the false claims the grader flagged; and the script reports correctness, tokens, cost and paired per-question bootstrap intervals. The [knowledge-graph](#knowledge-graph) skill's best practice points to it as the test to run before relying on a docs graph.

**Key Components:**
- `SKILL.md`: Design with the user (decision, thresholds, arms, questions, budget), probe, interleaved run, extract and leak check, blind judge, audit, compare, metrics and report, plus hard rules (ask before spending, keys out of reach, fixed instruction copies, no result before the audit)
- `README.md`: What it measures and how to run one, step by step
- `references/arms.md`: Arm recipes (plain search, graphs available, graphs directed, curated text, curated text plus code graph, instruction variants) and what each isolates
- `references/questions.md`: How to write questions and keys, including trap questions
- `references/audit-prompt.md`: Prompt for the independent false-claim audit
- `references/lessons.md`: Isolation and measurement mistakes from real runs and how the script avoids them
- `scripts/bench.py`: Subcommands `init`, `check`, `probe`, `run`, `extract`, `leakcheck`, `judge`, `compare`, `metrics`, `audit-prep`, `audit-merge`, `report`
- `tests/test_bench.py`: pytest suite (permission rules, own-copy loading, exclusion handling in graph-use counts, bootstrap determinism, redaction, blinded audit round trip)

**Requirements:**
- Claude Code logged in and `uv` (Python 3.12 is fetched). Graph arms need built graphs and curated-text arms a docs-curator staging folder; build them with knowledge-graph first. It installs nothing

**Features:**
- Has a [blog post](blog/kg-benchmark.md) that explains it in plain English
- After the merge, removes temporary files outside the benchmark output and keeps results and graphs

#### html-artifacts

---

Renders dense or visual output (plans, reports, research explainers, review summaries, comparisons, timelines, diagrams, walkthroughs, dashboards) as one self-contained HTML file in a fixed house style, instead of a long chat reply. The chat gets a short summary and the file path.

**Key Components:**
- `SKILL.md`: Skill definition with trigger conditions, hard rules, the house style tokens, layout patterns, and the verify-before-done rule
- `README.md`: Install, usage, requirements, and a summary of the house style
- `references/template.html`: Starter page with the tokens, components, theme toggle, print styles, and an example of each layout pattern
- `scripts/verify.sh`: Renders the file with headless Chromium and checks the result

**Requirements:**
- Chromium or Chrome (`chromium`, `chromium-browser`, or `google-chrome`) for the verify step; without it the skill reports that the render could not be verified

**Features:**
- Produces an artifact on an explicit request, and offers one in a single line when an answer would run past about 40 lines or hold a table wider than 3 columns
- One `.html` file with inline CSS and JS, no external dependencies, and full content with JS off
- Dark-first teal on slate, with Inter and JetBrains Mono system stacks, a 4px spacing scale, and an OS-following theme with a toggle
- Layout patterns for report, comparison table, timeline, diagram, dashboard, and walkthrough
- `verify.sh` takes full-height screenshots at 1280 and 390 px in the default and a forced-dark theme, fails on console errors or any external URL, and the skill requires reading the screenshots before declaring the artifact done
- Saves to `~/artifacts/<YYYY-MM-DD>-<slug>.html` (or `./artifacts/` for project-specific work) and always prints the path
- Has a [blog post](blog/html-artifacts.md) that explains it in plain English
- After the merge, removes scratch files such as screenshots and keeps the HTML file

**Usage:**
```bash
docs/html-artifacts/scripts/verify.sh ~/artifacts/2026-10-24-my-report.html
```

#### token-saver

---

Token discipline for the rest of a job. It cannot erase the call it was loaded into; it only makes the work after it smaller.

**Key Components:**
- `SKILL.md`: Seven rules (local code first, search then send only matches, one accepted result, minimal tools, smaller model only when the whole job wins, answer sized to the request, one bounded repair) and the usage-reporting rule
- `README.md`: Install, usage, helper commands, and where the accepted result is stored
- `scripts/tokensaver.py`: `search` (capped passages, `--skip N` for one more bounded pull), `count`, `fields` (CSV/TSV/JSON/JSONL), `dates` (ISO 8601), `diff`, `accept`, `current`
- `tests/test_tokensaver.py`: Unit tests for XDG/`TOKEN_SAVER_STATE` resolution and legacy fallback

**Requirements:**
- `python3` (standard library only)

**Features:**
- Keeps one accepted result per job at `${XDG_STATE_HOME:-~/.local/state}/token-saver/<job-slug>/accepted.md` (override with `TOKEN_SAVER_STATE`, with read fallback to legacy `~/.claude/state/token-saver/`); rejected results are never saved
- Never retries a token-limit or usage-limit failure; reduces the input instead
- Reports usage numbers only when the harness provides them, otherwise `unavailable`
- The skill picks the job slug and runs the script itself, so the user manages no state file or paths
- Has a [blog post](blog/token-saver.md) that explains it in plain English
- After the merge, deletes that job's accepted-result folder and keeps other jobs

#### skill-audit

---

Audits skills and harness configuration and writes one HTML report. It is read-only: it never edits a skill or a config file, and every fix is listed for you to apply.

**Key Components:**
- `SKILL.md`: Target modes (single, multiple, all, installed), per-skill checks, the once-per-run config audit, and the report layout
- `README.md`: Install, usage, checks and output
- `assets/report-template.html`: Fixed layout for the HTML report (house-style CSS, five sections, sortable tables)
- `scripts/build-report.py`: Fills the template from one JSON data file; Python standard library only
- `scripts/installed-targets.py`: Picks the `--installed` targets: catalog skills whose source is this repo and that agentic-library installed globally or in this project; prints targets and skipped skills with reasons as JSON; Python standard library only. Run from the repo, or pass `--repo` and `--source owner/repo`, when the skill is an installed copy outside a git repo.
- `scripts/local-checks.py`: Keyless context-cost estimate (listing tokens, description length, `SKILL.md` lines) and broken-reference and unknown-MCP check, as JSON; Python standard library only
- `scripts/lib.sh`: Shared helpers that the four `tier-*` scripts source: repo detection, skill-name lookup, usage errors, and the filtered scan copy
- `scripts/tier-1-harness-check.sh`, `scripts/tier-1-validation-check.sh`, `scripts/tier-2-context-optimization-check.sh`, `scripts/tier-2-similarity-check.sh`: SkillEvaluator wrappers, described under [Checking the collection for duplicates](#checking-the-collection-for-duplicates) and the sections after it

**Requirements:**
- `skillevaluator` on your `PATH`, with its `tier2` and `security` extras (`uv tool install --force "skillevaluator[tier2,security]"`); without them the OpenRouter checks fail and pip-audit is skipped
- `python3` (standard library only) for `scripts/local-checks.py` and `scripts/installed-targets.py`
- The `html-artifacts` skill
- agentic-library and its `library.yaml` catalog, for `--installed` only
- An OpenRouter key for the two Tier 2 checks (optional; they are skipped and marked "not run" without one)

**Features:**
- Targets one skill, several skills, all skills, or the repo skills installed through agentic-library (`--installed`); asks which when none is given and never defaults to all
- In `--installed` mode, lists every skipped skill and the reason in the run log, and stops if nothing matches
- Audits `settings.json` drift, permissions, hooks, MCP servers and `CLAUDE.md` once per run
- Applies reviewed SkillSpector waivers from `security-baselines/<skill>.yaml` during Tier 1 validation
- Estimates context cost locally and ranks optimizations by severity
- Builds `../skills-reports/audit-<date>.html` from a fixed template so every report has the same layout, screenshot-verified
- Has a [blog post](blog/skill-audit.md) that explains it in plain English
- After the merge, removes scratch files and keeps the HTML report and the JSON and logs beside it

**Usage:**

```text
/skill-audit generate-readme
/skill-audit generate-readme commit-changes
/skill-audit --all
/skill-audit --installed
```

#### testing-runbook-creator

---

Makes testing knowledge persist in the repo. Triggers on any testing, verification, smoke-testing, QA, or debugging activity, not only when a runbook is mentioned.

**Key Components:**
- `SKILL.md`: Four rules (read first, update on mismatch, record as you go, record only what is reusable), the entry format, and the hard rules
- `README.md`: Install, runbook location, entry fields

**Requirements:**
- None

**Features:**
- Runbook location: an existing testing doc wins, else `docs/testing-runbook.md`, else `TESTING-RUNBOOK.md` at the repo root; created at the first discovery
- Entry fields: Scope, Last verified (date and commit), Prerequisites / seed, Steps, Safe actions, Destructive actions, Verification (exact command plus expected output), Cleanup, Known defects, Gotchas
- Never records secrets, never runs destructive steps without approval, never commits the runbook on its own
- After the merge, runs the entry's Cleanup field for what it created and keeps the runbook
- Has a [blog post](blog/testing-runbook-creator.md) that explains it in plain English

**Usage:**
```bash
ln -s "$PWD/testing/testing-runbook-creator" ~/.claude/skills/testing-runbook-creator
```

#### page-testing-memory

---

Global process for QA of any web page or UI, with a hard split: the process lives in the skill, and every page-specific fact lives in the repo's testing runbook.

**Key Components:**
- `SKILL.md`: Trigger conditions, the knowledge-split table, the QA process (page states, form testing, auth boundaries, breakpoints 375/768/1024/1440, screenshot evidence, reporting), the write-it-down-now rule, the leak test, and safety rules
- `README.md`: Install and usage

**Requirements:**
- `testing-runbook-creator` (owns the runbook location, entry format, and no-secrets rule)
- Some browser automation in the target repo; the skill is tool-agnostic

**Features:**
- Selectors, routes, test accounts, seed data, and cleanup quirks go into the repo runbook the moment they are learned
- Wanting to add a project detail to the skill is the signal it belongs in the repo runbook
- Screenshots go to a temp or scratchpad directory and are not committed unless the runbook says so
- Runs only against local or non-production environments; destructive actions need approval
- Has a [blog post](blog/page-testing-memory.md) that explains it in plain English
- After the merge, runs the runbook's Cleanup field for what it created and keeps the runbook entry

**Usage:**
```bash
ln -s "$PWD/testing/page-testing-memory" ~/.claude/skills/page-testing-memory
```

#### browser-qa

---

Tool layer for web page QA. Drives a real browser through Chrome DevTools MCP and requires a screenshot, metric or log excerpt for every finding.

**Key Components:**
- `SKILL.md`: Trigger conditions, setup and connection check, rules (evidence, read-only, credentials, evidence folder), recipes by change type, the report format, and runbook integration
- `README.md`: Install and coverage

**Requirements:**
- Chrome DevTools MCP (`npx chrome-devtools-mcp@latest`) and Chrome or Chromium
- `page-testing-memory` (QA process) and `testing-runbook-creator` (runbook)

**Features:**
- Layout recipe: full-page screenshots at 1440x900, 768x1024 and 390x844 with a horizontal-overflow check
- Performance recipe: throttled mobile trace; LCP <= 2.5 s, INP <= 200 ms, CLS <= 0.1; INP via a scripted interaction, otherwise "not measured"
- New-feature recipe: scripted walkthrough with console-error and failed-request checks
- Read-only audits, no credentials typed or stored, tokens redacted; evidence saved to `.browser-qa/<date>-<slug>/` (globally gitignored)
- Thresholds and breakpoints can be overridden in the repo runbook
- After the merge, closes the pages it opened and stops dev servers it started, and keeps the evidence folder
- Has a [blog post](blog/browser-qa.md) that explains it in plain English

**Usage:**
```bash
ln -s "$PWD/testing/browser-qa" ~/.claude/skills/browser-qa
```

#### plain-english-docs

---

Writes READMEs, setup guides, how-to steps, user-facing messages and chat explanations in plain English a non-technical reader can follow. Skips code comments, commit messages, and agent-facing files.

**Key Components:**
- `SKILL.md`: Trigger conditions, the four modes (tutorial, how-to, reference, explanation), sentence rules, failure coverage, and the self-check
- `banned-words.md`: Agent-English ban list with plain replacements; grows when you catch a new word
- `scripts/check.py`: Counts em dashes and lists ban-list hits in a file
- `README.md`: Install and coverage

**Requirements:**
- Python 3 for `scripts/check.py`
- Works with `generate-readme` and `html-artifacts`, which decide structure and format

**Features:**
- Picks one mode per section and never mixes them; a how-to's background goes in a skippable block
- Defines each term in the sentence where it first appears
- Steps are commands: one action each, place before action, labels instead of screen directions
- Reasons stay out of steps; no em dashes; plain words; talking-down words stay out of instructions (the list is in `banned-words.md`)
- Every step that can fail says what failure looks like and what to do
- Self-check before delivery: em dash count, undefined terms, doing versus why, weakest sentence read aloud
- Has a [blog post](blog/plain-english-docs.md) that explains it in plain English
- After the merge, removes scratch copies saved for `scripts/check.py` and keeps the documents

**Usage:**
```bash
ln -s "$PWD/docs/plain-english-docs" ~/.claude/skills/plain-english-docs
python3 docs/plain-english-docs/scripts/check.py path/to/draft.md   # exit 0 when clean
```

#### visible-delegation

---

Delegates a bounded task to another coding-agent session (Claude Code or opencode) running in an Orca terminal tab the user can watch. The delegate is a supervised Orca worker: Orca wakes the supervising agent when it reports, asks a question, waits on an approval only a person can answer, or exits. The supervising agent launches, steers by Orca mail, verifies, and cleans up the delegate; the user answers the delegate's approval dialogs.

**Key Components:**
- `SKILL.md`: Skill definition with supervision workflow, wake handling, approval policy, and reporting format
- `references/delegate-addendum.md`: Supervision instructions appended to the delegate's goal prompt
- `references/supervision.md`: Approval policy, when to step in, and how to intervene (loaded on demand)
- `scripts/lib.sh`: Shared helpers sourced by the other scripts (run metadata, current Dispatch, worker state, screen reading, transcript path)
- `scripts/launch.sh`: Opens a terminal tab in the workdir's Orca workspace, starts the agent (adds destructive-command deny rules, pre-approves Orca mail commands and a fixed session id for Claude), and assigns the goal with `orca orchestration worker-start --terminal`
- `scripts/status.sh`: One-shot check of worker state, a pending person-only prompt, the screen, git status, and risky commands from Claude's transcript
- `scripts/say.sh`: Sends the delegate a message (or a follow-up task) through Orca mail
- `scripts/cleanup.sh`: Saves the screen and Claude transcript and closes the delegate's terminal; refuses while its task is open unless forced, then stops the worker first

**Requirements:**
- Orca and its CLI (`ORCA_CLI_COMMAND` or `orca`)
- `jq`: Parses Orca's JSON output

**Features:**
- Visible execution in a `deleg-<slug>` Orca terminal tab, never a hidden background run
- Supports Claude Code (default) and opencode delegates
- No polling: Orca wakes the supervisor, with clear intervene-vs-wait rules and an approval policy for the user
- Independently re-runs every verification gate before reporting results
- Has a [blog post](blog/visible-delegation.md) that explains it in plain English
- Closes only the terminal it created; refuses to close an unfinished task unless forced
- After the merge, closes the delegate, removes the worktree and branches it created (never forced) and updates local `main`

#### jira-archive

---

Archives one or more Jira Cloud issues to `<KEY>/` folders. It reads Jira's REST API inside an authenticated Playwright browser context, so it needs no API token and never sees the password.

**Key Components:**
- `SKILL.md`: Inputs, steps, exit codes, output layout and rules (untrusted ticket content, profile secrecy, read-only)
- `scripts/archive.mjs`: Login flow, paged fetch of the issue, comments and changelog, ADF-to-Markdown conversion, attachment download and the validation report

**Requirements:**
- Node.js and Playwright (`npm i -g playwright && npx playwright install chromium`); the system Edge is used if present, then Chrome, then the downloaded Chromium
- A Jira Cloud site you can sign in to

**Features:**
- Batch of keys with one login; existing folders skipped unless `--force`
- First run opens a headed browser for a manual sign-in (SSO/MFA); the login is kept in `~/.config/jira-archive/edge-profile`
- `issue.md`, `comments.md`, `history.md`, raw `issue.json`, `validation.md` and `attachments/`
- DOM text fallback only when the API returns 401 or 403, reported in `validation.md`
- Has a [blog post](blog/jira-archive.md) that explains it in plain English
- After the merge, closes a browser window it left open and keeps the `<KEY>/` folder and the saved login

**Usage:**
```bash
ln -s "$PWD/jira/jira-archive" ~/.claude/skills/jira-archive
```

#### jira-comment

---

Posts one comment to a Jira Cloud issue by key or URL, reusing the jira-archive browser login. Posting is visible to others, so the skill verifies the issue, confirms the exact text with the user, and reads the comment back after posting.

**Key Components:**
- `SKILL.md`: Inputs, steps (verify, confirm, post, report), exit codes and rules
- `scripts/comment.mjs`: `verify` and `post` modes, Markdown-to-ADF conversion, same-origin POST (passes Jira's XSRF check) and read-back comparison
- `templates/bug-resolution.md`: Four-section format for comments that report how a bug was fixed

**Requirements:**
- Node.js and Playwright, as for jira-archive
- `plain-english-docs` for writing the comment text

**Features:**
- `--expect` stops the post unless the issue title contains the given text
- Clear "comment NOT posted" reporting; exit 12 flags a post whose read-back differs, so it is not posted twice
- One comment per run; never edits or deletes comments
- Has a [blog post](blog/jira-comment.md) that explains it in plain English
- After the merge, removes the scratch comment file

**Usage:**
```bash
ln -s "$PWD/jira/jira-comment" ~/.claude/skills/jira-comment
```

#### bug-triage

---

Looks into one Jira bug before it is fixed. It traces the root cause, proposes a fix and writes two reports. It changes no code and never posts to Jira.

**Key Components:**
- `SKILL.md`: Intake, data-path tracing, analysis, report filling, limits and fallbacks
- `references/`: Shared rules, project profile format and example, report contract, document-question rules and the two report templates (copied from `bugfix/_shared/`)

**Requirements:**
- A ticket folder from `jira-archive`, or a manual ticket export
- A project profile, `.bugfix/profile.md`, in the project being triaged (the skill offers to draft one)
- Optional: `heavy-file-ingestion`, `code-graph`, `knowledge-graph`, `plain-english-docs`, `testing-runbook-creator`, `pdftoppm` and `tesseract`

**Features:**
- DEV bug report and plain-language QA request; a draft Jira comment in the reply only
- Findings labelled verified or assumed; every fix labelled *Proposed*
- Uses a project's curated documents and docs graph only when they are up to date
- Asks before overwriting reports that already exist
- Has a [blog post](blog/bug-triage.md) that explains it in plain English
- After the merge, removes its scratchpad files and keeps the two reports; never touches branches

**Usage:**
```bash
ln -s "$PWD/bugfix/bug-triage" ~/.claude/skills/bug-triage
```

#### bug-fix

---

Fixes a bug that `bug-triage` has already looked into. It leaves the changes uncommitted for you to review and never posts to Jira.

**Key Components:**
- `SKILL.md`: Checks before starting, open questions, test-first fix, report updates, commit hand-off and stop rules
- `scripts/edits.py`: Keeps a copy of each file before it is changed, and puts them back on a stop
- `references/`: Shared rules, project profile format and example, report contract and document-question rules (copied from `bugfix/_shared/`)

**Requirements:**
- The two reports from `bug-triage`
- A project profile, `.bugfix/profile.md`, with protected branches, writable paths and test commands
- Python 3, and a branch that is not protected
- Optional: `code-graph`, graphify, `knowledge-graph`, `plain-english-docs`, `testing-runbook-creator`, `commit-changes` and `jira-comment`

**Features:**
- Stops on a protected branch or when the report no longer matches the code
- Runs the tests and checks before and after, so a failure that was already there is told apart from a new one
- Each regression test is shown failing before the fix and passing after
- Parts waiting on a question are left alone; a later run does only those still open
- A stop undoes everything that run changed
- Commit script with each file named, and a draft Jira comment in the reply only
- Has a [blog post](blog/bug-fix.md) that explains it in plain English
- After the user says the fix is merged, removes its scratchpad state folder and keeps the reports, runbook and hand-off script; never touches branches

**Usage:**
```bash
ln -s "$PWD/bugfix/bug-fix" ~/.claude/skills/bug-fix
```

#### bug-resolution

---

Works out how a resolved bug was actually fixed. It writes two reports per ticket, changes no code and never posts to Jira.

**Key Components:**
- `SKILL.md`: Intake, evidence gathering, test re-runs, analysis, report filling, batch mode and fallbacks
- `references/`: Shared rules, project profile format and example, report contract, document-question rules and the two report templates (copied from `bugfix/_shared/`), plus the `jira-comment` resolution template

**Requirements:**
- A ticket folder from `jira-archive`, or a manual ticket export
- Git history for the project and any related repositories in the profile
- A project profile, `.bugfix/profile.md` (the skill offers to draft one)
- Optional: `heavy-file-ingestion`, `code-graph`, graphify, `knowledge-graph`, `plain-english-docs`, `testing-runbook-creator`, `jira-comment`, `pdftoppm` and `tesseract`

**Features:**
- Labels each claim Confirmed, Inferred, Unverified or Not Available, with an evidence ID; a Closed status is never proof
- Several keys run as a batch: shared-commit pre-scan and one summary; with your agreement, one sub-agent per ticket, at most 4 at a time
- `verify`, or asking in plain words, re-runs only the regression tests, after you approve the exact commands
- Re-runs update both reports with a revision line, keeping hand-added notes and ticks and flagging any the new evidence contradicts; triage reports are never edited
- A ticket still in the open folder is analysed, and noted as such
- Has a [blog post](blog/bug-resolution.md) that explains it in plain English
- After the merge, removes its scratchpad files and keeps the two reports; never touches branches

**Usage:**
```bash
ln -s "$PWD/bugfix/bug-resolution" ~/.claude/skills/bug-resolution
```

#### bug-fixing

---

Orchestrates the repository's Jira bug-fixing skills (`jira-archive`, `bug-triage`, `bug-fix`, `bug-resolution`, `commit-changes`, and `jira-comment`) into an end-to-end workflow for Jira issues (`[A-Za-z]+-\d+`). Rejects GitHub issues and ticketless bugs cleanly.

**Key Components:**
- `SKILL.md`: Active and resolved bug tracks, smart resume matrices, mid-workflow entry rules, mandatory human gates, hard guardrails, and graceful fallbacks
- `README.md`: Install, usage, and workflow overview

**Requirements:**
- Jira ticket key(s) and the orchestrated skills in the `bug-fixing` plugin (`jira-archive`, `bug-triage`, `bug-fix`, `bug-resolution`, `jira-comment`)
- Optional companion skills from `core`: `code-graph`, `heavy-file-ingestion`, `testing-runbook-creator`, `plain-english-docs`, `commit-changes`

**Features:**
- Two tracks: Active Bug Track (`jira-archive` -> `bug-triage` -> Human Gate 1 -> `bug-fix` -> Human Gate 2 -> Human Gate 3) and Resolved Bug Track (`jira-archive` -> `bug-resolution` -> Human Gate R1)
- Smart resume detects existing archives, triage/fix/resolution reports, and commit hand-off scripts so completed stages are skipped
- Mid-workflow entry never bypasses downstream human approval gates
- Hard guardrails: never auto-commits, never touches git branches, never auto-posts to Jira, and never bypasses `bug-fix` offline or clean-undo stop rules
- Graceful fallbacks when optional companion skills are not installed

**Usage:**
- Claude Code plugin: `/bug-fixing:bug-fixing PROJ-123`
- Manual symlink:
```bash
ln -s "$PWD/workflows/bug-fixing" ~/.claude/skills/bug-fixing
```

#### context-management

---

Coordinates repository knowledge indexing, in-session token discipline, heavy document conversion, and read-only skill/harness audits across three tracks.

**Key Components:**
- `SKILL.md`: Track routing table, state detection checklist for smart resume, per-track execution guardrails, graceful fallbacks, and known limits
- `README.md`: Install, usage, and track overview

**Requirements:**
- Orchestrated skills in the `context-management` plugin (`knowledge-graph`, `docs-curator`, `kg-benchmark`, `token-saver`, `skill-audit`) and `core` (`code-graph`, `heavy-file-ingestion`); degrades gracefully when companion skills are absent

**Features:**
- Track A (Repo Onboarding & Knowledge Indexing): chains `knowledge-graph`, `docs-curator`, `code-graph`, and optional `kg-benchmark`
- Track B (In-Session Token Discipline & Heavy Inputs): converts binary or oversized files with `heavy-file-ingestion` before bounded search and revision with `token-saver`
- Track C (Harness & Skill-Listing Context Audit): runs read-only `skill-audit` reports in `../skills-reports/`
- Smart resume inspects `kg.yaml`, `.docs-curator/state.json`, `graphify-out/graph.json`, `.codegraph/`, `INDEX.md`, and `token-saver` state
- Enforces every underlying guardrail (PHI hard stop, explicit consent before `codegraph init` or `graphify` runs, read-only audits)

**Usage:**
- Claude Code plugin: `/context-management:context-management`
- Manual symlink:
```bash
ln -s "$PWD/workflows/context-management" ~/.claude/skills/context-management
```

#### dev-lifecycle

---

Guides a feature, enhancement, or multi-file development task through a portable 7-phase software development lifecycle (SDLC) without harness-specific dependencies.

**Key Components:**
- `SKILL.md`: 7-phase overview, smart resume rules, built-in plan and self-review checkpoints, hard guardrails, and graceful fallbacks
- `README.md`: Install, usage, and phase guide

**Requirements:**
- Orchestrated skills in the `dev-lifecycle` plugin (`current-info-search`, `goal-prompt-generator`, `visible-delegation`, `page-testing-memory`, `browser-qa`, `generate-readme`) and `core` (`code-graph`, `heavy-file-ingestion`, `testing-runbook-creator`, `plain-english-docs`, `commit-changes`); degrades gracefully when companion skills are absent

**Features:**
- 7 phases: Research & Impact, Plan Checkpoint, Implement (with strictly opt-in delegation), Verify & QA, Self-Review Checkpoint, Conditional Documentation, and strictly user-triggered Commit
- Built-in Phase 2 pause threshold: pauses for a written plan and sign-off on 3+ file changes, architectural/API/schema/dependency changes, or ambiguous requirements
- Smart resume detects completed phases from repo state and conversation history while enforcing all downstream gates
- Hard guardrails: never launches delegates unasked, never commits proactively, and skips browser QA on CLI/API/library changes with no rendered page

**Usage:**
- Claude Code plugin: `/dev-lifecycle:dev-lifecycle`
- Manual symlink:
```bash
ln -s "$PWD/workflows/dev-lifecycle" ~/.claude/skills/dev-lifecycle
```

---

## Contributing

### Development Setup

1. Fork the repository. A fork is your own copy of it on GitHub.
2. Clone your fork and open it.
3. Turn on the shared git hooks. A hook is a script that Git runs for you, for example when you commit. Run this once per clone, because Git does not copy hooks:
   ```bash
   git config core.hooksPath .githooks
   ```
4. Create a branch for your change:
   ```bash
   git checkout -b feature/add-new-skill
   ```
5. Make your changes.
6. Test your skill in an opencode or Claude Code session.
7. Open a pull request. This is a request to merge your branch into the main project.

If a commit is rejected, read the message. The `commit-msg` hook explains which rule the message broke. See Commit Convention below.

### Code Style

- Follow existing SKILL.md structure and formatting
- Use clear, concise language
- Include examples for complex behaviors
- Test your skill before submitting

### Commit Convention

This project follows [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<scope>): <description>
```

Types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `chore`, `ci`, `build`, `revert`

Examples:
```
feat(skill): Add new skill for code review
docs(skill): Update generate-readme documentation
fix(skill): Resolve commit-changes validation
```

The `commit-msg` hook rejects messages that don't match this format: a known type, optional lowercase scope, capitalized summary, no trailing period, and a subject of at most 50 characters.

### Versioning

Every skill has a [Semantic Versioning](https://semver.org) number in its `SKILL.md` frontmatter:

```yaml
---
name: visible-delegation
description: ...
metadata:
  version: 1.0.0
---
```

Bump it by how much the change affects people and agents using the skill:

| Level | When | Examples |
|-------|------|----------|
| **Major** (`X.0.0`) | The change breaks how the skill is used or what it depends on. | Renaming the skill; removing or renaming a script, argument, or output format; adding or swapping a required external tool; changing a structure another skill depends on. |
| **Minor** (`x.Y.0`) | New, backwards-compatible capability. | A new optional script, flag, mode, or reference file; support for another agent CLI; broader trigger conditions. |
| **Patch** (`x.y.Z`) | Fixes and wording that don't change the interface. | Script bug fixes; clarified instructions; typo and formatting fixes; description tweaks. |

The level follows the commit type:

- `feat` means minor.
- `fix`, `docs`, `style`, `refactor`, `perf`, and `revert` mean patch.
- `chore`, `test`, `ci`, and `build` mean no bump.
- `feat!:` (any type with `!`) or a `BREAKING CHANGE:` footer means major.

Each skill is bumped **at most once per pull request**, at the highest level of any commit in the PR that touches it. For example, `fix` + `fix` + `feat` on a skill at `1.2.3` merges as `1.3.0`. A change touching several skills bumps each one separately; a change touching only repo files such as `README.md` bumps nothing. A new skill starts at `1.0.0`.

With the hooks enabled, this happens automatically. After each commit on a feature branch, the `post-commit` hook sets every skill the commit touched to its target version and amends it into the same commit:

```text
target = (version at the merge-base with origin/main)
         bumped once by the highest level among the branch's commits touching the skill
```

Because the target is recomputed from the base each time, amending or rebasing gives the same result instead of stacking bumps. The hook skips merges, rebases, cherry-picks, and commits made directly on `main`, and keeps a version set by hand above the target. To use a base branch other than `origin/main`, run `git config skills.versionBase <ref>`.

To bump by hand, for example to fix a wrong level or declare a breaking change the commit messages don't mark:

```bash
scripts/bump-version.sh <skill> <major|minor|patch>   # <skill> is a name or a path such as docs/generate-readme
```

Update the **Version** column in [Available Skills](#available-skills) when a skill's version changes.

### Checking the collection for duplicates

`efficiency/skill-audit/scripts/tier-2-similarity-check.sh` runs `skillevaluator similarity-check` over every skill in the repo with OpenRouter embeddings. It reads the key from `ORCA_OPENROUTER_API_KEY` (or `OPENROUTER_API_KEY`) and never prints it. Reports (CLI, JSON, HTML) go to `../skills-reports/tier2-collection`, because SkillEvaluator rejects a report folder inside the folder it scans. SkillEvaluator has no exclude option and refuses symlinks, so the script scans a filtered copy of the repo that leaves out hidden folders (such as `.agents` installs), `node_modules` and `__pycache__`; the other `skill-audit` scripts skip hidden folders too. All four scripts load their shared helpers from `scripts/lib.sh` and audit the git repo you run them from, so they also work through a symlinked install, and fall back to their own location outside a git repo.

```bash
efficiency/skill-audit/scripts/tier-2-similarity-check.sh                    # default report folder
efficiency/skill-audit/scripts/tier-2-similarity-check.sh -o ~/reports/tier2 # another folder, outside the repo
```

### Checking a skill for repeated content

`efficiency/skill-audit/scripts/tier-2-context-optimization-check.sh` runs SkillEvaluator's Tier 2 `context-optimization-check` on one or more skills. It finds sections that say the same thing twice inside one skill, for example a table copied from `SKILL.md` into a reference file. The check reads only the skill's own files, so one result covers every harness.

README files are ignored: the check scans a copy of the skill without `README*` files, `node_modules`, `.pytest_cache` or `__pycache__`. Skills can be names or paths, several at once, or `--all`. When a skill fails, is not found, or the check errors, the script logs why and moves on to the next skill. At the end it prints a summary table (skill, status, reason) and exits 1 if any skill did not pass, 2 for a usage error, a missing `skillevaluator`, or a missing key.

It needs an OpenRouter key in `ORCA_OPENROUTER_API_KEY` or `OPENROUTER_API_KEY` (or the variable named by `OPENROUTER_KEY_VAR`) and never prints it. It uses OpenRouter for embeddings (`SKILL_EVAL_EMBEDDING_MODEL`, default `openai/text-embedding-3-small`) and for the LLM review of each repeated section (`SKILL_EVAL_LLM_MODEL`, default `anthropic/claude-haiku-4.5`). Reports (CLI, JSON, HTML) go to `../skills-reports/context-optimization/<skill>/`. Each run also writes `run-<timestamp>.log` in that folder.

```bash
efficiency/skill-audit/scripts/tier-2-context-optimization-check.sh generate-readme docs/markdown-pdf   # names and paths, mixed
efficiency/skill-audit/scripts/tier-2-context-optimization-check.sh --all                               # every skill
efficiency/skill-audit/scripts/tier-2-context-optimization-check.sh --all -- --threshold 0.85           # flags after -- go to skillevaluator
```

### Checking which agent harnesses load a skill

`efficiency/skill-audit/scripts/tier-1-harness-check.sh` runs SkillEvaluator's Tier 1 `harness-check` (advisory, no API key) for Claude Code, then prints a summary table. Skills can be names or paths, several at once, or `--all`. Per-skill JSON goes to `../skills-reports/harness-check`.

```bash
efficiency/skill-audit/scripts/tier-1-harness-check.sh generate-readme docs/markdown-pdf   # names and paths, mixed
efficiency/skill-audit/scripts/tier-1-harness-check.sh --all --strict                      # exit 1 if any skill is dropped or degraded
efficiency/skill-audit/scripts/tier-1-harness-check.sh --all -- --headless                 # flags after -- go to skillevaluator
```

### Running Tier 1 validation without an LLM

`efficiency/skill-audit/scripts/tier-1-validation-check.sh` runs `skillevaluator tier1 --no-llm` (structure, quality score, security, PII, secrets, license, script lint and harness checks) on one or more skills. It needs no API key and spends no model tokens. It runs every selected skill, prints a summary table (quality score and grade, gate result, count of high and critical findings), and exits 1 if any skill fails or is `INCOMPLETE`. Reports go to `../skills-reports/validation/<skill>/`.

```bash
efficiency/skill-audit/scripts/tier-1-validation-check.sh generate-readme docs/markdown-pdf   # names and paths, mixed
efficiency/skill-audit/scripts/tier-1-validation-check.sh --all                               # every skill
efficiency/skill-audit/scripts/tier-1-validation-check.sh --all -- --min-score 80             # flags after -- go to skillevaluator
```

**Reviewed scanner waivers.** When `security-baselines/<skill>.yaml` exists, the script passes it to SkillEvaluator with `--skillspector-baseline` and prints `using reviewed SkillSpector baseline`. Each file is a SkillSpector version 2 baseline. Every rule names a rule id, a file and the matched text, and gives a reason, so it hides only that one reviewed finding. A new finding, even of the same kind elsewhere, still shows up. Add a rule only after checking the finding is a false positive, and review the rules again when the matched code changes. These files cover SkillSpector only: Bandit findings under Code Risk Analysis and SkillSpector's aggregate risk score are not affected.

---

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.

---

*Generated with STANDARD fidelity level*
