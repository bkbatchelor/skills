---
name: skill-intro-video
description: >-
  Use when the user asks for an intro, introduction or explainer video about an agent skill, or an issue asks for one. Makes a narrated MP4 of about 2 minutes for one skill with explainroo, with script and video approval (AFK mode runs unattended), and can add it to the skill's README in a pull request. Not for videos about whole projects or other topics (use explainroo).
metadata:
  version: 1.3.0
  author: Brian Batchelor
  tags: [video, explainer, documentation, skills]
---

# Skill Intro Video

One narrated introduction video for one skill, for junior developers and managers, in any skills repo.

## Triggers

Use when the user asks for an intro, introduction or explainer video for a skill, directly or through an issue.

Skip when the video is about a whole project or another topic (use `explainroo`), or the user only wants a README written.

## Requirements

- The `explainroo` plugin. Load its skill (`explainroo:explainroo`) for how voicing, scenes and checks work. If it is not available, stop and tell the user to install it.
- Node.js (`npx`), `ffmpeg`, `ffprobe`, ImageMagick (`magick`), and Chrome or Chromium.
- `gh`, only for reading issues, opening a pull request and checking that it merged.

`scripts/video.sh` is in this skill's folder. Call it by the absolute path of the directory this SKILL.md was loaded from. It runs `explainroo@0.6.2` through `npx`, which downloads it on first use.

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

1. 🟥 **Not finished:** a step is still open (video approval, upload or publish), or the run stopped on an error. This applies even if the render succeeded. Merging the pull request is not an open step.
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

For a file, write one bullet. Start with the label, then a Markdown link whose target is `file://` plus the **absolute path** (expand `~`). The session shows it as a link that can be downloaded. The smaller copy and the script also have a GitHub link, after ` · `: the `https://github.com/user-attachments/assets/...` link for the smaller copy, and the link to the file on the pull request branch for the script. Until that link exists, write `GitHub link: not available yet (<reason>)` or `branch link: not available yet (<reason>)` in its place. After the pull request is merged, the script's GitHub link points to the file on the default branch (`main`) if the pull request included the script; otherwise write `GitHub link: none (script not committed)`. Never leave a link to the PR branch after the merge. On the next line, indented, write the absolute path as plain text, and the size (and length for videos) in brackets. Read each size with `ls -l` and each length with `ffprobe` before writing the rows; do not estimate them or write that they were not read.

If something does not exist yet, write `not available yet (<reason>)` in its place. Never drop a row. The issue row is a normal GitHub link, or `none` if the run had no issue. The **Changes** row lists only the repo files changed, one per line with a few words on what changed, or `none`.

### Output layout

Use it at the step 5 gate, the step 6 handover and the step 7 final summary. Put a horizontal rule above and below the block, so it stands out from your status messages.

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

