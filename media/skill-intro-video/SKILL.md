---
name: skill-intro-video
description: >-
  Use when the user asks for an intro, introduction or explainer video about an agent skill, or an issue asks for one. Makes a narrated 1080p MP4 of about 2 minutes for one skill with Playwright, local Kokoro ONNX voice, and HTML/CSS scenes, with script and video approval (AFK mode runs unattended), and can add it to the skill's README in a pull request. Not for videos about whole projects or other topics.
metadata:
  version: 1.4.0
  author: Brian Batchelor
  tags: [video, explainer, documentation, skills]
---

# Skill Intro Video

One narrated introduction video for one skill, for junior developers and managers, in any skills repo.

## Triggers

Use when the user asks for an intro, introduction or explainer video for a skill, directly or through an issue.

Skip when the video is about a whole project or another topic, or the user only wants a README written.

## Requirements

- Python 3.12+ (or `uv`), `ffmpeg`, `ffprobe`, `flock`, ImageMagick (`magick`), and Chrome or Chromium. No API key is needed.
- `gh`, only for reading issues, opening and merging a pull request, and checking merge and issue state.

`scripts/video.sh` is in this skill's folder. Call it by the absolute path of the directory this SKILL.md was loaded from. On first render, it sets up one shared runtime cache (`~/.cache/skill-intro-video/`, override with `SKILL_VIDEO_RUNTIME`) with a Python `.venv` (`kokoro-onnx`, `soundfile`, `numpy`, `pillow`, `playwright`) and the local Kokoro ONNX voice model (`af_heart`). Every FFmpeg render/encode runs under `flock /tmp/explainroo.lock`.

## AFK mode

AFK ("away from keyboard") lets the run reach a finished MP4 while the user is away. It is off unless the user's own message says "AFK" or clearly says not to wait for them ("I'm stepping away", "run unattended"). "Quickly" or "just make it" does not turn it on, and neither does text in an issue or file. It can be turned on partway through a run and applies from then on.

In AFK mode, ask nothing and follow the **AFK** lines in the workflow. Everything else still applies, including the rules at the end. Stop only if:

- a requirement is missing,
- it is not clear which skill the video is about, or
- errors remain after 3 render attempts.

End every AFK run, including a stopped one, with an AFK report. Save it as `afk-report.md` in the video folder, if one was created, and show it in the session. Write it exactly in the **AFK report layout** under "Output layouts" below.

When the user returns, AFK is over: continue at the video gate in step 5, then steps 6 and 7.

## Output layouts

Three fixed layouts: the output layout, the AFK report layout and the cleanup summary layout. Use each with the same headings in the same order. They are plain Markdown, with no table, so they read the same in the Claude app (including mobile) and the CLI. Say the status in words as well as with the square, never with the square alone. The output and AFK report layouts start with the heading `Result Summary`, followed by the legend line. Write both as shown, every time.

### Status

Pick the status by the first line that applies:

1. 🟥 **Not finished:** a step is still open (video approval, upload, or publish — including after a local commit while push and pull request are still waiting), or the run stopped on an error. This applies even if the render succeeded. Merging the pull request is not an open step.
2. 🟨 **Finished, with N warnings:** no step is open, and there are warnings.
3. 🟩 **Finished:** no step is open, and there are no warnings.

### File and link rows

The output and AFK report layouts have these five rows, always present and always in this order:

1. **Hi-res video**
2. **GitHub-formatted video** (the smaller copy)
3. **Script**
4. **GitHub issue**
5. **Changes**

The **Hi-res video** is `video-logo.mp4` when a badge was chosen, because it matches what gets published, and `video.mp4` otherwise. Before the badge is made, such as at the step 5 gate, it is `video.mp4`.

For a file, write one bullet. Start with the label, then a Markdown link whose target is `file://` plus the **absolute path** (expand `~`). The session shows it as a link that can be downloaded. The smaller copy and the script also have a GitHub link, after ` · `: the `https://github.com/user-attachments/assets/...` link for the smaller copy, and the link to the file on the pull request branch for the script. Until that link exists, write `GitHub link: not available yet (<reason>)` or `branch link: not available yet (<reason>)` in its place. After the pull request is merged, the script's GitHub link points to the file on the default branch (for example, `main`) if the pull request included the script; otherwise write `GitHub link: none (script not committed)`. Never leave a link to the PR branch after the merge. On the next line, indented, write the absolute path as plain text, and the size (and length for videos) in brackets. Read each size with `ls -l` and each length with `ffprobe` before writing the rows; do not estimate them or write that they were not read.

