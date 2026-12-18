---
title: "Test web pages in a real browser and back every result with proof"
skill: browser-qa
domain: testing
version: 1.0.3
date: 2026-12-18
---

# Test web pages in a real browser and back every result with proof

**browser-qa** opens your web page in Chrome, checks its layout, speed and behavior, and backs every finding with proof. It is for anyone who ships web changes and wants evidence instead of a guess.

## The problem

You finish a web page change. On your laptop it looks right, so you ask your coding assistant to check it. The assistant reads the code and says it looks fine.

Then someone opens the page on a phone. A table spills past the edge and forces sideways scrolling. A button is too small to tap. On a mobile connection, the page loads slowly, and clicking a menu logs a hidden error.

Checking every screen size, speed score and log by hand takes time, so steps get skipped. Reading source code alone cannot show what happens in a real browser.

## What the skill does

**browser-qa** drives Chrome through Chrome DevTools MCP, a connector that lets Claude control Chrome. MCP (Model Context Protocol) is a standard way for tools to plug into Claude. Every result must include a screenshot, a number or a log excerpt. Without proof, **browser-qa** marks a check as not verified instead of passed.

It runs three checks and writes a short report:

- **Layout screenshots:** full-page shots at desktop (`1440x900`), tablet (`768x1024`) and mobile (`390x844`), plus a check for overflow (content wider than the screen that forces sideways scrolling).
- **Speed traces:** a trace (a recording of how a page loads and responds) on a throttled mobile setup, slowed down to imitate a phone on Fast 4G. It checks Google's Core Web Vitals, three speed and stability scores: LCP (largest contentful paint, when main content appears, 2.5 seconds or less), INP (interaction to next paint, response time to a click or tap, 200 milliseconds or less) and CLS (cumulative layout shift, how much the page jumps while loading, 0.1 or less).
- **Feature walkthroughs:** scripted clicks and key presses that check for console errors (errors logged by the page) and failed requests (files or calls that did not load).
- **Evidence and runbook notes:** screenshots and traces saved in a dated folder under `.browser-qa/` in your working folder, plus updates to the project's testing runbook (a document of test steps).

## An example

*This example is made up. The page, numbers and findings are invented to show the flow.*

```text
Verify localhost:3000/pricing on desktop, tablet and mobile, check mobile speed, and open the FAQ menu.
```

1. **browser-qa** reads the testing runbook for custom screen sizes or limits.
2. It opens the page in Chrome, resizes the viewport (visible screen area) to desktop, tablet and mobile, saves full-page screenshots and checks for overflow.
3. It runs a throttled mobile load trace for LCP and CLS, then records a trace while clicking an FAQ item for INP.
4. It opens the FAQ menu on a fresh load and checks console errors and failed requests.
5. It writes a report with Passed, Failed, Not verified and Runbook sections. In this made-up run, desktop and tablet pass with screenshots, LCP passes at 1.8 seconds of lab data (from a test browser, not real visitors), and mobile fails because the table overflows by 48 pixels, with a screenshot and steps to reproduce it.

## What you need first

- Chrome or Chromium on your computer
- Chrome DevTools MCP (`npx chrome-devtools-mcp@latest`) connected to Claude (Playwright MCP also works, without speed traces)
- The `page-testing-memory` skill (testing process) and `testing-runbook-creator` skill (runbook format)

## How to use it

1. Clone the repo, add a symlink (a shortcut into `~/.claude/skills/` without copying), and connect Chrome DevTools MCP if needed:

   ```bash
   git clone https://github.com/bkbatchelor/skills.git
   cd skills
   ln -s "$PWD/testing/browser-qa" ~/.claude/skills/browser-qa
   claude mcp add chrome-devtools -- npx chrome-devtools-mcp@latest
   ```

   Restart Claude and run `claude mcp list`. If `chrome-devtools` is not `Connected`, run the `claude mcp add` command again and restart.

2. Ask Claude to verify a page:

   ```text
   Audit http://localhost:3000/pricing for layout, speed and console errors.
   ```

   If the page cannot be reached, **browser-qa** lists it under Not verified. Start your local site and run the check again.

## Things to know

- **Read-only by default:** **browser-qa** scrolls, hovers, opens menus and runs traces. It never submits forms, changes data, or finishes purchases or deletions unless you approve each step. It skips live production sites unless asked.
- **No passwords stored:** It never types or saves credentials, cookies or session tokens. If login is needed, it opens the login page in Chrome and waits for you to sign in.
- **Lab data and unmeasured checks:** Speed numbers come from one throttled run, not real visitors. If a check cannot run, such as INP with nothing to click, it reports "not measured", never "passed".
- **Cleanup after merge:** After your change merges, **browser-qa** closes pages it opened and stops local test servers (dev servers) it started, while keeping saved evidence and runbook notes.

## Learn more

- Skill folder: `testing/browser-qa/`
- Skills repo on GitHub: https://github.com/bkbatchelor/skills
- This skill on GitHub: https://github.com/bkbatchelor/skills/tree/main/testing/browser-qa
- README section: `README.md`, "browser-qa" under Skill Details
