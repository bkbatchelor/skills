---
title: "Hand a task to a second AI agent, watch it work, and get it back checked"
skill: visible-delegation
domain: delegation
version: 2.0.5
date: 2026-12-18
---

# Hand a task to a second AI agent, watch it work, and get it back checked

**visible-delegation** is a skill for anyone who wants a second AI agent to do part of a job while they keep an eye on it. The second agent works in a terminal tab you can watch. Your own agent then checks the results before it tells you they are good. A skill is a set of instructions that a coding agent follows. An agent is an AI assistant that can run commands and change files.

## The problem

Say you are fixing a website. One small job is dull and separate from the rest: update the install steps in a README, which is the first page of a project. You would like another agent to do it while you carry on.

The easy way is to start the other agent quietly in the background. That is where trouble starts. You cannot see what it is doing. You cannot stop it or point it somewhere else. If it goes wrong, you find out only when the damage is done.

And when it says "all finished", you have to take its word for it. A report is a claim. It is not proof.

## What the skill does

The **visible-delegation** skill hands a clearly bounded task to another agent session, either Claude Code or opencode. The other session is called the delegate. Your own agent is the supervisor. The delegate runs in a terminal tab in Orca, an app for running coding agents side by side. The skill starts it there as a supervised Orca worker. You can watch every step and take over at any moment.

The supervisor does five things:

- Writes a goal for the delegate: what to do, what counts as done, what is off limits, which checks to run and when to stop. It uses the `goal-prompt-generator` skill for this if it is installed.
- Opens the delegate in its own tab and gives it the goal.
- Waits. Orca sends the supervisor a message when the delegate finishes, asks a question, waits for an approval or exits. The supervisor does not keep polling.
- Runs the checks from the goal itself, and looks at which files changed, before it reports.
- Closes the delegate's tab when the work is done.

## An example

This example is made up, to show the shape of a run. Nothing here was run for real.

You type this to your agent:

```text
Delegate the README install-steps fix to another agent. Let me watch it.
```

Then:

1. Your agent shows you a short summary: the goal, the checks, what is off limits, and the delegate's name, such as `deleg-readme`. It also gives you the path of the goal file.
2. It opens a new tab called `deleg-readme` in Orca and starts the delegate there. You can click over and watch.
3. The delegate edits the README. At one point it asks to run a command, and an approval dialog appears in its tab. Your agent tells you whether it is safe to approve. You answer the dialog yourself in the tab.
4. The delegate reports that it is done. Your agent does not take that on trust. It runs each check from the goal itself and compares the answers with what the goal said to expect. It also looks at the list of changed files.
5. You get a report that says VERIFIED, FAILED VERIFICATION or BLOCKED. It lists each check with the expected and actual result, how many "definition of done" items were met, and which files changed. Then the tab is closed.

If a check fails, the report says so. Your agent does not quietly fix the delegate's work and call it a pass.

## What you need first

- **Orca**, the app, and its `orca` command. Check with `orca status`.
- **jq**, a small command-line tool for reading JSON data.
- The delegate's command on your computer: `claude` or `opencode`.
- The `goal-prompt-generator` skill is optional. Without it, your agent writes the goal itself.

## How to use it

1. Install it. In Claude Code, type `/agentic-library use visible-delegation`. This also installs `goal-prompt-generator`.
2. Ask for it in plain words, for example "delegate this task to another agent and check the result".

## Things to know

- **It starts only when you ask.** It never launches a delegate on its own.
- **Approvals are yours.** Orca does not let one agent answer another agent's approval dialogs. You answer them in the delegate's tab, and your agent tells you what it recommends.
- **Some commands are blocked.** For Claude delegates, the launch denies commands such as `git push`, `git reset --hard`, `sudo` and recursive deletes.
- **The task needs a clear finish line.** If the request is vague, the skill settles the open questions with you first.
- **A delegate that edits the same repo as you gets its own copy** (an Orca worktree), so two agents do not edit one set of files at the same time.
- **If you type in the delegate's tab, you have taken over.** Your agent stops sending it messages until you hand it back.

## Learn more

- Skill folder: `delegation/visible-delegation/`
- Skills repo on GitHub: https://github.com/bkbatchelor/skills
- This skill on GitHub: https://github.com/bkbatchelor/skills/tree/main/delegation/visible-delegation
- README section: `README.md`, "visible-delegation" under Skill Details
