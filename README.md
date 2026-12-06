# Truong Skill — Animation Studio

A scene-based 2D animation production pipeline. Build films from animated SVG scenes, character voice profiles, dialogue, lip-sync cues, and audio layers; render the final timeline to MP4 (1920×1080, 16:9) with GitHub Actions.

> This repository is the production engine. Film scripts, characters, locations, and scene assets will be added collaboratively later.

## Status

Scaffold initialized. Renderer, TTS provider integration, phoneme alignment/lip-sync, and final encoding are staged as modular components; provider-specific credentials and implementation must be configured before production renders.

## Quick start

1. Use Python 3.11+ and install dependencies: `python -m pip install -e ".[dev]"`.
2. Validate the starter project: `python -m animstudio validate projects/example`.
3. Run tests: `pytest`.
4. Render locally: `python -m animstudio render projects/example --output dist/example.mp4`.

## GitHub Actions

Use **Actions → Render film** and provide the project path. The workflow validates the project, renders it, and uploads the MP4 as an artifact. The workflow can also be triggered by pushing changes under `projects/`.

## Project format

Each film lives in `projects/<film-id>/` and contains `film.yaml`, `characters/`, `scenes/`, `audio/`, and optional shared assets. See `docs/PROJECT_FORMAT.md` and `projects/example/`.

## Configuration

Copy `.env.example` to `.env` for local development. Never commit credentials. Configure `VIENEU_API_KEY` as a GitHub Actions secret when a supported VieNeu v3 API adapter is implemented/configured.

## Architecture

See `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`, and `CONTRIBUTING.md`.

## License

No license has been selected yet. All rights remain with the repository owner until a license is added.
