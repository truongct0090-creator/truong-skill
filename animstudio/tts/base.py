"""Provider-neutral TTS request model."""

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class VoiceRequest:
    text: str
    voice_id: str
    language: str = "vi-VN"
    output_format: str = "wav"


class TTSProvider(Protocol):
    def synthesize(self, request: VoiceRequest, output: Path) -> Path:
        """Synthesize speech and return the resulting audio path."""
