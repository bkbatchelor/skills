---
title: "Hand a task to another AI agent and know when it is done"
skill: goal-prompt-generator
domain: delegation
version: 1.0.11
date: 2026-12-18
---

# Hand a task to another AI agent and know when it is done

**goal-prompt-generator** is a skill for anyone who wants another AI agent to do a piece of work on its own. It turns a plan into a written brief that the agent can follow without help. A skill is a set of instructions that a coding agent follows. An agent is an AI assistant that can run commands and change files.

## The problem

You have spent an hour with an AI agent working out a plan. You know which files to change, which choices you made and which ideas you threw away. Now you want a second agent to do the work while you do something else.

The second agent knows none of this. It cannot see your conversation. It does not know what "the bug" means or which option you picked. So it guesses. It changes files you wanted left alone. It stops halfway, or it says it is done when it is not.

You come back to a result and have no quick way to tell whether it is right. You have to work through the whole plan again to check.

## What the skill does

**goal-prompt-generator** packages the plan into a goal prompt. A goal prompt is a document that another session can pick up cold, work on without supervision, and that you can grade pass or fail afterwards. The skill only writes the prompt. It does not start the other agent.

Every goal prompt has the same seven sections:

- **Objective:** what to build or change, and why.
- **Background:** what a newcomer needs to know, including choices already made.
- **Definition of Done:** a checklist where each item is clearly true or false.
- **Repo Constraints:** which files may change, which must not, and the git rules. A repo is the folder that holds a project's code.
- **Verification Gates:** the exact commands to run and the result each one should give.
- **Stop Conditions:** the cases where the agent must halt and ask instead of guessing.
- **Completion Report:** what the agent hands back at the end.

Before it writes, the skill looks at your real repo. It checks that every file it names exists and finds the real test commands. When that is cheap, it runs them and records the starting result, so old failures are not blamed on the new work.

## An example

This example is made up. The project and the numbers do not exist.

Suppose you want a background session to add a `--dry-run` option to an `export` command. With this option, the command shows what it would write and writes nothing. You type:

```text
Package the plan to add a --dry-run flag to the export command so a background session can do it.
```

1. The skill finds the export command in your repo and the command that runs its tests.
2. It runs the tests once to see the starting state. Say 42 tests pass.
3. It writes the goal prompt. One Definition of Done item reads: "`export --dry-run` exits 0 and creates no files." One Stop Condition reads: "The export command does not exist where the plan says it does."
4. Its reply is a short note, such as "Assumed the flag is for the command line only. Baseline: 42 tests pass." Below the note is the whole prompt in one block that you can copy.

You paste that block into the other session. When it finishes, you read its Completion Report. It lists each Definition of Done item with proof, so you can check the work without redoing the plan.

## What you need first

- Read access to the repo the work will happen in, so the skill can check paths and commands.
- A plan or task to package. It can be an earlier plan in the chat, a plan file, an issue, or a description you give.

Nothing else.

## How to use it

1. Install it. In Claude Code, type `/agentic-library use goal-prompt-generator`. Or link the folder by hand:

   ```bash
   ln -s ~/Projects/skills/delegation/goal-prompt-generator ~/.claude/skills/goal-prompt-generator
   ```

   The path assumes you cloned the skills repo to `~/Projects/skills`.

2. Ask for it in plain words, such as "write a goal prompt for this" or "hand this task off to another session".

## Things to know

- It writes the prompt and stops. It does not run the task, and it does not launch or watch the other agent. For that, use `visible-delegation`.
- A plan that is too vague, such as "make auth better", gets a question or two first. The skill will not hide an open decision inside the prompt.
- It writes one goal per prompt. If your plan reads like three projects, it splits it and says what order to run them in.
- If it cannot read your repo, it marks every path and command as unchecked.

## Learn more

- Skill folder: `delegation/goal-prompt-generator/`
- Skills repo on GitHub: https://github.com/bkbatchelor/skills
- This skill on GitHub: https://github.com/bkbatchelor/skills/tree/main/delegation/goal-prompt-generator
- README section: `README.md`, "goal-prompt-generator" under Skill Details
