"""Vietnamese text-to-viseme timing and SVG mouth-rig helpers.

Timing is estimated from Vietnamese syllable structure and the generated clip duration.
Hand-authored cue arrays in dialogue.yaml override this estimate.
"""

from dataclasses import dataclass
import re
import unicodedata
from typing import Any

MOUTH_SHAPES = frozenset({"rest", "closed", "A", "E", "I", "O", "U", "FV", "L", "M", "wide"})
_VOWELS = re.compile(r"[aeiouy]+", re.IGNORECASE)


@dataclass(frozen=True)
class MouthCue:
    start: float
    end: float
    shape: str


def _ascii(text: str) -> str:
    normalized = unicodedata.normalize("NFD", text.lower())
    return "".join(ch for ch in normalized if unicodedata.category(ch) != "Mn")


def _shape_for_syllable(syllable: str) -> str:
    raw = _ascii(syllable)
    if not raw:
        return "closed"
    if raw.startswith(("m", "b", "p")) or raw.endswith(("m", "p", "b")):
        return "M"
    if raw.startswith(("f", "v")) or raw.endswith(("f", "v")):
        return "FV"
    if raw.startswith("l") or raw.endswith("l"):
        return "L"
    match = _VOWELS.search(raw)
    if not match:
        return "closed"
    first = match.group(0)[0]
    return {"a": "A", "e": "E", "i": "I", "o": "O", "u": "U", "y": "I"}.get(first, "wide")


def validate_cues(cues: list[MouthCue]) -> None:
    previous_end = 0.0
    for cue in cues:
        if cue.start < 0 or cue.end <= cue.start or cue.start < previous_end:
            raise ValueError("Lip-sync cues must be ordered, positive, and non-overlapping")
        if cue.shape not in MOUTH_SHAPES:
            raise ValueError(f"Unsupported mouth shape: {cue.shape}")
        previous_end = cue.end


def estimate_visemes(text: str, duration: float) -> list[MouthCue]:
    """Create editable approximate viseme cues over a synthesized speech clip."""
    if duration <= 0:
        return []
    words = re.findall(r"[^\s]+", text.strip())
    if not words:
        return []
    weights = [max(1, len(re.sub(r"[^\wÀ-ỹ]", "", word))) for word in words]
    pause_units = sum(0.7 for word in words if re.search(r"[,;:.!?…]$", word))
    total = sum(weights) + pause_units
    cursor = 0.0
    cues: list[MouthCue] = []
    for index, word in enumerate(words):
        span = duration * weights[index] / total
        cues.append(MouthCue(cursor, min(duration, cursor + span), _shape_for_syllable(word)))
        cursor += span
        if re.search(r"[,;:.!?…]$", word) and cursor < duration:
            pause = duration * 0.7 / total
            cues.append(MouthCue(cursor, min(duration, cursor + pause), "rest"))
            cursor += pause
    if cues and cues[-1].end < duration:
        cues.append(MouthCue(cues[-1].end, duration, "rest"))
    return cues


def parse_manual_cues(values: tuple[dict[str, Any], ...], duration: float) -> list[MouthCue]:
    cues = [MouthCue(float(v["start"]), float(v["end"]), str(v["shape"])) for v in values]
    validate_cues(cues)
    if cues and cues[-1].end > duration + 0.05:
        raise ValueError("Manual lip-sync cue extends beyond its audio clip")
    return cues
