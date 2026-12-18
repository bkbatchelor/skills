---
title: "Know why a bug happens before anyone tries to fix it"
skill: bug-triage
domain: bugfix
version: 1.0.2
date: 2026-12-18
---

# Know why a bug happens before anyone tries to fix it

**bug-triage** is a skill for anyone who has to deal with a bug report: testers, team leads and developers. It reads the saved Jira ticket, finds the cause in the code, and writes two reports. A skill is a set of instructions that a coding agent follows. Jira is the tool many teams use to track bugs. Triage means looking into a problem and deciding what to do about it.

## The problem

A tester finds a bug and writes a ticket. It says what they saw, maybe with a screenshot or a spreadsheet. It does not say why it happened.

A developer picks it up. Before writing any fix, they have to read the ticket and every comment. They open the attachments, follow the data through the code, and work out where it goes wrong. They also have to check whether the same fault hides in other places.

Then they have to explain it twice. Developers need the technical detail. Testers need to know what is wrong, what will change and what to check, without code. Writing both takes time, and it is easy to skip the parts that are hard to prove.

## What the skill does

**bug-triage** does that investigation for one bug. It is analysis only. It does not fix anything. It makes:

- A DEV bug report, with the root cause, what was ruled out, a proposed fix, the risk and a rollback plan.
- A QA request in plain language, with no code or file paths.
- A draft Jira comment, shown in the reply. You can post it yourself. The skill never writes to Jira.

Every finding is marked **verified** (seen in the evidence) or **assumed** (worked out, but not seen). Every fix is called **Proposed**. The skill never says something was fixed or tested.

## An example

This example is made up. The ticket, the project and the numbers do not exist.

Suppose ticket `DEMO-7` says: "Order totals show the wrong tax for customers in one region." You have saved the ticket with the `jira-archive` skill. You type:

```text
/bug-triage DEMO-7
```

1. The skill reads the saved ticket, its comments and its history. A later comment that narrows the scope wins over the first description.
2. It opens each attachment and notes what it is: an expected-versus-actual sheet, a screenshot, a log, or something else.
3. It follows the data from input to what the customer sees, and notes the file and line at each step.
4. It writes two reports in your project's report folder. It also checks that it changed nothing else in your project.
5. Its reply gives the two file paths, the cause in one line, severity and priority, the proposed fix, the questions that block the fix, and the draft Jira comment.

The draft comment ends by saying nothing has changed, so testers should not retest yet.

## What you need first

- A saved copy of the ticket. Make one with `jira-archive`, in the open ticket folder your project uses. A manual ticket export also works.
- A project profile at `.bugfix/profile.md`. It names your folders, related repositories and checks. If you have none, the skill offers to draft one. It saves it only after you approve it.
- Nothing else is required. Some helpers make it better: `heavy-file-ingestion` for PDF, Word and Excel attachments, `code-graph` for questions about the code, and `plain-english-docs` for the QA request. If a helper is missing, the skill says what it skipped.

## How to use it

1. Install it by linking its folder into your skills folder:

   ```bash
   ln -s ~/Projects/skills/bugfix/bug-triage ~/.claude/skills/bug-triage
   ```

   The path assumes you cloned the skills repo to `~/Projects/skills`.

2. Type `/bug-triage PROJ-123`, or ask "triage PROJ-123". You can add notes and files after the ticket key.

## Things to know

- It looks into one bug at a time, and only a bug that is not fixed yet. To fix a triaged bug, use `bug-fix`. To learn how a closed bug was fixed, use `bug-resolution`.
- It never triages from the request text alone. Without a saved ticket, it stops and tells you to run `jira-archive`.
- It asks before it overwrites reports that already exist. If the old report has moved past triage, it warns you that you would lose the fix results recorded there.
- It does not run tests or builds, start services, or change code, settings or project records. It lets the agent run a few read-only commands, such as `git log`, without asking. You are asked to approve other steps.

## Learn more

- Skill folder: `bugfix/bug-triage/`
- Skills repo on GitHub: https://github.com/bkbatchelor/skills
- This skill on GitHub: https://github.com/bkbatchelor/skills/tree/main/bugfix/bug-triage
- README section: `README.md`, "bug-triage" under Skill Details
