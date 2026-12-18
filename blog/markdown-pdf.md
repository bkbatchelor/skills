---
title: "Turn a Markdown file into a PDF without sending it anywhere"
skill: markdown-pdf
domain: docs
version: 1.0.9
date: 2026-12-18
---

# Turn a Markdown file into a PDF without sending it anywhere

**markdown-pdf** is a skill, which is a set of instructions for a coding agent. It turns a Markdown file into a PDF, HTML, PNG or JPEG file, and it does all the work on your own computer. Nothing is sent to a server. It is for anyone who writes notes, reports or documentation in Markdown and needs a file to share or print.

## The problem

Markdown is a way of writing plain text with simple marks, such as `#` for a heading or `-` for a list item. Files usually end in `.md`. It is easy to write, but not everyone can open it. A manager wants a PDF. A client wants something to print. A web page needs an image of your notes.

So you look for a converter. Many of them are websites. You paste your text into a box, and your text travels to someone else's server. That is a poor choice when the notes hold private plans, customer names or draft numbers.

There is also a second trouble. A good PDF needs choices: paper size, margins, page numbers, colored code, maths and diagrams. Setting all of that by hand takes time, and you do it again for every file.

## What the skill does

The **markdown-pdf** skill runs a script that reads your Markdown file and writes the output you ask for. It copies the features of a well-known VS Code add-on called Markdown PDF, and it uses the same setting names and the same defaults. It works from a terminal, so you can also ask an agent to run it for you.

It can:

- Write PDF, HTML, PNG or JPEG files, one format or several in one run.
- Convert many Markdown files at once.
- Color code blocks, show maths written in KaTeX (a maths typesetting tool), and draw Mermaid diagrams (diagrams written as text) from a copy stored on your computer.
- Set the page: paper size, orientation, margins, page ranges, and a header and footer with the title, date and page numbers.
- Apply your own CSS file (a file that sets colors, fonts and spacing) so the result matches your style.

## An example

This example is **made up** to show the idea. I did not run it for this post.

Imagine you keep a file called `project-notes.md` and you want a landscape PDF for a meeting. You type this in your agent's chat:

```text
Make a landscape PDF of project-notes.md on Letter paper, with no header or footer.
```

Here is what happens next:

1. The skill finds `project-notes.md` and picks PDF, the default format.
2. It checks that `project-notes.pdf` does not already exist from a different source, so it will not overwrite someone else's file without asking.
3. It runs the script with the options for landscape, Letter and no header or footer.
4. It opens or inspects the result to check it, for example by counting pages, and reports any warning, such as a missing image.
5. You get `project-notes.pdf`, saved beside your Markdown file.

If your notes contain a Mermaid diagram, it is drawn on your computer and appears in the PDF.

## What you need first

- Node.js 20 or newer. Node.js is the program that runs the script. If it is missing, the skill stops and tells you. It does not install Node for you.
- Chrome, Chromium or Edge, for PDF, PNG and JPEG output. HTML output does not need a browser. The skill never downloads a browser.
- Internet access on the first run only. The script installs the packages it needs into the skill folder once. After that it works offline.

## How to use it

1. Install the skill. In Claude Code, type `/agentic-library use markdown-pdf`. Or make a symlink (a shortcut to a folder) from the skill's folder to `~/.claude/skills/markdown-pdf`.
2. Ask your agent in plain words, for example: "Make a PDF of README.md." It starts when you ask to convert, export or print a Markdown file.

You can also run the script yourself: `scripts/convert.sh README.md` writes `README.pdf` next to the source. Add `-t all` for all four formats. Run `scripts/convert.sh --help` to see every setting and its default.

## Things to know

- **Your text stays on your computer.** Mermaid diagrams are drawn locally. HTML output carries the diagram script inside the file, so it works offline, and the file is about 3 MB larger.
- **PlantUML is not supported, on purpose.** PlantUML is another diagram format. Drawing it needs a public server, and diagram text can hold private details. A PlantUML block stays as plain code and the script prints a warning. Rewrite it as Mermaid to get a drawing.
- **Links in your document are still fetched.** If your Markdown points at an image or style sheet on the web, the browser loads it, like any web page.
- **Raw HTML is cleaned by default.** Scripts, styles and frames inside your Markdown are removed. Leave that on for any Markdown you did not write yourself.
- **It is not a Word converter.** It does not make Word files, and it does not turn PDF or Office files into Markdown. For that, use `heavy-file-ingestion`.

## Learn more

- Skill folder: `docs/markdown-pdf/`
- Skills repo on GitHub: https://github.com/bkbatchelor/skills
- This skill on GitHub: https://github.com/bkbatchelor/skills/tree/main/docs/markdown-pdf
- README section: `README.md`, "markdown-pdf" under Skill Details
