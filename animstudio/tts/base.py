from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class VoiceRequest:
    text: str
    voice_id: str
    language: str = "vi-VN"
    output_format: str = "wav"

class TTSProvider(ABC):
    @abstractmethod
    def synthesize(self, request: VoiceRequest, output: Path) -> Path:
        """Synthesize speech to a local audio file."""
