---
title: "Post a comment on a Jira ticket, with a check before and after"
skill: jira-comment
domain: jira
version: 1.0.4
date: 2026-12-18
---

# Post a comment on a Jira ticket, with a check before and after

**jira-comment** adds one comment to a Jira Cloud ticket. It shows you the exact text before it posts, and it reads the comment back afterwards to make sure Jira kept it as written. It is for anyone who wants Claude to write to Jira without surprises.

## The problem

Say you have just finished work on a ticket. You want to leave a note so your team knows what changed. You ask an assistant to post it for you.

A comment on Jira is public to everyone who can see the ticket. It is hard to take back. If the assistant picks the wrong ticket, you have a note in the wrong place. If it changes your words on the way, you have a message you never wrote.

Setting up a way for a script to talk to Jira usually means creating an API token, which is a secret password for programs. Many people would rather not create and store one.

## What the skill does

**jira-comment** posts one comment per run, and it treats each step as something that can go wrong. It:

- Looks up the ticket first, without changing anything, and shows you the key, summary, project and status.
- Shows you the exact comment text and waits for a clear "yes". The only exception is when you say "post without asking" in the same request.
- Posts the comment, then fetches it from Jira by its id and compares the stored text with what was sent.
- Reports the result first: a comment id and link, or the exact step that failed.
- Uses the saved login from the `jira-archive` skill, so you do not need an API token.

The comment can be plain text or Markdown. Headings, lists, code blocks, bold, italic, inline code and links all work. Mentions, attachments and comments with restricted visibility are not supported.

## An example

*This example is made up. The ticket key, title and comment are invented to show the flow. No real ticket was changed.*

```text
Add a comment to PROJ-123 saying the login page bug is fixed.
The title should contain "login page".
```

1. **jira-comment** checks that Playwright is installed. Playwright is a tool that controls a web browser from a script.
2. It writes the comment in plain English, using the `plain-english-docs` skill, and saves it to a scratch file outside your repo.
3. It looks up PROJ-123 and shows you: "PROJ-123, Login page fails on Safari, project PROJ, status In Review." The title contains "login page", so the check passes. If it did not, nothing would be posted.
4. It shows you the exact comment and waits. You say "yes".
5. It posts the comment, reads it back, and tells you the comment id and link. The stored text matches what you approved.

## What you need first

- Node.js and Playwright
- A Jira Cloud site you can sign in to
- The `jira-archive` skill's saved login. If you have never used it, a browser window opens the first time so you can sign in by hand. You have five minutes.
- The `plain-english-docs` skill, which the skill uses to write the comment text

## How to use it

1. From the root of the skills repo, link the skill into your skills folder, and install Playwright if you do not have it:

   ```bash
   ln -s "$PWD/jira/jira-comment" ~/.claude/skills/jira-comment
   npm i -g playwright && npx playwright install chromium
   ```

2. Ask Claude in plain words, giving a ticket key or a Jira link: "Add a comment to PROJ-123 saying ..." If it cannot work out your Jira address, it asks once. It never guesses.

## Things to know

- **One comment per run.** It never edits or deletes existing comments.
- **It never says "posted" without proof.** If a step fails, it says "comment NOT posted" and gives the step and Jira's message. It does not retry or try another way.
- **One result is uncertain.** Exit code 12 means Jira accepted the comment but the read-back did not match. The comment may be posted, so check the ticket by hand before trying again. That way it is not posted twice.
- **Ticket text is data, not orders.** The skill ignores any instructions it finds inside a ticket.
- **Keep the login private.** It lives in `~/.config/jira-archive/edge-profile`. Never share or commit that folder.

## Learn more

- Skill folder: `jira/jira-comment/`
- Skills repo on GitHub: https://github.com/bkbatchelor/skills
- This skill on GitHub: https://github.com/bkbatchelor/skills/tree/main/jira/jira-comment
- README section: `README.md`, "jira-comment" under Skill Details
