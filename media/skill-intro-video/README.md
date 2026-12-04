# skill-intro-video

Makes a short introduction video, with a voice-over, for one agent skill. A skill is a set of instructions that a coding agent follows. The video is about 2 minutes long and written for junior developers and managers.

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

- The `explainroo` plugin, which makes the voice and the video on your computer. No API key is needed.
- Node.js, `ffmpeg` and ImageMagick. The first run downloads explainroo and its voice files.
- The GitHub command line tool `gh`, only if you want it to read an issue or open a pull request.

## What happens

1. It reads the skill and asks you one round of questions.
2. It writes the script. You approve it.
3. It renders the video. You watch and approve it.
4. It makes a copy under 10 MB. You upload that to GitHub, because the agent cannot.
5. If you want it published, it adds the link to the skill's README and opens a pull request. It merges only if you ask.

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
| `scripts/video.sh render <folder>` | Makes the voice, checks, renders and verifies |
| `scripts/video.sh sheet <folder>` | Makes one picture with 12 sample frames |
| `scripts/video.sh shrink <folder>` | Makes the copy under 10 MB |

## Contents

| Path | Purpose |
|------|---------|
| `SKILL.md` | The instructions: the steps, approvals and rules |
| `scripts/video.sh` | The four commands above |
| `references/template/` | Script outline, scene drawings, shared look, settings and color theme |
| `tests/test_video.py` | Tests for the script. Run `python3 -m unittest discover media/skill-intro-video/tests` from the repo root. |