1. **Confirm merge:** done. [#123](https://github.com/.../pull/123) is merged.
2. **Remove worktree:** skipped. This run created none.
3. **Delete local branch:** done. `docs/intro-video`
4. **Delete remote branch:** done. `origin/docs/intro-video`
5. **Update local main:** done. `abc1234` → `def5678`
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

Fill in `script.md`, following the rules at its top. Check the length with `npx --yes explainroo@0.6.2 voice <folder> --estimate`.

**Gate: show the full script and wait for approval.** Voice nothing before that.

**AFK:** do not wait. Check every claim in `script.md` against the files you read, fix or cut what they do not support, then go on.

### 4. Make the visuals and scenes

Keep examples in an `example/` folder beside `video/`, and pictures in `video/assets/`. All data is invented and labeled on screen (`madeUp`).

**Ask first** if making an example would run the target skill in a way that costs money, sends data off the computer, or changes files outside the example folder. Never show real secrets, names or private data.

**AFK:** do not run such an example; use a labeled made-up one. The exception is an action the user named and allowed in their request. A general "do whatever you need" does not count.

Read every screenshot before using it. Then replace the placeholders in `scenes.js`, keeping its scene names and `[#markers]` in step with `script.md`. `format.js` has `shots` for wide and phone, light and dark screenshots.

### 5. Render and review

```bash
scripts/video.sh render <folder>
scripts/video.sh sheet <folder>
```

Read the contact sheet for clipped, colliding or unreadable content. Fix every error, and fix warnings or explain why they stand. An overlap warning between two pictures that replace each other in one scene is expected. Older renders are kept as `video.prev-N.mp4`.

**Gate: show the output layout with every row filled in except the GitHub-formatted video, which is `not available yet`, and the times of any words the speech check was unsure of under **Warnings**. Wait for approval.** A contact sheet is not the same as watching the video; say so.

**AFK:** do not wait. Fix errors with at most 3 render attempts in total. If errors remain, skip step 6 and report the run as not finished, with the latest MP4 path if there is one.

### 6. Hand over for upload

```bash
scripts/video.sh shrink <folder>
```

No badge is added unless the user chose one. To add it, first run `scripts/video.sh default-logo <folder>` (the neon terminal-box logo in `references/template/theme/default/logo.png`) or `scripts/video.sh logo <folder> <image>` (the user's image). Either never touches the plain render, writes `video-logo.mp4` and `intro-github-logo.mp4` beside it, and warns when the corner has busy content. Read the corner on the contact sheet (`sheet` shows the plain render) and fix any covered text before going on. Show the output layout with the smaller copy's row filled in. Then ask the user to drag the printed file into a comment on the issue (or any issue or pull request in the repo), post it, and say when done. Agents cannot upload attachments. Read the `https://github.com/user-attachments/assets/...` link from the issue comments, or take the link the user pastes. If the user does not want it published, stop at the MP4.

**AFK:** run `shrink` (and the badge command if one was chosen), ask for no upload, and write the AFK report. Do not go on to step 7: no publishing, commit, push, pull request or merge.

### 7. Publish

Without an issue, first ask whether to publish. Then:

1. In the skill's README, add an "Intro video" section: one sentence with the length and what it covers, then the link on its own line. If the section exists, **replace its link** and say so before editing.
2. Bump the version the way the repo does. If a commit hook bumps it, do not bump it twice. Update any version table.
3. Commit on a feature branch, push, and open a pull request that closes the issue, if there is one.

**Merge only when the user asks.** After a merge, clean up, then show the output layout as the final summary, with the links filled in, followed by the cleanup summary layout. Put what was not checked, such as whether the video plays on the rendered README, under **Warnings**. If the pull request is not merged, show only the output layout and clean up nothing.

#### Clean up after the merge

Run this after any merge you know about: you merged at the user's request, or the user merged on GitHub and told you. Do not ask for a separate confirmation.

Remove only what this run made and can name: no wildcards, no guesses, and if you cannot tell whether the run made something, keep it. Never force (`--force`, `git branch -D`). Skip anything with uncommitted or unmerged work and say why.

1. **Confirm merge.** `gh pr view <number> --json state,headRefName,headRefOid,files`. Go on only if `state` is `MERGED`; otherwise mark every other step skipped.
2. **Remove worktree.** Only a worktree this run created, with an empty `git status --porcelain`: `git worktree remove <path>`. Keep worktrees set up by the user or Orca.
3. **Delete local branch.** Only if its tip is `headRefOid`. If the main checkout has it checked out and is clean, switch to the default branch first. If a kept worktree has it checked out, keep the branch and say so. Then `git branch -d <branch>`, before step 4 and without pruning first: after a squash merge, `-d` succeeds only while the remote-tracking branch still exists. If it refuses, keep the branch.
4. **Delete remote branch.** Check `git ls-remote --heads origin <branch>`. No output means it is already deleted. If its commit is `headRefOid`, run `git push origin --delete <branch>`; if not, keep it.
5. **Update local main.** Fast-forward the default branch: `git pull --ff-only` in the clean checkout that has it, or `git fetch origin main:main` when none does. List the files that changed (`git diff --name-only <old> <new>`).

Also delete temporary files this run created outside the video folder, such as scratch screenshots or notes, and list each under **Removed**. Keep `~/.ai_videos/<skill-name>/` (or the folder under `SKILL_VIDEO_DIR`) with all its files.

If something that should have been removed or updated was skipped or failed, list it under **Warnings** in the final summary (🟨, not 🟥). A step with nothing to do is not a warning.

## Rules

- Every claim in the narration and on screen comes from a file you read. "Screenshots checked" is not "facts checked".
- Plain words, no code walkthroughs. Aim for about 2 minutes and cut scenes that add nothing.
- Never overwrite an existing video or video folder.
- The user's own git, attribution and output-folder instructions take precedence over this file.
