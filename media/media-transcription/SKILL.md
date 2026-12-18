---
name: media-transcription
description: >-
  Use when the user gives a recording (voice memo, meeting, podcast, interview, lecture) and wants a transcript, captions, chapters or "who said what", or another skill needs its words. Transcribes a local audio or video file into a package (transcript, word timestamps, speakers, chapters, SRT/VTT captions) through OpenRouter (ElevenLabs Scribe v2) or the Gemini API, and ffmpeg. Not for live dictation or text-to-speech.
metadata:
  version: 1.1.6
  author: Brian Batchelor
  tags: [transcription, captions, audio, video, openrouter]
---

# Media Transcription

One command turns a recording into a transcription package next to it:

```bash
~/Projects/skills/media/media-transcription/scripts/transcribe.py ~/Videos/standup-2026-10-19.mp4
```

The script is in this skill's `scripts/` folder. Use the absolute path of the directory this SKILL.md was loaded from, since the skill may be linked into several places. It needs `python3` (standard library only), `ffmpeg` and `ffprobe`.

## Triggers

Use when the user gives a media file (mp3, wav, m4a, flac, ogg, opus, mp4, mov, mkv, webm, a voice memo, podcast, meeting or Zoom recording, interview, lecture, screen recording) and asks for a transcript, captions, subtitles, chapters, timestamps, speaker labels, "who said what", meeting notes or a summary that needs the words first, or to make it searchable. Also use when another skill needs the words or timings of a recording.

Skip when:
- The request is live microphone dictation, streaming, or text-to-speech.
- A transcript package already sits next to the file. Read it instead.

## Saved preferences

These live in `config.env` next to this file and are read on every run. To change a default permanently, edit `config.env`.

| Setting | Value |
|---|---|
| Provider | `openrouter` (`MEDIA_TRANSCRIPTION_PROVIDER`; `gemini` calls Google directly) |
| Speech model | `elevenlabs/scribe-v2` through OpenRouter (Gemini path: `gemini-3.5-transcribe`) |
| Chapter model | `google/gemini-3.8-flash` through OpenRouter (Gemini path: `gemini-3.8-flash`) |
| Privacy | `data_collection: deny` and zero data retention (`ZDR=true`) on every OpenRouter request |
| Output folder | `<media folder>/<stem>.transcript/`, or `-o DIR` |
| API key | `OPENROUTER_API_KEY=` line in `~/.config/openrouter/.env` (Gemini path: `GEMINI_API_KEY=` in `~/.config/gemini/.env`) |

Settings are per provider (`MEDIA_TRANSCRIPTION_OPENROUTER_MODEL`, `MEDIA_TRANSCRIPTION_GEMINI_MODEL`, ...). An unprefixed variable in the environment, such as `MEDIA_TRANSCRIPTION_MODEL=...`, overrides the active provider's value for one run.

The script reads the key from the env file on every run and never copies it anywhere else. Don't print it, `cat` the env file, put it on a command line, or write it into this skill or any output. If the key is missing or rejected (HTTP 401), the script says so. Tell the user to create a key at https://openrouter.ai/settings/keys (Gemini path: https://aistudio.google.com/apikey) and put it in that file in their editor (`chmod 600`), not by pasting it into the chat.

## What the script does

1. **Extracts the audio with ffmpeg.** Every input, video or audio, becomes mono 16 kHz FLAC in a temp folder: first audio track only, video and cover art dropped. This gives the API the same input every time. Files with no audio stream are rejected.
2. **Splits long media.** OpenRouter providers stop after about 60 seconds of processing and cap the base64 body at 25 MB, so anything over about 11 minutes is cut near silences into ~10-minute parts (Gemini path: ~25-minute parts, under its 30-minute limit). Timestamps are shifted back onto the original timeline.
3. **Transcribes each part.** OpenRouter: the part is encoded as Opus at 32 kbps (about 0.25 MB per minute) and sent inline to `/audio/transcriptions` with `verbose_json`, word timestamps and `diarize`. Gemini path: the FLAC part is uploaded to the Files API, transcribed in `verbatim` mode with diarization and word timestamps, then deleted.
4. **Writes chapters.** The finished transcript goes to Gemini Flash, which returns semantic chapters as structured JSON. The script then snaps each chapter to a turn boundary.
5. **Writes the package** and prints one JSON summary line to stdout. Progress goes to stderr.

