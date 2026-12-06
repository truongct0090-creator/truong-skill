# Contributing

Use Python 3.11+, FFmpeg, and Chromium. Install with python -m pip install -e ".[dev]" and python -m playwright install chromium. Run pytest and python -m animstudio validate projects/example before changes.

Keep film-specific assets inside projects/<film-id>/. Use stable lowercase IDs. Do not commit API keys, private data, or unlicensed assets. Never guess TTS endpoints or voice IDs; verify them with the provider first.
