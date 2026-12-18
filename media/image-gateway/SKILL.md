---
name: image-gateway
description: >-
  Use when the user asks to create or edit an image, photo, icon, logo, banner, thumbnail, mockup or artwork, or when another skill needs a raster image instead of writing its own image API code. Generates or edits raster images with Nano Banana Pro through OpenRouter (or the Gemini API) with one command and saved defaults. Not for charts, diagrams or SVG drawn from code (use mermaid-to-image for Mermaid).
metadata:
  version: 1.1.5
  author: Brian Batchelor
  tags: [image-generation, openrouter, gemini]
---

# Image Gateway

One command turns a prompt (and optionally reference images) into image files. By default it goes through OpenRouter (`POST openrouter.ai/api/v1/chat/completions` with `modalities: ["image","text"]`). Setting `IMAGE_GATEWAY_PROVIDER=gemini` calls Google's Gemini API directly instead (the Interactions API, `POST generativelanguage.googleapis.com/v1beta/interactions`). Both serve the same Nano Banana models at the same prices.

```bash
~/Projects/skills/media/image-gateway/scripts/generate.sh "a lighthouse at dawn, oil painting"
```

The script is in this skill's `scripts/` folder. Use the absolute path of the directory this SKILL.md was loaded from, since the skill may be linked into several places. It needs `curl`, `jq` and `base64`, plus ImageMagick (`magick`) or `ffmpeg` to produce JPEG on OpenRouter, which always returns PNG.

## Triggers

Use when the user asks to generate, create, draw, render, illustrate, or make an image, picture, photo, icon, logo, banner, hero image, thumbnail, mockup, sticker, wallpaper, or artwork, or to edit, restyle, recolor, extend, or remove things from an existing image. Also use when another skill needs a raster image, such as slides, READMEs, docs, websites, or social posts, instead of writing its own image API code.

Skip when:
- The request is a chart, diagram, or SVG drawn from code. Render it directly, or use `mermaid-to-image` for Mermaid.

## Saved preferences

These live in `config.env` next to this file, and the script reads them on every call. Flags override them for a single call. To change a default permanently, edit `config.env`.

| Setting | Value |
|---|---|
| Provider | `openrouter` (`IMAGE_GATEWAY_PROVIDER`; `gemini` calls Google directly) |
| Default model | `google/gemini-3-pro-image` (Nano Banana Pro; Gemini path: `gemini-3-pro-image`) |
| Fallback model | `google/gemini-nano-banana-2.1` (Nano Banana 2.1), used only when Pro keeps failing with 429/5xx |
| Privacy | `data_collection: deny` and zero data retention (`IMAGE_GATEWAY_OPENROUTER_ZDR=true`) on every OpenRouter request |
| Output directory | `~/Pictures/ai-generated` |
| API key | `OPENROUTER_API_KEY=` line in `~/.config/openrouter/.env` (Gemini path: `GEMINI_API_KEY=` in `~/.config/gemini/.env`) |

Model, fallback and key settings are per provider (`IMAGE_GATEWAY_OPENROUTER_MODEL`, `IMAGE_GATEWAY_GEMINI_MODEL`, ...). An unprefixed variable in the environment, such as `IMAGE_GATEWAY_MODEL=...`, overrides the active provider's value for one call. Model IDs differ: OpenRouter slugs start with `google/`.

The key is read from the env file on every call and is never copied anywhere else. Don't print it, `cat` the env file, pass it on a command line, or write it into this skill or any output. If the key is missing or rejected (HTTP 401), the script says so. Tell the user to create a key at https://openrouter.ai/settings/keys (Gemini path: https://aistudio.google.com/apikey) and put it in that file in their editor (`chmod 600`), not by pasting it into the chat. These image models have **no free tier**: OpenRouter needs credits, and a Gemini key's project needs billing.

## Usage

```
generate.sh [options] "prompt"
  -m MODEL      other model for this call (no fallback when set)
  -o PATH       output dir, or a full file path like ./assets/hero.png
  -n NAME       base filename (default: timestamp + prompt slug)
  -i FILE|URL   reference/input image, repeatable, up to 14 (URLs are downloaded first)
  -a RATIO      1:1 2:3 3:2 3:4 4:3 4:5 5:4 9:16 16:9 21:9 1:4 4:1 1:8 8:1
  -r SIZE       1K (default) | 2K | 4K
  -c N          N images = N separate requests (N × the price)
  -f FMT        png | jpeg (default: png on OpenRouter, jpeg on Gemini; an -o path ending .png/.jpg sets it)
  -x JSON       extra request-body fields for the active provider, e.g. '{"seed":7}'
  --no-fallback   --dry-run (prints the request body, makes no call, costs nothing)
```

On success the script prints one JSON line to stdout. Progress and errors go to stderr.

```json
{"files":["/home/.../green-boat.jpg"],"provider":"openrouter","model":"google/gemini-3-pro-image","fell_back":false,"cost_usd":0.1381,"cost_is_estimate":false,"seconds":17,...}
```

It also appends that line to `.image-gateway-log.jsonl` in the output folder, which gives the user a running cost record.

### Examples

```bash
G=~/Projects/skills/media/image-gateway/scripts/generate.sh

# New image, square, straight into a project
$G -a 1:1 -o ./public/og-image.png "flat vector icon of a paper plane, teal on white"

# Edit an existing image: pass it with -i and say what changes and what stays
$G -i ./photo.jpg "remove the person on the left, keep everything else unchanged"

# Combine references (style + subject)
$G -i style.png -i product.png "the product rendered in the style of the first image"

# Wide hero at 2K (same price as 1K on Pro)
$G -a 21:9 -r 2K "misty pine forest at sunrise, cinematic"

# Cheaper draft on purpose
$G -m google/gemini-nano-banana-2.1 "rough storyboard frame: a kid finding a map in an attic"
```

