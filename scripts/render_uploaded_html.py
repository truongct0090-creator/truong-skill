#!/usr/bin/env python3
"""Render an uploaded self-contained HTML/SVG animation using its own timeline."""
from __future__ import annotations

import argparse
import math
import subprocess
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--fps", type=int, default=24)
    args = parser.parse_args()

    source = args.input.resolve()
    output = args.output.resolve()
    if not source.is_file() or source.suffix.lower() not in {".html", ".htm"}:
        raise SystemExit(f"Expected an uploaded .html scene: {source}")
    if not 1 <= args.fps <= 60:
        raise SystemExit("--fps must be between 1 and 60")

    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="animstudio-html-") as temp:
        frame_pattern = str(Path(temp) / "frame-%06d.png")
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page(
                viewport={"width": 1920, "height": 1080},
                device_scale_factor=1,
                is_mobile=False,
            )
            page.add_init_script("window.__ANIMSTUDIO_CAPTURE__ = true;")
            page.goto(source.as_uri(), wait_until="domcontentloaded", timeout=120000)
            page.wait_for_function(
                "typeof window.__animstudioRenderAt === 'function' && "
                "typeof window.__ANIMSTUDIO_DURATION__ === 'number'",
                timeout=30000,
            )
            page.evaluate("() => document.fonts ? document.fonts.ready : Promise.resolve()")
            duration = float(page.evaluate("window.__ANIMSTUDIO_DURATION__"))
            if not math.isfinite(duration) or not 0 < duration <= 3600:
                raise SystemExit(f"Invalid scene duration declared by HTML: {duration!r}")

            frame_count = math.ceil(duration * args.fps)
            for index in range(frame_count):
                timestamp = min(index / args.fps, duration)
                page.evaluate("(t) => window.__animstudioRenderAt(t)", timestamp)
                page.screenshot(path=str(Path(temp) / f"frame-{index + 1:06d}.png"), animations="disabled")
            browser.close()

        subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-framerate", str(args.fps), "-start_number", "1", "-i", frame_pattern,
                "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
                "-map", "0:v:0", "-map", "1:a:0",
                "-frames:v", str(frame_count), "-t", f"{duration:.6f}",
                "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                "-pix_fmt", "yuv420p", "-r", str(args.fps),
                "-c:a", "aac", "-b:a", "192k", "-shortest",
                str(output),
            ],
            check=True,
        )
    print(f"Rendered {source.name}: {duration:.3f}s at {args.fps} fps -> {output}")


if __name__ == "__main__":
    main()