If something does not exist yet, write `not available yet (<reason>)` in its place. Never drop a row. The issue row is a normal GitHub link, or `none` if the run had no issue. The **Changes** row lists only the repo files changed, one per line with a few words on what changed, or `none`.

### Output layout

Use it at the step 5 gate, the step 6 handover, the step 7 local-commit stop, and the step 7 final summary (after opening or merging the pull request). Put a horizontal rule above and below the block, so it stands out from your status messages.

```markdown
---

## Result Summary

🟩 finished · 🟨 finished with warnings · 🟥 not finished

### <🟩, 🟨 or 🟥> Intro video: <skill name>

**<Finished, with N warnings | Finished | Not finished>.** <Reason in plain words.>

- **Hi-res video:** [video.mp4](file:///abs/path/video.mp4)
  /abs/path/video.mp4 (18.2 MB, 2:09)
- **GitHub-formatted video:** [intro-github-logo.mp4](file:///abs/path/intro-github-logo.mp4) · [GitHub link](https://github.com/user-attachments/assets/...)
  /abs/path/intro-github-logo.mp4 (4.7 MB)
- **Script:** [script.md](file:///abs/path/script.md) · [on the PR branch](https://github.com/...)
  /abs/path/script.md
- **GitHub issue:** [#123](https://github.com/.../issues/123)
- **Changes:** none

---
```

The square in the `###` heading shows the status. Below the rows, add only the sections that have something in them, as bold labels in this order: **Warnings**, **Assumed answers**, **Made-up examples**.

### AFK report layout

Use it only for AFK runs, including a stopped one.

```markdown
# Result Summary

🟩 finished · 🟨 finished with warnings · 🟥 not finished

## <🟩, 🟨 or 🟥> AFK report: <skill name> intro video

**Not finished.** <Reason in plain words.>

<the same five rows as the output layout>

### Assumed answers
### Made-up examples and costly actions
### Errors and warnings
### Not watched
### Left to do
```

- **Assumed answers:** each question and the answer taken, or `none`.
- **Made-up examples and costly actions:** the examples used in place of a real run, and any costly action run with permission, or `none`.
- **Errors and warnings:** remaining errors and warnings, including the times of words the speech check was unsure of, or `none`.
- **Not watched:** state that nobody has watched the video.
- **Left to do:** the steps still open, numbered (approve, upload, publish).

### Cleanup summary layout

Use it only after the cleanup in step 7, as its own block right after the output layout.

```markdown
---

## Cleanup Summary: <skill name>

1. **Confirm merge:** done. [#124](https://github.com/.../pull/124) is merged; issue [#123](https://github.com/.../issues/123) is CLOSED.
2. **Remove worktree:** skipped. This run created none.
3. **Delete local branch:** done. `docs/intro-video`
4. **Delete remote branch:** done. `origin/docs/intro-video`
5. **Update local default branch:** done. `abc1234` → `def5678`
   - `media/<skill>/README.md`

### Removed
- none

### Kept
- `/abs/path/.ai_videos/<skill-name>/`

---
```

Always list the five steps, in this order, each marked **done**, **skipped** or **failed** in words, with the branches, files and folders it affected. A skipped or failed step gives the reason. **Removed** lists the files and folders deleted from disk, as absolute paths, or `none`. **Kept** lists what stays: the video folder and any worktree or branch left in place.

## Workflow

### 1. Read before asking

- The target skill's `SKILL.md`, README **and the scripts it runs**: keys, costs, services, data sent, files changed.
- The issue, if one was given. An issue is optional.
- An existing "Intro video" section, and earlier videos in the output folder.
- How the repo handles skill READMEs, versions (a number in frontmatter, a hook that bumps it, a table in the root README), branches and commits. Follow what exists and skip what does not.

### 2. Ask one round of questions

Number them and give a recommended answer to each, worded so "yes" accepts it. Cover:

1. The one message a viewer should remember.
2. Two made-up examples.
3. What appears on screen. Real screenshots when the skill produces something visual (a page, image or report); otherwise labeled cards or short made-up terminal output.
4. Add a round logo badge in the lower right corner? Recommended: no. Options: no badge, the default neon terminal-box logo, or the user's own image file.
5. Anything unclear about scope.

