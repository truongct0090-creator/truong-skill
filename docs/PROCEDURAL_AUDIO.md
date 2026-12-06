# Procedural soundtrack and scene preview

This feature synthesizes original audio locally with Python's standard library. It does
not use downloaded music, sound libraries, external APIs or copyrighted samples.

## Render a standalone SVG scene

Requirements: Python 3.11+, FFmpeg/ffprobe, Chromium and Playwright.

```bash
python -m pip install "playwright>=1.48"
python -m playwright install chromium
python -m animstudio.scene_renderer buidoiongcong-canh/phancanh1/canh-001.svg \
  --output dist/canh-001-preview.mp4 --duration 14 --fps 24
```

The soundtrack generator creates a stereo 48 kHz WAV containing a darkly playful
ambient music bed, passing-car whooshes, a rising camera-dive rush and a metallic
manhole resonance. The renderer combines it with the animated SVG and encodes
H.264/AAC at 1920x1080, 24 fps.

## Reuse the generator

```python
from pathlib import Path
from animstudio.procedural_audio import generate_procedural_audio

generate_procedural_audio(Path("dist/my-original-score.wav"), duration=30.0)
```

The current sound design is deliberately a first-pass preview mix. Adjust the
synthesizer's chord progression, note motif, SFX timings and levels in
`animstudio/procedural_audio.py` as the film's sound direction develops.

A push affecting the scene SVG or these renderer/audio files automatically runs
the **Render SVG scene preview** workflow. The MP4 is uploaded as a 30-day artifact.
