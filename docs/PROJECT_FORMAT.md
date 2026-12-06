# Film project format

Create one directory per film under `projects/<film-id>/`.

```text
projects/<film-id>/
├── film.yaml
├── characters/
│   ├── character-id.yaml
│   └── ...
├── scenes/
│   ├── scene-001.svg
│   └── ...
├── dialogue/
│   └── dialogue.yaml
├── audio/
│   ├── music/
│   ├── ambience/
│   └── sfx/
└── references/
```

## film.yaml

```yaml
title: My animated film
id: my-film
language: vi-VN
video:
  width: 1920
  height: 1080
  fps: 24
dialogue_file: dialogue/dialogue.yaml
audio:
  tracks:
    - file: audio/music/theme.wav
      start: 0
      volume: 0.18
      loop: true
scenes:
  - id: scene-001
    svg: scenes/scene-001.svg
    duration: 12.5
  - id: scene-002
    svg: scenes/scene-002.svg
    duration: 8
```

## Character profile

```yaml
id: an
name: An
description: Character notes
voice:
  provider: vieneu-v3
  name: Mai Anh
  region: south
```

Voice names are validated against the actual installed VieNeu preset voice catalogue when synthesis runs. Run `python -m animstudio voices` to inspect the available names. Current SDK catalogue spans Northern, Central, and Southern accents; select the desired voice together for each character.

## Dialogue

```yaml
lines:
  - id: an-001
    scene_id: scene-001
    speaker: an
    text: Xin chào mọi người!
    start: 1.2
    gain: 1.0
    # Optional audio: audio/dialogue/an-001.wav
    # Optional manual override, times relative to the generated line:
    # lipsync:
    #   - {start: 0.00, end: 0.16, shape: closed}
    #   - {start: 0.16, end: 0.42, shape: I}
```

Every speaker ID must match a character profile filename/ID. If audio is omitted, VieNeu v3 synthesizes the text using the speaker's configured voice and caches the WAV. If audio is supplied, that clip is used instead of TTS.

## SVG animation and lip sync

Use a 1920×1080 viewBox. The renderer supports SVG SMIL and Web Animations/CSS animations that Chromium can advance. Put each character's mouth poses in aligned groups with `data-character="character-id"` and `data-mouth="A"` attributes. Supported poses: rest, closed, A, E, I, O, U, FV, L, M, wide. The renderer automatically switches the active pose during that character's dialogue.

Viseme timing is estimated from Vietnamese syllables and the generated clip duration. You can refine important dialogue manually using the `lipsync` array. This is not a forced-alignment phoneme recognizer, so final timing should be reviewed for close-ups.

## Audio tracks

Each `audio.tracks` entry in film.yaml accepts `file`, `start` (film seconds), `volume` (linear gain), and `loop` (boolean). Dialogue gain is configured per line. Audio is mixed to 48 kHz stereo and trimmed to the film duration.