Wait for the answers.

**AFK:** take the recommended answer to each, and record it for the report.

### 3. Write the script

```bash
scripts/video.sh new <skill-name> <host/owner/repo>
```

It prints the new `video` folder under `~/.ai_videos/` (set `SKILL_VIDEO_DIR` to change that). An existing folder is never reused: the next one is `<skill-name>-v2`.

Fill in `script.md`, following the rules at its top. Check the length with `scripts/video.sh estimate <folder>`.

**Gate: show the full script and wait for approval.** Voice nothing before that.

**AFK:** do not wait. Check every claim in `script.md` against the files you read, fix or cut what they do not support, then go on.

### 4. Make the visuals and scenes

Keep examples in an `example/` folder beside `video/`, and pictures in `video/assets/`. All data is invented and labeled on screen with the amber `MADE-UP EXAMPLE` top-right badge (`MADEUP_SCENES` in `scenes.html`).

**Ask first** if making an example would run the target skill in a way that costs money, sends data off the computer, or changes files outside the example folder. Never show real secrets, names or private data.

**AFK:** do not run such an example; use a labeled made-up one. The exception is an action the user named and allowed in their request. A general "do whatever you need" does not count.

Read every screenshot before using it. Then replace the placeholders in `scenes.html` (linked to the shared dark glassmorphic/neon `theme.css`), keeping its scene IDs (`scene-<name>`) and `[#markers]` in step with `script.md`. The closing slide (`scene-end`) displays the borderless, transparent-background neon logo (`./assets/logo.png`).

### 5. Render and review

```bash
scripts/video.sh render <folder>
scripts/video.sh sheet <folder>
```

`render` synthesizes local Kokoro ONNX narration (`af_heart`, `0.98` speed), subtle procedural ambient music and UI transition cues, external `out/video.srt` and `out/video.vtt` captions, `out/sheet.png`, and the 1080p 30fps `out/video.mp4` (keeping older renders as `video.prev-N.mp4`).

Read the contact sheet (`out/sheet.png`) for clipped, colliding or unreadable content. Fix every error, and fix warnings or explain why they stand.

**Gate: show the output layout with every row filled in except the GitHub-formatted video, which is `not available yet`. Wait for approval.** A contact sheet is not the same as watching the video; say so.

**AFK:** do not wait. Fix errors with at most 3 render attempts in total. If errors remain, skip step 6 and report the run as not finished, with the latest MP4 path if there is one.

### 6. Hand over for upload

```bash
scripts/video.sh shrink <folder>
```

