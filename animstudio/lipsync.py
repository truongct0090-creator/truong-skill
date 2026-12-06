from dataclasses import dataclass

MOUTH_SHAPES = frozenset({"rest", "closed", "A", "E", "I", "O", "U", "FV", "L", "M", "wide"})

@dataclass(frozen=True)
class MouthCue:
    start: float
    end: float
    shape: str

def validate_cues(cues: list[MouthCue]) -> None:
    end = 0.0
    for cue in cues:
        if cue.start < end or cue.end <= cue.start or cue.shape not in MOUTH_SHAPES:
            raise ValueError("Invalid, overlapping, or unsupported mouth cue")
        end = cue.end
