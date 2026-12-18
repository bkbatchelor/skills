---
title: "Map how your code connects and check changes against design rules"
skill: code-graph
domain: docs
version: 1.0.9
date: 2026-12-18
---

# Map how your code connects and check changes against design rules

**code-graph** is a skill, which is a set of instructions for a coding agent, for anyone working in a software repository (a folder of code tracked by Git). It answers questions about how parts of your code connect and checks your changes against written design rules.

## The problem

Suppose you need to change a function that retries failed orders. Before you edit it, you want to know what else calls it and what could break. Plain-text search returns noisy matches from comments, logs, and unrelated files, so you still have to open files one by one to trace the calls.

There is a second risk once you finish editing. Many teams keep design docs and architecture decision records (ADRs), which are short documents that record a design choice and why it was made. Months later, it is hard to remember which ADR limits the file you changed.

Checking both by hand takes time. You can miss a caller in another folder or break a design rule written down long ago.

## What the skill does

**code-graph** uses [codegraph](https://github.com/colbymchenry/codegraph), a tool that builds an index, which is a stored map of a repository's files, symbols (named functions or classes), and calls. It keeps that map separate from the docs graph, which is a stored map of your documents built by Graphify, a tool that builds knowledge graphs from documents. In a run, **code-graph**:

- checks that `codegraph` is installed and whether an index exists in `.codegraph/`
- asks for your approval before running `codegraph init` to build the index, and runs `codegraph sync` when code has changed
- answers code questions such as "how does X work", "what calls Y", and "what breaks if I change Z" from the index first, before using `grep` (a plain-text search tool) or opening files
- checks a diff, which is your set of changed files, against ADRs and design docs using `applies_to` in document front matter (settings between two `---` lines at the top of a file), file mentions in text, and read-only queries on the docs graph
- reads each matching passage next to your changed code and reports a verdict: `consistent`, `possibly conflicting`, or `can't tell`

## An example

This example is made up, to show how a run works. Say you edited `OrderService.retry` in `src/orders/service.py` and want to know what calls it and whether your change breaks an ADR. You type:

```text
What calls OrderService.retry, and does my change conflict with any ADR?
```

1. **code-graph** runs `scripts/check_env.sh` to check that `codegraph` is installed and `.codegraph/` exists, then runs `codegraph sync` because the code changed.
2. It runs `codegraph node OrderService.retry` and `codegraph explore` to return the function's source and its callers without opening unrelated files.
3. It runs `scripts/diff_links.sh` to list changed files and find Markdown documents (plain-text files ending in `.md`) that list `src/orders/service.py` under `applies_to:` or name it in text. It also reports whether the docs graph is `ok`, `stale`, or `missing`.
4. If the docs graph exists, **code-graph** runs a read-only `graphify query` for constraints on `OrderService.retry` and `src/orders/service.py`. If the graph is missing or stale, it tells you and searches the repo's Markdown files with `grep` instead.
5. It reads each matching ADR passage alongside your changed code and returns the callers, each document's path and status, the passage, and a verdict.

## What you need first

- A Git repository with source code to inspect, plus Markdown documents if you want change checks.
- The `codegraph` tool installed and on your PATH, which is the list of folders your terminal searches for commands.
- Optionally, for docs-graph checks, the `graphify` command-line tool and a docs graph built by Graphify (for example, through the `knowledge-graph` skill).

## How to use it

1. In Claude Code, type `/agentic-library use code-graph` to install **code-graph**.
2. Ask a code question, such as "what calls OrderService.retry?", or ask for a change check, such as "does this conflict with an ADR?".

   If `codegraph` is missing, **code-graph** stops and asks you to install it first.

   If the repository has no index, **code-graph** asks whether to run `codegraph init`. Reply yes to build `.codegraph/`, or no to fall back to `grep` and file reads.

## Things to know

- **code-graph** never installs `codegraph`, and never runs `codegraph init`, `codegraph index`, or `codegraph uninit` without your approval in that turn.
- The change check is advisory. It never blocks a commit, never claims a conflict from a text match alone, and treats superseded ADRs as not binding.
- **code-graph** never builds or edits the docs graph, `graphify-out/`, or your documents. If the docs graph is stale, it suggests refreshing it with `knowledge-graph` (or `docs-curator` then `graphify`).
- Use **code-graph** for code questions and change checks. Use `graphify` for PDF, slide, or Markdown content, and `docs-curator` for curating documents.

## Learn more

- Skill folder: `docs/code-graph/`
- Skills repo on GitHub: https://github.com/bkbatchelor/skills
- This skill on GitHub: https://github.com/bkbatchelor/skills/tree/main/docs/code-graph
- README section: `README.md`, "**code-graph**" under Skill Details
