---
title: "Save your work in git with a clear message, every time"
skill: commit-changes
domain: git
version: 2.0.5
date: 2026-12-18
---

# Save your work in git with a clear message, every time

**commit-changes** is a skill for anyone who uses git. When you ask, it saves your changes as a commit and writes the commit message in a fixed format. A skill is a set of instructions that a coding agent follows. A commit is a saved change in git, the tool that tracks the history of your files.

## The problem

You finish a change and need to save it. You have to stage the right files, which means marking them with `git add` so the next commit includes them. Then you have to write a message that explains the change to the next person who reads the history.

On a busy day the message gets short and vague. Two weeks later, nobody can tell what "fix stuff" fixed. On a team, every person words messages a little differently, so the history is hard to scan.

It gets harder when one sitting changes two unrelated things. A login form and its tests should be saved as two commits, each with its own message. Doing that by hand takes care, and it is easy to put the wrong file in the wrong commit.

## What the skill does

**commit-changes** saves your work and writes the message for you. In a normal run it:

- puts all your changes in one commit: modified, deleted and new files, except files listed in `.gitignore`
- writes the message as `Type(Scope): Summary`, for example `fix(api): Resolve timeout on large requests`
- follows the message rules: the summary starts with a capital letter, uses the imperative ("Add", not "Added"), has no period at the end and stays within 50 characters
- adds a short body that explains what changed and why, not how
- stops and asks before it commits a file that looks like a secret, or a new file that is unexpectedly large or binary

It also has three modes. `--staged` commits only what you already staged. `--split` plans several commits and makes them after you approve the plan. You can combine the two.

## An example

This example is made up, to show how a run goes. Say you changed a login page and added tests for it. You type:

```text
commit this as separate commits
```

1. The skill checks the repository. It stops if there are conflicts, or if a merge, rebase, cherry-pick or revert is unfinished. It also stops if there is nothing to commit.
2. It looks at the files that are about to go in, and finds nothing that looks like a secret.
3. It shows you a plan. In this example, one commit holds the login form and the other holds its tests. Each has its message and its files. It waits for you to approve.
4. You say yes. It makes the two commits, for example `feat(auth): Add login form` and `test(auth): Cover login errors`.
5. It lists the commits it made and the files in each.

Splitting works on whole files. It cannot put parts of one file into different commits. If one commit fails, it stops. The commits already made are kept, and the files not yet committed are staged again.

## What you need first

- A git repository with changes to commit.
- Nothing else. The skill has no scripts and needs no account or key.

## How to use it

1. In Claude Code, type `/agentic-library use commit-changes` to install it.
2. Ask for a commit, for example "commit this", or type `/commit-changes`. Add `--staged` or `--split` when you want one of those modes.

## Things to know

- It runs only when you ask for a commit. It never commits on its own after finishing other work.
- It never pushes, amends a commit or edits your files. If you want a push or a pull request, use a different skill, `commit-commands:commit-push-pr`.
- If you staged only part of your changes and did not use `--staged`, it asks whether to commit everything or only the staged part.
- Some repositories have hooks, which are scripts that git runs at set points, such as during a commit. A hook may add a change to your commit, for example a new version number. That is expected, and the skill leaves it alone.

## Learn more

- Skill folder: `git/commit-changes/`
- Skills repo on GitHub: https://github.com/bkbatchelor/skills
- This skill on GitHub: https://github.com/bkbatchelor/skills/tree/main/git/commit-changes
- README section: `README.md`, "**commit-changes**" under Skill Details
