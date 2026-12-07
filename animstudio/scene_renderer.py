"""Render animated SVG directly to high-resolution MP4 with procedural audio."""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

from animstudio.procedural_audio import generate_procedural_audio
from animstudio.audio import mix_audio, probe_duration
from animstudio.tts.vieneu import VieNeuProvider
import xml.etree.ElementTree as ET


def run(command: list[str]) -> None:
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "Render command failed")


def render_scene(
    svg: Path,
    output: Path,
    duration: float = 14.0,
    fps: int = 60,
    width: int = 2560,
    height: int = 1440,
    supersample: int = 2,
) -> Path:
    """Rasterize the source SVG at supersampled target resolution for every frame.

    The SVG is rendered directly by Chromium at the requested output dimensions;
    it is never enlarged from an existing 1080p video. A 2x device scale factor
    provides 5120x2880 source frames, then Lanczos downsamples to 2560x1440.
    """
    svg = svg.resolve()
    output = output.resolve()
    if not svg.is_file():
        raise FileNotFoundError(svg)
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise RuntimeError("FFmpeg and ffprobe are required")
    if duration <= 0 or not 1 <= fps <= 60:
        raise ValueError("duration must be positive and fps must be 1..60")
    if width < 320 or height < 180 or width / height != 16 / 9:
        raise ValueError("width and height must define a 16:9 frame of at least 320x180")
    if supersample not in (1, 2, 3, 4):
        raise ValueError("supersample must be 1, 2, 3 or 4")

    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="scene-preview-") as tmp:
        temp = Path(tmp)
        frame_dir = temp / "frames"
        frame_dir.mkdir()
        audio = generate_procedural_audio(temp / "procedural-soundtrack.wav", duration, scene_id=svg.stem)
        source_text = svg.read_text(encoding="utf-8")
        root = ET.fromstring(source_text)
        dialogue_node = root.find("./{http://www.w3.org/2000/svg}metadata[@id='sewer-gang-dialogue']")
        if dialogue_node is None or not (dialogue_node.text or "").strip():
            raise RuntimeError("Missing Sewer Gang dialogue metadata; refusing to render a video without TTS.")
        dialogue_data = json.loads(dialogue_node.text)
        if not dialogue_data.get("dialogue"):
            raise RuntimeError("Sewer Gang dialogue metadata contains no dialogue lines; refusing silent TTS render.")
            provider = VieNeuProvider()
            print(f"Generating TTS for {len(dialogue_data['dialogue'])} dialogue cues.", flush=True)
            tracks = [{"path": audio, "start": 0.0, "volume": 0.62}]
            voice_cache: dict[str, Path] = {}
            for index, line in enumerate(dialogue_data.get("dialogue", []), start=1):
                voice = str(line["voice"])
                if voice not in voice_cache:
                    voice_cache[voice] = temp / f"voice-{index}.wav"
                    # Voice preset names are fixed by the Sewer Gang character cast.
                raw_voice = temp / f"dialogue-{index:02d}.wav"
                print(f"TTS cue {index}/{len(dialogue_data['dialogue'])}: {voice}", flush=True)
                provider.synthesize(str(line["text"]), voice, raw_voice)
                slot = max(0.25, float(line["end"]) - float(line["start"]))
                speech_duration = probe_duration(raw_voice)
                if speech_duration > slot:
                    tempo = min(2.0, speech_duration / slot)
                    fitted = temp / f"dialogue-{index:02d}-fit.wav"
                    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                         "-i", str(raw_voice), "-filter:a", f"atempo={tempo:.5f}",
                         "-ar", "48000", "-ac", "2", str(fitted)])
                    raw_voice = fitted
                tracks.append({"path": raw_voice, "start": float(line["start"]), "volume": 1.0})
            audio = mix_audio(tracks, duration, temp / "scene4-full-mix.wav")
        source = re.sub(r"^\s*<\?xml[^>]*\?>", "", source_text, count=1)
        base_href = svg.parent.as_uri().rstrip("/") + "/"
        html = (
            '<!doctype html><html><head><meta charset="utf-8">'
            f'<base href="{base_href}">'
            '<style>html,body{margin:0;padding:0;width:100%;height:100%;overflow:hidden;background:#000}'
            f'#stage{{width:{width}px;height:{height}px;display:flex;align-items:center;justify-content:center}}'
            f'#stage>svg{{width:100%!important;height:100%!important;max-width:none!important;max-height:none!important;display:block;overflow:hidden}}'
            '</style></head><body><div id="stage">'
            + source
            + '<style id="renderer-root-svg-override">#stage>svg{width:100%!important;height:100%!important;max-width:none!important;max-height:none!important;display:block}</style>'
            + '</div><script>'
            'window.__setFrame=async(t)=>{'
            'const animations=document.getAnimations();'
            'for(const a of animations){try{a.pause();a.currentTime=t*1000}catch(e){}}'
            'await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));'
            '};'
            '</script></body></html>'
        )
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, args=[
                "--allow-file-access-from-files",
                "--disable-lcd-text",
                "--force-color-profile=srgb",
            ])
            page = browser.new_page(
                viewport={"width": width, "height": height},
                device_scale_factor=supersample,
                color_scheme="light",
            )
            page.set_content(html, wait_until="load")
            page.evaluate("async () => { await document.fonts.ready; await new Promise(requestAnimationFrame); }")
            frame_count = round(duration * fps)
            for frame in range(frame_count):
                # Sample the original SVG/CSS animation timeline at an exact CFR timestamp.
                page.evaluate("(t)=>window.__setFrame(t)", frame / fps)
                page.screenshot(
                    path=str(frame_dir / f"frame_{frame:08d}.png"),
                    animations="allow",
                    type="png",
                )
            browser.close()

        # Supersampled PNGs are downsampled once with Lanczos; encoding starts only
        # after this vector-to-raster step, preserving clean diagonal and curved edges.
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-framerate", str(fps), "-start_number", "0",
            "-i", str(frame_dir / "frame_%08d.png"), "-i", str(audio),
            "-map", "0:v:0", "-map", "1:a:0",
            "-vf", f"scale={width}:{height}:flags=lanczos,setsar=1",
            "-t", f"{duration:.6f}",
            "-c:v", "libx264", "-preset", "slow", "-crf", "16",
            "-profile:v", "high", "-pix_fmt", "yuv420p",
            "-r", str(fps), "-fps_mode", "cfr",
            "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart", str(output),
        ])
        probe = subprocess.check_output([
            "ffprobe", "-v", "error", "-show_entries",
            "format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels",
            "-of", "json", str(output),
        ], text=True)
        print(json.dumps(json.loads(probe), indent=2))
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description="Render an animated SVG as supersampled 2K MP4 with code-generated audio")
    parser.add_argument("svg", type=Path)
    parser.add_argument("--output", type=Path, default=Path("dist/canh-001-2k.mp4"))
    parser.add_argument("--duration", type=float, default=14.0)
    parser.add_argument("--fps", type=int, default=60)
    parser.add_argument("--width", type=int, default=2560)
    parser.add_argument("--height", type=int, default=1440)
    parser.add_argument("--supersample", type=int, default=2, choices=(1, 2, 3, 4))
    args = parser.parse_args()
    result = render_scene(
        args.svg, args.output, args.duration, args.fps,
        args.width, args.height, args.supersample,
    )
    print(f"MP4 ready: {result}")


if __name__ == "__main__":
    main()
