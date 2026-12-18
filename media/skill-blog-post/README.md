# skill-blog-post

Writes one blog post about one agent skill. A skill is a set of instructions that a coding agent follows. The post is plain Markdown, written for readers who are not technical, and is saved in this repo as `blog/<skill-name>.md`.

A longer plain-English write-up of what the skill does, with a made-up worked example: [Turn any agent skill into a plain-English blog post](../../blog/skill-blog-post.md).

## Triggers

It starts when you ask for a blog post or written explainer about a skill, or give it an issue that asks for one. It is not for videos (use `skill-intro-video`) or for posting to an outside blog. `SKILL.md` has the full rules.

## Install

In Claude Code, type this in the chat:

```text
/agentic-library use skill-blog-post
```

To install it by hand, run this in a terminal. It creates a symlink, a shortcut that makes the skill appear in `~/.claude/skills/` without copying it. The path assumes you cloned this repo to `~/Projects/skills`.

```bash
ln -s ~/Projects/skills/media/skill-blog-post ~/.claude/skills/skill-blog-post
```

## Requirements

- `git`.
- `gh`, only to read an issue or open a pull request.
- The `plain-english-docs` skill, if you have it. Without it, the rules in `SKILL.md` apply.

No API key and no account are needed. Nothing is published outside the repo.

## What happens

1. It reads the skill, its README section and its scripts, and asks you one round of questions.
2. It copies `references/template/post.md` to `blog/<skill-name>.md` and writes the post. Every post has the same headings in the same order, and the skill's name is in bold wherever it appears in the text. The post ends with GitHub links to the skills repo and the skill's folder, taken from the repo's `origin` remote.
3. It checks the post against the template and the skill's files. You approve the draft.
4. If you want, it links the post from the skill's README and opens a pull request. It merges only if you ask.

## AFK mode

AFK means "away from keyboard". It is off unless you ask for it:

```text
Write a blog post for the token-saver skill. I'm AFK.
```

The agent takes its own recommended answers, skips the approval, and does not commit, push or open a pull request. It ends with a result summary listing the answers it assumed.

## Files

- `SKILL.md`: Triggers, workflow, approval gate and rules
- `references/template/post.md`: The post template
