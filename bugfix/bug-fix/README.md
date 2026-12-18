# bug-fix

Fixes a bug that `bug-triage` has already looked into. It never commits.

You get:

- the fix the triage report proposed, left uncommitted in your project
- a regression test that failed before the fix and passes after it
- both triage reports, updated with what was done
- a commit script for you to read and run
- a draft Jira comment in the reply, for you to post. The skill never posts to Jira.

## Intro video

A 2 minute 12 second introduction with voice-over: how the skill works, what you need, two made-up examples and what it is not for.

https://github.com/user-attachments/assets/1d4e0659-b48e-4d47-a5e9-e53b905dc0ab

## Blog post

A longer plain-English write-up of what the skill does, with a made-up worked example: [Fix a triaged Jira bug with tests, reports and no surprises](../../blog/bug-fix.md).

## Before you start

1. Run `bug-triage` for the ticket. The skill stops without its two reports.
2. Fill in the project profile, `.bugfix/profile.md`. This skill needs the protected branches, the paths it may change and the test commands. See [the made-up example](references/profile-example.md).
3. Switch to a branch that is not protected. The skill does not create branches.
4. Have Python 3 installed.

## Use it

| To do this | Type |
|---|---|
| Fix a triaged bug | `/bug-fix PROJ-123` |
| Give the answer to an open question | `/bug-fix PROJ-123 question 1: yes (BA email, 2026-03-14)` |

Asking "fix PROJ-123" also works.

A part that waits on an unanswered question is left alone. Run the skill again once you have the answer; it does only the parts that are still open.

## When it stops

The skill stops if, for example, your branch is protected, the triage report no longer matches the code, or the proposed fix turns out to be wrong. A stop undoes everything that run changed. It saves what it removed to a temporary folder and tells you where.

Files that your own build or test commands create are listed, not deleted.

## Permissions

It lets the agent run a few read-only commands without asking first, such as `git log` and code index searches. Edits, tests and builds follow your normal permission settings.

## Optional helpers

The skill still works without these, and says what it skipped.

| Helper | Used for |
|---|---|
| `code-graph` | Checking the report against the code and finding similar bugs |
| graphify | Questions about project documents, when they are up to date |
| `knowledge-graph` | Checking whether those documents are up to date |
| `plain-english-docs` | Writing the QA request and draft comment |
| `testing-runbook-creator` | Reading and correcting the project's testing notes |
| `commit-changes` | Committing, if you ask for it yourself |
| `jira-comment` | Posting the draft comment, if you choose to |

## Install

```bash
ln -s ~/Projects/skills/bugfix/bug-fix ~/.claude/skills/bug-fix
```

The path assumes you cloned this repo to `~/Projects/skills`.

## Contents

| Path | Purpose |
|------|---------|
| `SKILL.md` | The instructions: checks before starting, the fix, stops, reports and limits |
| `scripts/edits.py` | Keeps a copy of each file before it is changed, and puts them back on a stop |
| `references/` | Shared rules, profile format and example, report contract and document-question rules. Copied from `bugfix/_shared/`; do not edit them here |
