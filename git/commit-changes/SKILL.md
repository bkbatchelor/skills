---
name: commit-changes
description: >-
  Use only when the user explicitly asks to commit, including `git commit -a`. Commits all changes (--staged: only what is staged; --split: several commits after approval) with a conventional message (Type(Scope): Summary). Never trigger proactively or after finishing work. Not for amending, pushing or opening a PR (use commit-commands:commit-push-pr).
metadata:
  version: 2.0.5
  author: Brian Batchelor
  tags: [git, commit, conventional-commits]
---

# Commit Changes Skill

This skill commits changes with a specific commit message format. By default it makes one commit holding all changes. It never pushes, amends or edits files.

## Triggers

Narrow on purpose: committing changes history, so run this skill only on an explicit request.

Use when the user says things like:
- "commit this", "commit my changes", `git commit -a`
- "commit what I've staged", "commit my staged changes"
- "commit this as separate commits", "split this into commits"
- asks for a commit message for, or a commit of, a diff

Skip when:
- The user has not asked to commit. Never commit proactively after finishing work.
- They want only to stage files, or to amend.
- They want a push or a PR. Use `commit-commands:commit-push-pr`.

## Options

Read these from the arguments or from the plain wording of the request.

| Option | Plain request | Effect |
|--------|---------------|--------|
| none | "commit this" | One commit with all modified, deleted and new files (`.gitignore` applies) |
| `--staged` | "commit what I've staged" | One commit with only what is staged |
| `--split` | "make separate commits" | Several commits from all changes, after the user approves a plan |
| `--staged --split` | "split my staged changes" | Several commits from only the staged content |

## Commit Message Rules

### Subject Line Format
`<Type>(<Scope>): <Summary>` (Scope is optional)

Rules:
- Start with uppercase letter
- Use imperative mood ("Add", not "Added")
- No period at end
- Maximum 50 characters

### Body Rules
- Explain *what* and *why* (not *how*)
- Wrap at 72 characters
- Separate from subject line with a blank line

## Commit Types
| Type | Description |
|------|-------------|
| feat | Introduces a new feature |
| fix | Patches a bug in the codebase |
| docs | Changes related to documentation |
| style | Formatting changes (whitespace, formatting, etc.) |
| refactor | Code changes that neither fix bugs nor add features |
| perf | Performance improvements |
| test | Adding or correcting tests |

## Examples

### Good Commit Messages

**Feature:**
```
feat(auth): Add JWT authentication

Implement JWT-based authentication to enhance security.
This replaces the basic session-based approach.
```

**Fix:**
```
fix(api): Resolve timeout on large requests

Increase timeout limit to handle large dataset requests.
Previously, requests with >1000 records would timeout.
```

**Documentation:**
```
docs(readme): Update installation instructions

Clarify Python version requirements and add troubleshooting section.
```

**Style:**
```
style(format): Apply prettier formatting

Standardize code formatting across the project.
```

**Refactor:**
```
refactor(validation): Extract validation logic

Move validation rules to separate module for better maintainability.
```

**Performance:**
```
perf(query): Optimize database queries

Add indexes to improve query performance by 50%.
```

**Test:**
```
test(user): Add unit tests for user service

Cover edge cases for user creation and update operations.
```

### Bad Commit Messages (Rule Violations)

**Lowercase subject:**
```
feat(auth): add user authentication
```
*Incorrect: Subject must start with uppercase*

**Period at end:**
```
feat(auth): Add user authentication.
```
*Incorrect: No period at end of subject*

**Too long:**
```
feat(auth): Add user authentication and improve security and fix bugs
```
*Incorrect: Exceeds 50 character limit*

**Past tense:**
```
feat(auth): Added user authentication
```
*Incorrect: Must use imperative mood*

**Missing type:**
```
Add user authentication
```
*Incorrect: Missing commit type*

**Bad body (explains how, not what/why):**
```
feat(auth): Add user authentication

Changed the code to use JWT tokens instead of sessions.
Added new middleware and updated routes.
```
*Incorrect: Body explains how, not what/why*

## Agent Workflow

Run every command from the repository root (`git rev-parse --show-toplevel`).

### 1. Check the repository

```bash
git status --porcelain --untracked-files=all
git ls-files -u
for h in MERGE_HEAD CHERRY_PICK_HEAD REVERT_HEAD; do
  git rev-parse -q --verify "$h" >/dev/null && echo "$h"
done
ls -d "$(git rev-parse --git-path rebase-merge)" "$(git rev-parse --git-path rebase-apply)" "$(git rev-parse --git-path sequencer)" 2>/dev/null
```

Check each name separately: `git rev-parse --verify` accepts only one at a time. A rebase is detected by its folder, not by `REBASE_HEAD`, which can remain after the rebase ends. A `sequencer` folder means a cherry-pick or revert of several commits is unfinished, even without its `_HEAD`.

Report and stop if there are conflicts, if a merge, rebase, cherry-pick or revert is in progress, or if there is nothing to commit. With `--staged`, "nothing to commit" means `git diff --cached --quiet` exits 0.

### 2. Protect a partial stage

Skip this step with `--staged`.

