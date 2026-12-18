---
title: "Find out how a bug was really fixed, not just that it was closed"
skill: bug-resolution
domain: bugfix
version: 1.0.1
date: 2026-12-18
---

# Find out how a bug was really fixed, not just that it was closed

**bug-resolution** is a skill for anyone who needs to know how a bug was fixed: testers, team leads and developers. It reads the saved Jira ticket and the git history, then writes two reports. A skill is a set of instructions that a coding agent follows. Jira is the tool many teams use to track bugs. Git is the tool that records every change to the code.

## The problem

A ticket says "Closed". A tester is about to check the fix and asks a simple question: what was changed? The ticket does not say. Comments say "fixed in the latest build" or "see the PR". The code change sits somewhere in the git history, mixed in with many others.

Closed does not mean fixed. A ticket can be closed because someone gave up, because another ticket covered it, or because the fix was planned and never built. Often a single change touches two tickets, and it is not clear which part belongs to which.

Finding the truth takes time. Someone has to read the ticket, search the history, read the code changes, and write down what they found. Then they have to explain it twice: once to developers in technical terms, and once to testers in plain words.

## What the skill does

**bug-resolution** rebuilds the story of a fix from the evidence it can find. It only reads. It changes no code, and it never posts to Jira or contacts any other outside service.

For each ticket it produces:

- A **DEV resolution report** for developers. Every claim in it carries a label and a reference to its source.
- A **QA resolution request** in plain language for testers. It says something is fixed or passed only when the DEV report confirms it.
- A **draft Jira comment** in the reply. You can post it yourself. The skill never does.

The labels are the heart of it. Each claim is marked **Confirmed** (the evidence says it directly), **Inferred** (a reasonable conclusion), **Unverified** or **Not Available**. A Closed, Resolved or Done status is never accepted as proof. The skill also never calls a proposed change "implemented" unless it finds a commit or another real artifact.

## An example

This example is made up. The ticket `PROJ-123` does not exist.

```text
/bug-resolution PROJ-123
```

1. The skill reads the saved copy of the ticket: the description, the comments, the history and any attachments.
2. It searches the git history for `PROJ-123`, reads each matching change, and notes which branches contain it.
3. It decides on a resolution status from the changes and the validation it found, never from the Jira status. If it finds no change that implements the fix, the status is "Implementation not confirmed".
4. It writes the two reports into the folder your project profile names. Anything it could not find becomes a listed gap, with a note on who could fill it.
5. In its reply you get the draft Jira comment, the report paths, one line on the root cause and the evidence gaps.

Add `verify` after the key to also re-run the bug's regression tests. A regression test checks that an old bug stays fixed. The skill shows you the exact commands first and waits for your yes.

## What you need first

- A saved copy of the ticket, made with the `jira-archive` skill. A manual ticket export also works.
- Git history for your project, and for any related projects named in your profile.
- A project profile at `.bugfix/profile.md`. It names your folders, branches and checks. If you have none, the skill offers to draft one and saves it only after you approve it.
- Optional helpers, such as `heavy-file-ingestion` for PDF and Word attachments and `plain-english-docs` for the QA text. Without them, the skill still works and says what it skipped.

## How to use it

1. Install it by linking its folder into your skills folder:
   `ln -s ~/Projects/skills/bugfix/bug-resolution ~/.claude/skills/bug-resolution`
   The path assumes you cloned the repo to `~/Projects/skills`.
2. Type `/bug-resolution PROJ-123`. Use several keys to report on several bugs at once. Notes and files can follow the keys.

With several keys, the skill asks whether to use one helper agent per ticket. That costs more. If you say yes, at most four run at a time. Either way, you get one summary.

## Things to know

- It changes nothing. It writes only the two reports per ticket and never edits triage reports or any code.
- Running it again updates the same two reports and adds a line saying what changed. It keeps notes and ticks you added by hand, and flags any that the new evidence contradicts.
- Deployment to a test or live environment counts as "Not Available" unless the skill finds proof.
- It asks before it re-runs tests, and you approve the exact commands first.
- If a ticket is still filed as open, the skill carries on and says so.

## Learn more

- Skill folder: `bugfix/bug-resolution/`
- Skills repo on GitHub: https://github.com/bkbatchelor/skills
- This skill on GitHub: https://github.com/bkbatchelor/skills/tree/main/bugfix/bug-resolution
- README section: `README.md`, "bug-resolution" under Skill Details
