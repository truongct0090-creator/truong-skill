"""Procedural soundtrack and sound-effects generator (Python standard library only).

All sounds are synthesized from oscillators, envelopes and deterministic noise.
No external samples, cloud APIs or third-party audio packages are used.
"""
from __future__ import annotations

import math
import random
import struct
import wave
from pathlib import Path


def _envelope(t: float, duration: float, attack: float = 0.15, release: float = 0.4) -> float:
    if t < 0 or t > duration:
        return 0.0
    return min(1.0, t / max(attack, 1e-4), (duration - t) / max(release, 1e-4))


def _tone(t: float, freq: float, phase: float = 0.0) -> float:
    return math.sin(2 * math.pi * freq * t + phase)


def generate_procedural_audio(output: Path, duration: float = 14.0, sample_rate: int = 48000) -> Path:
    """Create a stereo WAV with original ambient music and timed street/manhole SFX."""
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    rng = random.Random(20261206)
    frames = int(duration * sample_rate)
    # Darkly playful urban underscore: D-minor-ish low pad, sparse plucks, soft pulse.
    chords = [
        (0.0, (73.42, 110.0, 146.83)),
        (3.5, (65.41, 98.0, 130.81)),
        (7.0, (87.31, 130.81, 174.61)),
        (10.5, (73.42, 110.0, 146.83)),
    ]
    chord_len = 3.5
    noise_state = 0.0
    samples = bytearray()
    for i in range(frames):
        t = i / sample_rate
        chord_index = min(3, int(t / chord_len))
        local = t - chords[chord_index][0]
        freqs = chords[chord_index][1]
        fade_in = min(1.0, local / 0.65)
        fade_out = min(1.0, (duration - t) / 0.8)
        pad = sum(_tone(t, f, j * 0.12) for j, f in enumerate(freqs)) / 3
        pad *= 0.105 * fade_in * fade_out * (0.88 + 0.12 * math.sin(2 * math.pi * 0.16 * t))

        # Quiet, offbeat plucked notes create a slightly comic suspense motif.
        beat = t % 1.0
        note_idx = int(t * 2.0) % 8
        melody = (293.66, 349.23, 440.0, 392.0, 261.63, 329.63, 392.0, 349.23)[note_idx]
        pluck_env = math.exp(-beat * 7.5) if beat < 0.8 else 0.0
        pluck = 0.055 * pluck_env * (_tone(t, melody) + 0.22 * _tone(t, melody * 2.01))

        # Gentle low traffic-like rhythmic throb.
        pulse = 0.018 * max(0.0, math.sin(2 * math.pi * 1.0 * t)) ** 5 * _tone(t, 55.0)

        # Deterministic filtered noise bed.
        noise_state = 0.965 * noise_state + 0.035 * (rng.random() * 2 - 1)
        ambience = noise_state * 0.012

        left = pad + pluck + pulse + ambience
        right = pad * 0.94 + pluck * 0.78 + pulse + ambience

        # Four passing cars: soft broadband whooshes with a low engine sweep.
        for start, pan, length in ((0.8, -0.45, 2.6), (3.1, 0.4, 2.8),
                                   (6.2, -0.2, 2.4), (9.2, 0.35, 2.5)):
            u = (t - start) / length
            if 0.0 <= u <= 1.0:
                swell = math.sin(math.pi * u) ** 1.7
                engine = _tone(t, 68 + 22 * math.sin(math.pi * u), u * 2) * 0.06
                hiss = (rng.random() * 2 - 1) * 0.045
                whoosh = swell * (engine + hiss)
                left += whoosh * (1 - max(0.0, pan))
                right += whoosh * (1 + min(0.0, pan))

        # Camera dive: rising air rush from 10.2s to 13.4s.
        u = (t - 10.2) / 3.2
        if 0 <= u <= 1:
            swell = u ** 1.7
            rush = (rng.random() * 2 - 1) * 0.11 * swell
            rush += _tone(t, 90 + 300 * u, 0) * 0.035 * swell
            left += rush * 0.92
            right += rush

        # Metallic manhole resonance at the final beat.
        hit_t = t - 12.85
        if 0 <= hit_t <= 1.0:
            decay = math.exp(-4.6 * hit_t)
            clang = (0.17 * _tone(hit_t, 510) +
                     0.11 * _tone(hit_t, 760, 0.3) +
                     0.06 * _tone(hit_t, 1180, 0.8)) * decay
            left += clang
            right += clang * 0.9

        # Soft sub impact when the camera reaches the manhole.
        impact_t = t - 13.05
        if 0 <= impact_t <= 0.5:
            left += 0.16 * math.exp(-15 * impact_t) * _tone(impact_t, 48)
            right += 0.16 * math.exp(-15 * impact_t) * _tone(impact_t, 48)

        # Smooth fade at head and tail, keep peaks below clipping.
        edge = min(1.0, t / 0.12, max(0.0, (duration - t) / 0.45))
        left = max(-0.92, min(0.92, left * edge))
        right = max(-0.92, min(0.92, right * edge))
        samples.extend(struct.pack("<hh", int(left * 32767), int(right * 32767)))

    with wave.open(str(output), "wb") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(samples)
    return output
