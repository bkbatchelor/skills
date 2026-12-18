---
title: "Check your skills and Claude setup, and get one report of ranked fixes"
skill: skill-audit
domain: efficiency
version: 1.4.7
date: 2026-12-18
---

# Check your skills and Claude setup, and get one report of ranked fixes

**skill-audit** looks over your agent skills and your Claude settings, then writes one report that lists what to fix. It never changes a file for you. It is for anyone who keeps a growing set of skills and wants to know if they are healthy.

## The problem

Imagine you have thirty skills. A skill is a folder of instructions that teaches Claude one job. Over a few months you add some, copy some, and rename others. You also change your Claude settings and your `CLAUDE.md` notes file along the way.

Things go quietly wrong. One skill points to a file that no longer exists. Two skills do almost the same job. A long description is read at the start of every session, so it uses up space you could spend on your real work. A setting names a tool you removed last month.

Nothing tells you about any of this. You could check each file by hand, but that takes hours, and you would likely miss something.

## What the skill does

**skill-audit** checks your skills and your Claude configuration, then puts every finding into one HTML report. It is read-only. The only file it writes is the report. Each fix is shown as a diff or as exact steps, and you decide whether to apply it.

It looks at:

- How each skill loads in the harness. The harness is the program that runs Claude and loads its skills. Each skill is marked pass, degraded or dropped.
- Structure and quality, with a score and a grade.
- Broken references, such as a file the text names that is missing, and mentions of tool servers (MCP servers) that are not set up.
- Estimated context cost: how many tokens (small chunks of text) each skill adds at the start of a session.
- Duplicate skills, and text repeated inside one skill. These two checks need an OpenRouter key.
- Your settings, permissions, hooks, MCP servers and `CLAUDE.md` files, once per run.

## An example

*This example is made up. The skill name, numbers and findings are invented to show the flow.*

```text
/skill-audit generate-readme commit-changes
```

1. **skill-audit** finds both skills and runs its checks on each. If one check fails, it records why and carries on.
2. It reads your Claude settings and notes files, but does not change them.
3. It writes a report named `audit-2026-12-18.html` in a `skills-reports` folder next to your repo.
4. You open the report. It shows a scorecard, one row per skill, your config findings, and a list of fixes from critical down to low.
5. In the made-up report, the top fix says a permission rule names a tool that is gone, and gives the exact line to delete. Nothing is deleted until you do it.

## What you need first

- `skillevaluator` installed with its extras: `uv tool install --force "skillevaluator[tier2,security]"`
- `python3`
- The `html-artifacts` skill, which builds the report
- An OpenRouter key, only if you want the duplicate and repeated-content checks (optional)
- agentic-library and its catalog file, only for the `--installed` option

## How to use it

1. Download the repo and link the skill into your skills folder:

   ```bash
   git clone https://github.com/bkbatchelor/skills.git
   cd skills
   ln -s "$PWD/efficiency/skill-audit" ~/.claude/skills/skill-audit
   ```

2. Ask Claude to run it. Pick one way to choose targets:

   ```text
   /skill-audit generate-readme
   /skill-audit --all
   /skill-audit --installed
   ```

   You can name one skill or several. `--all` covers every skill in the repo. `--installed` covers the repo skills you installed through agentic-library. If you give no target, Claude asks which you want.

## Things to know

- It never edits a skill or a config file. It lists fixes and waits for you.
- It never starts a full run by itself. A full run with the OpenRouter checks can cost money, so you must ask for `--all`.
- Without an OpenRouter key, the duplicate and repeated-content sections show "not run". The other checks still run.
- A possible broken reference is only a candidate. It may be an example path, so the skill confirms it before it reports it.
- If a value in your config looks like a secret, the report names the file and key only. It never copies the value.

## Learn more

- Skill folder: `efficiency/skill-audit/`
- Skills repo on GitHub: https://github.com/bkbatchelor/skills
- This skill on GitHub: https://github.com/bkbatchelor/skills/tree/main/efficiency/skill-audit
- README section: `README.md`, "skill-audit" under Skill Details
