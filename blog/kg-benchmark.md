---
title: "Find out if a knowledge graph really helps your coding agent"
skill: kg-benchmark
domain: docs
version: 1.1.7
date: 2026-12-18
---

# Find out if a knowledge graph really helps your coding agent

**kg-benchmark** is a skill, which is a set of instructions for a coding agent. It is for anyone who maintains a software repository (a folder of code tracked by Git) and wants numbers, not impressions, on whether a change helps their agent answer questions about it.

## The problem

Suppose your team builds a knowledge graph of your repository. A knowledge graph is a searchable map of a repo's documents or code. Rebuilding it costs time and tokens (the units an AI model is billed in). You ask the agent a few questions, and the answers look good. Is the graph the reason?

Maybe not. The agent may have found the same files with plain search. You may have picked easy questions. Or you may have judged the answers while knowing which setup produced them, and favored the one you hoped would win.

The same doubt applies to other changes. You might edit the instructions file your agents follow, or hand them cleaned-up copies of your documents. Before you spend more on any of them, you want to know whether it makes answers better, cheaper, or neither.

## What the skill does

**kg-benchmark** answers that question with evidence. It runs the same questions about your repo in several setups, called arms. An arm is one combination of sources and instructions, such as "repo files only" or "curated text plus the code graph". Each run is a fresh Claude Code session that answers one question and then ends, so no session sees another's work.

The skill:

- keeps the arms apart: each gets only the tools and folders its setup allows, and the folder holding the answer keys is blocked in every arm
- grades blind: a separate session sees the question, your written key and the answer, but not which arm produced it
- checks the grader: false claims the grader flags go to an independent agent that verifies each one against the repo, because about half of the flags turn out to be wrong
- compares fairly: for each pair of arms it works out the difference per question, with a 95% interval (the range the true difference most likely falls in)
- shows what each arm did, such as how many times it used its graph, so an arm that ignored its graph is not mistaken for a test of that graph

A script called `bench` does every fixed step. Claude helps you design the test and writes the conclusion.

## An example

This example is made up, to show the shape of a run. Say you want to know whether to keep rebuilding your docs graph. You type:

```text
Benchmark the knowledge graph on this repo.
```

1. Claude asks what decision the result should inform and what counts as a win, such as "+0.5 correctness" or "25% fewer tokens". You agree on those numbers before any run.
2. You choose arms, for example "plain search" and "graphs available", and write 15 to 25 questions with keys. Each key names the points a full answer needs and the file and line that prove them.
3. `bench check` prints the number of runs and a rough cost. Claude asks for your yes before anything runs.
4. `bench probe` runs a short setup check in each arm. You confirm that each arm loads the right instructions and that blocked files really are blocked.
5. `bench run` answers every question in every arm, at least three times, in a rotating order. Then the skill extracts the answers, checks for leaks, grades them, audits the flagged claims, and runs `bench compare`.
6. You get `report.md` with the averages per arm, the interval for each pair, and a conclusion. If an interval includes zero, the report says the difference could be chance.

## What you need first

- Claude Code, logged in, and `uv`, a Python tool runner.
- The repo on your disk.
- For graph arms: `graphify` and `codegraph` with built graphs. The `knowledge-graph` skill builds them.
- For curated-text arms: a docs-curator staging folder.
- 15 to 25 questions about the repo, each with a written key.

**kg-benchmark** never installs anything.

## How to use it

1. In Claude Code, type `/agentic-library use kg-benchmark` to install **kg-benchmark**.
2. Say "benchmark the knowledge graph on this repo" and answer the design questions.

## Things to know

- It spends tokens. One run costs roughly as much as one real question, and grading adds about a fifth. Claude asks for your yes, with the estimate, before every run and every grading pass. That approval does not carry over to a later round.
- It is read-only towards your repo. It never edits, commits, fetches or builds there, and it keeps the answer keys outside the repo.
- Look at the range, not only the average. With three runs per question, differences of 0.1 to 0.2 on a 5-point scale are usually noise.
- The report states its limits: the number of runs, one repo, run order, and a grader from the same model family. The skill offers a 20% human spot-check of grades, the only check that is not a model.
- It is not for building graphs (use `knowledge-graph`) or for one-off questions (use `code-graph` or `graphify`).

## Learn more

- Skill folder: `docs/kg-benchmark/`
- Skills repo on GitHub: https://github.com/bkbatchelor/skills
- This skill on GitHub: https://github.com/bkbatchelor/skills/tree/main/docs/kg-benchmark
- README section: `README.md`, "kg-benchmark" under Skill Details
