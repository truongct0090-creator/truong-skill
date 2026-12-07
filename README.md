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

Open **Actions → Render film → Run workflow**. Choose **film-project** to render a project directory, or **uploaded-svg** to render one SVG from `uploads/scenes/`. In uploaded-SVG mode, select the filename, set its duration, and choose the MP4 output filename. The workflow installs FFmpeg, Python dependencies, Chromium and VieNeu; validates and renders the MP4; and uploads it as the `animation-film-mp4` artifact. See [uploads/scenes](uploads/scenes/README.md) for upload instructions and the dropdown limitation.

Pushing a new or updated film under `projects/` starts the film render workflow. Single SVG previews are started manually from **Actions → Render SVG scene preview** by supplying the SVG path. The Hugging Face model cache is retained between runs to reduce repeated downloads.

## Add a film

Create `projects/<film-id>/`, then add `film.yaml`, character profiles, dialogue lines, and SVG scenes. See [the project format](docs/PROJECT_FORMAT.md), [architecture](docs/ARCHITECTURE.md), and [contribution guide](CONTRIBUTING.md).

## VieNeu v3 note

VieNeu's hosted Cloud API retired engine v3. This repository deliberately uses the official on-device Python SDK, which still provides VieNeu-TTS v3 Turbo through ONNX on CPU. Voice names are read from the installed SDK at runtime; we do not hard-code a stale catalogue.

## Project status

This repository contains the reusable production engine only. Story scripts, characters, locations, SVG scenes, dialogue, generated audio and rendered MP4 files belong in a project folder and can be replaced for each new story.

## License

No project license has been selected yet. Rights remain with the repository owner until a license is added.