If something is staged (`git diff --cached --quiet` exits 1) **and** there are also unstaged or untracked changes, ask whether to commit everything or only the staged part. Wait for the answer. "Only the staged part" means continue as `--staged`.

### 3. Check what will be committed

Before staging or committing, look at the files that are about to go in (`--staged`: the staged ones). Stop and ask if any of them:

- looks like a secret (`.env`, private keys, `credentials.json`, tokens inside the content)
- is new and unexpectedly large (over 5 MB) or an unexpected binary

If the user says to leave a file out, unstage it if it is staged (with `--staged`, ask first), and exclude it in step 4. Unstage with `git restore --staged -- <path>`, or `git rm --cached -f -- <path>` in a repository with no commits yet. Both keep the working file.

### 4. Stage

- With `--staged`: **never run `git add`** or `git commit -a`.
- Otherwise: `git add -A`, or `git add -A -- . ':(exclude,literal)<path>'` for each file the user left out

### 5. Inspect

```bash
git diff --staged
```

### 6. Commit

Without `--split`, write the subject `<Type>(<Scope>): <Summary>` (Scope is optional) and a body explaining *what* and *why* (not *how*), then:

```bash
git commit -m "<Type>(<Scope>): <Summary>" -m "<Body>"
```

With `--split`, follow the next section.

Afterwards, list the commits made and the files in each.

## Splitting Into Several Commits

### Plan

1. List the files: `git -c core.quotePath=false diff --cached --name-status --no-renames`. If a path is still shown in double quotes (it contains a quote, backslash, tab or newline), report it and stop before changing the stage.
2. Group them by purpose: one feature or fix per commit, with its tests and docs.
3. Order the commits so that changes others depend on come first.
4. Use whole files only. Each file goes into exactly one commit. A file with mixed changes goes with its main purpose; say so in the plan.
5. Keep a renamed file's old and new paths in the same commit.
6. Show the plan (each commit's message and files) and **wait for approval**. Always, even if the changes belong together; in that case say so and propose one commit.

### Commit

Save the staged content as a snapshot first. Each commit takes its files from the snapshot, never from the working files, so unstaged edits stay out and stay untouched.

```bash
git write-tree          # prints the snapshot ID; keep it as <snapshot>
git rev-parse -q --verify HEAD   # keep as <start>; prints nothing if there are no commits yet
git -c core.quotePath=false diff --no-renames --name-only --diff-filter=A   # keep as <intent-to-add>
```

The second command lists files marked with `git add -N`. They are not in the snapshot, and emptying the stage removes the mark.

Then, for each commit in the plan:

```bash
git reset -q            # empty the stage; working files are not touched
git --literal-pathspecs restore --staged --source=<snapshot> -- <files in this commit>
git commit -m "<Type>(<Scope>): <Summary>" -m "<Body>"
```

In a repository with no commits yet, use `git read-tree --empty` in place of `git reset -q` for the first commit.

Do not use `git add` inside this loop: it would pull in unstaged edits.

After the last commit, if `<intent-to-add>` is not empty, mark those files again:

```bash
git --literal-pathspecs add -N -- <intent-to-add>
```

### If a commit or restore fails

Stop. Keep the commits already made. Put the files not yet committed back on the stage:

```bash
git --literal-pathspecs restore --staged --source=<snapshot> -- <remaining files>
```

If that command fails too, put the whole snapshot back instead:

```bash
git read-tree <snapshot>
```

Then mark any `<intent-to-add>` files again, as above.

Either restore can stage a reversal of changes that a hook made during the earlier commits, such as an old version number. Check the files those commits touched:

```bash
git -c core.quotePath=false log --format= --name-only <start>..HEAD
git --literal-pathspecs diff --cached -- <those files>
```

If there were no commits before this run, use `HEAD` in place of `<start>..HEAD`. If no commit was made, skip this check: with no files listed, `diff` would show everything.

Report the error and what is left. If the second command shows anything, name those files and tell the user that their staged content undoes a hook's change, so they should check it before committing.

## Constraints

- **Never** use `git reset --hard`, `--amend`, `--no-verify`, `git push` or `git stash`
- **Never edit working files**
- With `--staged`, commit only staged content and ignore untracked files
- If a commit fails in any mode, report the error and stop

## Repository Hooks

Some repositories enable git hooks that amend extra changes into the commit, such as this repository's `post-commit` hook, which sets a skill's `metadata.version`. Those changes are made by the hook, not by this skill, and are expected. Do not undo them or treat them as staging.

## Clean up after the merge

Do this when the user says the work this run fed into was merged, or when you merged it at their request. Do not ask again.

Remove only what this run made and can name. No wildcards, no guesses: if you cannot tell whether this run made something, keep it. Never use force. Skip anything with unsaved or unmerged work and say why.

- **Remove:** nothing. The skill leaves no files, branches or stashes. The snapshot from `git write-tree` is an unreferenced object that git removes on its own.
- **Keep:** the commits.
- **Branches and worktrees:** The skill never pushes and never deletes, so it removes no local branch, remote branch or worktree after a merge.

Finish with one short list of what you removed, kept and skipped. A step with nothing to do is not a warning.
