# bug-resolution

Works out how a resolved bug was actually fixed, from the ticket and the git history. It changes no code.

You get:

- a DEV resolution report, where every claim says how sure it is and what it rests on
- a QA resolution request in plain language
- a draft Jira comment in the reply, for you to post. The skill never posts to Jira.

A ticket marked Closed or Done does not count as proof of a fix.

## Intro video

A 2 minute 13 second introduction with voice-over: how the skill works, what you need, two made-up examples and what it is not for.

https://github.com/user-attachments/assets/c7fb08e3-59f4-43d8-959b-b99a9058caf2

## Blog post

A plain-English explanation of the skill: [Find out how a bug was really fixed, not just that it was closed](../../blog/bug-resolution.md).

## Before you start

1. Save a copy of the ticket with `jira-archive`, into the ticket folder your project uses. A manual ticket export also works.
2. Add a project profile at `.bugfix/profile.md`. It names your folders, branches and checks. See [the made-up example](references/profile-example.md). If you have none, the skill offers to draft one and saves it only after you approve it.

## Use it

| To do this | Type |
|---|---|
| Report on one bug | `/bug-resolution PROJ-123` |
| Report on several bugs at once | `/bug-resolution PROJ-123 PROJ-124` |
| Also re-run that bug's regression tests | `/bug-resolution PROJ-123 verify` |

You can add notes and files after the keys. Asking in plain words, such as "and re-run the tests", works like `verify`. The skill shows the test commands and waits for your yes before it runs them.

Running it again updates the same two reports and adds a line saying what changed. It keeps notes and ticks you added by hand, and flags any that the new evidence contradicts. It never edits triage reports.

If a ticket is still in the open ticket folder, the skill carries on and says so.

With several keys, the skill first asks whether to use one helper agent per ticket, which costs more. Say "use sub-agents" in your request to skip the question. With your yes, at most 4 helpers run at a time; otherwise the tickets are handled one at a time. Either way you get one summary.

It lets the agent run a few read-only commands without asking first, such as `git log` and code index searches. You are asked to approve other steps, such as saving the reports.

## Optional helpers

The skill still works without these, and says what it skipped.

| Helper | Used for |
|---|---|
| `heavy-file-ingestion` | Reading PDF, Word and Excel attachments |
| `code-graph` | Questions about the code |
| graphify | Questions about project documents, when they are up to date |
| `knowledge-graph` | Checking whether those documents are up to date |
| `plain-english-docs` | Writing the QA request and draft comment |
| `testing-runbook-creator` | Reading how the project is tested |
| `jira-comment` | Posting the draft comment, if you choose to |
| `pdftoppm` and `tesseract` | Reading scanned PDFs |

## Install

```bash
ln -s ~/Projects/skills/bugfix/bug-resolution ~/.claude/skills/bug-resolution
```

The path assumes you cloned this repo to `~/Projects/skills`.

## Contents

| Path | Purpose |
|------|---------|
| `SKILL.md` | The instructions: intake, evidence, re-runs, reports, batch mode and limits |
| `references/` | Shared rules, profile format and example, report contract, document-question rules, the two report templates and the Jira comment template. Copied by `bugfix/sync.py`; do not edit them here |
