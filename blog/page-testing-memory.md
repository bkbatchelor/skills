---
title: "Check any web page without re-explaining your app"
skill: page-testing-memory
domain: testing
version: 1.1.4
date: 2026-12-18
---

# Check any web page without re-explaining your app

**page-testing-memory** is a skill that gives an AI coding agent a repeatable process for checking web pages while keeping app details in each project's own testing document. It is for anyone checking a web page, form, or user interface without repeating setup details every session.

## The problem

You change a web page and ask your coding agent to check it. The agent opens the page, clicks one button, and calls it done. It misses empty lists, slow networks, and phone screens.

The next week, you ask it to check another page in the same project. The agent forgets how to start the local app, which placeholder account to sign in with, and which button label to click. You spend ten minutes re-explaining the same setup.

Saving those app details in a global prompt breaks as soon as you switch projects. A page address or test account from one app makes no sense in another. Testing habits should travel across projects, while app facts stay inside each project.

## What the skill does

A skill is a set of instructions that a coding agent follows. **page-testing-memory** splits web QA (quality assurance, which means checking that a page works before users see it) in two. The skill holds the general process. The project's testing runbook (a local document in a repository, which is a folder of project files that Git tracks) holds every fact about that app.

When you ask your agent to verify a UI (user interface, the part of an app that people see and use), **page-testing-memory** does five things:

- **Reads the runbook first.** It looks up the start command, routes (page addresses), placeholder accounts, and selectors (labels a test uses to find an element).
- **Checks page states and forms.** It inspects empty, loaded, error, and loading views, then tries valid inputs, invalid inputs, edge cases such as long text or double clicks, and keyboard navigation.
- **Tests login boundaries.** It checks logged-out access, lower-privilege roles, expired sessions, and changing an ID in the URL so another user's data never appears.
- **Checks screen widths and saves screenshots.** It tests four default breakpoints (screen widths where the layout changes): 375, 768, 1024, and 1440 pixels, and saves named screenshots to a temporary folder.
- **Writes new facts down immediately.** When the agent learns a selector, seed data (test data loaded before a test starts), cleanup step, or quirk, it updates the runbook right away.

## An example

This example is made up. The app, route, and findings are invented to show how **page-testing-memory** works.

Say you updated an orders page in a local shop app and type:

```text
QA the /orders page after the filter change and take screenshots.
```

1. The agent opens the testing runbook and sees no entry for `/orders`. It starts the local app and records the start command under Prerequisites / seed.
2. Using browser automation (a tool that drives a web page automatically), it checks empty, loaded, error, and loading states, then tests the filter form with valid text, empty input, long text, and a double click on Submit.
3. It checks that signing out redirects away from `/orders` with no data flash, and that changing an order ID in the URL never exposes another user's order.
4. It saves screenshots at 375, 768, 1024, and 1440 pixels, such as `orders-empty-375.png`, in a temporary folder. It spots a clipped filter bar at 375 pixels and logs that bug under Known defects, along with the selectors and cleanup steps it learned.
5. It reports pass, fail, or not tested for each state, form case, permission check, and screen width, with screenshot paths.

## What you need first

- The `testing-runbook-creator` skill. It decides where the runbook lives, its entry format, and the no-secrets rule.
- Browser automation in the project you are testing, such as Playwright or headless Chromium (Chrome running without a visible window). **page-testing-memory** uses whichever tool works in that repo.
- A local or non-production copy of the web app.

## How to use it

1. In a terminal at the root of the skills repository, run:

   ```bash
   ln -s "$PWD/testing/page-testing-memory" ~/.claude/skills/page-testing-memory
   ```

   This creates a symlink (a shortcut that makes the skill appear in `~/.claude/skills/` without copying it). You can copy the folder there instead. If the skill does not appear after you restart your agent, run `ls -l ~/.claude/skills/page-testing-memory` and check that it points to a folder with `SKILL.md`.

2. Ask your coding agent to QA, verify, smoke-test, or screenshot a web page or UI component. **page-testing-memory** starts on its own.

## Things to know

- **page-testing-memory** skips work with no rendered page, such as API-only (back-end data request), command-line, or unit-test tasks.
- It runs only against local or non-production environments, never production, and uses placeholder accounts only. It never writes real passwords or user data into the runbook or screenshots.
- It documents destructive actions in the runbook, but will not run one without your approval in that session.
- It edits the runbook in your working folder and saves screenshots to a temporary or scratchpad folder. It never commits the runbook unless asked, or commits screenshots unless the runbook says the repo keeps evidence.

## Learn more

- Skill folder: `testing/page-testing-memory/`
- Skills repo on GitHub: https://github.com/bkbatchelor/skills
- This skill on GitHub: https://github.com/bkbatchelor/skills/tree/main/testing/page-testing-memory
- README section: `README.md`, "page-testing-memory" under Skill Details
