# current-info-search

Answers questions about facts that change quickly. Examples are model releases, prices, limits, library versions, changelogs (lists of changes in each version), security advisories (warnings about security flaws) and news. It gets the answer from live Google Search. It does not use the facts the model learned during training. By default it reaches Google's Gemini model and Google Search through OpenRouter, a service that gives one API key access to many AI models.

## Intro video

A 2 minute 27 second introduction with voice-over: what the skill does, how it works, what you need and what you get.

https://github.com/user-attachments/assets/d483407e-062c-46fe-88c7-b34eebfd8c09

## How it works

1. **Gemini with Google Search grounding** runs first, every time. Gemini is Google's AI model. Grounding means the model bases its answer on live search results and cites them. This step returns the answer, numbered sources, and either the searches the model ran (Gemini API) or how many it ran and what they cost (OpenRouter). Google redirect links, which pass through a Google address, are changed into the real page addresses.
2. **Gemini Notebook web research** runs only when the Gemini answer is not enough. Gemini Notebook, called NotebookLM until July 2026, is a Google research tool. The skill uses its command-line tool, which still has the old name `notebooklm`.

The skill also tells Claude to check any version, price or date that it is about to write from memory.

## Triggers

It starts with questions about recent or fast-moving facts, such as releases, prices, versions and news. It also starts with words such as "latest" or "still true?". It starts when a fact from memory might be out of date. `SKILL.md` lists every trigger phrase and when to skip the skill.

A longer plain-English write-up of what the skill does, with a made-up worked example: [Look up fast-changing facts with live Google Search](../../blog/current-info-search.md).

## Install

In Claude Code, type this in the chat:

```text
/agentic-library use current-info-search
```

To install it by hand instead, run this in a terminal. It creates a symlink, which is a shortcut that makes the skill appear in `~/.claude/skills/` without copying it. The path assumes you cloned this repo to `~/Projects/skills`.

```bash
ln -s ~/Projects/skills/research/current-info-search ~/.claude/skills/current-info-search
```

## Requirements

- `python3`. The skill uses only the standard library, the part of Python that comes built in.
- An `OPENROUTER_API_KEY`. An API key is a secret string that lets this tool use your OpenRouter account. Set it as an environment variable, which is a named setting in your shell. Or put it on an `OPENROUTER_API_KEY=` line in `~/.config/openrouter/.env`. This is the same file that `image-gateway` and `media-transcription` use. Create a key at https://openrouter.ai/settings/keys, and keep the file private with `chmod 600 ~/.config/openrouter/.env`.
- Credits on the OpenRouter account. A question usually costs 3 to 7 cents with Google Search.
- Only if you set `CURRENT_INFO_PROVIDER=gemini`: a `GEMINI_API_KEY` in `~/.config/gemini/.env`, from https://aistudio.google.com/apikey

If the tool says `API error 401`, the key was rejected: create a new one and replace it in the file. `402` means the account is out of credits.
- For step 2, the `notebooklm` command-line tool, signed in with `notebooklm login`.

## Usage

Run one of these commands in a terminal. Replace `QUESTION` with your question.

```bash
scripts/search.py gemini "latest stable Python release and its date"
scripts/search.py gemini "QUESTION" --json
scripts/search.py gemini "QUESTION" --model MODEL_ID
```

## Configuration

Defaults live in `config.env`, a settings file in the skill folder. The skill reads them on every run. To change a setting for one run, set the name without the provider in the environment, for example `CURRENT_INFO_SEARCH_ENGINE=exa scripts/search.py gemini "QUESTION"`.

| Variable | Meaning |
|----------|---------|
| `CURRENT_INFO_PROVIDER` | `openrouter` (the default) or `gemini` |
| `CURRENT_INFO_<PROVIDER>_MODEL` | The Gemini model used in step 1, for example `CURRENT_INFO_OPENROUTER_MODEL` |
| `CURRENT_INFO_<PROVIDER>_ENV_FILE` | The file that holds the API key |
| `CURRENT_INFO_OPENROUTER_SEARCH_ENGINE` | `native` (Google Search, the default) or `exa` (cheaper, not Google) |
| `CURRENT_INFO_OPENROUTER_ZDR` | `true` (the default) sends requests only to providers that keep no copy of your question |
| `CURRENT_INFO_NOTEBOOKLM` | The command that runs the Gemini Notebook tool |
| `CURRENT_INFO_NOTEBOOK_PREFIX` | The name prefix for notebooks the skill creates |
| `CURRENT_INFO_NOTEBOOK_TIMEOUT` | How many seconds to wait for Gemini Notebook research |

## Contents

| Path | Purpose |
|------|---------|
| `SKILL.md` | The instructions: when to search and how to answer |
| `scripts/search.py` | The search command |
| `config.env` | Saved settings |
