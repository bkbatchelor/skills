# skill-audit

A read-only audit of agent skills and harness configuration. It checks how each harness loads the skills you pick, validates them, finds duplicates and repeated content, estimates context cost, audits your Claude config files, and writes everything into one HTML report. It never edits a skill or a config file.

The harness is the program that runs Claude and loads its skills.
A longer plain-English write-up of what the skill does, with a made-up worked example: [Check your skills and Claude setup, and get one report of ranked fixes](../../blog/skill-audit.md).


## Intro video

A 2 minute 22 second introduction with voice-over: what the skill does, how it works and what you get.

https://github.com/user-attachments/assets/b64a2039-df92-4b9c-ae67-628a9a3ac8a8

## Quick Start

Run these in a terminal. They download (clone) the repo with git, then create a symlink. A symlink is a shortcut that makes the skill appear where your harness loads skills.

```bash
git clone https://github.com/bkbatchelor/skills.git
cd skills
ln -s "$PWD/efficiency/skill-audit" ~/.claude/skills/skill-audit
```

Then ask Claude:

```text
/skill-audit generate-readme                          # one skill
/skill-audit generate-readme commit-changes    # several skills
/skill-audit --all                                    # every skill in the repo
/skill-audit --installed                              # repo skills installed by agentic-library
```

`--installed` audits only the repo skills that are listed in your agentic-library catalog (`~/.agents/skills/agentic-library/library.yaml`) and installed from it, globally (`~/.agents/skills/`) or in this project (`.agents/skills/`). `scripts/installed-targets.py` works out the list on every run, and the report's run log names each skill it skipped and why. Without the catalog it stops with an error.

Names and paths both work. If you give no target, Claude asks which mode you want. It never starts a full run by itself.

## What it checks

| Check | Needs a key | Source |
|-------|-------------|--------|
| Loading per harness (Claude Code) | No | `scripts/tier-1-harness-check.sh` |
| Structure, quality score, security | No | `scripts/tier-1-validation-check.sh` |
| Broken references and missing MCP servers | No | `scripts/local-checks.py` |
| Duplicate skills | Yes | `scripts/tier-2-similarity-check.sh` |
| Estimated token cost of each skill | No | `scripts/local-checks.py` |
| Repeated content inside a skill | Yes | `scripts/tier-2-context-optimization-check.sh` |
| `settings.json` drift, permissions, hooks, MCP servers, `CLAUDE.md` | No | Local code, run once per run |

README files (`README*`, at any depth) are left out of the validation, repeated-content and duplicate-skill checks, because they are written for people rather than the agent. Local build and test output (`node_modules`, `.pytest_cache`, `__pycache__`) is left out too.

The checks marked "Yes" need an OpenRouter key in `ORCA_OPENROUTER_API_KEY` or `OPENROUTER_API_KEY`. Without a key, those sections show "not run" and the rest continue.

## Output

One self-contained HTML file at `../skills-reports/audit-<date>.html`, next to the repo. It holds a scorecard, a per-skill table, config findings, recommendations sorted by severity, and the run log. Script reports and logs go to `../skills-reports/`. The layout is fixed: `assets/report-template.html` holds the page and `scripts/build-report.py` fills it from a JSON data file, so every report looks the same.

## Scripts

The four `scripts/tier-*` scripts and `scripts/local-checks.py` also work on their own; the `tier-*` scripts share helpers in `scripts/lib.sh`. Run them from the repo root:

```bash
efficiency/skill-audit/scripts/tier-1-harness-check.sh --all --strict
efficiency/skill-audit/scripts/tier-1-validation-check.sh generate-readme
efficiency/skill-audit/scripts/tier-2-context-optimization-check.sh --all
efficiency/skill-audit/scripts/tier-2-similarity-check.sh
python3 -I efficiency/skill-audit/scripts/local-checks.py --all
python3 -I efficiency/skill-audit/scripts/installed-targets.py   # targets for --installed, as JSON   # run from the repo when using an installed copy, or add --repo DIR --source owner/repo
```

## Requirements

- `skillevaluator` on your `PATH`, installed with its `tier2` and `security` extras: `uv tool install --force "skillevaluator[tier2,security]"`. Without them the OpenRouter checks fail (no `openai` package) and pip-audit is skipped
- `python3` (standard library only) for `scripts/local-checks.py` and `scripts/installed-targets.py`
- agentic-library and its `library.yaml` catalog, for `--installed` only
- The `html-artifacts` skill, to build the report
- An OpenRouter key for the two Tier 2 checks (optional)
