---
title: "Turn a recording into a transcript and captions"
skill: media-transcription
domain: media
version: 1.1.6
date: 2026-12-18
---

# Turn a recording into a transcript and captions

**media-transcription** turns an audio or video file into a written transcript, captions, and a guide to who spoke and when. If you work with recorded interviews, meetings, or lectures, it puts those files in one folder beside the recording.

## The problem

Imagine you’ve recorded an interview for a short video. You remember the guest telling a story near the end, but you need the exact words for a quote. You drag the playback bar back and forth to find the start of the story, then pause every few seconds to type what you hear.

When you prepare the video for sharing, you also need captions, the words that appear on screen as people speak. Your notes have the quote, but they don’t say when each line starts or who is speaking. To make the captions by hand, you’d spend more time matching words to the recording.

## What the skill does

**media-transcription** takes the first audio track from your file and sends it to a speech recognition service, which turns spoken words into text. The skill then uses the transcript to make chapters, short sections based on where the conversation changes topic.

- A readable transcript groups speech by chapter. Each stretch of speech shows a speaker label and a timestamp, the point in the recording where that person starts speaking.
- Caption files in two common formats, SRT and VTT, tell video players when to display each line.
- A word timing file gives the start and end time of each word. If you’re editing, you can look up where a quote begins and ends.
- Speaker and chapter files list who spoke when and give each chapter a title, a short summary, and a time range.
- A run record shows the cost and any warnings. The folder also keeps the service’s original replies so you can rebuild the files without paying to transcribe the audio again.

## An example

This interview is made up. Say you have a video called `interview.mp4` on your computer and want captions plus a transcript you can read while editing.

```text
Transcribe my interview.mp4 file and give me the transcript and captions.
```

1. The skill takes the audio from the video and sends it through OpenRouter, the online service it uses by default. ElevenLabs Scribe v2 writes down the words, records their timing, and labels voices as speakers such as `S1` and `S2`.
2. The skill sends the transcript through OpenRouter to Google’s Gemini Flash model, which groups the conversation into chapters. It saves the results in `interview.transcript/` beside the video.
3. You get `interview.transcript.md` to read and `interview.srt` and `interview.vtt` for captions. To find the guest’s story, look through the chapter list, then use the timestamp by the guest’s words to find that spot in the video.

## What you need first

- An audio or video file with recorded speech, saved on your computer.
- Python 3 to run the script, plus `ffmpeg` to prepare the audio and `ffprobe` to inspect the recording.
- An OpenRouter API key, a secret code that gives the script access to the service. See the skill’s README for where to save it. If you set the skill to use Google’s Gemini service directly, use a Gemini API key.

## How to use it

1. In Claude Code, type `/agentic-library use media-transcription`. The skill’s README also has manual installation instructions.
2. Give Claude Code the location of your file and ask for a transcript or captions. If the script says it can’t find the file, check the location and try again.

## Things to know

- The recording’s audio leaves your computer. With the default settings, the skill asks OpenRouter to route requests to providers that keep no copy of what they receive.
- A default run costs about 25 to 30 cents for an hour of audio. The skill gives an estimate before running a recording longer than two hours or a batch of files.
- Speaker labels can switch where a long recording is split into parts. The warnings list the times to check. If you know who the labels refer to, you can ask the skill to add their names without paying to transcribe the audio again.

## Learn more

- Skill folder `media/media-transcription/`
- [Skills repo on GitHub](https://github.com/bkbatchelor/skills)
- [This skill on GitHub](https://github.com/bkbatchelor/skills/tree/main/media/media-transcription)
- [README section under Skill Details](https://github.com/bkbatchelor/skills/blob/main/README.md#media-transcription)
