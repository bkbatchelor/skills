# Transcription API reference

`scripts/transcribe.py` already does all of this. Read this file only to debug the script or to extend it. Part A covers OpenRouter, the default provider (`MEDIA_TRANSCRIPTION_PROVIDER=openrouter`). Part B covers Google's Gemini API, used directly when the provider is `gemini`.

## Contents
- A. OpenRouter (default)
  - A1. Transcription request
  - A2. Response, as actually returned
  - A3. Chapter request
  - A4. Limits, privacy and model support
  - A5. Prices and cost reporting
  - A6. Test results (2026-11-29)
  - A7. Raw curl example
- B. Gemini API (direct)
  - B1. Upload (Files API)
  - B2. Transcribe request
  - B3. Response, as actually returned
  - B4. Chapter request
  - B5. Limits and incompatibilities
  - B6. Prices
  - B7. Raw curl example

# A. OpenRouter (default)

Checked on 2026-11-29 against https://openrouter.ai/docs/guides/overview/multimodal/stt, https://openrouter.ai/docs/api/api-reference/stt/create-transcription.md, https://openrouter.ai/docs/guides/features/structured-outputs, https://openrouter.ai/docs/guides/administration/usage-accounting, the public model API (`/api/v1/models`, `/api/v1/models/<slug>/endpoints`), and live responses.

Base URL `https://openrouter.ai/api/v1`, header `Authorization: Bearer <OPENROUTER_API_KEY>`. The script sends the key to no other host.

## A1. Transcription request

`POST /audio/transcriptions`, `Content-Type: application/json`. The audio goes inline as raw base64 (not a `data:` URI). There is no upload step.

```json
{
  "model": "elevenlabs/scribe-v2",
  "input_audio": {"data": "<base64>", "format": "ogg"},
  "response_format": "verbose_json",
  "timestamp_granularities": ["word"],
  "diarize": true,
  "language": "en",
  "provider": {"data_collection": "deny", "zdr": true}
}
```

