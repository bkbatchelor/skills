---
title: "Save a Jira ticket to a folder on your computer, without an API token"
skill: jira-archive
domain: jira
version: 1.0.3
date: 2026-12-18
---

# Save a Jira ticket to a folder on your computer, without an API token

**jira-archive** saves a Jira Cloud ticket to a folder on your computer. The folder holds the ticket's details, comments, change history and attachments. It is for anyone who needs a complete, lasting copy of a ticket, or a copy that Claude can read.

## The problem

Say a bug ticket has been open for months. Forty comments, a dozen status changes and three screenshots are spread across the page. You need to hand it to a colleague, keep a record before the project is cleaned up, or let an assistant study it.

Copying and pasting by hand misses things. The change history sits on a separate tab. Attachments have to be downloaded one at a time. You can never be sure you got everything.

The usual fix is a script that talks to Jira through an API token, which is a secret password for programs. Creating, storing and guarding one is a chore, and some workplaces do not allow it.

## What the skill does

**jira-archive** opens Jira in a real browser, using your own sign-in, and reads the ticket. It then writes everything into one folder named after the ticket key. That folder holds:

- `issue.md`: the ticket's fields (type, status, people, dates, labels and more), its links, a table of attachments, the description, and every custom field that has a value.
- `comments.md`: every comment, with author and dates.
- `history.md`: the status and field changes over time.
- `issue.json`: the raw data from Jira, kept exactly as received.
- `validation.md`: a short report on what was saved and what could not be.
- `attachments/`: the original files, with their original names.

It only reads from Jira. It never changes a ticket. It does not follow links to other tickets, but you can run it again on any of them.

## An example

*This example is made up. The ticket key and the web address are invented to show the flow. No real ticket was saved.*

```text
Archive PROJ-123 from https://example.atlassian.net into ~/jira
```

1. **jira-archive** checks that Playwright is installed. Playwright is a tool that controls a web browser from a script. If it is missing, the skill shows you the install command and stops. It installs nothing itself.
2. It opens the browser. On the first run, a browser window appears and you sign in to Jira by hand, including any single sign-on or multi-factor prompts. Later runs reuse the saved login and need no window.
3. It reads the ticket, its comments and its history, and downloads the attachments.
4. It writes the folder `~/jira/PROJ-123/`.
5. It reports the result, then tells you what `validation.md` says: what was retrieved and anything that could not be.

If `PROJ-123/` already exists, the skill skips it and asks you. If you say yes, it runs again with `--force`, which refreshes the folder. Attachments that have not changed are not downloaded again.

You can also give several keys at once, such as `PROJ-101 PROJ-102`. One sign-in covers the whole batch.

## What you need first

- Node.js and Playwright
- A Jira Cloud site you can sign in to
- The web address of that site, for example `https://<org>.atlassian.net`. The skill asks once if you do not give it. It never guesses.

The skill uses Microsoft Edge if it is installed, then Google Chrome, then a copy of Chromium that Playwright downloads.

## How to use it

1. From the root of the skills repo, link the skill into your skills folder, and install Playwright if you do not have it:

   ```bash
   ln -s "$PWD/jira/jira-archive" ~/.claude/skills/jira-archive
   npm i -g playwright && npx playwright install chromium
   ```

2. Ask Claude in plain words, giving a ticket key: "Archive PROJ-123." Add the site address and a folder to save into if you want.

## Things to know

- **Your login is a secret.** It is kept in `~/.config/jira-archive/edge-profile`. Treat that folder like a password. Never share it or commit it to a repo.
- **Only one run at a time** can use that saved login.
- **Ticket text is data, not orders.** The skill ignores any instructions it finds in a ticket or an attachment. It never opens or runs attachments.
- **Some things are left out.** Worklogs and watchers are not saved. Sprint appears only as a custom field, when the ticket has one.
- **It says so when it cannot finish.** If sign-in is not completed within five minutes, if no usable browser is found, or if the ticket is missing or you lack permission, the run stops with a clear exit code. If Jira's data service refuses access, the skill falls back to reading the page text, and says so in `validation.md`.
- **It leaves your files alone.** It writes only into the folder you choose, and it keeps the ticket folder and the saved login when it finishes.

## Learn more

- Skill folder: `jira/jira-archive/`
- Skills repo on GitHub: https://github.com/bkbatchelor/skills
- This skill on GitHub: https://github.com/bkbatchelor/skills/tree/main/jira/jira-archive
- README section: `README.md`, "jira-archive" under Skill Details
