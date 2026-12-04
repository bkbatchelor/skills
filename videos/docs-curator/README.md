# docs-curator introductory video

The finished video is in the [docs-curator-video-v1 release](https://github.com/bkbatchelor/skills/releases/tag/docs-curator-video-v1). This folder holds what it is made from.

| Path | What it is |
|------|------------|
| `example-docs/` | Made-up documents for a fictional company, used in the demo run |
| `video/script.md` | The narration |
| `video/scenes.js` | What is drawn on screen |
| `video/readme-look.json` | The dark theme |
| `video/assets/dashboard.png` | Screenshot of the dashboard from the demo run |

## Render it again

You need Node.js 20.11 or newer, ffmpeg, and Chrome or Chromium. From the repository root, run:

```bash
npx --yes explainroo doctor --fetch
npx --yes explainroo voice videos/docs-curator/video
npx --yes explainroo render videos/docs-curator/video
npx --yes explainroo verify videos/docs-curator/video
```

The first command downloads the voice models once. The video is written to `video/out/`, which Git ignores.

The numbers and file names in the scenes are typed by hand from one demo run. If `docs-curator` changes, run it on `example-docs/` again and check the script, the scenes and the screenshot against the new output.