| Field | Notes |
|---|---|
| `input_audio.format` | `ogg` (the script's Opus 32 kbps default), `mp3` or `flac`. Support depends on the provider |
| `response_format` | `verbose_json` adds `segments[]`, and with `timestamp_granularities: ["word"]` also `words[]`. `srt`, `vtt` and `text` return 400 |
| `diarize` | Turns on speaker labels. A model whose provider can't do it returns **400 "The selected model does not support diarize"**; the script then retries without it |
| `language` | One code. The script sends the first `-l`, trimmed to the base code (`en-US` → `en`). Leave it out for auto-detect |
| `provider.data_collection` / `provider.zdr` | Privacy routing (see A4). `order`/`only`/`ignore` are not documented as working on this endpoint |

## A2. Response, as actually returned

From `elevenlabs/scribe-v2` on 2026-11-29:

```json
{
  "text": "Is it, is it okay? Yeah, it sounds better. …",
  "task": "transcribe", "language": "eng", "language_confidence": 0.985, "duration": 74.99,
  "segments": [{"id": 0, "start": 1.24, "end": 74.9, "text": "…"}],
  "words": [
    {"word": "Is", "start": 1.24, "end": 1.36, "speaker": 0, "speaker_label": "speaker_0", "confidence": 0.99999},
    {"word": "[laughs]", "type": "audio_event", "start": 24.44, "end": 24.74, "speaker": 0, "speaker_label": "speaker_0", "confidence": 0.96}
  ],
  "usage": {"seconds": 74.99, "cost": 0.00458}
}
```

- `word` includes attached punctuation (`"it,"`), like Gemini's `text`.
- Sound tags come back as words with `"type": "audio_event"` (`[laughs]`, `[chuckles]`). The package keeps them with `"type": "event"`.
- `language` is a 3-letter code (`eng`). The package stores it as `settings.detected_language`.
- Only one segment came back for 75 s of two speakers, so the script builds turns from `words`, never from `segments`.
- `google/gemini-3.5-transcribe` (without `diarize`) returns the same shape minus `speaker`, `confidence` and `language`, and its `usage` is tokens: `{"input_tokens": 1876, "output_tokens": 185, "total_tokens": 2061, "cost": 0.005972}`.
- The response also carries an `X-Generation-Id` header.

## A3. Chapter request

`POST /chat/completions` with structured output:

```json
{
  "model": "google/gemini-3.8-flash",
  "messages": [{"role": "user", "content": "Split this transcript into semantic chapters … [0] 00:00:00 S1: …"}],
  "response_format": {"type": "json_schema", "json_schema": {"name": "chapters", "strict": true, "schema": {…}}},
  "provider": {"data_collection": "deny", "zdr": true, "require_parameters": true}
}
```

The JSON is `choices[0].message.content`. The script adds `additionalProperties: false` to every object in `CHAPTER_SCHEMA` for strict mode. `require_parameters` keeps OpenRouter off providers that would ignore `response_format`. Gemini 3.8 Flash always reasons (medium effort by default), and reasoning tokens bill at the output rate.

## A4. Limits, privacy and model support

| Limit | Value |
|---|---|
| Body size | 25 MB of base64 for most providers (only OpenAI and Groq accept more). The script refuses a larger part |
| Processing time | Providers time out after about 60 s per request, so the script splits at about 10 minutes |
| Audio size | Mono 16 kHz FLAC is about 2.1 MB/min (2.8 MB/min after base64); Opus 32 kbps is about 0.25 MB/min |
| Privacy | `data_collection: "deny"` always. `zdr: true` (on by default) routes only to zero-data-retention endpoints and fails with **404 "No endpoints found matching your data policy"** when none exist |

Speech models checked on 2026-11-29:

| Model | Word timestamps | Speakers | ZDR endpoint |
|---|---|---|---|
| `elevenlabs/scribe-v2` (default) | yes | yes | yes |
| `google/gemini-3.5-transcribe` | yes | **no** (400 on `diarize`, though the model page claims it) | **no** |
| `deepgram/nova-3`, `microsoft/mai-transcribe-2` | per docs | per endpoint metadata | not tested |
| `openai/gpt-4o-transcribe` | no (rejects `verbose_json`) | no | not tested |

The endpoint metadata (`/api/v1/models/<slug>/endpoints` → `supports_diarization`) matched the live 400 for Gemini, so check it before switching models.

## A5. Prices and cost reporting

Every response includes `usage.cost`, the USD actually charged. The script sums it over parts and chapters and writes `cost.is_estimate: false`. No price table is needed for this provider.

| Model | Price (checked 2026-11-29) |
|---|---|
| `elevenlabs/scribe-v2` | about $0.0037 per minute of audio (measured: $0.00458 for 75 s) |
| `google/gemini-3.5-transcribe` | $2 / $12 per 1M input / output tokens (measured: $0.0060 for 75 s) |
| `google/gemini-3.8-flash` | $0.825 / $4.125 per 1M input / output tokens |

The 75-second test clip cost $0.0075 end to end with Scribe v2 and chapters.

## A6. Test results (2026-11-29)

75 seconds from a public-domain two-person interview (Wikimedia Commons), mono 16 kHz:

| Run | Result |
|---|---|
| Gemini transcribe, `diarize`, FLAC, with and without ZDR | 400: model does not support diarize |
| Gemini transcribe, no `diarize`, Opus | 146 words, timestamps, no speakers, 3.2 s |
| Gemini transcribe, no `diarize`, ZDR on | 404: no ZDR endpoint |
| Scribe v2, FLAC, ZDR | 165 entries, 2 speakers, every turn right including one-word replies, 2.3 s |
| Scribe v2, Opus 32k, ZDR | 163 entries, same speakers and timings within 0.04 s, 3.8 s |

## A7. Raw curl example

```bash
KEY=$(grep '^OPENROUTER_API_KEY=' ~/.config/openrouter/.env | cut -d= -f2-)   # in a script only; never echo it
ffmpeg -i talk.mp4 -vn -ac 1 -ar 16000 -c:a libopus -b:a 32k -application voip /tmp/a.ogg
jq -n --rawfile b64 <(base64 -w0 /tmp/a.ogg) '{model:"elevenlabs/scribe-v2", input_audio:{data:$b64, format:"ogg"},
  response_format:"verbose_json", timestamp_granularities:["word"], diarize:true,
  provider:{data_collection:"deny", zdr:true}}' \
| curl -s https://openrouter.ai/api/v1/audio/transcriptions -H "Authorization: Bearer $KEY" \
  -H "Content-Type: application/json" --data-binary @-
```

# B. Gemini API (direct)

Checked on 2026-10-20 against https://ai.google.dev/gemini-api/docs/transcribe, https://ai.google.dev/gemini-api/docs/models/gemini-3.5-transcribe, https://ai.google.dev/gemini-api/docs/files and https://ai.google.dev/gemini-api/docs/pricing, and against live API responses. The package records this provider as `"gemini"`, and parts without a `provider` field (packages made before schema 1.1) are read as Gemini responses.

## B1. Upload (Files API)

Audio goes through the Files API, which is free. Files are kept for 48 hours, at most 2 GB each. The script deletes them as soon as the transcription returns.

1. **Start.** `POST https://generativelanguage.googleapis.com/upload/v1beta/files` with these headers: `x-goog-api-key`, `X-Goog-Upload-Protocol: resumable`, `X-Goog-Upload-Command: start`, `X-Goog-Upload-Header-Content-Length: <bytes>`, `X-Goog-Upload-Header-Content-Type: audio/flac`, `Content-Type: application/json`. Body: `{"file": {"display_name": "…"}}`. The upload URL comes back in the `X-Goog-Upload-URL` response header.
2. **Upload.** `POST <upload url>` with `X-Goog-Upload-Offset: 0`, `X-Goog-Upload-Command: upload, finalize`, and the raw bytes as the body. The response is `{"file": {"name": "files/abc", "uri": "https://…/v1beta/files/abc", "mimeType", "sizeBytes", "state": "ACTIVE", "expirationTime", …}}`. Audio was already `ACTIVE` in testing. The script polls `GET /v1beta/files/abc` while it isn't.
3. **Delete.** `DELETE https://generativelanguage.googleapis.com/v1beta/files/abc`.

## B2. Transcribe request

`POST https://generativelanguage.googleapis.com/v1beta/interactions` (the Interactions API), headers `x-goog-api-key` and `Content-Type: application/json`:

```json
{
  "model": "gemini-3.5-transcribe",
  "input": [{"type": "audio", "uri": "https://generativelanguage.googleapis.com/v1beta/files/abc", "mime_type": "audio/flac"}],
  "generation_config": {
    "transcription_config": {
      "language_codes": ["en-US"],
      "mode": {"type": "verbatim", "diarization_mode": "speaker", "timestamp_granularities": ["word"]}
    }
  },
  "store": false
}
```

| Field | Notes |
|---|---|
| `model` | The speech model field. `gemini-3.5-transcribe` handles files. `gemini-3.5-transcribe-live` is the WebSocket streaming variant: no diarization or word timestamps, 10-minute sessions, not used here |
| `input[].type` | `"audio"`, with `uri` (Files API) or inline base64 `data` (requests under 100 MB) and a `mime_type` |
| `transcription_config.language_codes` | BCP-47 codes. Omit it or pass `[]` for auto-detect, which handles code-switching |
| `transcription_config.mode` | `"smart"` (string) for a cleaned, formatted transcript, or `{"type": "verbatim", …}` (the default). `diarization_mode` and `timestamp_granularities` work **only in verbatim** |
| `mode.diarization_mode` | `"speaker"` |
| `mode.timestamp_granularities` | `["word"]`. Google notes this may slightly lower accuracy |
| `transcription_config.custom_vocabulary` | Up to 1,000 terms (100 or fewer works best). **Rejected together with diarization or timestamps** |
| `store` | `false` means Google doesn't keep the interaction |

Supported MIME types: `audio/wav`, `mp3`, `aiff`, `aac`, `ogg`, `flac`, `mpeg`, `m4a`, `l16`, `opus`, `alaw`, `mulaw`, `webm`. The script always sends FLAC that ffmpeg made, so container quirks don't matter.

## B3. Response, as actually returned

```json
{
  "status": "completed", "model": "gemini-3.5-transcribe", "object": "interaction",
  "steps": [{"type": "model_output", "content": [{
    "type": "text",
    "text": "Welcome back to Build Notes. … GitHub Actions.Yeah, we finally did it …",
    "annotations": [
      {"type": "word_info", "text": "Welcome", "start_offset": "0.100s", "end_offset": "0.400s",
       "speaker": "spk:0", "start_index": 0, "end_index": 7},
      {"type": "word_info", "text": "Notes.", "start_offset": "1.100s", "end_offset": "1.700s", "speaker": "spk:0", …},
      {"type": "word_info", "text": "Today", "start_offset": "2s", …}
    ]
  }]}],
  "usage": {"total_input_tokens": 1105, "input_tokens_by_modality": [{"modality": "audio", "tokens": 1104}, …],
            "total_output_tokens": 151, "total_thought_tokens": 0}
}
```

Differences from Google's docs, seen in live responses on 2026-10-20:

- Speaker labels are `spk:0`, `spk:1`, …, not `spk_1`.
- Offsets are duration strings that drop trailing zeros: `"2s"`, `"0.100s"`.
- Word `text` includes the punctuation attached to it. `start_index`/`end_index` are character offsets into `text`.
- The full `text` joins turns with no space between them (`"Actions.Yeah,"`). Build display text from the words, not from `text`.
- Audio costs 25 tokens per second (44 s → 1,104 tokens).

## B4. Chapter request

Same endpoint, a text model, and structured output:

```json
{
  "model": "gemini-3.8-flash",
  "input": "Split this transcript into semantic chapters … [0] 00:00:00 S1: Welcome back …",
  "response_format": {"type": "text", "mime_type": "application/json", "schema": {"type": "object", "properties": {"chapters": {…}}}},
  "store": false
}
```

The JSON is the `text` of the `model_output` step's text content. See `CHAPTER_SCHEMA` in the script.

## B5. Limits and incompatibilities

| Limit | Value |
|---|---|
| Audio per request | 1 hour. **30 minutes with diarization or word timestamps on**, so the script splits at about 25 minutes |
| Speakers | Up to 8. Google calls 3 or more experimental |
| Languages | 85+, auto-detected. Codes are listed in the transcribe doc |
| `smart` mode | Can't be combined with diarization or timestamps |
| `custom_vocabulary` | Can't be combined with diarization or timestamps |
| Batch / Flex / caching | Not supported for this model |

## B6. Prices

Standard paid tier, checked 2026-10-20. The free tier is free of charge but rate-limited.

| Model | Input per 1M tokens | Output per 1M tokens | Effective |
|---|---|---|---|
| `gemini-3.5-transcribe` | $2.00 (audio) | $12.00 | about $0.003/min in + $0.002/min out = **about $0.005 per minute** |
| `gemini-3.8-flash` (chapters) | $0.75 until 2026-12-31, then $1.50 | $3.75, then $7.50 | well under $0.01 for an hour-long transcript |
| `gemini-3.5-transcribe-live` | $3.50 | $21.00 | not used |

The test clip (44 s) cost $0.0068 in total, chapters included. Prices live in `config.env` so they can be updated without code changes.

## B7. Raw curl example

```bash
KEY=$(grep '^GEMINI_API_KEY=' ~/.config/gemini/.env | cut -d= -f2-)   # in a script only; never echo it
ffmpeg -i talk.mp4 -vn -ac 1 -ar 16000 -c:a flac /tmp/a.flac
N=$(stat -c%s /tmp/a.flac)
URL=$(curl -s -D - -o /dev/null "https://generativelanguage.googleapis.com/upload/v1beta/files" \
  -H "x-goog-api-key: $KEY" -H "X-Goog-Upload-Protocol: resumable" -H "X-Goog-Upload-Command: start" \
  -H "X-Goog-Upload-Header-Content-Length: $N" -H "X-Goog-Upload-Header-Content-Type: audio/flac" \
  -H "Content-Type: application/json" -d '{"file":{"display_name":"a"}}' | grep -i '^x-goog-upload-url:' | cut -d' ' -f2 | tr -d '\r')
URI=$(curl -s "$URL" -H "X-Goog-Upload-Offset: 0" -H "X-Goog-Upload-Command: upload, finalize" --data-binary @/tmp/a.flac | jq -r .file.uri)
curl -s https://generativelanguage.googleapis.com/v1beta/interactions -H "x-goog-api-key: $KEY" -H "Content-Type: application/json" \
  -d "{\"model\":\"gemini-3.5-transcribe\",\"input\":[{\"type\":\"audio\",\"uri\":\"$URI\",\"mime_type\":\"audio/flac\"}],
       \"generation_config\":{\"transcription_config\":{\"mode\":{\"type\":\"verbatim\",\"diarization_mode\":\"speaker\",\"timestamp_granularities\":[\"word\"]}}},\"store\":false}"
```
