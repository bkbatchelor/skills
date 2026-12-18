# page-testing-memory

Sets out the general process for QA (quality assurance, which means checking that a page works before users see it) on any web page or UI. A UI is the part of an app that people see and use.

Facts about one page never go in this skill. They go in the repo's testing runbook, a document that records how to test that repo.

## Intro video

A 2 minute 9 second introduction with voice-over: what the skill does, how it works and what you get.

https://github.com/user-attachments/assets/47c217a4-7330-49af-87b9-ed482ed1dcb3

## Blog post

A longer plain-English write-up of what the skill does, with a made-up worked example: [Check any web page without re-explaining your app](../../blog/page-testing-memory.md).

## Install

Symlink this folder into your agent's skills folder. A symlink is a shortcut that makes the skill appear there without copying it. Run this in a terminal from the root of this repo:

```bash
ln -s "$PWD/testing/page-testing-memory" ~/.claude/skills/page-testing-memory
```

You can also copy the folder there instead of making a symlink.

## Usage

Ask Claude to QA, verify, or screenshot a page. The skill starts on its own. It works with `testing-runbook-creator`, which decides where the runbook lives and how its entries are formatted.

## What lives where

- **This skill:** the QA process, the states and inputs to try, the default screen widths (breakpoints, where the layout changes), and the pass or fail decisions.
- **Repo runbook:** routes (page addresses), selectors (the labels a test uses to find an element), test accounts (placeholder logins, not real ones), seed data (test data loaded before a test starts), cleanup steps, and quirks (odd behavior to know about).
