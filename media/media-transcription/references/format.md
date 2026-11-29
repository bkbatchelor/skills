# Transcription package format, schema 1.1

This is the contract between `media-transcription` and every skill that reads its output. All times are **seconds as floats** on the original media's timeline (millisecond precision), even when the audio was transcribed in parts. All JSON is UTF-8 with 2-space indentation.

## Contents
1. Folder layout and naming
2. manifest.json
3. `<stem>.words.json`
4. `<stem>.speakers.json`
5. `<stem>.chapters.json`
6. `<stem>.transcript.md`
7. Captions
8. Invariants consumers can rely on
9. Versioning

## 1. Folder layout and naming

`<stem>` is the media file name without its extension. By default the folder sits next to the media.

```
<media dir>/
├── <stem>.<ext>
└── <stem>.transcript/
    ├── manifest.json
    ├── <stem>.transcript.md
    ├── <stem>.words.json
    ├── <stem>.speakers.json
    ├── <stem>.chapters.json
    ├── <stem>.srt
    ├── <stem>.vtt
    └── _raw/
        ├── transcribe-00.json   (one per part, untouched API response)
        └── chapters.json        (untouched chapter-model response)
```

Find a package by its manifest, not by guessing names: `manifest.json` → `files` maps a role to a file name inside the folder.

## 2. manifest.json

```json
{
  "schema_version": "1.1",
  "package": "media-transcription",
  "created": "2026-11-29T02:41:07-05:00",
  "source": {"path": "/abs/path/talk.mp4", "sha256": "…", "size_bytes": 2125798, "duration_s": 74.993, "had_video": true},
  "provider": "openrouter",
  "models": {"transcribe": "elevenlabs/scribe-v2", "chapters": "google/gemini-3.8-flash"},
  "settings": {"mode": "provider default", "diarization": true, "word_timestamps": true, "language_codes": [],
               "language_sent": null, "detected_language": "eng", "audio_format": "opus"},
  "chunks": [{"i": 0, "start": 0.0, "duration_s": 74.993, "raw": "_raw/transcribe-00.json", "provider": "openrouter"}],
  "warnings": [],
  "cost": {"usd": 0.0075, "is_estimate": false, "transcribe_tokens": {"input": 0, "output": 0}},
  "seconds": 10.3,
  "files": {"transcript_md": "talk.transcript.md", "words": "talk.words.json", "speakers": "talk.speakers.json",
            "chapters": "talk.chapters.json", "captions_srt": "talk.srt", "captions_vtt": "talk.vtt"},
  "counts": {"words": 163, "turns": 11, "speakers": 2, "chapters": 2}
}
```

- `models.chapters` is `null` when chapters were skipped or failed. In that case there is one chapter covering the whole recording.
- `provider` (added in 1.1) is `"openrouter"` or `"gemini"`. Each `chunks[]` entry also has `provider`, which says how to read its `_raw` file. A chunk without it is a Gemini response (packages made before 1.1).
- `settings.mode` is `"verbatim"` (Gemini, requested explicitly) or `"provider default"` (OpenRouter has no verbatim setting). `settings.diarization` is `false` when the model could not label speakers; every word is then `S1`. `language_sent`, `detected_language` (a provider code such as `eng`, or `null`) and `audio_format` were added in 1.1 and are missing from older packages.
- `cost.is_estimate` is `false` when `usd` is what OpenRouter reported charging, and `true` when it was computed from the price table in `config.env` (Gemini).
- `counts.words` counts spoken words only, not sound tags.

## 3. `<stem>.words.json`

```json
{
  "schema_version": "1.1", "source": "/abs/path/talk.mp4", "duration_s": 74.993, "time_unit": "seconds",
  "words": [
    {"i": 0, "text": "Is", "start": 1.24, "end": 1.36, "speaker": "S1", "turn": 0, "confidence": 1.0},
    {"i": 51, "text": "[laughs]", "start": 24.44, "end": 24.74, "speaker": "S1", "turn": 6, "type": "event", "confidence": 0.947}
  ]
}
```

- `text` is the word as displayed, **with attached punctuation** (`"Notes."`, `"Yeah,"`). Numbers come out normalized, for example `"14"` and `"1.32"`. Joining `text` values with single spaces reproduces the turn text exactly.
- `i` is the index into `words`. `speaker` is a speaker `id`, and `turn` is a turn `i`.
- `type` (added in 1.1) is present only on sound tags such as `[laughs]`, as `"event"`. Spoken words have no `type`. Tags appear in turn text, the Markdown and captions, but don't count toward `word_count`, `talk_time_s` or `counts.words`. Filter them out with `w.get("type") != "event"`.
- `confidence` (added in 1.1) is the provider's 0-1 score for the word, present only when the provider returns one (Scribe v2 does, Gemini doesn't).

