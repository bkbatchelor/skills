# commit-changes

Commits your changes using a fixed commit message template. By default it puts all changes in one commit.

A commit is a saved change in git, the tool that tracks file history. Staging marks changes with `git add`, so the next commit includes them. An untracked file is a new file that git does not track yet.

## Options

| Type this | What you get |
|-----------|--------------|
| `/commit-changes` | One commit with all modified, deleted and new files. Files listed in `.gitignore` stay out. |
| `/commit-changes --staged` | One commit with only what you have staged |
| `/commit-changes --split` | A plan for several commits, made after you approve it |
| `/commit-changes --staged --split` | The same, using only what you have staged |

It asks before it continues if:

- you staged only part of your changes and did not use `--staged`
- a file looks like a secret, or a new file is unexpectedly large or binary

Splitting works on whole files. It cannot put parts of one file into different commits.

## Triggers

It runs only when you ask for a commit, for example with "commit this" or "commit what I've staged". It never runs on its own, pushes or amends. `SKILL.md` lists every trigger phrase and when to skip the skill.

## Install

In Claude Code, type this in the chat:

```text
/agentic-library use commit-changes
```

To install it by hand instead, run this in a terminal. It creates a symlink, which is a shortcut that makes the skill appear in `~/.claude/skills/` without copying it. The path assumes you cloned this repo to `~/Projects/skills`.

```bash
ln -s ~/Projects/skills/git/commit-changes ~/.claude/skills/commit-changes
```

## Contents

| Path | Purpose |
|------|---------|
| `SKILL.md` | The instructions: options, commit message rules, workflow, splitting, limits, and how it handles repository hooks (scripts that git runs at set points, such as before a commit) |
