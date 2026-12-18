---
title: "Look up fast-changing facts with live Google Search"
skill: current-info-search
domain: research
version: 1.1.4
date: 2026-12-18
---

# Look up fast-changing facts with live Google Search

**current-info-search** is a skill that checks fast-changing facts through live Google Search instead of an AI model's memory. A skill is a set of instructions a coding agent follows. It is for anyone who asks an agent about new releases, prices, software versions or news.

## The problem

AI models learn from training data, which is the text they studied before release. Weeks or months later, a library ships a new version, a company updates its prices or a security flaw gets patched.

When you ask a coding agent for the latest package version or current model price, it may answer from memory with an old number. Worse, it can write that stale number straight into your code or docs. Stopping to search in a browser and check official pages breaks your flow every time.

## What the skill does

**current-info-search** tells your coding agent to search live before answering any question about recent facts, and before writing a version number, price, model name or date from memory. By default, it calls Google's Gemini model through OpenRouter, a service that gives one key access to many AI models, or through Google's Gemini API directly. An API (application programming interface) is how one program calls another program's service.

In a normal run, **current-info-search**:

- runs Google Search grounding (basing the answer on live search results and citing them) first on every question, using `google/gemini-3.8-flash` by default
- adds today's date, converts Google redirect links (addresses that pass through a Google page) into real page addresses and prints the answer, numbered sources and cost
- sends `data_collection: deny` and zero data retention (routing only to providers that keep no copy of your question) on every OpenRouter request by default
- falls back to Gemini Notebook (a Google research tool called NotebookLM until July 2026) for questions that need many sources, using a throwaway notebook that it deletes afterward
- cites publication dates, today's retrieval date and links to primary sources (official announcements, docs, pricing pages or release notes)

## An example

This example is made up. The question, search count and cost are invented to show how a run goes.

Say you are setting up a project and want the current stable release of Python. You type this in the chat:

```text
What is the latest stable Python release and when did it come out?
```

1. **current-info-search** sees "latest" and runs `scripts/search.py gemini "latest stable Python release and its date"` instead of answering from memory.
2. The script reads your key from `~/.config/openrouter/.env`, adds today's date and calls `google/gemini-3.8-flash` with Google Search grounding and zero data retention on.
3. The script turns Google's redirect links into real page addresses and prints the answer, numbered sources such as `python.org`, the search count and the charge (for example, 4 searches for about 5 cents).
4. The agent replies with the release number, its release date, today's retrieval date and the official link, and states that Gemini answered.

You get a dated answer backed by an official link instead of a guess from old training data.

## What you need first

- **Python 3:** `python3`, using only the standard library (the part of Python that comes built in).
- **OpenRouter API key:** An API key is a secret string for your account. Create one at https://openrouter.ai/settings/keys, add `OPENROUTER_API_KEY=` in `~/.config/openrouter/.env` (shared with `image-gateway` and `media-transcription`) and run `chmod 600 ~/.config/openrouter/.env` so only you can read it.
- **OpenRouter credits:** A question usually costs 3 to 7 cents with Google Search.
- **Optional direct Gemini setup:** To set `CURRENT_INFO_PROVIDER=gemini` in `config.env`, put `GEMINI_API_KEY=` in `~/.config/gemini/.env` from https://aistudio.google.com/apikey.
- **Optional Gemini Notebook setup:** For step 2 research, install `notebooklm-py` and run `notebooklm login`.

## How to use it

1. Install **current-info-search**. In Claude Code, type `/agentic-library use current-info-search`.
2. Ask about a recent fact in plain words, such as: "What is the current API price for Gemini Flash?"

If the script prints `API error 401`, your key was rejected. Create a new key and replace it in your `.env` file. If it prints `API error 402`, your OpenRouter account is out of credits. If it prints `API error 404`, no provider qualifies for that model with zero data retention on.

You can also run the script directly from the skill folder:

```bash
scripts/search.py gemini "latest stable Python release and its date"
```

## Things to know

- **Every search costs money.** On OpenRouter, Google Search grounding costs about 1.4 US cents per search (usually 3 to 5 per question). Setting `CURRENT_INFO_OPENROUTER_SEARCH_ENGINE=exa` costs about 0.8 cents per question and returns page titles, but does not use Google Search.
- **Gemini Notebook is slower.** Fast research takes about 1 minute, and `--deep` takes about 5 minutes. Each run deletes its throwaway notebook afterward unless you pass `--keep`, and never touches your existing notebooks.
- **Skip it for timeless or local questions.** **current-info-search** is not for unchanging facts, your own code or local files.
- **Unverified answers are flagged.** If a search returns no source links, the script prints a warning so you know nothing was searched.

## Learn more

- Skill folder: `research/current-info-search/`
- Skills repo on GitHub: https://github.com/bkbatchelor/skills
- This skill on GitHub: https://github.com/bkbatchelor/skills/tree/main/research/current-info-search
- README section: `README.md`, "current-info-search" under Skill Details
