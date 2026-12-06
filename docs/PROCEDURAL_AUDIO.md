# Procedural soundtrack and high-resolution SVG rendering

Audio is synthesized locally with Python's standard library. The soundtrack uses
original oscillators, envelopes and deterministic noise; it does not use downloaded
music, samples, external APIs or third-party audio packages.

## Render the SVG directly to 2K

Requirements: Python 3.11+, FFmpeg/ffprobe, Chromium and Playwright.

```bash
python -m pip install "playwright>=1.48"
python -m playwright install chromium
python -m animstudio.scene_renderer buidoiongcong-canh/phancanh1/canh-001.svg \
  --output dist/canh-001-2k.mp4 --duration 14 --fps 60 \
  --width 2560 --height 1440 --supersample 2
```

The renderer reads the original SVG and samples its CSS/SVG animation timeline at
60 frames per second. Chromium renders every frame at 2x device scale (5120x2880),
then FFmpeg downsamples once with Lanczos to 2560x1440. This is a genuine 2K
vector-source render, not an upscale of the earlier 1080p MP4. Output is H.264
High Profile, CRF 16, 60 fps, AAC stereo at 48 kHz.

Supported 16:9 output sizes include 1920x1080, 2560x1440 and 3840x2160. Use
`--supersample 1` for native rendering or 2-4 for higher-quality edge sampling.
Higher sizes and supersampling require more render time and temporary disk space.

## Reuse the procedural audio generator

```python
from pathlib import Path
from animstudio.procedural_audio import generate_procedural_audio

generate_procedural_audio(Path("dist/my-original-score.wav"), duration=30.0)
```

The first-pass soundtrack contains an ambient music bed, passing-car whooshes,
a rising camera-dive rush and a metallic manhole resonance. Adjust the chord
progression, note motif, SFX timings and levels in
`animstudio/procedural_audio.py` as the film's sound direction develops.

A push affecting scene SVGs or renderer/audio code automatically runs the
**Render SVG scene preview** workflow and uploads a 30-day MP4 artifact.
