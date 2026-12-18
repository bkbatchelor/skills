---
title: "Turn large documents into small plain-text chunks before AI reads them"
skill: heavy-file-ingestion
domain: research
version: 1.2.10
date: 2026-12-18
---

# Turn large documents into small plain-text chunks before AI reads them

**heavy-file-ingestion** is a skill for Claude Code, an AI assistant you talk to in plain language. It turns large files and office documents into small plain-text files with a map before the AI reads them, for anyone asking questions about long PDFs, slide decks, or big spreadsheets.

## The problem

Suppose a colleague sends you a 60-page PDF annual report and asks what it says about warehouse costs in the third quarter. A PDF is a binary file, meaning it is stored in a format only programs can read rather than plain text. If you point an AI assistant straight at that file, it has to wade through the whole document at once, including repeated page headers, footers, and pages that are only scanned pictures.

The same trouble shows up with PowerPoint decks, multi-sheet Excel workbooks, and data exports with tens of thousands of rows. Reading the whole file wastes space in the assistant's working memory and makes it harder to get a clear answer with the exact page or sheet where a fact came from.

## What the skill does

**heavy-file-ingestion** converts a file first and lets the AI analyze only the converted copy. It never reads the original file directly during analysis. It runs when you ask about a binary document (PDF, Word, PowerPoint, Excel, older Office formats, or an EPUB e-book) or a plain-text or data file over about 200 KB or 2,000 lines. Small plain-text files are read directly.

- It splits the document into smaller files called chunks, each under about 25,000 characters, using Markdown (a plain-text format that uses marks like `#` for headings) or CSV (comma-separated values, a table in plain text).
- It writes an index file called `INDEX.md` that lists every chunk, its size, a one-line summary, and a Warnings section for issues such as scanned pages with no readable text.
- For PDFs, it removes repeated headers and footers and saves embedded images to an `assets/` folder. For CSV and TSV (tab-separated values) files, it splits rows into chunks of 2,000 with the header repeated and adds `profile.md` with column types, non-null counts, and sample values.
- It saves the output in an `_ingested` folder next to the source file, or in `~/.cache/heavy-file-ingestion/` if that folder is not writable. On later runs, it skips conversion when the file's SHA-256 fingerprint (a code made from its contents) has not changed.

## An example

This example is made up. Suppose you have a 60-page report at `~/reports/annual-report.pdf` and you want the third-quarter warehouse numbers. In Claude Code, type:

```text
What does ~/reports/annual-report.pdf say about warehouse costs in Q3?
```

1. **heavy-file-ingestion** checks `~/reports/_ingested/annual-report/INDEX.md`. No previous conversion exists, so it runs `scripts/ingest.py` on the PDF.
2. The script extracts text page by page, strips repeated headers and footers, splits the report into three Markdown files (`pages-001-020.md`, `pages-021-040.md`, and `pages-041-060.md`), saves embedded charts to `assets/`, and writes `INDEX.md`.
3. Claude reads `INDEX.md` first, checks the Warnings section, and sees from the summaries that Q3 operations are in `pages-021-040.md`.
4. Claude opens only `pages-021-040.md` and answers your question, citing the chunk file and page number.

## What you need first

- `uv`, a tool that runs Python programs, and `python3`.
- `markitdown`, a required converter for Office, EPUB, and web files. Install it with:

  ```bash
  uv tool install 'markitdown[pdf,pptx,docx,xlsx,xls]' --with 'lxml<6.2'
  ```

  The `--with 'lxml<6.2'` part avoids a bug in version 6.2.0 of the `lxml` library that breaks Word `.docx` files.
- `poppler` (recommended for PDFs), a set of PDF tools including `pdftotext`, `pdfinfo`, `pdfimages`, and `pdftoppm`. Without `pdftotext` and `pdfinfo`, PDFs fall back to `markitdown`, which loses page markers, header and footer removal, and scan detection.
- Optional tools: `libreoffice` for older Office formats (`.doc`, `.ppt`, `.xls`, `.odt`, `.rtf`), and `tesseract` for OCR (optical character recognition, software that reads text from pictures).

## How to use it

1. In Claude Code, install the skill by typing:

   ```text
   /agentic-library use heavy-file-ingestion
   ```

   To install it by hand from a local clone at `~/Projects/skills`, run this in a terminal to create a symlink (a shortcut to the skill folder). Replace `~/Projects/skills` if you cloned the repo elsewhere.

   ```bash
   ln -s ~/Projects/skills/research/heavy-file-ingestion ~/.claude/skills/heavy-file-ingestion
   ```

2. In a terminal, check which conversion tools are installed:

   ```bash
   uv run --no-project python ~/.claude/skills/heavy-file-ingestion/scripts/ingest.py --check
   ```

   If `markitdown` is listed as `MISSING`, install it with the command in "What you need first" before converting files.
3. In Claude Code, ask a question about any PDF, Office file, or large CSV or text file. **heavy-file-ingestion** runs before Claude answers.

## Things to know

- **heavy-file-ingestion** runs locally on your computer and does not upload your files to an outside service.
- Images and charts from PDFs are extracted to `assets/` but are never described automatically. Pages with little or no text are flagged in `INDEX.md` Warnings. When your question depends on a flagged page, Claude renders that single page to a PNG picture to inspect it, or runs `tesseract` on it.
- Installing system tools such as `poppler`, `libreoffice`, or `tesseract` needs administrator permission (`sudo`), so Claude asks before installing them.
- This skill only prepares files for reading. It does not create or edit PDF, Word, or PowerPoint files.

## Learn more

- Skill folder: `research/heavy-file-ingestion/`
- Skills repo on GitHub: https://github.com/bkbatchelor/skills
- This skill on GitHub: https://github.com/bkbatchelor/skills/tree/main/research/heavy-file-ingestion
- README section: `README.md`, "heavy-file-ingestion" under Skill Details