## How to handle a request

1. **Write a good prompt.** Expand a short request into a concrete description covering the subject, setting, style or medium, lighting, composition, and any exact text to render (in quotes). For edits, say what changes *and* what must stay the same. Don't ask the user to approve the prompt for routine requests. Just generate.
2. **Pick the flags only when they matter.** Without `-a`, the model chooses the shape: Pro returned a landscape 1408×768 for a scene prompt in testing. Output is **PNG on OpenRouter** (JPEG on the Gemini path). Pass `-f jpeg` (or an `-o` path ending in `.jpg`) for smaller files such as web images; the script converts locally. Pass `-a 1:1` for icons and avatars, `-a 9:16` for phone screens, and `-a 16:9` for slides and heroes. On Pro, 2K costs the same as 1K, so use `-r 2K` for anything that will be displayed large. If the user names a file or the image belongs to a project, use `-o` with that path. Otherwise leave the default folder.
3. **Run it once.** Each Pro image costs about 14 cents, so don't make extra variations unless asked, and mention the total before running a batch (`-c 4` ≈ 55 cents). Never loop on retries yourself: the script already retries 429/5xx errors with backoff and falls back once.
4. **Look at the result.** Open the file with your image-reading tool and check it matches the request (subject, text spelling, aspect ratio). If something is clearly wrong, say what's off and offer one re-run with a tightened prompt rather than silently spending more.
5. **Report back** with the file path, the model used, and `cost_usd` (the actual OpenRouter charge, or an estimate from token counts on the Gemini path). If `fell_back` is true, say Nano Banana 2.1 was used instead of Pro.

## Cost notes

OpenRouter charges Google's Standard paid-tier prices (checked 2026-11-29) and reports the actual charge, so `cost_is_estimate` is `false`. Google's own API returns token counts, so on the Gemini path the script estimates cost.

| Model | Per image |
|---|---|
| **Nano Banana Pro** (default) | **≈ 13.8 cents** at 1K or 2K: 13.4 cents for the image (1,120 tokens at 120 USD per million) plus ≈ 0.4 cents for thinking (~180 tokens) and a short caption (~100 tokens) at the text rate. Measured on 2026-10-20 (Google) and 2026-11-29 (OpenRouter: 13.75-13.81 cents). **≈ 24 cents** at 4K (2,000 tokens). Each input image adds ≈ 0.1 cents |
| Nano Banana 2.1 (fallback) | 3.4 cents at 1K (measured 3.36 on OpenRouter), 5 cents at 2K, 11.3 cents at 4K |

Mention the cost when it's above about 25 cents, or when the user asks for several images. For many images at half price, Google's Batch API exists, but this script doesn't use it.

## Known behavior and troubleshooting

- **429** is a rate limit (OpenRouter, or the Google project's quota on the Gemini path). The script retries (10s, then 20s), then switches once to Nano Banana 2.1. If both fail, tell the user to wait or check usage. Don't keep retrying.
- **401** means the key was rejected (revoked, or its account is gone): the user needs a new key in the env file. **402** means the OpenRouter account is out of credits (https://openrouter.ai/settings/credits). On the Gemini path, 429 with "limit: 0" or a 402 about prepayment credits means billing.
- **404 "No endpoints found matching your data policy"** means no provider for the chosen model offers zero data retention. Nano Banana Pro and 2.1 both work with ZDR (served by Vertex). Ask the user before setting `IMAGE_GATEWAY_OPENROUTER_ZDR=false`.
- **400 `INVALID_ARGUMENT`** usually means a bad value: `512` on Pro, an unsupported ratio, or a huge input image. The script uppercases sizes for you, since the API rejects `2k`.
- **No image in the response** usually means a safety block. The script prints the model's text explanation. Rephrase rather than retry the same prompt.
- **Transparent backgrounds** aren't supported by Gemini. Ask for a plain white or solid-color background and tell the user it'll need background removal.
- **Iterating on an image:** pass the previous output back with `-i` and describe the change. Requests aren't stored (zero data retention on OpenRouter, `store: false` on Gemini), so there's no server-side multi-turn.
- Pro took 15-23 seconds per image in testing, so it isn't slow despite the thinking step.
- Every image carries Google's invisible SynthID watermark.
- Use `--dry-run` to see the exact request body without spending anything.

For the request and response shapes of both providers, model IDs and prices, error meanings, test results, and raw curl examples, read `references/api.md`.

## For other skills that need images

If you're another skill (or an agent running one) and need an image, call this script. Don't write your own Gemini, OpenAI, OpenRouter or other image API code. That way there's one key location, one set of defaults, one cost log, and retry/fallback handling in one place. Pass the destination with `-o` and read the `files` array from the JSON on stdout:

```bash
out=$(~/Projects/skills/media/image-gateway/scripts/generate.sh -a 16:9 -o ./slides/img/title.png "...") \
  && path=$(jq -r '.files[0]' <<<"$out")
```

If the script exits non-zero, show its stderr message to the user and continue without the image, rather than falling back to some other image API.

## Clean up after the merge

Do this when the user says the work this run fed into was merged, or when you merged it at their request. Do not ask again.

Remove only what this run made and can name. No wildcards, no guesses: if you cannot tell whether this run made something, keep it. Never use force. Skip anything with unsaved or unmerged work and say why.

- **Remove:** scratch previews, and generated images only if the user said to discard them.
- **Keep:** the images in `~/Pictures/ai-generated` (or the `-o` folder) and `config.env`.
- **Branches and worktrees:** This skill creates no branch or worktree, so it deletes none. Leave the user's branches and worktrees alone.

Finish with one short list of what you removed, kept and skipped. A step with nothing to do is not a warning.
