# Image API reference

`scripts/generate.sh` already does all of this. Read this file only to debug the script, use a field it has no flag for (pass it with `--extra`), or check prices. Part A covers OpenRouter, the default provider (`IMAGE_GATEWAY_PROVIDER=openrouter`). Part B covers Google's Gemini API, used directly when the provider is `gemini`.

## Contents
- Models and prices (both providers)
- A. OpenRouter (default)
  - A1. Endpoint and request body
  - A2. Response
  - A3. Routing and privacy
  - A4. Errors
  - A5. Test results (2026-11-29)
  - A6. Raw curl example
- B. Gemini API (direct)
  - B1. Endpoint and request body
  - B2. Response
  - B3. Billing and cost estimate
  - B4. Errors
  - B5. Raw curl example

# Models and prices (both providers)

USD per 1M tokens, Standard paid tier. OpenRouter charges Google's rates. Checked on 2026-11-29 against OpenRouter's model API and Google's pricing page (https://aistudio.google.com/docs/pricing).

| Name | OpenRouter slug | Gemini model ID | Input | Text + thinking out | Image out | Per image |
|---|---|---|---|---|---|---|
| Nano Banana Pro | `google/gemini-3-pro-image` | `gemini-3-pro-image` | $2.00 | $12.00 | $120 | image tokens alone: **$0.134** (1K/2K, 1,120 tok), **$0.24** (4K, 2,000 tok). Measured total with text, thinking and an input image: **$0.1375-0.1381** (1K/2K) |
| Nano Banana 2.1 | `google/gemini-nano-banana-2.1` | `gemini-nano-banana-2.1` | $1.50 | $7.50 | $30 | $0.034 (1K, measured $0.0336), $0.050 (2K), $0.113 (4K) |
| Nano Banana 2 | `google/gemini-3.1-flash-image` | `gemini-3.1-flash-image` | $0.50 | $3.00 | $60 | ≈ $0.067 (1K) |
| Nano Banana 2 Lite | `google/gemini-3.1-flash-lite-image` | `gemini-3.1-flash-lite-image` | $0.25 | $1.50 | $30 | ≈ $0.034 (1K). Cheapest; 1K only, weak at reference images |

`-preview` variants of Pro and Nano Banana 2 also exist. Each input image costs about 560 tokens (≈ $0.001 on Pro). Thinking tokens are billed at the text rate, which adds a few tenths of a cent on Pro.

# A. OpenRouter (default)

Checked on 2026-11-29 against the public model API (`/api/v1/models?output_modalities=image`, `/api/v1/models/<slug>/endpoints`) and live responses.

## A1. Endpoint and request body

`POST https://openrouter.ai/api/v1/chat/completions` with headers `Authorization: Bearer $OPENROUTER_API_KEY` and `Content-Type: application/json`.

```json
{
  "model": "google/gemini-3-pro-image",
  "messages": [{"role": "user", "content": [
    {"type": "text", "text": "make the boat yellow, keep everything else"},
    {"type": "image_url", "image_url": {"url": "data:image/png;base64,<BASE64>"}}
  ]}],
  "modalities": ["image", "text"],
  "image_config": {"aspect_ratio": "16:9", "image_size": "2K"},
  "provider": {"data_collection": "deny", "zdr": true}
}
```

| Field | Notes |
|---|---|
| `model` | OpenRouter slug (see Models and prices). Same models as Google's IDs with a `google/` prefix |
| `messages[].content` | Text blocks plus `image_url` blocks with `data:` URLs for reference images, up to 14 |
| `modalities` | `["image", "text"]` turns on image output |
| `image_config.aspect_ratio` | Same values as Gemini. Verified: `16:9` gave 1376×768 at 1K and 2752×1536 at 2K, `1:1` gave 1024×1024 |
| `image_config.image_size` | `1K`, `2K`, `4K`. The script uppercases it |
| `image_config.mime_type` | **Ignored**: a JPEG request still returned PNG. The script converts locally with ImageMagick or ffmpeg |
| `provider` | `data_collection: "deny"` always; `zdr: true` unless `IMAGE_GATEWAY_OPENROUTER_ZDR=false` |
| `seed`, `temperature`, `reasoning`, `tools` | Listed as supported parameters; pass with `--extra` |

One image per request, so `-c N` makes N requests.

