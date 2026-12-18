---
title: "Keep a long AI job cheap by reading less and counting with code"
skill: token-saver
domain: efficiency
version: 1.1.3
date: 2026-12-18
---

# Keep a long AI job cheap by reading less and counting with code

**token-saver** is a skill that keeps the rest of a job cheap. A skill is a set of instructions that a coding agent follows. This one is for anyone who asks an AI assistant to work with big files, such as a long chat transcript, a log or a code repository, and does not want to pay for the assistant to read all of it.

## The problem

An AI model reads and writes text in small units called tokens. Tokens set what a job costs. They also limit how much text fits in one request.

Say you have a log file with tens of thousands of lines, and you need the lines about one failed payment. The easy way is to hand the whole file to the model. It reads every line, and you pay for every line. The answer is a few lines long.

Long jobs waste tokens in other ways too. You ask for a small change to a report. The assistant re-reads the whole chat that made the report. Or it asks a model to count rows, a job a few lines of code do exactly and for free.

## What the skill does

**token-saver** changes how Claude spends its effort for the rest of the job. You do not summarize old chats, pick files, make a state file or learn a script path. Claude does that work. In short, it:

- Uses local code for work that has one right answer: counting, sorting, exact text search, pulling out fields, fixing date formats, converting formats, comparing files and checking output.
- Searches large sources and sends the model only the matching passages. If those are not enough, it pulls one more small passage. It never falls back to loading everything.
- Keeps one accepted result per job. The next change starts from that saved result, not from the whole chat.
- Loads only the tools the job needs. A job that needs no tools gets none.
- Keeps answers the size of the request. A one-sentence question gets a one-sentence answer.

It also has a rule for choosing a smaller model. Claude hands work to a smaller model only when the work is bulk, mechanical and checkable by code afterward. If a check fails, it repairs once and checks again. It never retries after a token limit or a usage limit. It sends less input instead.

## An example

This example is made up. The file name and the numbers are not from a real run.

```text
Use token-saver. Find the failed payment for order 4471 in server.log.
```

1. Claude does not open the whole file. It runs a search helper that ships with the skill, asking for lines that match `order 4471`.
2. The helper prints only the matching passages, with a few lines around each match. A passage is a few lines around a match. The output is capped at 6000 characters by default. It also says how many matches are left.
3. You get the answer in a sentence or two, based on those few lines. If you ask for more, Claude pulls one more bounded passage instead of reading the file.

Later, you read the result and say "good". Claude saves it as the accepted result. When you ask for a change, it starts from that saved result plus your new request.

## What you need first

- Git, to download the skill.
- `python3`. The helper commands use only what comes built in with Python, so there is nothing else to install.

## How to use it

1. Download the repo and link the skill into your skills folder:

   ```bash
   git clone https://github.com/bkbatchelor/skills.git
   cd skills
   ln -s "$PWD/efficiency/token-saver" ~/.claude/skills/token-saver
   ```

2. Ask Claude to use token-saver, or say you want to save tokens. Use it when a job touches a large transcript, repo, log or export.

## Things to know

- **token-saver** cannot undo the call it was loaded into. That input is already spent. It only makes the work after that call smaller.
- It is not for short one-off questions where nothing large is read.
- Accepted results are saved in `~/.claude/state/token-saver/<job-slug>/accepted.md`, outside your repo. A new accepted result replaces the old one. A rejected result is never saved. You can set `TOKEN_SAVER_STATE` to use a different folder.
- When you ask for usage numbers, it reports only what the harness shows or a session transcript records. The harness is the program that runs Claude. Anything else is shown as `unavailable`, never estimated.

## Learn more

- Skill folder: `efficiency/token-saver/`
- Skills repo on GitHub: https://github.com/bkbatchelor/skills
- This skill on GitHub: https://github.com/bkbatchelor/skills/tree/main/efficiency/token-saver
- README section: `README.md`, "token-saver" under Skill Details
