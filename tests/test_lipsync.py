import pytest
from animstudio.lipsync import MouthCue, validate_cues

def test_valid_cues():
    validate_cues([MouthCue(0, 0.1, "closed"), MouthCue(0.1, 0.2, "A")])

def test_overlapping_cues_fail():
    with pytest.raises(ValueError):
        validate_cues([MouthCue(0, 0.2, "A"), MouthCue(0.1, 0.3, "O")])
