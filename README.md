# Truong Skill — Animation Studio

A scene-based 2D animation production engine for animated SVG scenes, Vietnamese character voices, lip-sync, sound design, and Full HD MP4 export.

## Output

- MP4, H.264 video + AAC stereo audio
- 1920×1080, 16:9, 24 fps by default
- SVG SMIL and CSS/Web Animations rendered frame-by-frame in Chromium
- VieNeu-TTS v3 Turbo local SDK, CPU/ONNX backend
- Per-character voice assignment, dialogue timing, viseme mouth switching
- Music, ambience, and SFX mixed on a shared timeline

## Install locally

Requirements: Python 3.11+, FFmpeg (including ffprobe), and Chromium.

```bash
python -m pip install -e ".[dev]"
python -m playwright install chromium
```

VieNeu v3 runs locally through its official Python SDK. The model downloads on first synthesis; no API key is required for the on-device SDK.

## Commands

```bash
# Check the complete film project
python -m animstudio validate projects/my-film

# List the voices actually available in the installed VieNeu SDK
python -m animstudio voices

# Render the film, generating any missing dialogue audio
python -m animstudio render projects/my-film --output dist/my-film.mp4

# Preview without TTS (works only when dialogue lines already have audio files)
python -m animstudio render projects/my-film --skip-tts --output dist/preview.mp4

# Run tests
pytest
```

## GitHub Actions

Open **Actions → Render film → Run workflow**. Choose the project directory and output filename. The workflow installs FFmpeg, Python dependencies, Chromium and VieNeu; validates the project; renders the MP4; and uploads it as the `animation-film-mp4` artifact.

Pushing changes under `projects/` or `animstudio/` also starts a render. The Hugging Face model cache is retained between runs to reduce repeated downloads.

## Add a film

Copy `projects/example/` to `projects/<film-id>/`, then create `film.yaml`, character profiles, dialogue lines, and SVG scenes. See [the project format](docs/PROJECT_FORMAT.md), [architecture](docs/ARCHITECTURE.md), and [contribution guide](CONTRIBUTING.md).

## VieNeu v3 note

VieNeu's hosted Cloud API retired engine v3. This repository deliberately uses the official on-device Python SDK, which still provides VieNeu-TTS v3 Turbo through ONNX on CPU. Voice names are read from the installed SDK at runtime; we do not hard-code a stale catalogue.

## Project status

This repository is the reusable production engine. The example project is a technical render test, not a film story. Film-specific scripts, characters, locations, and SVG animation will be developed collaboratively after the engine is verified.

## License

No project license has been selected yet. Rights remain with the repository owner until a license is added.
