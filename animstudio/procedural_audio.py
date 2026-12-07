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


def generate_procedural_audio(output: Path, duration: float = 14.0, sample_rate: int = 48000, scene_id: str = "canh-001") -> Path:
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

        # Scene-specific Foley/SFX. The ambient music bed above stays consistent,
        # while foreground effects are tied to visible actions in each scene.
        if scene_id == "canh-001":
            # Street traffic passes in alternating lanes.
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

            # Camera dives toward the open manhole: air suction, iron lid scrape and impact.
            u = (t - 10.2) / 3.2
            if 0 <= u <= 1:
                swell = u ** 1.7
                rush = (rng.random() * 2 - 1) * 0.11 * swell
                rush += _tone(t, 90 + 300 * u) * 0.035 * swell
                left += rush * 0.92
                right += rush
            hit_t = t - 12.85
            if 0 <= hit_t <= 1.0:
                decay = math.exp(-4.6 * hit_t)
                clang = (0.17 * _tone(hit_t, 510) + 0.11 * _tone(hit_t, 760, 0.3)
                         + 0.06 * _tone(hit_t, 1180, 0.8)) * decay
                left += clang
                right += clang * 0.9
            impact_t = t - 13.05
            if 0 <= impact_t <= 0.5:
                thud = 0.16 * math.exp(-15 * impact_t) * _tone(impact_t, 48)
                left += thud
                right += thud

        elif scene_id == "canh-002":
            # Empty sewer: close water movement, slow bubbles and isolated ceiling drips.
            water = (rng.random() * 2 - 1) * 0.014
            water += 0.010 * _tone(t, 37 + 4 * math.sin(t * 0.7))
            left += water * 0.9
            right += water
            for drop_at, pan in ((0.65, -0.5), (2.35, 0.35), (4.6, -0.2),
                                 (6.35, 0.55), (8.0, -0.4)):
                dt = t - drop_at
                if 0 <= dt <= 0.32:
                    drip = (0.075 * math.sin(2 * math.pi * (620 - 360 * dt) * dt)
                            * math.exp(-13 * dt))
                    left += drip * (1 - max(0.0, pan))
                    right += drip * (1 + min(0.0, pan))
            # Camera sweeps across the tunnel with short, soft air movements.
            for sweep_at, sweep_len, pan in ((1.45, 0.8, -0.3), (4.0, 0.9, 0.3),
                                              (6.65, 1.0, -0.2)):
                u = (t - sweep_at) / sweep_len
                if 0 <= u <= 1:
                    envelope = math.sin(math.pi * u) ** 2
                    rush = envelope * ((rng.random() * 2 - 1) * 0.035
                                       + _tone(t, 115 + 80 * u) * 0.018)
                    left += rush * (1 - max(0.0, pan))
                    right += rush * (1 + min(0.0, pan))
            # A low drain gurgle swells as the camera settles.
            g = t - 7.2
            if 0 <= g <= 1.4:
                bubble = math.sin(2 * math.pi * (42 + 18 * g) * g)
                left += 0.055 * bubble * math.exp(-1.4 * g)
                right += 0.05 * bubble * math.exp(-1.4 * g)

        elif scene_id == "canh-003":
            # Muỗi on the sagging wire: thin, high wing buzz and a faint wire creak.
            for buzz_at, buzz_len, pan in ((1.75, 1.35, -0.35), (2.75, 0.45, -0.35)):
                u = (t - buzz_at) / buzz_len
                if 0 <= u <= 1:
                    pulse = 0.5 + 0.5 * math.sin(2 * math.pi * 34 * t)
                    buzz = 0.026 * pulse * (_tone(t, 760) + 0.45 * _tone(t, 1120))
                    left += buzz * (1 - max(0.0, pan))
                    right += buzz * (1 + min(0.0, pan))
            wire_t = t - 2.25
            if 0 <= wire_t <= 0.9:
                creak = 0.022 * math.sin(2 * math.pi * (185 - 55 * wire_t) * wire_t)
                creak *= math.exp(-2.5 * wire_t)
                left += creak
                right += creak * 0.8

            # Ruồi on the crushed beer can: lazy wing flutter and tiny cigarette ember crackle.
            fly_t = t - 4.55
            if 0 <= fly_t <= 1.5:
                flutter = (0.5 + 0.5 * math.sin(2 * math.pi * 27 * t))
                flutter *= math.sin(math.pi * fly_t / 1.5)
                wing = 0.022 * flutter * (_tone(t, 145) + 0.4 * _tone(t, 210))
                left += wing * 0.85
                right += wing
            ember_t = t - 5.6
            if 0 <= ember_t <= 0.75:
                crackle = (rng.random() * 2 - 1) * 0.018 * math.exp(-3 * ember_t)
                left += crackle
                right += crackle * 0.7

            # Gián lounging on cardboard: dry shell/antenna rustle with a soft board creak.
            roach_t = t - 7.75
            if 0 <= roach_t <= 1.25:
                rustle_env = math.sin(math.pi * roach_t / 1.25)
                rustle = (rng.random() * 2 - 1) * 0.028 * rustle_env
                left += rustle * 0.7
                right += rustle
                creak = 0.014 * math.sin(2 * math.pi * (92 + 12 * roach_t) * roach_t)
                creak *= math.exp(-1.6 * roach_t)
                left += creak
                right += creak

            # Chuột chewing stale bread: close, irregular crunchy bites and tiny jaw clicks.
            for bite_at in (10.85, 11.18, 11.52, 11.86, 12.2, 12.55, 12.9, 13.25):
                bite_t = t - bite_at
                if 0 <= bite_t <= 0.16:
                    bite_env = math.exp(-22 * bite_t)
                    crunch = (rng.random() * 2 - 1) * 0.075 * bite_env
                    crunch += 0.025 * math.sin(2 * math.pi * 230 * bite_t) * bite_env
                    left += crunch * 0.9
                    right += crunch

        elif scene_id == "canh-004":
            # Scene 4 dialogue scene: keep only the shared quiet underscore.
            # Do not add invented Foley; character dialogue is handled separately.
            pass

        else:
            raise ValueError(f"Unsupported scene audio profile: {scene_id}")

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
