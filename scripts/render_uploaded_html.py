#!/usr/bin/env python3
"""Render an uploaded self-contained HTML/SVG animation using its own timeline."""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from animstudio.audio import mix_audio
from animstudio.procedural_audio import generate_procedural_audio
from playwright.sync_api import sync_playwright


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--audio-config", type=Path, default=ROOT / "uploads/scenes/audio_profile.json")
    args = parser.parse_args()

    source = args.input.resolve()
    output = args.output.resolve()
    if not source.is_file() or source.suffix.lower() not in {".html", ".htm"}:
        raise SystemExit(f"Expected an uploaded .html scene: {source}")
    if not 1 <= args.fps <= 60:
        raise SystemExit("--fps must be between 1 and 60")

    config_path = args.audio_config.resolve()
    if not config_path.is_file():
        raise SystemExit(f"Audio profile config not found: {config_path}")
    audio_config = json.loads(config_path.read_text(encoding="utf-8"))
    scene_audio = audio_config.get("scenes", {}).get(source.name)
    if not scene_audio:
        raise SystemExit(
            f"No sound profile configured for {source.name}. Add it to {config_path}."
        )
    music_config = audio_config["background_music"]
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

        # Every scene in this script regenerates the exact same deterministic
        # music bed from the shared seed. Foley is generated separately per scene.
        music_path = Path(temp) / "shared-background-music.wav"
        sfx_path = Path(temp) / "scene-sfx.wav"
        mixed_audio_path = Path(temp) / "scene-audio-mix.wav"
        generate_procedural_audio(
            music_path,
            duration=float(music_config["duration_seconds"]),
            scene_id="generic",
            include_music=True,
            include_sfx=False,
            seed=int(music_config["seed"]),
        )
        generate_procedural_audio(
            sfx_path,
            duration=duration,
            scene_id=str(scene_audio["sfx_profile"]),
            include_music=False,
            include_sfx=True,
            seed=int(music_config["seed"]),
        )
        mix_audio(
            [
                {"path": music_path, "start": 0.0, "volume": float(music_config["volume"]), "loop": True},
                {"path": sfx_path, "start": 0.0, "volume": float(scene_audio.get("sfx_volume", 1.0))},
            ],
            duration,
            mixed_audio_path,
        )

        subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-framerate", str(args.fps), "-start_number", "1", "-i", frame_pattern,
                "-i", str(mixed_audio_path),
                "-map", "0:v:0", "-map", "1:a:0",
                "-frames:v", str(frame_count), "-t", f"{duration:.6f}",
                "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                "-pix_fmt", "yuv420p", "-r", str(args.fps),
                "-af", f"afade=t=out:st={max(0.0, duration - 0.8):.6f}:d={min(0.8, duration):.6f}",
                "-c:a", "aac", "-b:a", "192k", "-shortest",
                str(output),
            ],
            check=True,
        )
    print(f"Rendered {source.name}: {duration:.3f}s at {args.fps} fps -> {output}")


if __name__ == "__main__":
    main()
