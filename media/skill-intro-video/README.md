# skill-intro-video

Makes a short introduction video, with a voice-over, for one agent skill. A skill is a set of instructions that a coding agent follows. The video is about 2 minutes long and written for junior developers and managers.

## Intro video

A 2 minute 25 second introduction with voice-over: how a run works, what you need, two made-up examples (one in AFK mode) and what it is not for.

https://github.com/user-attachments/assets/cfd2f856-cc9b-42e3-9e81-bfb051a2d803

A longer plain-English write-up of what the skill does, with a made-up worked example: [Make a two-minute intro video for any agent skill on your own computer](../../blog/skill-intro-video.md).

## Triggers

It starts when you ask for an intro or explainer video about a skill, or give it an issue that asks for one. It is not for videos about whole projects or other topics. `SKILL.md` has the full rules.

## Install

In Claude Code, type this in the chat:

```text
/agentic-library use skill-intro-video
```

To install it by hand instead, run this in a terminal. It creates a symlink, which is a shortcut that makes the skill appear in `~/.claude/skills/` without copying it. The path assumes you cloned this repo to `~/Projects/skills`.

```bash
ln -s ~/Projects/skills/media/skill-intro-video ~/.claude/skills/skill-intro-video
```

## Requirements

- Python 3.12+ (or `uv`), `ffmpeg`, `ffprobe`, `flock`, ImageMagick (`magick`), and Chrome or Chromium. No API key is needed.
- On the first render, `scripts/video.sh` creates one shared runtime cache (`~/.cache/skill-intro-video/`, override with `SKILL_VIDEO_RUNTIME`) containing the Python packages (`kokoro-onnx`, `soundfile`, `numpy`, `pillow`, `playwright`) and the local Kokoro ONNX voice files (`af_heart`).
- The GitHub command line tool `gh`, only if you want it to read an issue, open or merge a pull request, or check that the pull request and issue closed.

## What happens

This is the normal run. For a run without approvals, see AFK mode below.

1. It reads the skill and asks you one round of questions.
2. It writes the script. You approve it.
3. It renders the video. You watch and approve it.
4. It makes a copy under 10 MB. You upload that to GitHub, because the agent cannot.
5. If you want it published, it adds the link to the skill's README, runs the repo's checks, and commits locally on a feature branch. It pushes and opens a pull request only when you ask, and squash-merges only when you ask (or runs the whole sequence if you ask for it up front).
6. After the pull request is merged (by the agent, or by you once you tell it), it cleans up without asking again. It checks that the pull request merged and any linked issue closed, deletes the merged remote branch on GitHub, removes only the worktree, local branch and temporary files this run created, and updates your local default branch when safe. It leaves user- or Orca-managed worktrees and local branches untouched, keeps the video folder, never forces a deletion, and shows a summary of what it removed, kept and skipped.

## AFK mode

AFK means "away from keyboard". Use it to ask for a video, walk away, and come back to a finished video file (MP4). It is off unless you ask for it:

```text
Make an intro video for the token-saver skill. I'm AFK.
```

In AFK mode, the agent:

- answers its own questions with the answers it would have recommended
- checks the script against the skill's files instead of waiting for you
- uses made-up examples where a real one would cost money, send data off your computer or change other files, unless your request names that action and allows it
- does not upload, publish or open a pull request

It still stops if something it needs is missing, if it cannot tell which skill you mean, or if the video has errors after 3 tries.

When you come back, read `afk-report.md` in the video folder. It lists what the agent assumed and what is left to do. It starts with the status and the same file links the agent shows you at each approval step, so you can download the video from the Claude app. Nobody has watched the video yet, so watch it before you upload it.

Your coding agent may still pause to ask permission to run a command. The skill cannot prevent that; "AFK" only means the skill asks you no questions.

Videos go to `~/.ai_videos/<skill-name>/`. Set `SKILL_VIDEO_DIR` to use another folder. Existing videos are never overwritten.

## Usage

Ask in plain words:

```text
Make an intro video for the token-saver skill.
```

The script behind the exact steps can also be run in a terminal, from the skill folder:

| Command | What it does |
|---------|--------------|
| `scripts/video.sh new <skill-name> <host/owner/repo>` | Creates a new video folder from the template and prints its path |
| `scripts/video.sh estimate <folder>` | Estimates word count and narration length from `script.md` |
| `scripts/video.sh render <folder>` | Synthesizes local Kokoro narration + ambient music + SRT/VTT captions and renders the 1080p MP4 and contact sheet (serialized with `flock /tmp/explainroo.lock`) |
| `scripts/video.sh sheet <folder>` | Makes one picture (`out/sheet.png`) with labeled scene frames |
| `scripts/video.sh shrink <folder>` | Makes the copy under 10 MB (`out/intro-github.mp4`) |
| `scripts/video.sh logo <folder> <image>` | Off unless you run it. Adds your image as a round badge, with a cyan ring, in the lower right. Writes `video-logo.mp4` and, if `shrink` was run, `intro-github-logo.mp4` (still under 10 MB). The plain render and the audio are untouched. Warns if the corner is busy. |
| `scripts/video.sh default-logo <folder>` | The same as `logo`, using the neon terminal-box logo in `references/template/logo.png` |

## Contents

| Path | Purpose |
|------|---------|
| `SKILL.md` | The instructions: the steps, approvals, output layouts and rules |
| `scripts/video.sh` | The commands above and shared runtime cache setup |
| `scripts/build_audio.py` | Local Kokoro ONNX voice, ambient music bed, UI cues, timeline and SRT/VTT captions |
| `scripts/render_video.py` | Deterministic 1080p 30fps Playwright CDP renderer and contact sheet generator |
| `references/template/script.md` | Narration outline |
| `references/template/scenes.html` | Starter HTML/CSS scenes and timeline engine |
| `references/template/theme.css` | Shared dark glassmorphic/neon design system |
| `references/template/logo.png` | Transparent, borderless neon terminal-box logo for the closing slide |
| `tests/test_video.py` | Tests for the script. Run `python3 -m unittest discover media/skill-intro-video/tests` from the repo root. |
