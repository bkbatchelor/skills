# image-gateway

Makes and edits images with Google's Nano Banana Pro image model. By default it goes through OpenRouter, a service that gives one API key access to many AI models. It can also call Google's Gemini API directly instead. An API (application programming interface) is how one program calls another program's service.

You run one command. Saved defaults mean you do not set up each call again. Other skills can call this skill, so they do not need their own image code.

## Intro video

A 2 minute 8 second introduction with voice-over: what the skill does, what it needs, what it costs and two examples.

https://github.com/user-attachments/assets/60e08414-cce2-45d0-aeb6-3846ba3a1d43

## Triggers

It starts when you ask to generate, draw, make or edit an image, icon, logo, banner or artwork. It also starts when another skill needs a raster image. A raster image is a picture made of pixels, such as a PNG or JPEG file. `SKILL.md` lists every trigger phrase and when to skip the skill.

A longer plain-English write-up of what the skill does, with a made-up worked example: [Create and edit images with one command and saved defaults](../../blog/image-gateway.md).

## Install

In Claude Code, type this in the chat:

```text
/agentic-library use image-gateway
```

To install it by hand instead, run this in a terminal. It creates a symlink, which is a shortcut that makes the skill appear in `~/.claude/skills/` without copying it. The path assumes you cloned this repo to `~/Projects/skills`.

```bash
ln -s ~/Projects/skills/media/image-gateway ~/.claude/skills/image-gateway
```

## Requirements

- `curl`, `jq` and `base64`. To save JPEG files, also ImageMagick or `ffmpeg`, because OpenRouter always sends PNG and the tool converts it.
- An OpenRouter API key, on an `OPENROUTER_API_KEY=` line in `~/.config/openrouter/.env`. An API key is a secret string that lets this tool use your account. Create one at https://openrouter.ai/settings/keys, open the file in an editor, paste the key after the `=`, save, then run `chmod 600 ~/.config/openrouter/.env` so only you can read it.
- Credits on the OpenRouter account. These image models have no free tier, so every image costs money (about 14 cents for Nano Banana Pro).
- Only for the `gemini` provider: a `GEMINI_API_KEY=` line in `~/.config/gemini/.env` (from https://aistudio.google.com/apikey), with billing turned on in the Google Cloud project that owns the key.

If the tool says `HTTP 401`, the key was rejected: create a new one and replace it in the file. `HTTP 402` means the account is out of credits.

## Usage

Run this in a terminal:

```bash
scripts/generate.sh [options] "prompt"
```

| Option | Meaning |
|--------|---------|
| `-m MODEL` | Use another model for this call only. The tool does not try a fallback model. |
| `-o PATH` | The output folder, or a full file path |
| `-n NAME` | The base file name |
| `-i FILE\|URL` | A reference or input image. Repeat the option for up to 14 images. |
| `-a RATIO` | The aspect ratio, for example `16:9` |
| `-r SIZE` | The image size: `1K` (default), `2K` or `4K` |
| `-c N` | Make N images. Each image is charged as one request. |
| `-f FMT` | `png` (the default on OpenRouter) or `jpeg` (the default on the `gemini` provider) |
| `--dry-run` | Print the request that would be sent, without sending it |

On success, the command prints one line of JSON, a structured text format. The line lists the files, the provider, the model and the cost. On OpenRouter the cost is what you were actually charged; on the `gemini` provider it is an estimate. The tool also adds that line to `.image-gateway-log.jsonl`, a log file in the output folder.

## Configuration

Defaults live in `config.env`, a settings file in the skill folder:

| Variable | Meaning |
|----------|---------|
| `IMAGE_GATEWAY_PROVIDER` | `openrouter` (the default) or `gemini` |
| `IMAGE_GATEWAY_OUT_DIR` | The default output folder |
| `IMAGE_GATEWAY_<PROVIDER>_MODEL` | The default model, for example `IMAGE_GATEWAY_OPENROUTER_MODEL` |
| `IMAGE_GATEWAY_<PROVIDER>_FALLBACK_MODEL` | A second model, used only when the default keeps failing with 429 (too many requests) or 5xx (server errors) |
| `IMAGE_GATEWAY_<PROVIDER>_ENV_FILE` | The file that holds the API key |
| `IMAGE_GATEWAY_OPENROUTER_ZDR` | `true` (the default) sends requests only to providers that keep no copy of your prompts and images |

To change a setting for one call, set the name without the provider in the environment:

```bash
IMAGE_GATEWAY_MODEL=google/gemini-nano-banana-2.1 scripts/generate.sh "a quick sketch of a cat"
```

## Contents

| Path | Purpose |
|------|---------|
| `SKILL.md` | The instructions, cost notes and troubleshooting |
| `scripts/generate.sh` | The generation command |
| `references/api.md` | OpenRouter and Gemini API details, prices and test results |
| `config.env` | Saved settings |
