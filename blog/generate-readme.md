---
title: "Get a README that only says what is true about your project"
skill: generate-readme
domain: docs
version: 1.1.4
date: 2026-12-18
---

# Get a README that only says what is true about your project

**generate-readme** is a skill that writes the README for a project. A skill is a set of instructions that a coding agent follows. A README is the front page of a project: a file that explains what the project is and how to use it. **generate-readme** is for anyone who needs that page and wants every line in it to be correct.

## The problem

Most projects start with no README, or with one that was written once and never touched again. A new reader opens it and finds a setup command that no longer works, or a folder that was renamed months ago.

Writing a good one by hand takes time. You have to look through the project, remember how it runs and decide how much detail to include. A quick note for a small tool needs far less than the page for a large system.

Asking a general-purpose assistant for a README brings a different risk. It may fill gaps with plausible guesses: a test command that does not exist, or a feature the project never had. Those guesses read well, so they are easy to miss.

## What the skill does

**generate-readme** writes a `README.md` by reading the real files in your project. Every statement it writes must come from a file it read. If it did not see something, it does not write it.

In a normal run, **generate-readme**:

- picks one of three levels of detail from your request, and tells you which one it used
- reads the project's setup files, license, build settings and top-level layout
- skips any file that `.gitignore` lists. That file tells git, the tool that tracks file history, which files to leave out
- keeps the accurate, hand-written parts of an existing README when you ask for an update
- checks each command, file path and diagram before it writes them down

The three levels are BASIC, STANDARD and ADVANCE. BASIC covers the name, the tools used, how to get started and how to use it. STANDARD adds the folder structure, the main parts, how to contribute and the license. ADVANCE adds architecture diagrams, settings, the API, testing and deployment.

Diagrams use Mermaid, a text format for drawing diagrams. The skill draws one only when the project has something real to show, and every box in it must match a real file, part or service. A project with no real architecture gets no diagram.

## An example

This example is made up, to show how a run goes. Say you have a small project and ask for a mid-sized README:

```text
Write a README for this project with the usual sections.
```

1. **generate-readme** reads this as a STANDARD request. If your words were unclear, it would ask you, and it would suggest STANDARD.
2. It reads the project's setup file, the license and the list of files that git tracks.
3. It finds an old `README.md` with uncommitted changes. Git cannot get that version back, so the skill renames it to `README.1.md` first and tells you.
4. It drafts the README from the STANDARD template and deletes any section the project has no real content for.
5. It confirms that each command and path it mentioned exists.
6. It writes `README.md` and reports the level used, the backup file and any items it could not confirm.

If it cannot confirm something, it either drops the item or leaves a `<!-- TODO: verify -->` marker for you to check.

## What you need first

- Read access to the project files.
- Git is optional. It gives the best handling of ignored files and backups.
- `mmdc`, the Mermaid command-line tool, is optional. With it the skill can render and check each diagram. Without it, the skill checks the diagram syntax by eye.

## How to use it

1. Install it. In Claude Code, type `/agentic-library use generate-readme` in the chat. To install it by hand, see the skill's README.
2. Ask in plain words. For example: "write a README for this repo", "refresh the README" or "this project needs docs".

## Things to know

- It writes only `README.md`. It does not make changelogs, API reference sites or image files. For diagram images it hands off to `mermaid-to-image`, and for banner images to `image-gateway`.
- If you want one section of a README changed, edit it directly. This skill is for the whole file.
- It makes a backup only when git cannot recover the old file. If the old README is tracked and clean, there is no backup.
- It never puts secrets, such as keys or passwords, in the output. Its results are only as complete as the files it can read, and sections with nothing behind them are dropped.

## Learn more

- Skill folder: `docs/generate-readme/`
- Skills repo on GitHub: https://github.com/bkbatchelor/skills
- This skill on GitHub: https://github.com/bkbatchelor/skills/tree/main/docs/generate-readme
- README section: `README.md`, "generate-readme" under Skill Details
