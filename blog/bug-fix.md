---
title: "Fix a triaged Jira bug with tests, reports and no surprises"
skill: bug-fix
domain: bugfix
version: 1.0.1
date: 2026-12-18
---

# Fix a triaged Jira bug with tests, reports and no surprises

**bug-fix** is a skill for teams that track bugs in Jira, a tool for managing defects and work items. A skill is a set of instructions that a coding agent follows. **bug-fix** applies a proposed fix, proves it with a test, updates the triage reports and leaves you in charge of saving the work.

## The problem

Finding the cause of a bug is only half the job. Once a triage report (a document explaining why a bug happens and how to fix it) is ready, a developer still has to apply the change safely.

Under pressure, small steps get missed. You must avoid editing a protected branch, which is a shared line of work in git, the tool that tracks file history. You must confirm the code still matches the report, run existing tests first, add a new test, apply the fix, update both reports and draft a note for Jira.

Some tickets also have open questions. When one part is ready and another waits on an answer, tracking what is done and what is still blocked gets messy fast.

## What the skill does

**bug-fix** carries out the fix proposed by `bug-triage`, one part at a time. It checks the repository, which is the folder of project files tracked by git, before touching any file. It never makes a commit (a saved change in git) and never posts to Jira.

In a normal run, **bug-fix**:

- runs your project's tests before editing, so pre-existing failures are separated from new ones
- adds a regression test, which is an automated check that confirms a bug stays fixed, showing it fail before the fix and pass after
- edits only paths allowed by `.bugfix/profile.md`, a project profile listing protected branches, editable paths and test commands
- updates both triage reports: the developer report and the plain-language request for QA, meaning Quality Assurance testers
- writes a commit script naming each changed file for you to review and run, plus a draft Jira comment in the reply only

## An example

This example is made up, to show how a run goes. Say `bug-triage` wrote two reports for ticket `PROJ-123`. Part A is ready, and part B waits on an open question. You switch to a working branch and type:

```text
/bug-fix PROJ-123
```

1. **bug-fix** reads `.bugfix/profile.md` and both reports. It checks that your branch is not protected, the target files are clean and the report still matches the code.
2. It runs your tests to record a baseline, which is the starting result before any edits.
3. Before editing any file, `scripts/edits.py` saves a copy in a temporary folder.
4. For part A, it writes a regression test, sees it fail for the reported reason, applies the fix and confirms the test passes.
5. It skips part B because its question is unanswered, and marks it blocked in both reports.
6. It re-runs all tests, updates both reports, writes a commit hand-off script and shows a draft Jira comment in the reply.

Once you have the answer, run **bug-fix** again with the answer and its source:

```text
/bug-fix PROJ-123 question 1: yes (BA email, 2026-03-14)
```

The second run skips part A and fixes only part B.

## What you need first

- Two triage reports for the ticket from `bug-triage`.
- A project profile at `.bugfix/profile.md` with protected branches, editable paths and test commands.
- A git branch that is not protected.
- Python 3 installed.
- Optional helpers (**bug-fix** works without them and says what it skipped): `code-graph`, graphify, `knowledge-graph`, `plain-english-docs`, `testing-runbook-creator`, `commit-changes` and `jira-comment`.

## How to use it

1. Link the skill into Claude Code, assuming you cloned this repo to `~/Projects/skills`:
   ```bash
   ln -s ~/Projects/skills/bugfix/bug-fix ~/.claude/skills/bug-fix
   ```
   If `~/.claude/skills` does not exist, create it first and run the command again.
2. In your project, switch to a branch that is not protected.
   If your branch is protected, **bug-fix** stops and prints the `git switch` command you need.
3. Type `/bug-fix PROJ-123` or ask "fix PROJ-123".
   If either triage report is missing, **bug-fix** stops and tells you to run `bug-triage` first.

## Things to know

- **bug-fix** never commits, pushes, stashes, resets or creates branches. You review the changes and run the commit script yourself.
- It never starts services, deploys code or writes to Jira. Checks run offline, and the draft comment appears only in the reply.
- On any stop, such as stale report lines or a wrong proposed fix, it undoes every file it changed and saves the removed changes in a temporary folder. Files your build or test tools created are listed, not deleted.
- It asks before changing a part that cannot have a failing test, before continuing when report status is past In Progress, and when a blocker needs an answer with its source.

## Learn more

- Skill folder: `bugfix/bug-fix/`
- Skills repo on GitHub: https://github.com/bkbatchelor/skills
- This skill on GitHub: https://github.com/bkbatchelor/skills/tree/main/bugfix/bug-fix
- README section: `README.md`, "**bug-fix**" under Skill Details