## 4. `<stem>.speakers.json`

```json
{
  "schema_version": "1.1", "source": "…", "duration_s": 44.16,
  "speakers": [
    {"id": "S1", "label": "Maya", "name": "Maya", "api_labels": ["speaker_0"], "word_count": 56, "talk_time_s": 18.1, "first_start": 0.1}
  ],
  "turns": [
    {"i": 0, "speaker": "S1", "start": 0.1, "end": 6.6, "word_range": [0, 19], "text": "Welcome back to Build Notes. …"}
  ]
}
```

- `api_labels` holds the provider's own label: `speaker_0` (OpenRouter/Scribe), `spk:0` (Gemini), or `unknown` when the model returned no speakers.
- `id` is stable for a package: `S1`, `S2`, … in order of first speech. Use `id` in data. Use `label` for display: it is `name` if one was set with `--speakers`, otherwise `"Speaker N"`.
- A **turn** is one speaker's continuous speech. A new turn starts when the speaker changes or after a pause longer than 2.0 s. `word_range` is inclusive `[first, last]` word indices.

## 5. `<stem>.chapters.json`

```json
{
  "schema_version": "1.1", "source": "…", "duration_s": 44.16, "model": "google/gemini-3.8-flash",
  "chapters": [
    {"i": 0, "title": "Migrating Deploys to GitHub Actions", "start": 0.0, "end": 27.0,
     "start_turn": 0, "end_turn": 3, "summary": "…", "keywords": ["Jenkins", "GitHub Actions", "OIDC"]}
  ]
}
```

Chapters are contiguous, in order, and cover the whole recording. The first starts at `0.0`, each chapter's `end` equals the next chapter's `start`, and the last ends at `duration_s`. A chapter always begins on a turn boundary (`start` = that turn's start, except chapter 0).

## 6. `<stem>.transcript.md`

Meant for people and for grep. Its layout is stable, so a consumer can rely on it:

```markdown
# <stem>

- **Source:** `<abs path>`
- **Duration:** HH:MM:SS
- **Transcribed:** YYYY-MM-DD with `<model>` (<verbatim | provider-default mode>[, speaker diarization], word timestamps)
- **Speakers:** <label> (S1), <label> (S2)

> **Note:** <warnings, only if any>

## Chapters

1. **HH:MM:SS** <title>: <summary>

## Transcript

### HH:MM:SS · <chapter title>

**<speaker label>** `[HH:MM:SS]`
<turn text>
```

Each turn is two lines and a blank line. Timestamps are always zero-padded `HH:MM:SS`, rounded to the nearest second. Use the JSON files for sub-second precision.

## 7. Captions

- `<stem>.srt`: standard SRT. When the speaker changes, the cue text starts with `<label>: `.
- `<stem>.vtt`: WebVTT. Every cue carries a voice tag, `<v <label>>text`.

Cues never span two turns, last at most about 6 s, and hold at most 84 characters.

## 8. Invariants consumers can rely on

- Every word belongs to exactly one turn, and every turn to exactly one chapter.
- `words[i].i == i`, `turns[i].i == i` and `chapters[i].i == i`.
- Times never decrease along `words`, and `start <= end` for every item.
- The same media file (same sha256) re-run without `--force` returns the existing package unchanged.
- `--rerender` rebuilds every derived file from `_raw/` and keeps the speaker names and chapters, so derived files are disposable but `_raw/` is not.

## 9. Versioning

`schema_version` is `MAJOR.MINOR`.

- A **minor** bump only adds fields. Consumers must ignore fields they don't know.
- A **major** bump renames, removes or changes the meaning of a field or file. Consumers should refuse a major version they weren't written for.

Any change goes here first, then into `SCHEMA_VERSION` in `scripts/transcribe.py`.

The script treats an existing package with the same file hash and the same **major** version as already done, so a 1.0 package is not transcribed again. `--rerender` on a 1.0 package rewrites it as 1.1.

### Changes

- **1.1** (2026-11-29): added `provider`, `chunks[].provider`, `settings.language_sent`, `settings.detected_language`, `settings.audio_format`, the `"provider default"` mode value, and the optional `type` and `confidence` fields on words. `counts.words`, `word_count` and `talk_time_s` exclude sound tags.
- **1.0** (2026-10-20): first version.
