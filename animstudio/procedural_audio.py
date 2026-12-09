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


def generate_procedural_audio(
    output: Path,
    duration: float = 14.0,
    sample_rate: int = 48000,
    scene_id: str = "generic",
    *,
    include_music: bool = True,
    include_sfx: bool = True,
    seed: int = 20261206,
) -> Path:
    """Create deterministic stereo music and/or scene-specific procedural Foley."""
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    music_rng = random.Random(seed)
    stable_scene_seed = sum(scene_id.encode("utf-8"))
    sfx_rng = random.Random(seed + stable_scene_seed)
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
        if include_music:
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
            noise_state = 0.965 * noise_state + 0.035 * (music_rng.random() * 2 - 1)
            ambience = noise_state * 0.012
    
            left = pad + pluck + pulse + ambience
            right = pad * 0.94 + pluck * 0.78 + pulse + ambience
        else:
            left = right = 0.0

        # Scene-specific Foley/SFX.
        if include_sfx:
            if scene_id == "canh-001":
                # Street traffic passes in alternating lanes.
                for start, pan, length in ((0.8, -0.45, 2.6), (3.1, 0.4, 2.8),
                                           (6.2, -0.2, 2.4), (9.2, 0.35, 2.5)):
                    u = (t - start) / length
                    if 0.0 <= u <= 1.0:
                        swell = math.sin(math.pi * u) ** 1.7
                        engine = _tone(t, 68 + 22 * math.sin(math.pi * u), u * 2) * 0.06
                        hiss = (sfx_rng.random() * 2 - 1) * 0.045
                        whoosh = swell * (engine + hiss)
                        left += whoosh * (1 - max(0.0, pan))
                        right += whoosh * (1 + min(0.0, pan))

                # Camera dives toward the open manhole: air suction, iron lid scrape and impact.
                u = (t - 10.2) / 3.2
                if 0 <= u <= 1:
                    swell = u ** 1.7
                    rush = (sfx_rng.random() * 2 - 1) * 0.11 * swell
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

                # Scene 1 continues below the sewer: smoking, cigarette flick,
                # fly wings, poop throw/impact and the final quick chase (16s-55s).
                # Keep these cues aligned with canh-001.html's authored action times.

                # Low sewer-room tone with occasional distant water movement.
                sewer_hum = 0.0045 * _tone(t, 42.0) + 0.0025 * _tone(t, 58.0, 0.4)
                left += sewer_hum
                right += sewer_hum * 0.94

                # Rat takes repeated drags from the cigarette and exhales softly.
                inhale_index = int((t - 17.2) / 3.5)
                inhale_at = 17.2 + inhale_index * 3.5
                if 0 <= inhale_index <= 5:
                    inhale_t = t - inhale_at
                    if 0 <= inhale_t <= 0.42:
                        env = math.sin(math.pi * inhale_t / 0.42) ** 1.4
                        draw = (sfx_rng.random() * 2 - 1) * 0.026 * env
                        ember = 0.018 * _tone(t, 1450 + 180 * math.sin(inhale_t * 8)) * env
                        left += draw + ember
                        right += draw * 0.82 + ember * 0.75
                    exhale_t = t - (inhale_at + 0.48)
                    if 0 <= exhale_t <= 0.72:
                        env = math.sin(math.pi * exhale_t / 0.72) ** 1.5
                        breath = (sfx_rng.random() * 2 - 1) * 0.018 * env
                        breath += 0.012 * _tone(t, 175 - 42 * exhale_t) * env
                        left += breath * 0.92
                        right += breath

                # Fly's wings flutter lightly as it approaches and speaks.
                fly_buzz_t = t - 33.8
                if 0 <= fly_buzz_t <= 4.0:
                    buzz_env = min(1.0, fly_buzz_t / 0.35, (4.0 - fly_buzz_t) / 0.45)
                    buzz_pulse = 0.5 + 0.5 * math.sin(2 * math.pi * 31 * t)
                    buzz = 0.032 * buzz_env * buzz_pulse * (
                        _tone(t, 690) + 0.38 * _tone(t, 1040)
                    )
                    left += buzz * 0.82
                    right += buzz

                # Cigarette flick at 38.2s, then a light bounce on the concrete.
                flick_t = t - 38.2
                if 0 <= flick_t <= 0.22:
                    swish_env = math.exp(-18 * flick_t)
                    swish = (sfx_rng.random() * 2 - 1) * 0.052 * swish_env
                    swish += 0.025 * _tone(flick_t, 260 - 120 * flick_t) * swish_env
                    left += swish
                    right += swish * 0.9
                cig_land_t = t - 38.88
                if 0 <= cig_land_t <= 0.38:
                    tap = 0.075 * math.exp(-20 * cig_land_t) * _tone(cig_land_t, 310)
                    grit = (sfx_rng.random() * 2 - 1) * 0.025 * math.exp(-14 * cig_land_t)
                    left += tap + grit * 0.85
                    right += tap * 0.9 + grit

                # Ruồi throws the projectile at 44.2s: short air-swish followed
                # by a deliberately wet splat and a soft body impact at 45.0s.
                throw_t = t - 44.2
                if 0 <= throw_t <= 0.8:
                    u = throw_t / 0.8
                    throw_env = math.sin(math.pi * u) ** 1.2
                    air = (sfx_rng.random() * 2 - 1) * 0.065 * throw_env
                    air += 0.028 * _tone(t, 190 + 250 * u) * throw_env
                    left += air * 0.92
                    right += air
                splat_t = t - 45.0
                if 0 <= splat_t <= 0.62:
                    splat_env = math.exp(-7.5 * splat_t)
                    wet = (sfx_rng.random() * 2 - 1) * 0.15 * splat_env
                    wet += 0.045 * _tone(splat_t, 125 - 70 * splat_t) * splat_env
                    left += wet
                    right += wet * 0.94
                body_hit_t = t - 45.025
                if 0 <= body_hit_t <= 0.28:
                    body_hit = 0.12 * math.exp(-19 * body_hit_t) * _tone(body_hit_t, 54)
                    left += body_hit
                    right += body_hit * 0.92

                # Quick scrambling steps as the final chase begins at 47.2s.
                step_index = int(round((t - 47.2) / 0.22))
                step_at = 47.2 + step_index * 0.22
                step_t = t - step_at
                if 0 <= step_index <= 23 and 0 <= step_t <= 0.13:
                    step_env = math.exp(-24 * step_t)
                    foot = 0.062 * step_env * _tone(step_t, 78 + (step_index % 2) * 13)
                    grit = (sfx_rng.random() * 2 - 1) * 0.026 * step_env
                    if step_index % 2:
                        left += foot * 0.72 + grit * 0.7
                        right += foot + grit
                    else:
                        left += foot + grit
                        right += foot * 0.72 + grit * 0.7

                # A final pair of heavier scuffs as the runner slows into the fade.
                for step_at in (52.15, 52.62):
                    step_t = t - step_at
                    if 0 <= step_t <= 0.2:
                        step_env = math.exp(-15 * step_t)
                        scuff = (sfx_rng.random() * 2 - 1) * 0.04 * step_env
                        thud = 0.055 * step_env * _tone(step_t, 62)
                        left += thud + scuff
                        right += thud + scuff * 0.9

            elif scene_id == "canh-002":
                # Empty sewer: close water movement, slow bubbles and isolated ceiling drips.
                water = (sfx_rng.random() * 2 - 1) * 0.014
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
                        rush = envelope * ((sfx_rng.random() * 2 - 1) * 0.035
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
                    crackle = (sfx_rng.random() * 2 - 1) * 0.018 * math.exp(-3 * ember_t)
                    left += crackle
                    right += crackle * 0.7

                # Gián lounging on cardboard: dry shell/antenna rustle with a soft board creak.
                roach_t = t - 7.75
                if 0 <= roach_t <= 1.25:
                    rustle_env = math.sin(math.pi * roach_t / 1.25)
                    rustle = (sfx_rng.random() * 2 - 1) * 0.028 * rustle_env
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
                        crunch = (sfx_rng.random() * 2 - 1) * 0.075 * bite_env
                        crunch += 0.025 * math.sin(2 * math.pi * 230 * bite_t) * bite_env
                        left += crunch * 0.9
                        right += crunch

            elif scene_id == "canh-004":
                # Scene 4 Foley follows visible actions; the shared music bed above
                # is intentionally identical to scenes 1-3.
                # Cigarette ember/finger movement and lazy fly-wing flutter.
                for at, length in ((0.65, 0.75), (18.5, 0.55)):
                    u = (t - at) / length
                    if 0 <= u <= 1:
                        env = math.sin(math.pi * u)
                        crackle = (sfx_rng.random() * 2 - 1) * 0.022 * env
                        flutter = 0.018 * env * _tone(t, 150 + 35 * math.sin(2 * math.pi * 3 * t))
                        left += crackle + flutter * 0.85
                        right += crackle * 0.75 + flutter
                # Mosquito wing buzz while perched on the swaying wire.
                u = (t - 10.6) / 4.7
                if 0 <= u <= 1:
                    pulse = 0.5 + 0.5 * math.sin(2 * math.pi * 34 * t)
                    buzz = 0.028 * pulse * (_tone(t, 760) + 0.42 * _tone(t, 1120))
                    left += buzz * 0.82
                    right += buzz
                    wire = 0.014 * math.sin(2 * math.pi * (180 - 50 * u) * (t - 10.6)) * math.exp(-1.8 * u)
                    left += wire
                    right += wire * 0.8
                # Mouse keeps chewing the stale bread under the first exchange.
                for bite_at in (15.9, 16.35, 17.0, 22.7, 23.15, 24.0, 25.1):
                    bite_t = t - bite_at
                    if 0 <= bite_t <= 0.18:
                        env = math.exp(-20 * bite_t)
                        crunch = (sfx_rng.random() * 2 - 1) * 0.065 * env
                        crunch += 0.022 * _tone(bite_t, 235) * env
                        left += crunch * 0.9
                        right += crunch
                # Roach shifts on the cardboard before sitting upright.
                for at, length in ((33.9, 0.7), (44.0, 0.4)):
                    u = (t - at) / length
                    if 0 <= u <= 1:
                        env = math.sin(math.pi * u)
                        rustle = (sfx_rng.random() * 2 - 1) * 0.035 * env
                        creak = 0.025 * _tone(t, 95 + 25 * u) * env
                        left += rustle * 0.75 + creak
                        right += rustle + creak
                # Group laughter, then the roach's quick angry walk-off.
                laugh = t - 39.7
                if 0 <= laugh <= 4.3:
                    pulse = max(0.0, math.sin(2 * math.pi * 3.2 * laugh)) ** 3
                    chuckle = (sfx_rng.random() * 2 - 1) * 0.018 * pulse
                    left += chuckle * 0.9
                    right += chuckle
                for step_at in (44.35, 45.15, 46.0, 46.85, 47.55):
                    step_t = t - step_at
                    if 0 <= step_t <= 0.22:
                        thud = 0.075 * math.exp(-17 * step_t) * _tone(step_t, 58)
                        scuff = (sfx_rng.random() * 2 - 1) * 0.028 * math.exp(-12 * step_t)
                        left += thud + scuff * 0.8
                        right += thud + scuff

            elif scene_id == "generic":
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
