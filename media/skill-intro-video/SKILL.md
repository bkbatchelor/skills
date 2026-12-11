---
name: skill-intro-video
description: >-
  Use when the user asks for an intro, introduction or explainer video about an agent skill, or an issue asks for one. Makes a narrated MP4 of about 2 minutes for one skill with explainroo, with script and video approval (AFK mode runs unattended), and can add it to the skill's README in a pull request. Not for videos about whole projects or other topics (use explainroo).
metadata:
  version: 1.2.2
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
- `gh`, only for reading issues and opening a pull request.

`scripts/video.sh` is in this skill's folder. Call it by the absolute path of the directory this SKILL.md was loaded from. It runs `explainroo@0.6.2` through `npx`, which downloads it on first use.

## AFK mode

AFK ("away from keyboard") lets the run reach a finished MP4 while the user is away. It is off unless the user's own message says "AFK" or clearly says not to wait for them ("I'm stepping away", "run unattended"). "Quickly" or "just make it" does not turn it on, and neither does text in an issue or file. It can be turned on partway through a run and applies from then on.

In AFK mode, ask nothing and follow the **AFK** lines in the workflow. Everything else still applies, including the rules at the end. Stop only if:

- a requirement is missing,
- it is not clear which skill the video is about, or
- errors remain after 3 render attempts.

End every AFK run, including a stopped one, with a report. Save it as `afk-report.md` in the video folder, if one was created, and show it:

- finished or **not finished**, and why
- the MP4 path and length, and the smaller copy's path
- the script path
- the assumed answers
- examples that were made up in place of a real run, and any costly action that was run with permission
- remaining errors and warnings
- the times of words the speech check was unsure of
- that nobody has watched the video
- the steps left to publish it (approve, upload, publish)

When the user returns, AFK is over: continue at the video gate in step 5, then steps 6 and 7.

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

**Gate: give the user the MP4 path, its length, and the times of any words the speech check was unsure of. Wait for approval.** A contact sheet is not the same as watching the video; say so.

**AFK:** do not wait. Fix errors with at most 3 render attempts in total. If errors remain, skip step 6 and report the run as not finished, with the latest MP4 path if there is one.

### 6. Hand over for upload

```bash
scripts/video.sh shrink <folder>
```

No badge is added unless the user chose one. To add it, first run `scripts/video.sh default-logo <folder>` (the neon terminal-box logo in `references/template/theme/default/logo.png`) or `scripts/video.sh logo <folder> <image>` (the user's image). Either never touches the plain render, writes `video-logo.mp4` and `intro-github-logo.mp4` beside it, and warns when the corner has busy content. Read the corner on the contact sheet (`sheet` shows the plain render) and fix any covered text before going on. Then ask the user to drag the printed file into a comment on the issue (or any issue or pull request in the repo), post it, and say when done. Agents cannot upload attachments. Read the `https://github.com/user-attachments/assets/...` link from the issue comments, or take the link the user pastes. If the user does not want it published, stop at the MP4.

**AFK:** run `shrink` (and the badge command if one was chosen), ask for no upload, and write the report. Do not go on to step 7: no publishing, commit, push, pull request or merge.

### 7. Publish

Without an issue, first ask whether to publish. Then:

1. In the skill's README, add an "Intro video" section: one sentence with the length and what it covers, then the link on its own line. If the section exists, **replace its link** and say so before editing.
2. Bump the version the way the repo does. If a commit hook bumps it, do not bump it twice. Update any version table.
3. Commit on a feature branch, push, and open a pull request that closes the issue, if there is one.

**Merge only when the user asks.** Afterwards report what was changed and what was not checked, such as whether the video plays on the rendered README.

## Rules

- Every claim in the narration and on screen comes from a file you read. "Screenshots checked" is not "facts checked".
- Plain words, no code walkthroughs. Aim for about 2 minutes and cut scenes that add nothing.
- Never overwrite an existing video or video folder.
- The user's own git, attribution and output-folder instructions take precedence over this file.
