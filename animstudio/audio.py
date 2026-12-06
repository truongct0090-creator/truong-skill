"""FFmpeg-backed audio probing and timeline mixing."""

import shutil
import subprocess
from pathlib import Path


def _run(command: list[str]) -> None:
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "FFmpeg command failed")


def probe_duration(path: Path) -> float:
    if not shutil.which("ffprobe"):
        raise RuntimeError("ffprobe is required (install FFmpeg)")
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True,
    )
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or f"Cannot read audio duration: {path}")
    return float(result.stdout.strip())


def mix_audio(tracks: list[dict], duration: float, output: Path) -> Path:
    """Mix audio tracks using start offsets, gain, optional looping, and a fixed duration."""
    output.parent.mkdir(parents=True, exist_ok=True)
    if not tracks:
        _run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
            "-t", f"{duration:.6f}", "-c:a", "pcm_s16le", str(output),
        ])
        return output

    command = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
    for track in tracks:
        if track.get("loop"):
            command.extend(["-stream_loop", "-1"])
        command.extend(["-i", str(track["path"])])

    filters = []
    labels = []
    for index, track in enumerate(tracks):
        delay = max(0, round(float(track.get("start", 0)) * 1000))
        volume = max(0.0, float(track.get("volume", 1.0)))
        label = f"a{index}"
        filters.append(
            f"[{index}:a]aresample=48000,adelay={delay}|{delay},"
            f"volume={volume:.5f},aformat=sample_fmts=fltp:channel_layouts=stereo[{label}]"
        )
        labels.append(f"[{label}]")
    filters.append(
        "".join(labels) + f"amix=inputs={len(tracks)}:duration=longest:dropout_transition=0,"
        f"apad,atrim=duration={duration:.6f}[mixed]"
    )
    command.extend([
        "-filter_complex", ";".join(filters), "-map", "[mixed]", "-t", f"{duration:.6f}",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(output),
    ])
    _run(command)
    return output
