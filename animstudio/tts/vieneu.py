"""VieNeu-TTS v3 Turbo local SDK adapter.

The hosted VieNeu Cloud API retired its v3 engine. This adapter uses the official
on-device Python SDK, which still runs v3 Turbo through ONNX on CPU.
"""

from pathlib import Path
from typing import Any


class VieNeuProvider:
    def __init__(self) -> None:
        try:
            from vieneu import Vieneu
        except ImportError as exc:
            raise RuntimeError(
                "VieNeu SDK is not installed. Install project dependencies with "
                "'python -m pip install -e .'"
            ) from exc
        self.engine = Vieneu(backend="onnx")

    def voices(self) -> list[dict[str, str]]:
        result = []
        for item in self.engine.list_preset_voices():
            if isinstance(item, (tuple, list)) and len(item) >= 2:
                result.append({"name": str(item[0]), "id": str(item[1])})
            else:
                result.append({"name": str(item), "id": str(item)})
        return result

    def synthesize(self, text: str, voice: str, output: Path) -> Path:
        output.parent.mkdir(parents=True, exist_ok=True)
        available = self.voices()
        accepted = {v["name"] for v in available} | {v["id"] for v in available}
        if voice not in accepted:
            names = ", ".join(v["name"] for v in available)
            raise ValueError(f"Unknown VieNeu v3 voice '{voice}'. Available voices: {names}")
        audio: Any = self.engine.infer(text, voice=voice)
        self.engine.save(audio, str(output))
        if not output.is_file() or output.stat().st_size == 0:
            raise RuntimeError(f"VieNeu did not create audio output: {output}")
        return output
