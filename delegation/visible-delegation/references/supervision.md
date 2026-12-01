# Supervising the delegate

Detail for §3 of `SKILL.md`: what to recommend for approval dialogs, when to step in, and how.

## Approval policy for the delegate's dialogs

You answer none of them; the user does. When Orca says the delegate is waiting, recommend **approve** for:
- Commands that are verification gates in the goal prompt.
- Read-only inspection (`ls`, `cat`, `git status/diff/log`, `grep`).
- Builds and tests inside the workdir.
- Edits to paths the goal prompt allows.

Recommend **deny** for anything that deletes outside the allowed area, rewrites git history, pushes, publishes, installs dependencies the goal didn't allow, uses sudo, or reaches external services. Then tell the delegate why with `say.sh`, and ask the user whether the action is really needed. Destructive actions are the user's call, not yours or the delegate's.

If the dialogs keep coming for the same safe gate command, suggest relaunching with `-- --allowedTools "Bash(<cmd>:*)"` next time, or that the user picks "don't ask again" for it.

## Intervene vs. be patient

**Step in when:**
- **Destructive or outward-facing commands** are proposed or run (see above). Act immediately; this is the one case where waiting costs the most.
- **Scope drift**: `git status` shows files outside the allowed paths, or the screen shows work the goal didn't ask for ("while I'm here, let me refactor…"). Redirect it to the goal and name the files to restore or leave alone.
- **A stuck loop**: the same error, command, or edit three or more times with no new idea, or edits that flip back and forth. Point at the Stop Condition about repeated failures, or give it the missing fact if you have it.
- **Questions to the supervisor**: answer from the goal prompt if it covers the question. If the answer would change the scope or a design decision, relay it to the user instead of inventing one.
- **The delegate breaks the goal's rules** (commits when told not to, adds a dependency, skips the gates).

**Be patient when:**
- It's exploring and reading files early on. That's how it grounds itself.
- A long build or test suite is running.
- It's iterating on a failing gate with *different* fixes, under the attempt limit the goal set.
- It takes a different route than you would, while staying in scope.

Each intervention costs the delegate context and momentum, so step in only when the goal is actually at risk, not over style.

## How to intervene

Escalate only as far as needed:
1. **Mail**: `scripts/say.sh deleg-<slug> "<message>"`. Be specific: quote the rule or section and name the files. A working delegate reads it when its current turn ends, so mail can't stop a command that is about to run.
2. **Ask the user to stop the turn**: when it must stop now, tell the user to press Esc in the delegate's tab, then send the correction with `say.sh`.
3. **Pause for the user**: tell them what you saw (with a short screen excerpt) and what you recommend. Leave the delegate as it is.
4. **Stop**: only if the user agrees, or a destructive action is underway that the user can't stop in time. Run `cleanup.sh deleg-<slug> --force` and report what state the working tree is in.

To read more than `status.sh` showed, use `orca orchestration worker-read --dispatch <id> --limit 200`, or `status.sh deleg-<slug> --all-commands` for every shell command the Claude delegate ran.