## A2. Response

```json
{
  "provider": "Google",
  "choices": [{"finish_reason": "stop", "message": {
    "role": "assistant", "content": null, "reasoning": "…",
    "images": [{"type": "image_url", "image_url": {"url": "data:image/png;base64,<BASE64>"}}]
  }}],
  "usage": {"prompt_tokens": 568, "completion_tokens": 1283, "cost": 0.137492,
            "completion_tokens_details": {"reasoning_tokens": 163, "image_tokens": 1120}}
}
```

The script takes the **last** entry of `message.images` and decodes the `data:` URL. `usage.cost` is the USD actually charged, so the summary reports `cost_is_estimate: false`. When there is no image, `message.content` and `finish_reason` explain why (usually a safety block).

## A3. Routing and privacy

Prices are in Models and prices above. Pro is served by Google AI Studio and Vertex; Nano Banana 2.1 by Vertex and AI Studio. With `zdr: true`, both Pro and 2.1 were routed to Vertex (`"provider": "Google"`) and worked.

## A4. Errors

Error body: `{"error": {"code": 401, "message": "User not found."}}`.

- `401`: the key was rejected (revoked, or its account is gone). The script says to replace it.
- `402`: out of credits.
- `404 "No endpoints found matching your data policy"`: no zero-data-retention provider serves the model.
- `429`, `5xx`: transient. The script retries, then falls back once.
- `400`: a bad field value.

## A5. Test results (2026-11-29)

| Run | Result |
|---|---|
| Nano Banana 2.1, 16:9, 1K, ZDR | PNG 1376×768, $0.0336, 10 s |
| Pro edit of that image ("make the boat yellow"), 16:9, 2K, ZDR, JPEG asked | PNG 2752×1536 (JPEG ignored), only the boat changed, $0.1375, 23 s |
| Script: Pro edit to `green-boat.jpg` | converted to JPEG 1376×768, $0.1381, 17 s |
| Script: Nano Banana 2.1 `-a 1:1` | PNG 1024×1024, $0.0336 |

## A6. Raw curl example

```bash
KEY=$(sed -n 's/^OPENROUTER_API_KEY=//p' ~/.config/openrouter/.env | tail -n1)
printf 'header = "Authorization: Bearer %s"\n' "$KEY" \
  | curl -sS -K - https://openrouter.ai/api/v1/chat/completions \
      -H 'Content-Type: application/json' \
      -d '{"model":"google/gemini-3-pro-image","messages":[{"role":"user","content":"a red apple on a wooden table"}],"modalities":["image","text"],"image_config":{"aspect_ratio":"1:1"},"provider":{"data_collection":"deny","zdr":true}}' \
  > /tmp/resp.json
jq -r '.choices[0].message.images[-1].image_url.url' /tmp/resp.json | sed 's/^data:[^,]*,//' | base64 -d > apple.png
jq '.usage.cost, .error' /tmp/resp.json
```

# B. Gemini API (direct)

Checked against https://ai.google.dev/gemini-api/docs/image-generation, https://ai.google.dev/api/interactions-api and https://aistudio.google.com/docs/pricing (formerly ai.google.dev/gemini-api/docs/pricing) on 2026-10-19; prices rechecked 2026-11-29.

## B1. Endpoint and request body

`POST https://generativelanguage.googleapis.com/v1beta/interactions` with headers `x-goog-api-key: $GEMINI_API_KEY` and `Content-Type: application/json`.

This is Google's **Interactions API**, which the current docs use for every image example. The older `models/<id>:generateContent` route with `responseModalities: ["IMAGE"]` and `imageConfig` still appears in older guides. Don't mix the two shapes.

```json
{
  "model": "gemini-3-pro-image",
  "input": [
    {"type": "text", "text": "Make it snow outside the window. Keep everything else unchanged."},
    {"type": "image", "mime_type": "image/png", "data": "<BASE64>"}
  ],
  "response_format": {"type": "image", "aspect_ratio": "16:9", "image_size": "2K", "mime_type": "image/png"},
  "store": false
}
```

