"""Generate one consistent speech sample for every installed VieNeu preset voice."""

import json
import re
from pathlib import Path

from animstudio.tts.vieneu import VieNeuProvider


DEFAULT_SAMPLE = (
    "Chào mọi người! Hôm nay chúng ta cùng xem chuyện gì đang xảy ra "
    "ở khu phố nhé."
)


def _slug(value: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9_-]+", "-", value.strip()).strip("-_").lower()
    return value or "voice"


def generate_voice_previews(output_dir: Path, sample_text: str = DEFAULT_SAMPLE) -> list[dict[str, str]]:
    output_dir.mkdir(parents=True, exist_ok=True)
    provider = VieNeuProvider()
    voices = provider.voices()
    if not voices:
        raise RuntimeError("VieNeu SDK returned no preset voices.")

    manifest: list[dict[str, str]] = []
    for index, voice in enumerate(voices, start=1):
        name = voice["name"]
        voice_id = voice["id"]
        filename = f"{index:02d}-{_slug(name)}-{_slug(voice_id)}.wav"
        output = output_dir / filename
        provider.synthesize(sample_text, voice["id"], output)
        manifest.append({
            "index": str(index),
            "name": name,
            "id": voice_id,
            "sample_text": sample_text,
            "wav_file": filename,
            "mp3_file": filename[:-4] + ".mp3",
        })
        print(f"Generated {index}/{len(voices)}: {name} ({voice_id})")

    (output_dir / "voices.json").write_text(
        json.dumps({"sample_text": sample_text, "voices": manifest}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return manifest
