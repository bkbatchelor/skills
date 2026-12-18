---
title: "Never relearn how to test your project"
skill: testing-runbook-creator
domain: testing
version: 1.1.3
date: 2026-12-18
---

# Never relearn how to test your project

**testing-runbook-creator** keeps a testing runbook inside your project so your coding agent never has to figure out how to test the same feature twice. A runbook is a document with the exact steps, commands and expected output for testing a project. This skill is for anyone who tests or debugs software with an AI coding agent.

## The problem

You start a new session and ask your coding agent to check a bug fix. Ten minutes pass while it hunts for the test command, misses a service that needs to run first, and guesses three times before finding what works.

Two weeks later, a new session starts. The agent has no memory of last time and repeats the same trial and error. Old testing notes do not help when nobody updated them after a command changed.

Every test run teaches you something useful: the command, the sample data, what passing looks like, and which steps are safe. Without one place to save those facts, they disappear when the session ends.

## What the skill does

A skill is a set of instructions that a coding agent follows. **testing-runbook-creator** activates whenever the agent runs or observes your software, including running tests, checking a web page or web service, reproducing a bug, or trying a script. You do not need to mention a runbook.

It keeps one runbook in your repository (a project folder tracked by Git). If a testing doc such as `TESTING.md` or `docs/testing.md` already exists, the skill uses it. Otherwise, it creates `docs/testing-runbook.md` on its first discovery, or `TESTING-RUNBOOK.md` at the repo root when there is no `docs/` folder.

The skill follows four rules:

- **Read first.** Before running anything, the agent opens the runbook and follows the saved steps instead of guessing.
- **Update when reality differs.** When a step fails or command output changes, the agent fixes the entry right away and updates the `Last verified` date and Git commit (a saved snapshot of changes in Git).
- **Record as you go.** As soon as a command works or a surprise appears, the agent saves it in small edits with real trimmed output.
- **Record only what is reusable.** Routine checks stay in one shared entry rather than a log of every run. Each workflow entry uses ten fields: Scope, Last verified, Prerequisites / seed, Steps, Safe actions, Destructive actions, Verification, Cleanup, Known defects and Gotchas.

## An example

This example is made up. The project, command and output are invented to show how the skill works.

Suppose you ask your coding agent to smoke-test (run a quick check that the basics work) the login flow of a local web app:

```text
Smoke-test the login flow on the local app and verify a seeded user can sign in.
```

1. The agent checks the repository for an existing testing doc. Finding none, it waits for verified steps before creating `docs/testing-runbook.md`.
2. It starts the app, loads seed data (sample data loaded so tests have something to work with), and runs a login check. The check fails until an environment variable (a named setting stored outside the code) called `AUTH_MODE` is set to `local`.
3. Once the check passes, the agent creates `docs/testing-runbook.md` with an index and a `## Login flow` entry. It records `AUTH_MODE=local` under **Prerequisites / seed**, read-only checks under **Safe actions**, wiping the test database under **Destructive actions**, the exact command and trimmed output under **Verification**, plus **Cleanup** and **Gotchas**.
4. In its final reply, the agent tells you it created `docs/testing-runbook.md` and what it added, without committing it.

## What you need first

- A coding agent that can load Markdown skills.
- A project repository to test in.
- Nothing else. No extra tools, accounts or API keys are needed.

## How to use it

1. In a terminal, open the root of the skills repository and create a symlink (a shortcut that points to another folder without copying it):

   ```bash
   ln -s "$PWD/testing/testing-runbook-creator" ~/.claude/skills/testing-runbook-creator
   ```

   If the terminal prints `No such file or directory`, `~/.claude/skills` does not exist yet. Run `mkdir -p ~/.claude/skills`, then run the symlink command again.

2. Ask your coding agent to test, verify, smoke-test or debug something in your project. **testing-runbook-creator** starts automatically whenever the task runs or observes your software.

## Things to know

- **No secrets in the runbook.** The runbook is meant to be committed, so the skill never writes passwords, tokens, keys or real user data. It names the environment variable and uses placeholder or seed accounts.
- **Destructive steps need approval.** The skill flags actions that delete data, change shared state, cost money or touch production, and will not run them without your approval in that session.
- **It never commits on its own.** The skill edits the runbook in your working tree (the live files on your computer before they are committed) and tells you what changed.
- **It skips pure reading and editing.** When nothing is run or observed, it stays inactive. After a merge, it runs the entry's **Cleanup** steps for what it created and keeps the runbook.

## Learn more

- Skill folder: `testing/testing-runbook-creator/`
- Skills repo on GitHub: https://github.com/bkbatchelor/skills
- This skill on GitHub: https://github.com/bkbatchelor/skills/tree/main/testing/testing-runbook-creator
- README section: `README.md`, "testing-runbook-creator" under Skill Details
