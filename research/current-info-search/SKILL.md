---
name: current-info-search
description: Answers questions about fast-changing facts from live Google Search (a Gemini model with grounding, through OpenRouter or the Gemini API) and Gemini Notebook web research instead of training data or default web search. Use whenever the user asks about anything recent or fast-moving, such as AI model releases, model pricing, context windows or limits, software or library versions, changelogs, API changes or deprecations, security advisories, news, or "latest", "current", "new", "today", "this week", "still true?". Also use whenever the user's claim or your own knowledge of such a fact might be stale (a version number, price, model name or date from memory), and when another skill or task depends on a fact like that being current. Not for timeless facts, questions about the user's own code, or searching local files.
metadata:
  version: 1.1.4
---

# Current Info Search

Training data goes stale. For anything that changes quickly, look it up live with `scripts/search.py` before answering:

```bash
~/Projects/skills/research/current-info-search/scripts/search.py gemini "latest stable Python release and its date"
```

The script is in this skill's `scripts/` folder. Use the absolute path of the directory this SKILL.md was loaded from, since the skill may be linked into several places. It needs `python3` (standard library only).

## Saved preferences

These live in `config.env` next to this file and are read on every run. To change a default permanently, edit `config.env`.

| Setting | Value |
|---|---|
| Provider | `openrouter` (`CURRENT_INFO_PROVIDER`; `gemini` calls Google directly) |
| Gemini model | `google/gemini-3.8-flash` through OpenRouter (Gemini path: `gemini-3.8-flash`); `--model` overrides it for one call |
| Search engine | `native`: Google Search grounding, about 1.4 US cents per search the model runs (usually 3-5 per question). `exa` is about 0.8 US cents per question but isn't Google |
| Privacy | `data_collection: deny` and zero data retention (`ZDR=true`) on every OpenRouter request |
| API key | `OPENROUTER_API_KEY`: an exported variable wins, otherwise the line in `~/.config/openrouter/.env` (shared with image-gateway and media-transcription). Gemini path: `GEMINI_API_KEY` in `~/.config/gemini/.env` |
| Gemini Notebook CLI | `notebooklm` (notebooklm-py). It signs in with `notebooklm login`, not with an API key |

Settings are per provider (`CURRENT_INFO_OPENROUTER_MODEL`, `CURRENT_INFO_GEMINI_MODEL`, ...). An unprefixed variable in the environment, such as `CURRENT_INFO_SEARCH_ENGINE=exa`, overrides the active provider's value for one run.

Never print the key, `cat` the env file, pass the key on a command line you display, or write it into this skill or any output. If the key is missing or rejected (HTTP 401) the script says so. Tell the user to create one at https://openrouter.ai/settings/keys (Gemini path: https://aistudio.google.com/apikey) and put it in that file in their editor (`chmod 600`), not by pasting it into the chat.

## When to use it

Search **before answering** when any of these hold:

- The question is about something recent or fast-moving: model releases, pricing, context limits, software and package versions, API behavior or deprecations, changelogs, security advisories, news, who currently holds a role.
- The question contains "latest", "current", "newest", "now", "today", "this week/month", or a year at or after your training cutoff.
- The user states a version, price, model name, date or "X was released" that you cannot confirm. Check it instead of agreeing or correcting from memory.
- You are about to write a version number, price, model ID or date from memory into code, config or docs.

Skip it for timeless facts, the user's own code, and anything answerable from local files. For library or framework API docs, prefer a docs tool (such as Context7) when one is available.

## Step 1: Gemini with Google Search grounding (always first)

```bash
search.py gemini "QUESTION"            # answer, searches run, numbered sources
search.py gemini "QUESTION" --json     # same, as JSON
search.py gemini "QUESTION" --model MODEL_ID   # use a different model for one call
```

Put the time frame and the exact thing you need in the question ("since 2026-09-24", "API price per 1M tokens", "official announcement link"). The script prepends today's date. Source links come back as Google redirects, and the script resolves them to the real URLs. With the `native` engine a source's title is only its domain; the `exa` engine returns page titles.

The footer names the provider. Through OpenRouter it shows how many searches ran and the actual cost, not the search strings: OpenRouter reports only the count. The Gemini path lists the search strings.

The same call as raw curl through OpenRouter (the key comes from the environment):

