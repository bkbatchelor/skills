---
title: "Clean up a folder of documents without changing the originals"
skill: docs-curator
domain: docs
version: 2.1.5
date: 2026-12-18
---

# Clean up a folder of documents without changing the originals

**docs-curator** is a skill for Claude Code, a tool you can give instructions to in plain language. It helps people sort through a large folder of documents by making a cleaner set of copies and pointing out disagreements for someone to resolve.

## The problem

Imagine you look after a staff handbook. Someone asks how many days employees have to submit travel expenses. You find a Word file, a copy of it in another folder, and a newer handbook. A separate travel guide gives a different deadline. You want to know which copies are safe to set aside and which documents need a closer look.

You could read each file and make a list by hand. That takes time when the folder also holds years of forms, meeting notes, and slide decks. And you still want the originals available in case someone needs to see an old version or check a quote in context.

## What the skill does

**docs-curator** works through a folder in three passes. It reads and groups files, reviews related documents for changes and disagreements, then builds a separate folder of copies. That folder is called `staging`. The copies use Markdown, a plain-text format that uses marks such as `#` for headings.

- It keeps one copy when files are identical. It can also spot the same document in different formats, such as a slide deck and its PDF export.
- It can set aside an older version when the evidence shows that a newer one replaces it. If the older version contains unique material, it can save a copy in a history folder.
- It lists disagreements with quotes from the documents. It checks the quotes against the text it read and marks any it could not verify.
- It writes a report and a dashboard, a web page you can open without an internet connection. You can search the dashboard to see what happened to a specific file.

## An example

This example is made up. Say your handbook folder contains two identical copies of the current handbook, last year's edition, and a travel guide. Ask Claude Code:

```text
Curate ~/handbook. Put the result in ~/curated/handbook.
```

1. The skill scans the folder and groups the two identical copies. It also puts related documents together for review, including files that may be different versions of the same handbook.
2. Claude reviews the groups. The current handbook says, “Submit travel expenses within 30 days.” The travel guide says, “Submit travel expenses within 14 days.” Claude records both statements, leaving the decision about which deadline applies to the people who own the policy.
3. The skill builds the separate output folder. In this example, it keeps one copy of the current handbook in `staging` and sets aside last year's edition because the documents show it was replaced. The two deadline quotes appear in `staging/_curated/CONFLICTS.md`. The report tells you which copy was kept, and you still have all the original files.

## What you need first

- Claude Code and the folder of documents you want it to read. The output folder must be outside that folder.
- The `heavy-file-ingestion` skill. It turns PDF, Word, Excel, and PowerPoint documents into Markdown. For PDFs it needs `pdftotext`, a tool that pulls text from a PDF.
- `uv`, a tool that runs Python programs. The skill runs with Python 3.12, which `uv` can download if needed.
- A first-run download for the default model that helps group documents by meaning. If it cannot load, Claude asks whether to switch to a method that compares words.

## How to use it

1. In a terminal at the root of the skills project folder, link the skill into Claude Code. This creates a shortcut to the skill's files.

   ```bash
   ln -s "$(pwd)/docs/docs-curator" ~/.claude/skills/docs-curator
   ```

   If Claude names a missing tool during its setup check, install that tool and try again.
2. In Claude Code, type `Curate the docs in ~/handbook.` Use the path to your own folder. If Claude asks for the source folder, give it the path to the originals.

## Things to know

- The copies carry the text from PDF, Word, and Excel files. Return to the originals for page layout, pictures, or formatting.
- A scan with no readable text shows up in the report and gets a copy with an empty body. The skill can read text already present in a file and leaves text inside images unread.
- By default, the skill keeps and flags near duplicates. Check “Flagged but kept” and the list of replaced versions after your first run. If a file should be included or excluded, you can ask Claude to rebuild the output with that choice.

## Learn more

- Skill folder `docs/docs-curator/`
- [Skills project on GitHub](https://github.com/bkbatchelor/skills)
- [Skill files on GitHub](https://github.com/bkbatchelor/skills/tree/main/docs/docs-curator)
- [Skill Details in the project README](https://github.com/bkbatchelor/skills/blob/main/README.md#docs-curator)
