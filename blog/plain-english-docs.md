---
title: "Write instructions that a beginner can follow"
skill: plain-english-docs
domain: docs
version: 1.0.6
date: 2026-12-18
---

# Write instructions that a beginner can follow

**plain-english-docs** is a skill that makes a coding agent write documentation in short, concrete sentences. It is for anyone who needs a setup guide, a README or a help message that a non-technical reader can follow.

## The problem

You ask an AI model to write a setup guide. It comes back looking professional. Then a new colleague tries it and gets stuck on the second step.

Reading the guide, you see why. Words like "leverage" and "utilize" sit where "use" would do. A step says "Click the gear icon in the top right", and the gear moved last month. One term was explained in a glossary three pages away. Nothing says what to do when a step fails.

Nobody wrote this on purpose. It is the stiff, padded style that AI models drift into. This post calls it agent English. Readers pay for it: they want to get something done, and the text makes it harder.

## What the skill does

A skill is a set of instructions that a coding agent follows. **plain-english-docs** gives the agent a set of writing rules and a way to check its own text. The rules cover:

- **One mode per section.** Each section is a tutorial (teaches a beginner by doing), a how-to (gives the steps to finish a task), a reference (lists facts to look up) or an explanation (gives background and reasons). Modes are never mixed. If a how-to needs background, the background goes in its own block that the reader can skip.
- **Terms defined where they first appear.** The definition sits in the same sentence, not in a glossary.
- **Steps written as commands.** One action per step, starting with a verb. The place comes before the action: "In Settings, click Publish." Steps use menu names, not screen directions.
- **No reasons inside steps, no em dashes, no talking down.** Words such as "simply", "just" and "easy" stay out of instructions.
- **Failure coverage.** Every step that can fail says what the failure looks like and what to do next.
- **A ban list.** The file `banned-words.md` lists agent-English words and the plain word to use instead. When you catch a new one, the skill adds it to the list.

## An example

This example is made up. The sample text and the file name are invented to show how the skill works.

Say a draft guide contains these two lines:

```text
Utilize the settings menu — it is easy.
Simply leverage the export button.
```

You ask the agent to rewrite them with the skill. The skill ends with a self-check, and part of that check is a small script. You can also run the script yourself on any text file:

```text
python3 docs/plain-english-docs/scripts/check.py sample.md
```

1. The script counts em dashes (the long dash character) in the file. It finds one, on line 1.
2. The script compares each line with the ban list. It reports four hits: "leverage", "utilize", "simply" and "easy".
3. The agent fixes each hit. It writes steps as commands, with the place first, and adds a line for what to do if a step fails. A rewrite could look like this: "In Settings, click Export. If the Export button is missing, ask the project owner to give you edit access, then reload the page."

The script exits with 0 when the file is clean and 1 when it finds something. That gives you a quick pass or fail.

## What you need first

- Python 3, only if you want to run `scripts/check.py`.
- Nothing else. The skill works on its own.

The skill is meant to work together with two other skills, `generate-readme` and `html-artifacts`. They decide what goes in a document and how it looks. **plain-english-docs** decides how each sentence reads.

## How to use it

1. Run this in a terminal from the root of the skills repository. It creates a symlink, a shortcut that makes the skill appear in `~/.claude/skills/` without copying it:

   ```bash
   ln -s "$PWD/docs/plain-english-docs" ~/.claude/skills/plain-english-docs
   ```

2. Ask your agent to write or fix a guide, README or help message for a non-technical reader. The skill starts when the task matches that description.

## Things to know

- It does not apply to code comments, commit messages or files written for agents, such as `SKILL.md`, `CLAUDE.md` and prompts.
- The reader is assumed to be non-technical by default, even when the audience is developers. The skill keeps the technical term and defines it where it first appears.
- `scripts/check.py` only counts em dashes and finds ban-list words. The other checks in the self-check, such as undefined terms and the weakest sentence, are done by the agent reading the text.
- The skill does not invent failures. If it does not know how a step fails, it tells you so.

## Learn more

- Skill folder: `docs/plain-english-docs/`
- Skills repo on GitHub: https://github.com/bkbatchelor/skills
- This skill on GitHub: https://github.com/bkbatchelor/skills/tree/main/docs/plain-english-docs
- README section: `README.md`, "plain-english-docs" under Skill Details
