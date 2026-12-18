# bug-triage

Looks into one Jira bug and writes up what it finds. It changes no code.

You get:

- a DEV bug report, with the root cause and a proposed fix
- a QA request in plain language
- a draft Jira comment in the reply, for you to post. The skill never posts to Jira.

## Intro video

A 2 minute 26 second introduction with voice-over: how a run works, what you need, what you get, two made-up examples and what it is not for.

https://github.com/user-attachments/assets/eba5b8fe-0a2c-4a15-86fe-44949f6eb529

## Blog post

A plain-English explanation of the skill: [Know why a bug happens before anyone tries to fix it](../../blog/bug-triage.md).

## Before you start

1. Save a copy of the ticket with `jira-archive`, into the open ticket folder your project uses. A manual ticket export also works.
2. Add a project profile at `.bugfix/profile.md`. It names your folders, branches and checks. See [the made-up example](references/profile-example.md). If you have none, the skill offers to draft one and saves it only after you approve it.

## Use it

Type `/bug-triage PROJ-123`, or ask "triage PROJ-123". You can add notes and files after the key.

The skill asks before it overwrites reports that already exist.

It lets the agent run a few read-only commands without asking first, such as `git log` and code index searches. You are asked to approve other steps, such as saving the reports.

## Optional helpers

The skill still works without these, and says what it skipped.

| Helper | Used for |
|---|---|
| `heavy-file-ingestion` | Reading PDF, Word and Excel attachments |
| `code-graph` | Questions about the code |
| `knowledge-graph` | Checking whether those documents are up to date |
| `plain-english-docs` | Writing the QA request |
| `testing-runbook-creator` | Reading how the project is tested |
| `pdftoppm` and `tesseract` | Reading scanned PDFs |

## Install

```bash
ln -s ~/Projects/skills/bugfix/bug-triage ~/.claude/skills/bug-triage
```

The path assumes you cloned this repo to `~/Projects/skills`.

## Contents

| Path | Purpose |
|------|---------|
| `SKILL.md` | The instructions: intake, tracing, analysis, reports and limits |
| `references/` | Shared rules, profile format and example, report contract, document-question rules and the two report templates. Copied from `bugfix/_shared/`; do not edit them here |