| Field | Notes |
|---|---|
| `model` | Model ID (see Models and prices) |
| `input` | A string, or an array of content blocks: `{"type":"text","text":...}` and `{"type":"image","data":<base64>,"mime_type":...}` (or `"uri"` for Files API uploads). Up to 14 reference images |
| `response_format.type` | `"image"` |
| `response_format.aspect_ratio` | `1:1 2:3 3:2 3:4 4:3 4:5 5:4 9:16 16:9 21:9 1:4 4:1 1:8 8:1` |
| `response_format.image_size` | `512` (3.1 Flash Image only), `1K` (default), `2K`, `4K`. **Uppercase K**, because `2k` is rejected |
| `response_format.mime_type` | `image/png` or `image/jpeg`. **When omitted, the API returns JPEG** (verified with Pro) |
| `response_format.delivery` | `inline` (base64 in the response) or `uri` |
| `store` | `false` means Google doesn't keep the interaction. The script sends this, which rules out `previous_interaction_id` multi-turn edits. For iterating, pass the last image back with `-i` instead |
| `previous_interaction_id` | Continue a stored conversation (needs `store` true) |
| `tools` | e.g. Google Search grounding for real-world facts. Billed per search after 5,000 free per month |
| `generation_config` | `thinking_level`, `thinking_summaries`, sampling settings |

Gemini returns **one image per request**, so `-c N` makes N requests.

## B2. Response

```json
{
  "id": "v1_...", "object": "interaction", "status": "completed", "model": "gemini-3-pro-image",
  "steps": [
    {"type": "model_output", "content": [
      {"type": "text", "text": "Here is ..."},
      {"type": "image", "mime_type": "image/png", "data": "<BASE64>"}
    ]}
  ],
  "usage": {"total_input_tokens": 32, "total_output_tokens": 1223, "total_thought_tokens": 180,
            "total_tokens": 1435, "input_tokens_by_modality": [{"modality": "text", "tokens": 32}],
            "output_tokens_by_modality": [{"modality": "image", "tokens": 1120}]}
}
```

That `usage` is real, from a 1K Pro image on 2026-10-20. `total_output_tokens` includes about 100 caption-text tokens on top of the 1,120 image tokens. Only `output_tokens_by_modality` separates them.

Take the **last** `image` block from the `model_output` steps. The SDKs expose this as `interaction.output_image`. The response has no dollar cost, so the script estimates it from `usage` (see §B3).

## B3. Billing and cost estimate

Prices are in Models and prices above. **None of these image models has a free tier.** The key's Google Cloud project needs billing enabled. The Batch and Flex tiers are half price but asynchronous, and the script doesn't use them.

Estimate: `(input × in + (thought + output − image) × text + image × image_rate) / 1e6`, with image tokens taken from `output_tokens_by_modality`. For the test image: (32×2 + 283×12 + 1120×120) / 1e6 = **$0.1379**.

## B4. Errors

Error body: `{"error": {"code": 429, "message": "...", "status": "RESOURCE_EXHAUSTED"}}`.

- `429 RESOURCE_EXHAUSTED`: the key's project hit its rate or quota limit. A message mentioning "limit: 0" or the free tier means the project has no billing, and these models need it. Check at https://aistudio.google.com/usage.
- `400 INVALID_ARGUMENT`: a bad field value (lowercase `2k`, `512` on Pro, an unsupported ratio) or an oversized input image.
- `403 PERMISSION_DENIED`: the key is invalid or restricted, or the API isn't enabled for the project.
- `500/503`: transient. The script retries.
- `status` other than `completed`, or no image block: usually a safety block. The model's text explains why.

## B5. Raw curl example

This reads the key from the env file without `source`, and keeps it out of `ps` and shell history:

```bash
KEY=$(sed -n 's/^GEMINI_API_KEY=//p' ~/.config/gemini/.env | tail -n1)
printf 'header = "x-goog-api-key: %s"\n' "$KEY" \
  | curl -sS -K - -X POST https://generativelanguage.googleapis.com/v1beta/interactions \
      -H 'Content-Type: application/json' \
      -d '{"model":"gemini-3-pro-image","input":"a red apple on a wooden table","response_format":{"type":"image","aspect_ratio":"1:1"},"store":false}' \
  > /tmp/resp.json
jq -r '[.steps[] | select(.type=="model_output") | .content[] | select(.type=="image")] | last | .data' /tmp/resp.json \
  | base64 -d > apple.png
jq '.usage, .error' /tmp/resp.json
```
