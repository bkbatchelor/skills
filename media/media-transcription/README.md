# media-transcription

Turns a local audio or video file into a transcription package with one command. A package is a folder of related files. By default the skill sends the audio through OpenRouter, a service that gives one API key access to many AI models. The speech model is ElevenLabs Scribe v2 and the chapter model is Google's Gemini Flash. It can also call Google's Gemini API directly instead. It uses ffmpeg, a tool that converts audio and video files.

See [Turn a recording into a transcript and captions](../../blog/media-transcription.md) for an example with a recorded interview.

## Intro video

A 2 minute 18 second introduction with voice-over: what the skill does, how it works and what you get.

https://github.com/user-attachments/assets/d940a257-14c5-452a-a7e6-006e11524c84

## What you get

For `talk.mp4`, the skill makes a `talk.transcript/` folder with these files:

| File | Contents |
|------|----------|
| `talk.transcript.md` | A readable transcript, with chapters, speaker turns and timestamps. A timestamp is the point in the recording where the words are spoken. |
| `talk.words.json` | Every word, with its start and end time in seconds, its speaker, its turn and a confidence score. Sound tags such as `[laughs]` are marked as events. JSON is a structured text format. |
| `talk.speakers.json` | The speakers and their turns |
| `talk.chapters.json` | The chapters, with titles, summaries and keywords |
| `talk.srt`, `talk.vtt` | Caption files, in two common formats |
| `manifest.json` | A record of the source file's fingerprint (hash), the provider and models used, the settings, the detected language, the warnings and the cost |
| `_raw/` | The untouched API responses. The package can be rebuilt from them without paying the API again. |

If the file has not changed, the skill reuses the existing package. Add `--force` to build it again.

## How it works

1. ffmpeg converts the input to mono 16 kHz audio. Mono means one audio channel. 16 kHz is a sample rate of 16,000 samples per second.
2. A recording longer than about 11 minutes is cut into parts of about 10 minutes at quiet gaps. The timestamps are shifted so they match the original recording.
3. Each part is compressed to Opus, a small speech-friendly audio format, and sent to OpenRouter. The speech model transcribes it with speaker labels (who is talking) and word timestamps. Requests ask OpenRouter to route only to providers that keep no copy of the data.
4. A second model writes the chapters.

With the `gemini` provider, parts are about 25 minutes long, stay in FLAC (a lossless format), and go through Google's Gemini Files API instead.

## Triggers

It starts when you give it an audio or video file and ask for a transcript, captions, chapters, speaker labels or meeting notes. `SKILL.md` lists every trigger phrase and when to skip the skill.

## Install

In Claude Code, type this in the chat:

```text
/agentic-library use media-transcription
```

To install it by hand instead, run this in a terminal. It creates a symlink, which is a shortcut that makes the skill appear in `~/.claude/skills/` without copying it. The path assumes you cloned this repo to `~/Projects/skills`.

```bash
ln -s ~/Projects/skills/media/media-transcription ~/.claude/skills/media-transcription
```

## Requirements

- `ffmpeg` and `python3`.
- An OpenRouter API key, on an `OPENROUTER_API_KEY=` line in `~/.config/openrouter/.env`. The key is a secret string that gives this tool access to OpenRouter. Create one at https://openrouter.ai/settings/keys, open the file in an editor, paste the key after the `=`, save, then run `chmod 600 ~/.config/openrouter/.env` so only you can read it.
- Only for the `gemini` provider: a `GEMINI_API_KEY=` line in `~/.config/gemini/.env`, from https://aistudio.google.com/apikey

If the script says `HTTP 401`, OpenRouter rejected the key: create a new one and replace it in the file. `HTTP 402` means the account is out of credits.

## Usage

Run this in a terminal. Replace `MEDIA` with the path to your audio or video file.

```bash
scripts/transcribe.py MEDIA [options]
```

Run `scripts/transcribe.py --help` to see every option.

## Configuration

Defaults live in `config.env`, a settings file in the skill folder. It sets:

- the provider: `openrouter` (default) or `gemini` (`MEDIA_TRANSCRIPTION_PROVIDER`)
- for each provider: the transcription model, the chapter model, the env file that holds the key, and the length of each part in seconds
- for OpenRouter: the upload format (`opus`, `mp3` or `flac`) and zero data retention (on by default)
- for Gemini: the price per token, which the skill uses for cost estimates. OpenRouter reports the actual cost, so it needs no prices.

Each setting name includes the provider, for example `MEDIA_TRANSCRIPTION_OPENROUTER_MODEL`. To change a setting for one run, set the name without the provider in the environment:

```bash
MEDIA_TRANSCRIPTION_CHUNK_SECONDS=300 scripts/transcribe.py talk.mp4
```

## Contents

| Path | Purpose |
|------|---------|
| `SKILL.md` | The instructions |
| `scripts/transcribe.py` | The transcription command |
| `references/format.md` | The exact format of every file in the package |
| `references/api.md` | OpenRouter and Gemini API details, limits, prices and test results |
| `config.env` | Saved settings |
