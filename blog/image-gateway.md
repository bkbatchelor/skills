---
title: "Create and edit images with one command and saved defaults"
skill: image-gateway
domain: media
version: 1.1.5
date: 2026-12-18
---

# Create and edit images with one command and saved defaults

**image-gateway** is a skill that creates and edits picture files with one command, saved defaults and a cost log. A skill is a set of instructions a coding agent follows. It is for anyone who needs images for projects, slides or web pages, and for other skills that need pictures.

## The problem

Say you are building a web page or a slide deck and need a banner or an edited photo. You open an image website, type a prompt, download the file, rename it and move it into your project. When you need several images across a week, you repeat those steps every time.

Things get messier when you use a coding agent with several skills. Each tool can ask for a different account, store secret keys in a different place or pick a different model. You end up with no single record of what each image cost and no clear answer on whether the service keeps copies of your prompts and photos.

## What the skill does

**image-gateway** gives you and other skills one shared way to make and edit raster images, which are pictures made of pixels such as PNG or JPEG files. It calls Google's Nano Banana Pro model through OpenRouter, a service that gives one key access to many AI models, or through Google's Gemini API directly. An API (application programming interface) is how one program calls another program's service.

In a normal run, **image-gateway**:

- creates a PNG or JPEG from a plain-English prompt in `~/Pictures/ai-generated` or a path you choose
- edits or combines up to 14 reference images from local files or web addresses
- loads defaults from `config.env` and your API key (a secret string for your account) from one local file, with zero data retention on by default so OpenRouter routes only to providers that keep no copy of your data
- retries temporary errors and switches once to a backup model, Nano Banana 2.1, if the default keeps failing
- prints one line of JSON (a structured text format) with the file path and cost, and adds it to `.image-gateway-log.jsonl` in the output folder

## An example

This example is made up. The prompt, file path and cost are invented to show how a run goes.

Say you need a wide banner for a landing page, saved in your project. You type this in the chat:

```text
Make a wide 16:9 hero image of a misty pine forest at sunrise and save it to ./assets/hero.png.
```

1. **image-gateway** expands your prompt into a scene description and picks `-a 16:9` for the aspect ratio (image shape), `-r 2K` for the size and `-o ./assets/hero.png` for the output path.
2. It runs `scripts/generate.sh`, reads your key from `~/.config/openrouter/.env` and sends the request with zero data retention on.
3. The script saves `./assets/hero.png`, prints the JSON summary with the exact charge (about 14 cents) and appends it to `./assets/.image-gateway-log.jsonl`.
4. The agent opens `./assets/hero.png` to check the result, then reports the file path, model and cost.

You end up with the image in your project folder and a log entry of what it cost.

## What you need first

- **Tools:** `curl`, `jq` and `base64`. For JPEG output on OpenRouter, also ImageMagick (`magick`) or `ffmpeg`, because OpenRouter returns PNG and the script converts it locally.
- **OpenRouter API key:** create one at https://openrouter.ai/settings/keys, add `OPENROUTER_API_KEY=` in `~/.config/openrouter/.env` and run `chmod 600 ~/.config/openrouter/.env` so only you can read it.
- **Credits:** these models have no free tier. Add OpenRouter credits first.
- **Optional Gemini setup:** to set `IMAGE_GATEWAY_PROVIDER=gemini` in `config.env`, put `GEMINI_API_KEY=` in `~/.config/gemini/.env` from https://aistudio.google.com/apikey with billing enabled on that Google Cloud project.

## How to use it

1. Install **image-gateway**. In Claude Code, type `/agentic-library use image-gateway`.
2. Ask in plain words, such as: "Make a square teal icon of a paper plane on a white background and save it to ./public/icon.png."

If the tool reports `HTTP 401`, your key was rejected. Replace it in your `.env` file. If it reports `HTTP 402`, your OpenRouter account is out of credits.

You can also run the script yourself from the skill's folder, or add `--dry-run` to preview the request for free:

```bash
scripts/generate.sh -a 16:9 -r 2K -o ./assets/hero.png "misty pine forest at sunrise, cinematic"
```

## Things to know

- **Every image costs money.** Nano Banana Pro costs about 14 cents at 1K or 2K and about 24 cents at 4K. **image-gateway** runs once per request and mentions the total before a batch or any run over about 25 cents.
- **No transparent backgrounds.** Gemini does not return transparent PNGs. Ask for a solid background and remove it afterward.
- **Not for code-drawn graphics.** Skip **image-gateway** for charts, diagrams or SVGs (graphics drawn from code). Use `mermaid-to-image` for Mermaid diagrams.
- **Watermarks and edits.** Every image carries Google's invisible SynthID watermark. Requests are not stored on the server, so to revise an image, pass it back with `-i` and describe what changes and what stays.

## Learn more

- Skill folder: `media/image-gateway/`
- Skills repo on GitHub: https://github.com/bkbatchelor/skills
- This skill on GitHub: https://github.com/bkbatchelor/skills/tree/main/media/image-gateway
- README section: `README.md`, "image-gateway" under Skill Details
