# Architecture

The pipeline is split into independent layers:

1. Project loader reads film metadata and ordered scene references.
2. Validator checks the Full HD profile, scene durations, and SVG assets.
3. SVG renderer uses headless Chromium to advance SVG SMIL and Web Animations timelines and capture frames.
4. Future audio services synthesize and cache dialogue, align Vietnamese phonemes, create viseme cues, and mix voice/music/SFX.
5. FFmpeg encodes H.264 video and AAC audio in an MP4 container.
6. GitHub Actions validates, renders, and uploads the MP4 artifact.

Film content belongs under projects/<film-id>/. Reusable engine code belongs under animstudio/. TTS is provider-agnostic; the VieNeu v3 adapter must be based on verified API documentation and real voice IDs. The current starter renderer produces a silent MP4 with an AAC silence track. TTS, phoneme alignment, character rig mouth control, audio mixing, incremental rendering, and visual regression tests are not implemented yet.
