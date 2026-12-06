import pytest

from animstudio.lipsync import MouthCue, estimate_visemes, validate_cues


def test_estimate_visemes_returns_ordered_cues():
    cues = estimate_visemes("Xin chào các bạn!", 2.0)
    assert cues
    assert cues[0].start == 0
    assert cues[-1].end == pytest.approx(2.0)
    validate_cues(cues)


def test_overlapping_cues_fail():
    with pytest.raises(ValueError):
        validate_cues([MouthCue(0, 0.2, "A"), MouthCue(0.1, 0.3, "O")])


def test_unknown_mouth_shape_fails():
    with pytest.raises(ValueError):
        validate_cues([MouthCue(0, 0.2, "smile")])