```bash
curl -s https://openrouter.ai/api/v1/chat/completions \
  -H "Authorization: Bearer $OPENROUTER_API_KEY" -H "Content-Type: application/json" \
  -d '{"model":"google/gemini-3.8-flash",
       "messages":[{"role":"user","content":"What is the latest Python release?"}],
       "plugins":[{"id":"web","engine":"native"}],
       "provider":{"data_collection":"deny","zdr":true}}'
```

The answer is in `choices[0].message.content`. The sources are in `choices[0].message.annotations[].url_citation` (`url` is a Google redirect with the native engine, `title` is only the domain). The number of searches is in `usage.server_tool_use_details.web_search_requests` and the charge in `usage.cost`. If there are no annotations, nothing was searched, so treat the answer as unverified.

On the Gemini path (`CURRENT_INFO_PROVIDER=gemini`), the call is `POST https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash:generateContent` with `"tools":[{"google_search":{}}]`. Sources are in `candidates[0].groundingMetadata.groundingChunks[].web` and the searches run in `webSearchQueries`.

## Step 2: Gemini Notebook research (only when needed)

Gemini Notebook was called NotebookLM until July 2026. Its command-line tool and the `CURRENT_INFO_NOTEBOOKLM` setting keep the old `notebooklm` name.

Run it when the question needs synthesis across many sources, when the user asks for it, or when Gemini's sources are thin, conflicting or all secondary.

```bash
search.py notebook "QUESTION"           # fast web research, ~1 minute
search.py notebook "QUESTION" --deep    # deep research, about 5 minutes
search.py notebook "QUESTION" --keep    # keep the notebook instead of deleting it
```

The script runs these `notebooklm` commands, and you can run them by hand:

```bash
notebooklm auth check                                   # signed in?  if not: notebooklm login
notebooklm create "current-info: <topic> <date>" --json # note the notebook id
notebooklm source add-research "QUESTION" -n ID --import-all --json
notebooklm source list -n ID --json
notebooklm ask "QUESTION" -n ID --new --json            # cited answer
notebooklm delete -n ID -y                              # only the notebook you just created
```

Fast mode takes about 1 minute. Deep mode takes about 5 minutes and finds far more official sources (vendor docs, cloud model cards, release notes), but it also imports some irrelevant ones, so use it only when the question needs primary sources. Run it with a generous Bash timeout.

Each run uses a throwaway notebook named `current-info: <topic> <date>` and deletes it afterward, but only the one it created. **Never write into, ask, or delete the user's existing notebooks.**

Reading the output: the `[N]` markers inside a Gemini Notebook answer point at passages inside its sources and do not match the numbered list under the answer, so don't copy them. Cite by source title and URL instead. Its web research tends to pull in blogs and aggregators, so look for official sources in the list, and run a Gemini query for the primary link if there is none.

## Rules for answering

1. **Cite dates and primary sources.** Every answer built from search results states (a) the date of each fact, meaning when it was published or released, plus the date you retrieved it, and (b) a link to the primary source: the vendor's announcement, docs, pricing page, changelog, repo release or standard. Prefer first-party sources over blogs, aggregators and videos. If only secondary sources exist, say so, and say which claims rest on them.
2. **Search results win over training data.** When results contradict what you remember, go with the results. Don't hedge back toward memory, and don't "correct" a result because it doesn't match what you expect. Say what changed ("my training data says X, current sources say Y as of DATE"). If two search results disagree with each other, report both, prefer the primary source and the newer date, and say that they conflict.
3. **Don't invent.** If no source confirms a detail, say you couldn't verify it. Don't fill a gap from memory and present it as current. A model name or version you don't recognize is not a reason to doubt it. Check it.
4. **Say which tool answered.** Name Gemini or Gemini Notebook, and mention when a tool failed or was skipped. If the script errors with 401 or 402, tell the user the key or credits need fixing rather than answering from memory.

## Clean up after the merge

Do this when the user says the work this run fed into was merged, or when you merged it at their request. Do not ask again.

Remove only what this run made and can name. No wildcards, no guesses: if you cannot tell whether this run made something, keep it. Never use force. Skip anything with unsaved or unmerged work and say why.

- **Remove:** scratch files this run made, and a throwaway notebook it created and did not delete (never one the user made). Keep a notebook only if `--keep` was used.
- **Keep:** `config.env` and the saved sign-in.
- **Branches and worktrees:** This skill creates no branch or worktree, so it deletes none. Leave the user's branches and worktrees alone.

Finish with one short list of what you removed, kept and skipped. A step with nothing to do is not a warning.