It skips work when a package for the same file already exists (matched by file hash). `--force` redoes it.

## The output package

For `talk.mp4`, everything goes in `talk.transcript/`, and every file name starts with the media file's name:

| File | Contents |
|---|---|
| `talk.transcript.md` | Readable transcript: header, chapter list, then speaker turns grouped under chapter headings, each with `[HH:MM:SS]` |
| `talk.words.json` | Every word with `start`/`end` in seconds, `speaker` and `turn` |
| `talk.speakers.json` | Speakers (`S1`, `S2`, … with label, name, talk time) and turns (one speaker's continuous speech) |
| `talk.chapters.json` | Chapters with title, summary, keywords, start/end seconds, turn range |
| `talk.srt`, `talk.vtt` | Captions, max ~6 s and 84 characters per cue, with speaker names |
| `manifest.json` | Source path and hash, provider, models, settings, detected language, parts, warnings, cost, file list |
| `_raw/` | Untouched API responses, so the package can be rebuilt without paying again |

The exact schema of each file is in `references/format.md`. Read it before writing code that consumes the package.

## Usage

```
transcribe.py MEDIA [options]
  -o DIR            package folder (default <media dir>/<stem>.transcript/)
  -l CODE           BCP-47 language hint, e.g. -l en-US (default: auto-detect). Repeatable on the
                    Gemini path; OpenRouter sends only the first, as a base code (en), and warns
  --speakers MAP    'S1=Maya Chen,S2=Sam Ortiz' sets display names
  --rerender        rebuild every file from _raw/ (no API cost). Use with --speakers
  --rechapter       with --rerender, also regenerate chapters (one cheap Flash call, active provider)
  --no-chapters     skip the chapter call (one chapter covers the whole recording)
  --force           transcribe again even if the package exists
  --dry-run         print the active provider's transcribe request (audio left out), make no calls
```

Summary line on success:

```json
{"package_dir": ".../talk.transcript", "skipped_existing": false, "files": {"transcript_md": ".../talk.transcript.md", "words": "...", ...}, "duration_s": 44.16, "words": 111, "turns": 7, "speakers": 2, "chapters": 2, "cost_usd": 0.0075, "warnings": []}
```

## How to handle a request

1. **Run it once** on the path the user gave. Don't ask them to confirm routine runs. A minute of audio costs about half a cent (Scribe v2: about 0.37 cents per minute plus a cent or less for chapters), so an hour costs about 25-30 cents. OpenRouter runs record the actual charge in `manifest.json`; Gemini runs record an estimate. Mention the estimate before running anything over 2 hours or a batch of files. Add `-l` only when the user names the language or the audio clearly isn't in the language auto-detection would guess.
2. **Name the speakers if you can.** The API labels speakers by voice, not by name. Read the start of `<stem>.transcript.md`. Sound tags such as `[laughs]` show up inline; they are marked `"type": "event"` in `words.json`. If the conversation makes names obvious ("Thanks, Sam"), or the user tells you them, run `--rerender --speakers 'S1=…,S2=…'`. That's free, and it updates every file. If you're guessing, tell the user who you think S1 and S2 are rather than applying names silently.
3. **Answer what they asked.** For a transcript, give the path to the `.md` and a short excerpt or summary. For captions, give the `.srt`/`.vtt` paths. For chapters, give the chapter list with timestamps. For "searchable", point to `words.json` for exact timestamps and the `.md` for grep and reading. Always give the package folder path.
4. **Surface warnings.** If `warnings` is non-empty, say so: speakers may swap where long media was split, or chapter generation failed and can be retried with `--rerender --rechapter`.

If the user wants something the package doesn't hold (a summary, action items, quotes, a clip list), produce it from the package files. Don't call the speech API again.

## Known behavior and limits

- **Speaker IDs.** The APIs return labels like `speaker_0` (Scribe) or `spk:0` (Gemini). The package always uses `S1`, `S2`, … in order of first appearance, and keeps the original label in `speakers.json` → `api_labels`. Spot-check group recordings with 3 or more speakers.
- **Models without speaker labels.** OpenRouter can't label speakers with `google/gemini-3.5-transcribe`. If the configured model refuses `diarize`, the script retries without it, puts every word under `S1`, sets `settings.diarization` to false and adds a warning. That model also has no zero-data-retention endpoint, so with `ZDR=true` it fails with HTTP 404; don't turn ZDR off without asking the user.
- **Split parts.** Each part is diarized separately, and speakers are matched across parts by the API's label. That held in testing, but it isn't guaranteed, so the warning gives the split times to check.
- **Custom vocabulary is not used.** Gemini rejects `custom_vocabulary` combined with diarization or word timestamps, and the package needs both. If jargon keeps coming out wrong, fix it in the Markdown for the user.
- **Verbatim output.** OpenRouter has no setting for verbatim mode, so `settings.mode` is `"provider default"`. Scribe v2 keeps filler words ("uh", "um") anyway; another model may drop them. The Gemini path asks for `verbatim` explicitly. For a cleaned-up read, edit from the `.md`.
- **No speech.** Silent or music-only files exit with an error, and the raw response is kept in `_raw/`.
- **Speed.** Scribe v2 transcribed a 75-second clip in 2-4 seconds; the chapter call takes most of the run.
- **Errors.** 429 and 5xx responses are retried automatically (5 s, 15 s, 40 s). Don't add your own retry loop. A 400 usually means a bad `-l` code. A 401 means the key was rejected and a 402 means the account is out of credits (https://openrouter.ai/settings/credits; Gemini path: https://aistudio.google.com/usage).

For the request and response shapes of both providers, prices, test results, and raw curl examples, read `references/api.md`.

## For editing, research and other skills

The package is an input format other skills rely on: video editors cutting on word timestamps, research skills quoting with timecodes, note-takers summarizing by chapter. That only works if the shape never drifts, so:

- Consume the package through the files and fields in `references/format.md`. Check `schema_version` (currently `1.1`) and treat an unknown major version as unsupported.
- Don't edit `words.json`, `speakers.json` or `chapters.json` by hand. Hand edits are lost on `--rerender`, and they can break the links between words, turns and chapters. Change names with `--speakers`. Put derived artifacts (summaries, clip lists, notes) in your own files inside the package folder, with names like `<stem>.summary.md`.
- If you're another skill and need a recording transcribed, run this script rather than writing your own speech-to-text code. Check for an existing `<stem>.transcript/manifest.json` first, since the script reuses it for free anyway.
- If the format really must change, change it here: bump `SCHEMA_VERSION` in the script, update `references/format.md`, and say what changed. Don't fork the format in another skill.

## Clean up after the merge

Do this when the user says the work this run fed into was merged, or when you merged it at their request. Do not ask again.

Remove only what this run made and can name. No wildcards, no guesses: if you cannot tell whether this run made something, keep it. Never use force. Skip anything with unsaved or unmerged work and say why.

- **Remove:** temporary audio that `ffmpeg` extracted outside the transcript package.
- **Keep:** the `<stem>.transcript/` package.
- **Branches and worktrees:** This skill creates no branch or worktree, so it deletes none. Leave the user's branches and worktrees alone.

Finish with one short list of what you removed, kept and skipped. A step with nothing to do is not a warning.
