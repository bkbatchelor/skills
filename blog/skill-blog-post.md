---
title: "Turn any agent skill into a plain-English blog post"
skill: skill-blog-post
domain: media
version: 1.2.0
date: 2026-12-18
---

# Turn any agent skill into a plain-English blog post

**skill-blog-post** turns one agent skill into one plain-English blog post saved in your project. It is for anyone who wants non-technical readers to understand what a skill does before they install it.

## The problem

You have a folder of skills for your coding agent, an AI tool that reads and edits files for you. Each skill has a `SKILL.md` file written for the agent and a README, the overview file in a project folder, written for people who already know the tools.

Then someone outside your team asks what a skill does and whether to install it. Handing them `SKILL.md` does not help. It is full of workflow rules, file paths and commands meant for an AI model, not a person deciding if the tool fits their work.

Writing an explainer by hand takes time. Asking an agent with no structure gives you a different layout each time, jargon and guessed features. You want every post to share the same shape, stick to real facts and wait for your approval.

## What the skill does

A skill is a set of instructions that a coding agent follows. **skill-blog-post** reads a skill's `SKILL.md`, its README section and any scripts it runs. It writes one Markdown file (Markdown is a plain-text format for headings, lists and links) in your repository, a folder tracked by Git (a tool that records file changes).

- **Uses a fixed template.** It copies `references/template/post.md` to `blog/<skill-name>.md`, keeping the same headings in the same order.
- **Asks one round of questions.** It asks for the main takeaway, the worked example and whether you want a pull request (a request to merge changes on GitHub), each with a recommended answer.
- **Sticks to verified facts.** Every detail comes from the skill's files, and made-up examples are labeled as made up.
- **Waits for your approval.** It checks the draft against the template and the skill's files, then shows you the full post before continuing.
- **Links and delivers on request.** If you want a pull request, it links the post from the skill's README, updates the root `README.md` if needed, commits on a feature branch (a separate line of work in Git) and opens the pull request. After the merge, it removes the merged branch and updates local `main` while keeping the post.

## An example

This example is made up. The run below is invented to show how **skill-blog-post** works.

You want a blog post explaining the `token-saver` skill. In your agent chat, type:

```text
Write a blog post for the token-saver skill.
```

1. **skill-blog-post** reads `token-saver`'s `SKILL.md`, its README section and its scripts. It checks whether `blog/token-saver.md` already exists.
2. It asks three numbered questions with recommended answers: the main takeaway, whether to use a real or made-up example, and whether to open a pull request. You reply "yes".
3. It writes `blog/token-saver.md` from `references/template/post.md`, puts the skill's name in bold in the body text, adds GitHub links from the `origin` remote (the GitHub address linked to your local folder) and checks every heading, placeholder and command.
4. It shows you the full draft and waits. Once you approve it, it links `blog/token-saver.md` in the skill's README, commits on a feature branch, pushes and opens a pull request.

## What you need first

- Git.
- `gh`, the GitHub command-line tool, only to read a GitHub issue or open a pull request.
- The `plain-english-docs` skill, if installed. Without it, the rules in `SKILL.md` apply.
- No API key and no outside blog account. Nothing is published outside the repository.

## How to use it

1. In Claude Code, type this command in the chat:

   ```text
   /agentic-library use skill-blog-post
   ```

   To install **skill-blog-post** by hand instead, run this in a terminal. It creates a symlink, a shortcut that makes the skill appear in `~/.claude/skills/` without copying it, assuming you cloned the repository to `~/Projects/skills`:

   ```bash
   ln -s ~/Projects/skills/media/skill-blog-post ~/.claude/skills/skill-blog-post
   ```

   If the terminal says the path does not exist, replace `~/Projects/skills` with your clone path.

2. In your agent chat, ask for a blog post about a skill or paste a GitHub issue that asks for one:

   ```text
   Write a blog post for the token-saver skill.
   ```

   If the agent says it cannot find `SKILL.md`, check the skill name and make sure you are inside the skills repository.

## Things to know

- **skill-blog-post** never publishes to an outside website and merges a pull request only when you ask.
- It writes one post per skill. Given a list of skills, it writes them one after another, with a separate approval step for each.
- It never overwrites an existing `blog/<skill-name>.md` without asking.
- AFK ("away from keyboard") mode is off unless your own message asks for it, not an issue or file. In AFK mode, **skill-blog-post** uses its recommended answers, skips approval, writes `blog/<skill-name>-v2.md` if a post exists and never commits, pushes or opens a pull request.

## Learn more

- Skill folder: `media/skill-blog-post/`
- Skills repo on GitHub: https://github.com/bkbatchelor/skills
- This skill on GitHub: https://github.com/bkbatchelor/skills/tree/main/media/skill-blog-post
- README section: `README.md`, "skill-blog-post" under Skill Details
