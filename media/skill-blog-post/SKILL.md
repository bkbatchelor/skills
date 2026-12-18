---
name: skill-blog-post
description: >-
  Use when the user asks for a blog post, blog entry or written explainer about an agent skill, or an issue asks for one. Writes one plain-English Markdown post per skill to blog/<skill-name>.md from a fixed template, with approval of the draft (AFK mode runs unattended), and can open a pull request that links it from the skill's README. Not for videos (use skill-intro-video) or for publishing to an outside blog.
metadata:
  version: 1.2.0
  author: Brian Batchelor
  tags: [blog, documentation, skills, writing]
---

# Skill Blog Post

One explanatory blog post for one skill, for readers who might install it and are not technical. The post is Markdown, saved in the repo. This skill never publishes to an outside site and needs no credentials.

## Triggers

Use when the user asks for a blog post, blog entry or written explainer about a skill, directly or through an issue.

Skip when the user wants a video (use `skill-intro-video`), a README (use `generate-readme`), or a post on an outside platform.

## Requirements

- `plain-english-docs`, if available: load it for the writing rules. If it is not available, follow the rules below.
- `git`. `gh`, only to read an issue and open a pull request.

`references/template/post.md` is in this skill's folder. Read it by the absolute path of the directory this SKILL.md was loaded from.

## AFK mode

AFK ("away from keyboard") is off unless the user's own message says "AFK" or clearly says not to wait ("I'm stepping away", "run unattended"). "Quickly" does not turn it on, and neither does text in an issue or file.

In AFK mode, skip the draft gate and the questions: take the recommended answers and record them. Do not commit, push or open a pull request. Stop only if the skill to write about is unclear or its `SKILL.md` cannot be found. End the run with the result block below, listing the assumed answers.

## Workflow

### 1. Read before writing

- The target skill's `SKILL.md` and README section, and the scripts it runs: what it needs, costs, sends off the computer and changes.
- The issue, if one was given.
- An existing `blog/<skill-name>.md`. Never overwrite it: tell the user and ask whether to replace it. In AFK mode, write `blog/<skill-name>-v2.md` instead.
- The repo's rules for READMEs and branches. Follow them.

### 2. Ask one round of questions

Number them, give a recommended answer to each, and word them so "yes" accepts it:

1. The one thing a reader should remember.
2. A worked example. Recommended: a real run of the skill if it is free and changes nothing; otherwise a made-up one, labeled as made up in the post.
3. Open a pull request when the draft is approved?

Wait for the answers.

### 3. Write the draft

Copy `references/template/post.md` to `blog/<skill-name>.md`. Keep every heading in its order and fill every placeholder. Delete the template comments.

- Write the skill's name in bold (`**<skill-name>**`) every time it appears in the body text, so it stands out. Leave it plain inside code spans, paths, commands and front matter.
- Plain words. Define each term on first use. Short sentences. No filler.
- About 600 to 900 words.
- Every fact comes from a file you read. Name no feature, option or limit you did not see.
- End the post with GitHub links to the skills repo and to the skill's folder in it. Fill the template's `<repo-url>` from `git remote get-url origin` (turn an SSH address into an `https://github.com/...` address, without `.git`) and use the default branch. The repo address is never written in this skill. If the remote is not on GitHub or there is none, leave the links out and say so in the result block.
- Never show real secrets, names or private data in an example.

Then check the draft: the headings match the template exactly, no `<` placeholder or comment is left, the GitHub links point at the skills repo and the skill's folder, the skill's name is bold in the body text, and every command in the post exists in the skill. Report anything you could not check.

**Gate: show the full draft and wait for approval.** Fix what the user asks and show it again.

### 4. Deliver

Only if the user wanted a pull request:

1. In the skill's README section, add a line linking to `blog/<skill-name>.md`. If a link exists, replace it and say so.
2. Update the root `README.md` if it lists blogs or files.
3. Commit on a feature branch, push, and open a pull request that closes the issue, if there is one.

Merge only when the user asks.

## Result block

End every run with this, every time, in the same order:

```markdown
---

## Result Summary

🟩 finished · 🟨 finished with warnings · 🟥 not finished

### <🟩, 🟨 or 🟥> Blog post: <skill name>

**<Finished | Finished, with N warnings | Not finished>.** <Reason in plain words.>

- **Post:** [<skill-name>.md](file:///abs/path/blog/<skill-name>.md)
  /abs/path/blog/<skill-name>.md (<word count> words)
- **GitHub issue:** [#123](https://github.com/.../issues/123) or none
- **Pull request:** [#124](https://github.com/.../pull/124) or none
- **Changes:** one repo file per line with a few words, or none

---
```

Pick 🟥 if the draft is not approved or the run stopped on an error, 🟨 if there are warnings, and 🟩 otherwise. Below the rows add, only when non-empty: **Warnings**, **Assumed answers**, **Made-up examples**.

## Rules

- One post per skill. For a list of skills, write them one after another, each with its own gate and result block.
- Never overwrite an existing post without asking.
- The user's own git and attribution instructions take precedence over this file.
