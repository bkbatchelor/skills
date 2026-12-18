---
title: "Get a long answer as one web page you can keep and share"
skill: html-artifacts
domain: docs
version: 1.1.8
date: 2026-12-18
---

# Get a long answer as one web page you can keep and share

**html-artifacts** is a skill, which is a set of instructions for a coding agent. It turns long or visual answers into one web page file, so you read a clean page instead of a wall of chat text. It is for anyone who asks an AI assistant for plans, reports or comparisons.

## The problem

Say you ask your assistant to compare three tools and recommend one. The reply comes back as a long block of text. There is a table with six columns that wraps in odd places. There is a list of caveats, and a timeline described in sentences.

You read it once and scroll back up to find one number. You want to send it to a colleague, but copying it out of a chat window ruins the layout. A week later you cannot find it.

Chat is good for short answers. It is poor for anything dense, anything with a diagram, or anything worth keeping. You need that kind of answer in a form you can open, print and share.

## What the skill does

**html-artifacts** puts the dense answer in one HTML file. HTML is the format web pages use, so any browser can open the file. Your chat gets a short summary and the path to the file.

The skill:

- makes the page when you ask for a plan, report, explainer, review summary, comparison, timeline, diagram, walkthrough or dashboard
- offers a page in one line when a chat answer would run past about 40 lines or hold a table wider than 3 columns, and writes nothing until you say yes
- builds one file that holds its own styles and scripts, loads nothing from the internet, and shows all of its content even when JavaScript is turned off
- uses one fixed look, called the house style: teal on dark slate by default, with a light theme that follows your computer's setting and a button to switch
- renders the page in a browser and checks screenshots before it tells you the page is done

It skips short answers and code edits. If you want a Word file, a PowerPoint file, a PDF or an SVG image, it steps aside.

## An example

This example is made up, to show the shape of a run. Say you type:

```text
Compare three note-taking apps for a small team and give me a report.
```

1. The skill sees an explicit request for a comparison and a report, so it starts from its template page and picks the comparison table pattern. The table has the apps as columns and your criteria as rows. A short summary card comes before the detail.
2. It saves the file as `~/artifacts/2026-12-18-note-taking-apps.html`. If your request is clearly about one project, it saves to `./artifacts/` in that project instead.
3. It runs a check script that takes four full-height screenshots: a wide screen and a phone-sized screen, each in the normal theme and in dark. The script also fails if the page prints errors or tries to load anything from outside.
4. Claude reads the four screenshots, looking for things like text that overflows on the phone-sized view or low contrast. It fixes any problem and runs the check again.
5. It opens the page in your browser. In chat you get the full path to the file, a one or two sentence summary, and what the check covered.

The skill's rules say it must not invent numbers or sources to fill a layout. If your comparison needs a figure that nobody gave it, the page should not make one up.

## What you need first

- Chromium or Chrome, a web browser. The check step uses it to take screenshots. The skill looks for a command named `chromium`, `chromium-browser` or `google-chrome`.

Without one of those, the skill still makes the page. It then says it could not verify how the page looks, and does not claim success.

## How to use it

1. Install it. In Claude Code, type this in the chat:

   ```text
   /agentic-library use html-artifacts
   ```

2. Ask for a plan, report, comparison, timeline, diagram, walkthrough or dashboard in plain words. If you only want one for something long you already asked, say yes when it offers.

To check a page yourself, run `scripts/verify.sh` with the path to the file. It saves the screenshots in a `.shots/` folder beside the file.

## Things to know

- It is not a charting tool. The skill's description rules out numeric charts that need a charting library.
- The look is fixed. Pages follow the house style, so do not expect each one to match your own brand.
- It never reaches out to the internet when you open a page. The fonts are Inter and JetBrains Mono, but if your computer lacks them the page uses fonts that it does have.
- The skill removes the `.shots/` screenshots when it finishes, unless you ask to keep them.

## Learn more

- Skill folder: `docs/html-artifacts/`
- Skills repo on GitHub: https://github.com/bkbatchelor/skills
- This skill on GitHub: https://github.com/bkbatchelor/skills/tree/main/docs/html-artifacts
- README section: `README.md`, "html-artifacts" under Skill Details
