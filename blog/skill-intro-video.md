---
title: "Make a two-minute intro video for any agent skill on your own computer"
skill: skill-intro-video
domain: media
version: 1.3.0
date: 2026-12-18
---

# Make a two-minute intro video for any agent skill on your own computer

**skill-intro-video** turns one agent skill into a narrated video of about two minutes, rendered right on your computer. A skill is a set of instructions that a coding agent follows. This skill is for teams, junior developers and managers who want a quick way to see what a skill does without reading long setup files.

## The problem

A team builds a library of agent skills. Each skill has an instruction file, scripts and a README, which is the main guide file in a project folder. When a new teammate or a manager wants to know what a skill does, they face a wall of text.

A short explainer video solves that, but making one by hand takes hours. You have to write a script, record a voice-over, which is spoken narration played over the video, draw slides, set the timing and shrink the file so it fits on GitHub. Most teams skip the video.

## What the skill does

**skill-intro-video** writes, draws, voices and renders an intro video for one skill in any skills repository, which is a folder of files that Git tracks. Everything runs on your computer through `explainroo`, so you need no API key, which is a paid password for an outside cloud service. It:

- Reads the skill's instruction file, README and scripts so every spoken claim matches what the skill does.
- Writes a short script and waits for your approval before making any voice audio.
- Renders a full-size MP4, which is a standard video file, plus a contact sheet, which is one picture of 12 sample frames, so you can check for clipped or overlapping text.
- Makes a copy under 10 MB for GitHub, and can add an optional round logo badge with a cyan ring in the lower right corner.
- Adds an "Intro video" section to the skill's README and opens a pull request, which is a request to merge changes into a GitHub repository, if you want to publish it.

## An example

This example is made up. The run and file paths are not from a real session.

```text
Make an intro video for the token-saver skill.
```

1. **skill-intro-video** reads `token-saver` and asks one round of questions: the main message, two made-up examples, what to show on screen and whether to add a logo badge.
2. It creates `~/.ai_videos/token-saver/`, writes `script.md` and waits for your approval.
3. It builds scenes with labeled, made-up data, renders `video.mp4` and makes `sheet.png` with 12 sample frames. It waits for you to watch and approve the video.
4. It shrinks the video to `intro-github.mp4` (under 10 MB) and prints the path. Drag that file into a GitHub comment and share the link. Agents cannot upload GitHub attachments themselves.
5. If you want it published, the skill adds the link to the skill's README and opens a pull request. It merges only when you ask, then removes the merged branch and keeps your video folder.

## What you need first

- The `explainroo` plugin, which is an add-on that makes the voice and video on your computer. No API key is needed.
- Node.js (`npx`), `ffmpeg`, `ffprobe`, ImageMagick (`magick`) and Chrome or Chromium. The first run downloads `explainroo@0.6.2` and its voice files.
- The GitHub command line tool `gh`, only if you want the skill to read a GitHub issue, open a pull request or check that it merged.

## How to use it

1. Install the skill in Claude Code by typing this in the chat:

   ```text
   /agentic-library use skill-intro-video
   ```

   To install it by hand instead, clone the repository to `~/Projects/skills`. Then run this in a terminal, which is the text command window on your computer, to make a symlink (a shortcut that links the folder without copying it):

   ```bash
   ln -s ~/Projects/skills/media/skill-intro-video ~/.claude/skills/skill-intro-video
   ```

2. Ask your agent for an intro video about a skill:

   ```text
   Make an intro video for the token-saver skill.
   ```

   Add "I'm AFK" to your message to turn on AFK ("away from keyboard") mode.

## Things to know

- **skill-intro-video** covers one agent skill at a time. For videos about whole projects or other topics, use `explainroo` directly.
- A normal run pauses for your approval twice: after the script and after the render. It also asks before running any example that costs money, sends data off your computer or changes other files.
- In AFK mode, it takes its recommended answers, tries up to 3 renders if errors appear, saves `afk-report.md` in the video folder and stops before uploading or opening a pull request. Watch the video yourself before uploading it.
- Existing folders and renders are never overwritten. A second run for `token-saver` goes to `token-saver-v2`, older renders stay as `video.prev-1.mp4` and `SKILL_VIDEO_DIR` lets you choose another output folder.

## Learn more

- Skill folder: `media/skill-intro-video/`
- Skills repo on GitHub: https://github.com/bkbatchelor/skills
- This skill on GitHub: https://github.com/bkbatchelor/skills/tree/main/media/skill-intro-video
- README section: `README.md`, "skill-intro-video" under Skill Details
