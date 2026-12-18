---
title: "Keep your repo's knowledge graphs up to date, safely"
skill: knowledge-graph
domain: docs
version: 1.7.15
date: 2026-12-18
---

# Keep your repo's knowledge graphs up to date, safely

**knowledge-graph** is a skill, which is a set of instructions for a coding agent. It is for people who look after a software repository (a folder of code tracked by Git) and want its two knowledge graphs rebuilt the same safe way every time.

## The problem

A knowledge graph is a searchable map. It has nodes, which are things such as a document or a function, and links between them. Many teams build one for their repo so an AI agent can find answers faster.

Keeping that map current is harder than building it once. Someone has to clean up the documents first, because copies and old versions confuse the graph. Someone has to decide which documents win when two disagree. Someone has to run a build that costs tokens, the units an AI model is billed in. And if the build fails halfway, the last good graph may be gone.

There is also a safety risk. If the folder holds patient records or other sensitive files, they must never end up in a graph.

Doing this by hand means a long list of steps, and one missed step can cost money or leak data.

## What the skill does

**knowledge-graph** runs one repeatable process through a script called `kg`. The script does every step that has a fixed answer. The skill handles the steps that need judgment, such as reviewing groups of related documents, and it asks you when it needs a person.

The process builds two graphs:

- **The docs graph.** The `docs-curator` skill cleans up your documents first. Then Graphify builds the graph from the clean copies.
- **The code graph.** A tool called `codegraph` maps your code, such as which function calls which.

Along the way the skill:

- runs the docs steps only on the branches `main`, `develop` and `develop-*`, and only when you have no unsaved changes
- keeps paths you list as sensitive (`phi_globs`) out of every step, and stops the run with exit code 4 if any trace appears
- saves a snapshot, a saved copy of the graph and its working state, before each curate step and each graph run, so `kg restore` can undo a bad run
- shows a token-cost estimate and asks for your yes before it builds the docs graph

## An example

This example is made up, to show the shape of a run. Say your team has a repo called `acme-handbook`, and a teammate just merged new documents. You type:

```text
Refresh the knowledge graphs for this repo.
```

1. The skill runs `kg status`. It reports what changed since the last run and names the next step.
2. It runs `kg curate`. The script stops and says some clusters, which are groups of related documents, need review. The skill reviews them and writes its verdicts.
3. It runs `kg apply`. The staging folder, where the kept documents live as Markdown, is updated.
4. It runs `kg code`, which refreshes the code graph.
5. If you want the docs graph rebuilt, it asks one question: "Update the docs graph? 12 changed files, about 40,000 input tokens." Nothing is spent until you say yes.

You end up with current graphs, a record of the run, and a snapshot you can go back to.

## What you need first

- The `docs-curator`, `heavy-file-ingestion` and `code-graph` skills.
- The `graphify` command-line tool (version 0.9.103 or later) with its own skill, plus `codegraph` and `uv`, a Python tool runner.
- A Git repo.

The skill never installs any of these. The command `kg preflight` names what is missing.

## How to use it

1. In Claude Code, type `/agentic-library use knowledge-graph` to install **knowledge-graph**.
2. Set up your repo once. Ask Claude to set up the knowledge graph for the repo. It runs `kg init <repo>`, asks for your sensitive folders, and asks before it indexes your code.
3. After that, say "refresh the knowledge graphs". Or run `kg status` to see the next step, and `kg all` to run the scripted steps until one needs a person.

## Things to know

- It asks before it spends. Each docs-graph build needs your yes, with the estimate. An earlier yes does not carry over to the next run.
- A benchmark found that the cleaned-up document text answered document questions well and the docs graph added nothing on top at several times the cost. The code graph did help with callers and the effect of a change. So you can set `graph.refresh: on_request` and rebuild the docs graph only when you ask. The `kg-benchmark` skill lets you test this on your own repo.
- It never commits to your repos, installs tools, or edits the generated `overrides.yaml` by hand.
- When a step stops with exit code 2, the branch or working tree failed the check. Switch to an allowed branch with no unsaved changes. The skill does not override this unless you ask.
- It is not for one-off questions (use `graphify` or `code-graph`) or for folders that are not Git repos.

## Learn more

- Skill folder: `docs/knowledge-graph/`
- Skills repo on GitHub: https://github.com/bkbatchelor/skills
- This skill on GitHub: https://github.com/bkbatchelor/skills/tree/main/docs/knowledge-graph
- README section: `README.md`, "knowledge-graph" under Skill Details
