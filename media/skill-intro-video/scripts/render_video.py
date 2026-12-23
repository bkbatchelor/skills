#!/usr/bin/env python3
"""
Deterministic 1920x1080 30fps renderer for skill-intro-video.
Drives Headless Chromium via Playwright CDP, pipes frames directly into
ffmpeg under flock /tmp/explainroo.lock, and generates out/sheet.png.

Usage:
  render_video.py <video-folder> [--sheet-only]
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import shutil
import subprocess
import time
from pathlib import Path

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright


def find_chromium() -> str | None:
    for cand in ("/usr/bin/chromium", "/usr/bin/chromium-browser", "/usr/bin/google-chrome"):
        if Path(cand).is_file():
            return cand
    for name in ("chromium", "chromium-browser", "google-chrome"):
        found = shutil.which(name)
        if found:
            return found
    return None


def pick_sheet_samples(page, timeline: dict) -> list[tuple[str, float]]:
    """Use window.getSheetSamples(timeline) if defined by scenes.html; else pick 1 frame per scene."""
    custom = page.evaluate(
        "tl => (typeof window.getSheetSamples === 'function') ? window.getSheetSamples(tl) : null",
        timeline,
    )
    if custom:
        return [(str(lbl), float(ts)) for lbl, ts in custom]

    samples: list[tuple[str, float]] = []
    for sc in timeline["scenes"]:
        name = sc["name"]
        s, e = sc["start"], sc["end"]
        if name == "end":
            samples.append(("end", s + (e - s) * 0.45))
        else:
            samples.append((name, max(s + 0.8, e - 1.1)))
    return samples


def build_contact_sheet(page, cdp, timeline: dict, sheet_out: Path) -> None:
    samples = pick_sheet_samples(page, timeline)
    cols = 3
    rows = (len(samples) + cols - 1) // cols
    tw, th = 640, 360
    pad = 16
    label_h = 30
    sheet_w = cols * tw + (cols + 1) * pad
    sheet_h = rows * (th + label_h) + (rows + 1) * pad

    sheet = Image.new("RGB", (sheet_w, sheet_h), (10, 15, 28))
    draw = ImageDraw.Draw(sheet)

    for idx, (label, ts) in enumerate(samples):
        page.evaluate("t => window.renderAt(t)", ts)
        res = cdp.send("Page.captureScreenshot", {"format": "png"})
        img = Image.open(io.BytesIO(base64.b64decode(res["data"]))).resize((tw, th), Image.Resampling.LANCZOS)

        r, c = divmod(idx, cols)
        x = pad + c * (tw + pad)
        y = pad + r * (th + label_h + pad)
        sheet.paste(img, (x, y + label_h))
        draw.rectangle([x, y, x + tw, y + label_h], fill=(22, 31, 51))
        draw.text((x + 10, y + 8), f"{label}  @ {ts:.2f}s", fill=(226, 232, 240))

    sheet_out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(sheet_out, "PNG", optimize=True)
    print(f"Saved contact sheet: {sheet_out} ({sheet_w}x{sheet_h}, {len(samples)} tiles)")


def render_mp4(page, cdp, timeline: dict, master_wav: Path, video_out: Path) -> None:
    fps = int(timeline["fps"])
    total_frames = int(timeline["total_frames"])
    video_out.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        "flock",
        "/tmp/explainroo.lock",
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-f",
        "image2pipe",
        "-vcodec",
        "mjpeg",
        "-framerate",
        str(fps),
        "-i",
        "pipe:0",
        "-i",
        str(master_wav),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "18",
        "-vf",
        "scale=in_range=full:out_range=tv,format=yuv420p",
        "-pix_fmt",
        "yuv420p",
        "-color_range",
        "tv",
        "-r",
        str(fps),
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-movflags",
        "+faststart",
        "-shortest",
        str(video_out),
    ]

    print(f"Rendering {total_frames} frames @ {fps}fps to {video_out} ...")
    t0 = time.time()
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    try:
        for f in range(total_frames):
            ts = f / fps
            page.evaluate("t => window.renderAt(t)", ts)
            res = cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 94})
            proc.stdin.write(base64.b64decode(res["data"]))
            if (f + 1) % 300 == 0 or f == total_frames - 1:
                elapsed = time.time() - t0
                rate = (f + 1) / max(elapsed, 1e-6)
                eta = (total_frames - (f + 1)) / max(rate, 1e-6)
                print(
                    f"  frame {f + 1:4d}/{total_frames} ({100.0 * (f + 1) / total_frames:5.1f}%) "
                    f"[{rate:5.1f} fps, ETA {eta:4.0f}s]",
                    flush=True,
                )
    finally:
        proc.stdin.close()

    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg exited with code {rc}")
    print(f"Finished MP4 in {time.time() - t0:.1f}s -> {video_out}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path, help="Path to the video folder")
    parser.add_argument("--sheet-only", action="store_true", help="Only render out/sheet.png")
    args = parser.parse_args()

    root = args.folder.resolve()
    timeline_path = root / "audio" / "timeline.json"
    master_wav = root / "audio" / "master.wav"
    html_path = root / "scenes.html"
    if not html_path.is_file() and (root / "src" / "scenes.html").is_file():
        html_path = root / "src" / "scenes.html"
    out_dir = root / "out"
    video_out = out_dir / "video.mp4"
    sheet_out = out_dir / "sheet.png"

    if not timeline_path.is_file():
        raise SystemExit(f"FAIL: {timeline_path} not found; run build_audio.py first")
    if not html_path.is_file():
        raise SystemExit(f"FAIL: {html_path} not found")

    timeline = json.loads(timeline_path.read_text(encoding="utf-8"))
    chromium = find_chromium()
    launch_kwargs: dict = {
        "headless": True,
        "args": [
            "--no-sandbox",
            "--disable-gpu-sandbox",
            "--disable-dev-shm-usage",
            "--font-render-hinting=none",
        ],
    }
    if chromium:
        launch_kwargs["executable_path"] = chromium

    with sync_playwright() as p:
        browser = p.chromium.launch(**launch_kwargs)
        context = browser.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        page = context.new_page()
        page.goto(html_path.as_uri(), wait_until="networkidle")
        page.evaluate("() => document.fonts.ready")
        page.evaluate("tl => window.setTimeline(tl)", timeline)
        cdp = context.new_cdp_session(page)

        build_contact_sheet(page, cdp, timeline, sheet_out)
        if not args.sheet_only:
            render_mp4(page, cdp, timeline, master_wav, video_out)

        browser.close()


if __name__ == "__main__":
    main()
