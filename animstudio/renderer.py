"""Deterministic SVG scene capture, character lip-sync, audio mix and MP4 encoding."""

import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

from animstudio.audio import mix_audio, probe_duration
from animstudio.lipsync import estimate_visemes, parse_manual_cues
from animstudio.project import FilmProject, validate_project
from animstudio.tts.vieneu import VieNeuProvider


def _ffmpeg(command: list[str]) -> None:
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "FFmpeg failed")


def _cache_key(text: str, voice: str) -> str:
    payload = json.dumps({"text": text, "voice": voice, "engine": "v3-turbo"}, ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _scene_timeline(project: FilmProject, fps: int) -> tuple[dict[str, tuple[int, int]], int]:
    timeline: dict[str, tuple[int, int]] = {}
    cursor = 0
    for scene in project.scenes:
        count = max(1, round(scene.duration * fps))
        timeline[scene.id] = (cursor, count)
        cursor += count
    return timeline, cursor


def _dialogue_assets(project: FilmProject, fps: int, build_dir: Path, synthesize: bool):
    provider = None
    timeline, _ = _scene_timeline(project, fps)
    scenes = {scene.id: scene for scene in project.scenes}
    audio_tracks: list[dict] = []
    cues_by_scene: dict[str, list[dict]] = {}
    for line in project.dialogue:
        if line.audio:
            audio_path = line.audio
        else:
            profile = project.characters[line.speaker]
            voice_config = profile.get("voice") or {}
            voice_name = str(voice_config.get("name") or voice_config.get("id") or "")
            if not voice_name:
                raise ValueError(f"Character '{line.speaker}' has no voice.name configured")
            if not synthesize:
                raise ValueError(
                    f"Dialogue '{line.id}' needs TTS; remove --skip-tts or provide an audio file"
                )
            if provider is None:
                provider = VieNeuProvider()
            audio_path = build_dir / "tts-cache" / f"{_cache_key(line.text, voice_name)}.wav"
            if not audio_path.is_file():
                provider.synthesize(line.text, voice_name, audio_path)

        clip_duration = probe_duration(audio_path)
        scene = scenes[line.scene_id]
        if line.start + clip_duration > scene.duration + 0.05:
            raise ValueError(
                f"Dialogue '{line.id}' audio ({clip_duration:.2f}s) exceeds the remaining "
                f"time in scene '{line.scene_id}'"
            )
        scene_start_frames, _ = timeline[line.scene_id]
        global_start = scene_start_frames / fps + line.start
        audio_tracks.append({
            "path": audio_path, "start": global_start, "volume": line.gain, "loop": False,
        })
        cues = parse_manual_cues(line.lipsync, clip_duration) if line.lipsync else estimate_visemes(
            line.text, clip_duration
        )
        cues_by_scene.setdefault(line.scene_id, []).append({
            "speaker": line.speaker, "start": line.start, "cues": cues,
        })

    for track in project.audio_tracks:
        audio_tracks.append({
            "path": track["path"], "start": float(track.get("start", 0)),
            "volume": float(track.get("volume", 1)), "loop": bool(track.get("loop", False)),
        })
    return audio_tracks, cues_by_scene


def _mouth_state(scene_cues: list[dict], time_in_scene: float) -> dict[str, str]:
    active: dict[str, str] = {}
    for line in scene_cues:
        relative = time_in_scene - line["start"]
        if relative < 0:
            continue
        for cue in line["cues"]:
            if cue.start <= relative < cue.end:
                active[line["speaker"]] = cue.shape
                break
    return active


def render_project(
    project: FilmProject,
    output: Path,
    fps: int | None = None,
    *,
    synthesize: bool = True,
) -> Path:
    validate_project(project)
    if not shutil.which("ffmpeg"):
        raise RuntimeError("FFmpeg is required. Install FFmpeg and ensure it is on PATH.")
    fps = fps or project.fps
    if not 1 <= fps <= 60:
        raise ValueError("fps must be between 1 and 60")

    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    build_dir = project.root / ".animstudio"
    build_dir.mkdir(exist_ok=True)
    scene_timeline, total_frames = _scene_timeline(project, fps)
    total_duration = total_frames / fps

    with tempfile.TemporaryDirectory(prefix="animstudio-render-") as temp:
        temp_dir = Path(temp)
        frame_dir = temp_dir / "frames"
        frame_dir.mkdir()
        audio_file = temp_dir / "mix.wav"
        audio_tracks, cues_by_scene = _dialogue_assets(project, fps, build_dir, synthesize)
        mix_audio(audio_tracks, total_duration, audio_file)

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                headless=True, args=["--allow-file-access-from-files"]
            )
            page = browser.new_page(
                viewport={"width": project.width, "height": project.height},
                device_scale_factor=1,
            )
            for scene in project.scenes:
                svg_source = re.sub(
                    r"^\s*<\?xml[^>]*\?>", "",
                    scene.svg.read_text(encoding="utf-8"),
                    count=1,
                )
                base_href = scene.svg.parent.as_uri().rstrip("/") + "/"
                html = (
                    '<!doctype html><html><head><meta charset="utf-8">'
                    f'<base href="{base_href}">'
                    '<style>html,body{margin:0;width:100%;height:100%;overflow:hidden;background:#000}'
                    '#stage{width:1920px;height:1080px;display:flex;align-items:center;'
                    'justify-content:center}#stage>svg{width:1920px;height:1080px;'
                    'display:block;overflow:hidden}</style></head><body><div id="stage">'
                    + svg_source
                    + '</div><script>'
                    'window.__setFrame=(t,m)=>{const s=document.querySelector("svg");'
                    'if(s&&typeof s.setCurrentTime==="function"){try{s.setCurrentTime(t)}catch(e){}}'
                    'document.getAnimations().forEach(a=>{try{a.pause();a.currentTime=t*1000}catch(e){}});'
                    'document.querySelectorAll("[data-character][data-mouth]").forEach(el=>{'
                    'const c=el.getAttribute("data-character");const shape=m[c]||"rest";'
                    'el.style.display=el.getAttribute("data-mouth")===shape?"":"none";});};'
                    '</script></body></html>'
                )
                page.set_content(html, wait_until="load")
                page.evaluate("() => document.fonts.ready")
                scene_start, frame_count = scene_timeline[scene.id]
                scene_cues = cues_by_scene.get(scene.id, [])
                for frame in range(frame_count):
                    local_time = frame / fps
                    mouth = _mouth_state(scene_cues, local_time)
                    page.evaluate("({t,m})=>window.__setFrame(t,m)", {"t": local_time, "m": mouth})
                    page.screenshot(path=str(frame_dir / f"frame_{scene_start + frame:08d}.png"))
            browser.close()

        _ffmpeg([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-framerate", str(fps), "-start_number", "0",
            "-i", str(frame_dir / "frame_%08d.png"), "-i", str(audio_file),
            "-map", "0:v:0", "-map", "1:a:0", "-t", f"{total_duration:.6f}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
            "-r", str(fps), "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart", str(output),
        ])
    return output
