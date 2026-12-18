---
title: "Turn diagram text into picture files that open anywhere"
skill: mermaid-to-image
domain: docs
version: 1.2.8
date: 2026-12-18
---

# Turn diagram text into picture files that open anywhere

**mermaid-to-image** is a skill that turns diagram text into picture files and checks them before it hands them over. A skill is a set of instructions that a coding agent follows. The skill is for anyone who keeps diagrams as text and needs them as images for a report, a slide or a design tool.

## The problem

Many teams write diagrams as text. The format is called Mermaid. You type a few lines such as "Request, then Review, then Approved", and a program draws the boxes and arrows. The text is easy to edit and easy to keep in a project's files.

The trouble starts when you need the picture itself. A slide deck, a Word report and an email cannot read Mermaid text. They want an image file. Getting one means installing a renderer, finding the right options and hoping the result looks right.

Even then, the file can let you down. A picture that looks fine in a web browser may show empty boxes in another program, because some programs cannot read the way a browser draws the labels. A typo in the text can also leave you with a picture of an error message instead of your diagram.

## What the skill does

**mermaid-to-image** draws your Mermaid diagrams with [mermaid-cli](https://github.com/mermaid-js/mermaid-cli), a command-line renderer, and then checks what it made. The main output is an SVG, a picture format that stays sharp at any size. It can also make PNG and PDF files.

In a normal run, **mermaid-to-image**:

- reads diagrams from a `.mmd` file, from every Mermaid block in a Markdown file, or from text you paste into the chat
- saves each picture next to its source, with the same file name, unless you name another place
- checks that each SVG is not empty, is well formed and is not Mermaid's "Syntax error" picture
- offers a "portable" mode that draws labels as plain text, so programs such as Word, PowerPoint, Figma and Inkscape show them
- offers a modern look with rounded boxes and a frame, in dark or light, with a plain, dotted, grid or blueprint background

It also looks at the result itself and reports what it wrote and which options it used. It does not silently drop parts of a diagram to make it render.

## An example

This example is made up. The file names and the diagram are invented to show how a run goes.

Say you are writing a report in Word and have a small flowchart saved as `approval.mmd`. It has three steps: Request, Review and Approved. You type this in the chat:

```text
Render docs/approval.mmd as a picture I can put in a Word report.
```

1. The skill sees a `.mmd` file and picks `docs/approval.svg` as the output, because you did not name one. It checks that no file with that name exists, so nothing gets overwritten.
2. Because the picture is going into Word, the skill turns on portable mode. It also adds a PNG with `--png`, since a PNG is the safer format for a Word page.
3. It runs the render script, then checks the SVG. It looks at the PNG to confirm that the three boxes, their labels and the arrows match your text and that nothing is cut off.
4. It tells you what it wrote: `docs/approval.svg` and `docs/approval.png`, the options it used and why.

You end up with two files that you can drop straight into the report.

## What you need first

- **Node.js**, which provides `node` and `npx`. If `mmdc` is not already installed, the skill runs mermaid-cli through `npx`, and the first run needs internet access to download it. If Node is missing, the skill stops and tells you. It does not install Node for you.
- **Chrome or Chromium**, a web browser. The renderer uses it to draw the diagram. If none is found, a copy is downloaded, which can be large.
- **Optional:** `xmllint`, for the well-formed check, and `rsvg-convert`, for a preview of how the file looks outside a browser.

## How to use it

1. Install the skill. In Claude Code, type `/agentic-library use mermaid-to-image`.
2. Ask in plain words, for example: "Render every diagram in README.md as SVG and PNG."

You can also run the script yourself, from the skill's folder:

```bash
scripts/render.sh --portable --png docs/approval.mmd
```

## Things to know

- Portable mode and the modern look do not always go together. Programs such as Inkscape and Office ignore the background patterns, and the coloured background may be dropped as well.
- PDF files are not checked the way SVG files are.
- The skill pins one version of mermaid-cli, 12.0.0, so results are repeatable. The SVG's internal ids can still change between runs, so a difference in the file does not always mean the diagram changed.
- If a diagram has a syntax error, the script stops and shows the error with a line number. The skill points to a troubleshooting guide for common fixes. The skill does not design a diagram from a plain description. That job belongs to the `archify` skill. Charts of numbers and raster art belong to `image-gateway`.

## Learn more

- Skill folder: `docs/mermaid-to-image/`
- Skills repo on GitHub: https://github.com/bkbatchelor/skills
- This skill on GitHub: https://github.com/bkbatchelor/skills/tree/main/docs/mermaid-to-image
- README section: `README.md`, "mermaid-to-image" under Skill Details
