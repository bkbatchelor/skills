---
name: code-graph
description: >-
  Use for code questions ("how does X work", "what calls Y", "what breaks if I change Z"), ADR conflicts and setting up a repo's code index. Answers with codegraph (symbols, callers, dependencies, blast radius) and checks a code change against the ADRs and design docs in the docs graph. Skip for PDF, slide or Markdown content (use graphify) and for curating documents (use docs-curator).
metadata:
  version: 1.0.9
  author: Brian Batchelor
  tags: [codegraph, code-search, architecture, adr]
---

# Code Graph

Code goes in one graph (codegraph), documents in another (graphify; `docs-curator` only curates the documents it reads). The two are never merged. This skill queries the code graph, and for change checks it also reads the docs graph, read-only.

## Prerequisites

Script paths are relative to this skill's folder (for example `~/.claude/skills/code-graph`). Run `bash scripts/check_env.sh [repo]` from that folder:

- Exit 1, `codegraph: missing`: stop. Do not install it. Tell the user to install it, then re-run the check.
- Exit 2, `index: absent`: ask the user before indexing (below).
- Exit 0: ready.

## Setting up the index

Indexing is the user's decision. When the index is absent, ask once: "Index this repo with `codegraph init`? It writes `.codegraph/` at the repo root." Run `codegraph init <repo>` only after a yes in this turn; an earlier yes does not carry over. If the user declines, fall back to grep and Read, and say so.

When the index exists but the code has changed since, run `codegraph sync <repo>` before answering. Use `codegraph status <repo>` to see what is indexed. `codegraph index` rebuilds from scratch; use it only if `sync` looks wrong.

## Answering code questions

Use `codegraph explore "<symbol names or the question>"` before grep or Read. It returns the relevant symbols' source and the call paths between them. Use `codegraph node <name>` for one symbol with its callers and callees, `codegraph context "<task>"` to gather context for a task, and `codegraph query <text>` to search symbols. Treat the output as already read; do not re-open those files. If an MCP `codegraph_explore` tool is listed, it gives the same answer.

## Checking a change against the docs

Run this when the user asks "does this conflict with an ADR", before committing a change to code that docs may constrain, or when reviewing a diff. It is advisory: it never blocks anything.

1. **Find the changed code.** `bash scripts/diff_links.sh [--base REF] [repo]` (from the skill folder) lists the changed files and, for each, the Markdown documents that list it under `applies_to:` (exact) or name it in their text (fuzzy). Use `codegraph explore` or `codegraph node` to name the changed symbols and their callers.
2. **Ask the docs graph, read-only.** If the script printed `docs-graph: ok <path>` or `stale <path>`, run `graphify query "<constraints on SYMBOL or FILE>" --graph <path>` for the changed symbols and modules. Also look for `applies_to` entries that name a symbol: `grep` the docs for it. Never build or update the docs graph here; that costs tokens and belongs to `graphify` or `knowledge-graph` with the user's approval.
3. **Fall back when the graph is missing or stale.** For `docs-graph: missing`, say so, then search the repository's own ADR and design folders (`grep -rn` for the file and symbol names). For `stale`, say that the graph is older than the newest document, suggest refreshing it with the `knowledge-graph` skill (or `docs-curator` then `graphify`), and still run the text search so a recent ADR is not missed.
4. **Judge each hit.** Read the document passage and the changed code. A hit is a candidate, not proof. Report, per candidate: the document path and status (superseded ADRs are not binding), the passage, the changed code, and a verdict: `consistent`, `possibly conflicting`, or `can't tell`. When nothing was found, say which sources you searched.

If a question mixes code and documents, answer each half from its own graph and label which graph each answer came from.

## Hard rules

- Never install codegraph. Never run `codegraph init`, `index` or `uninit` without the user's yes in this turn.
- Never write to the docs graph, `graphify-out/`, or the user's documents. The cross-graph step only reads.
- Never claim a conflict from a text match alone; read both sides first.
- Answer only code questions from the code graph. For what a document says, use `graphify` on the docs graph.

## Clean up after the merge

Do this when the user says the work this run fed into was merged, or when you merged it at their request. Do not ask again.

Remove only what this run made and can name. No wildcards, no guesses: if you cannot tell whether this run made something, keep it. Never use force. Skip anything with unsaved or unmerged work and say why.

- **Remove:** scratch files you wrote while checking a change against the docs.
- **Keep:** the codegraph index and the docs graph.
- **Branches and worktrees:** This skill creates no branch or worktree, so it deletes none. Leave the user's branches and worktrees alone. After a merge the index is behind the code: run `codegraph sync <repo>` before the next code question.

Finish with one short list of what you removed, kept and skipped. A step with nothing to do is not a warning.