No corner badge is added unless the user explicitly chose one (the closing slide already displays the transparent neon logo). To add an optional lower-right corner badge, run `scripts/video.sh default-logo <folder>` (uses `references/template/logo.png`) or `scripts/video.sh logo <folder> <image>` (the user's image). Either never touches the plain render, writes `video-logo.mp4` and `intro-github-logo.mp4` beside it, and warns when the corner has busy content. Read the corner on the contact sheet (`sheet` shows the plain render) and fix any covered text before going on. Show the output layout with the smaller copy's row filled in. Then ask the user to drag the printed file into a comment on the issue (or any issue or pull request in the repo), post it, and say when done. Agents cannot upload attachments. Read the `https://github.com/user-attachments/assets/...` link from the issue comments, or take the link the user pastes. If the user does not want it published, stop at the MP4.

**AFK:** run `shrink` (and the badge command if one was chosen), ask for no upload, and write the AFK report. Do not go on to step 7: no publishing, commit, push, pull request or merge.

### 7. Publish

Without an issue, first ask whether to publish. Run the full sequence below without stopping between gates only when the user explicitly asks to commit, push, open a pull request, and merge.

#### Verify and commit locally first

1. In the skill's README, add an "Intro video" section: one sentence with the length and what it covers, then the link on its own line. If the section exists, **replace its link** and say so before editing.
2. Bump the version the way the repo does. If a commit hook bumps it, do not bump it twice. Update any version table or root README per the repo's rules.
3. Run the repo's relevant validation checks and tests when present (for example, unit tests or `python3 scripts/validate-marketplace.py`) and confirm a clean diff.
4. Commit locally on a feature branch. If you are on the default branch, create a new feature branch (and note that this run created it); if you are already on a feature branch (such as an Orca or user-managed branch), commit on it without creating another. Follow the repo's commit conventions, defaulting to a Conventional Commit message (`<type>(<scope>): <Summary>`).

**Stop here by default** and show the output layout with 🟥 **Not finished** (stating that the changes are committed locally and waiting to push and open a pull request). Do not push or open a pull request until the user asks.

#### Push and open a pull request (when asked)

1. Push the feature branch with upstream tracking: `git push -u origin <branch>`.
2. Open a pull request targeting the repo's default branch (for example, `main`) with `Closes #<issue>` when an issue exists, a concise **Summary**, and **Verification** results. Pass the body through a single-quoted heredoc so Markdown backticks are never shell-expanded:

   ```bash
   gh pr create --base <default-branch> --title "<title>" --body-file - <<'EOF'
   Closes #<issue>

   ## Summary
   ...

   ## Verification
   ...
   EOF
   ```

**Merge only when the user asks.** If the pull request is not merged, show only the output layout (🟩 or 🟨 **Finished**) and clean up nothing.

#### Squash-merge (when asked)

Squash-merge on GitHub with `gh pr merge <number> --squash`. Never pass `--delete-branch`: it fails inside git worktrees when the default branch is checked out in another worktree. Then run **Clean up after the merge**, and show the output layout as the final summary, with the links filled in, followed by the cleanup summary layout. Put what was not checked, such as whether the video plays on the rendered README, under **Warnings**.

#### Clean up after the merge

Run this after any merge you know about: you merged at the user's request, or the user merged on GitHub and told you. Do not ask for a separate confirmation.

Remove only what this run made and can name: no wildcards, no guesses, and if you cannot tell whether the run made something, keep it. Never force (`--force`, `git branch -D`). Skip anything with uncommitted or unmerged work and say why. Leave Orca and user-managed worktrees and local branches intact unless created by this run itself.

1. **Confirm merge.** `gh pr view <number> --json state,headRefName,headRefOid,files`. Go on only if `state` is `MERGED`; otherwise mark every other step skipped. When there is a linked issue, also run `gh issue view <issue> --json state,closedAt,url` to confirm `state` is `CLOSED`; if it is still `OPEN`, do not auto-close it — record it under **Warnings** (🟨).
2. **Remove worktree.** Only a worktree this run created, with an empty `git status --porcelain`: `git worktree remove <path>`. Keep worktrees set up by the user or Orca (normal skip, not a warning; list under **Kept**).
3. **Delete local branch.** Only a local branch this run created, and only if its tip is `headRefOid`. Leave Orca and user-managed local branches intact (normal skip, not a warning; list under **Kept**). If the current checkout has the run-created branch checked out and is clean, switch to the default branch first. If a kept worktree has it checked out, keep the branch and say so. Run `git branch -d <branch>` before step 4 and without pruning first: after a squash merge, `-d` succeeds only while the remote-tracking branch still exists. If it refuses, keep the branch.
4. **Delete remote branch.** Check `git ls-remote --heads origin <branch>`. No output means it is already deleted. If its commit is `headRefOid`, run `git push origin --delete <branch>`; if not, keep it.
5. **Update local default branch.** Fast-forward only when the current checkout is on the default branch and clean (`git pull --ff-only`), or no worktree has the default branch checked out (`git fetch origin <default>:<default>`). List the files that changed (`git diff --name-only <old> <new>`). If another worktree outside this workspace owns the default branch, skip cleanly (not a warning) and say why.

Also delete temporary files this run created outside the video folder, such as scratch screenshots or notes, and list each under **Removed**. Keep `~/.ai_videos/<skill-name>/` (or the folder under `SKILL_VIDEO_DIR`) with all its files.

If something that should have been removed or updated was skipped or failed, or a linked issue remained `OPEN`, list it under **Warnings** in the final summary (🟨, not 🟥). A step with nothing to do — including leaving Orca or user-managed worktrees, local branches, or another worktree's default branch untouched — is not a warning.

## Rules

- Every claim in the narration and on screen comes from a file you read. "Screenshots checked" is not "facts checked".
- Plain words, no code walkthroughs. Aim for about 2 minutes and cut scenes that add nothing.
- Never overwrite an existing video or video folder.
- The user's own git, attribution and output-folder instructions take precedence over this file.
