#!/usr/bin/env python3
"""Render an uploaded self-contained HTML/SVG animation with VieNeu dialogue and audio."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import sys
import tempfile
import time
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from animstudio.audio import mix_audio, probe_duration
from animstudio.procedural_audio import generate_procedural_audio
from animstudio.tts.vieneu import VieNeuProvider
from playwright.sync_api import sync_playwright


def _voice_key(value: str) -> str:
    """Normalize display names so punctuation/diacritics do not break preset matching."""
    normalized = unicodedata.normalize("NFKD", value).casefold()
    return "".join(ch for ch in normalized if ch.isalnum())


def _resolve_voice(speaker: str, mapping: dict, voices: list[dict[str, str]]) -> str:
    character = mapping.get(speaker)
    if not isinstance(character, dict):
        raise RuntimeError(
            f"No voice mapping for dialogue speaker '{speaker}'. "
            "Add the exact character name to uploads/scenes/character_voices.json."
        )

    candidates = [str(character.get(key, "")).strip()
                 for key in ("voice_id", "voice_name") if character.get(key)]
    for candidate in candidates:
        key = _voice_key(candidate)
        for preset in voices:
            if key in {_voice_key(preset["id"]), _voice_key(preset["name"])}:
                return preset["id"]
    available = ", ".join(f'{v["name"]} ({v["id"]})' for v in voices)
    raise RuntimeError(
        f"Configured VieNeu voice for '{speaker}' was not found "
        f"({', '.join(candidates)}). Installed presets: {available}"
    )


def _atempo_filter(factor: float) -> str:
    """Build an FFmpeg atempo chain; each filter stays within its supported 0.5..2 range."""
    filters = []
    while factor > 2.0:
        filters.append("atempo=2.0")
        factor /= 2.0
    while factor < 0.5:
        filters.append("atempo=0.5")
        factor /= 0.5
    filters.append(f"atempo={factor:.6f}")
    return ",".join(filters)


def _prepare_dialogue(
    cues: list[dict],
    character_config: dict,
    cache_dir: Path,
    temp_dir: Path,
) -> list[dict]:
    if not cues:
        return []
    provider = VieNeuProvider()
    presets = provider.voices()
    if not presets:
        raise RuntimeError("VieNeu returned an empty preset voice catalogue.")
    characters = character_config.get("characters", {})
    tracks = []

    for index, cue in enumerate(cues, start=1):
        speaker = str(cue.get("speaker", "")).strip()
        text = str(cue.get("text", "")).strip()
        start = float(cue.get("start", 0))
        end = float(cue.get("end", 0))
        if not speaker or not text or not math.isfinite(start) or not math.isfinite(end) or start < 0 or end <= start:
            raise RuntimeError(f"Invalid dialogue cue #{index}: {cue!r}")
        voice = _resolve_voice(speaker, characters, presets)
        cache_key = hashlib.sha256(
            (voice + "\\0" + text).encode("utf-8")
        ).hexdigest()
        cached_wav = cache_dir / f"{cache_key}.wav"
        cache_dir.mkdir(parents=True, exist_ok=True)

        if not cached_wav.is_file() or cached_wav.stat().st_size == 0:
            print(f"VieNeu TTS {index}/{len(cues)}: {speaker} / {voice}", flush=True)
            provider.synthesize(text, voice, cached_wav)
        else:
            print(f"VieNeu TTS cache hit {index}/{len(cues)}: {speaker}", flush=True)

        speech_duration = probe_duration(cached_wav)
        slot = end - start
        speech_path = cached_wav
        if speech_duration > slot:
            factor = speech_duration / slot
            fitted = temp_dir / f"dialogue-{index:02d}-fit.wav"
            subprocess.run(
                ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                 "-i", str(cached_wav), "-filter:a", _atempo_filter(factor),
                 "-t", f"{slot:.6f}", "-ar", "48000", "-ac", "2", str(fitted)],
                check=True,
            )
            speech_path = fitted
        actual_duration = probe_duration(speech_path)
        tracks.append({
            "path": speech_path,
            "start": start,
            "volume": 1.0,
            "speaker": speaker,
            "audio_end": start + actual_duration,
            "audio_duration": actual_duration,
        })
    return tracks


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--preset", default="fast", choices=("ultrafast", "superfast", "veryfast", "faster", "fast", "medium"))
    parser.add_argument("--audio-config", type=Path, default=ROOT / "uploads/scenes/audio_profile.json")
    parser.add_argument("--voice-config", type=Path, default=ROOT / "uploads/scenes/character_voices.json")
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
    voice_config_path = args.voice_config.resolve()
    voice_config = json.loads(voice_config_path.read_text(encoding="utf-8")) if voice_config_path.is_file() else {"characters": {}}
    music_config = audio_config["background_music"]
    output.parent.mkdir(parents=True, exist_ok=True)
    timings = {}
    total_started = time.perf_counter()

    with tempfile.TemporaryDirectory(prefix="animstudio-html-") as temp_name:
        temp = Path(temp_name)

        # Read the scene's timeline and dialogue before generating audio.
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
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
            dialogue_cues = page.evaluate("() => window.__ANIMSTUDIO_DIALOGUE__ || []")
            if not isinstance(dialogue_cues, list):
                raise RuntimeError("window.__ANIMSTUDIO_DIALOGUE__ must be an array of dialogue cues.")
            for cue in dialogue_cues:
                if float(cue.get("end", 0)) > duration:
                    raise RuntimeError(f"Dialogue cue ends after scene duration: {cue!r}")
            browser.close()

        # Build audio before frame capture so FFmpeg can encode while Chromium produces frames.
        stage_started = time.perf_counter()
        music_path = temp / "shared-background-music.wav"
        sfx_path = temp / "scene-sfx.wav"
        mixed_audio_path = temp / "scene-audio-mix.wav"
        generate_procedural_audio(
            music_path,
            duration=duration,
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
        dialogue_tracks = _prepare_dialogue(
            dialogue_cues,
            voice_config,
            source.parent / ".animstudio" / "tts-cache",
            temp,
        )
        tracks = [
            {"path": music_path, "start": 0.0, "volume": float(music_config["volume"])},
            {"path": sfx_path, "start": 0.0, "volume": float(scene_audio.get("sfx_volume", 1.0))},
            *dialogue_tracks,
        ]
        mix_audio(tracks, duration, mixed_audio_path)
        dialogue_timing = [
            {
                "speaker": track["speaker"],
                "start": float(track["start"]),
                "end": min(duration, float(track["audio_end"])),
                "audioDuration": float(track["audio_duration"]),
            }
            for track in dialogue_tracks
        ]
        timings["audio"] = time.perf_counter() - stage_started

        frame_count = math.ceil(duration * args.fps)
        ffmpeg_command = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "image2pipe", "-vcodec", "png", "-framerate", str(args.fps), "-i", "pipe:0",
            "-i", str(mixed_audio_path),
            "-map", "0:v:0", "-map", "1:a:0",
            "-frames:v", str(frame_count), "-t", f"{duration:.6f}",
            "-c:v", "libx264", "-preset", args.preset, "-crf", "18",
            "-pix_fmt", "yuv420p", "-r", str(args.fps),
            "-af", f"afade=t=out:st={max(0.0, duration - 0.8):.6f}:d={min(0.8, duration):.6f}",
            "-c:a", "aac", "-b:a", "192k", "-shortest",
            str(output),
        ]
        encoder = subprocess.Popen(ffmpeg_command, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        stage_started = time.perf_counter()
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(args=[
                    "--disable-background-timer-throttling",
                    "--disable-renderer-backgrounding",
                    "--disable-backgrounding-occluded-windows",
                ])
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
                page.evaluate(
                    "(timings) => { window.__ANIMSTUDIO_AUDIO_TIMING__ = timings; }",
                    dialogue_timing,
                )
                print(
                    f"Streaming {frame_count} frames ({duration:.2f}s, 1920x1080, {args.fps} fps); "
                    f"dialogue cues: {len(dialogue_cues)}",
                    flush=True,
                )
                # Stream lossless PNG screenshots straight into FFmpeg: no hundreds of
                # temporary frame files and no second disk read before encoding.
                for index in range(frame_count):
                    timestamp = min(index / args.fps, duration)
                    page.evaluate("(t) => window.__animstudioRenderAt(t)", timestamp)
                    frame_png = page.screenshot(animations="disabled", type="png")
                    encoder.stdin.write(frame_png)
                browser.close()
            encoder.stdin.close()
            stderr = encoder.stderr.read().decode("utf-8", errors="replace")
            return_code = encoder.wait()
            if return_code:
                raise RuntimeError(stderr.strip() or f"FFmpeg exited with status {return_code}")
        except Exception:
            if encoder.poll() is None:
                encoder.kill()
            encoder.wait()
            raise
        timings["capture_and_encode"] = time.perf_counter() - stage_started

    timings["total"] = time.perf_counter() - total_started
    print(
        f"Rendered {source.name}: {duration:.3f}s at {args.fps} fps -> {output}",
        flush=True,
    )
    print("Render timings: " + json.dumps(timings, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
