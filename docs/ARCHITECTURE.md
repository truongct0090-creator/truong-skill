# Animation Studio architecture

## Render pipeline

1. Load and validate the film manifest, ordered scenes, character profiles, dialogue, and audio tracks.
2. Synthesize missing dialogue clips through the official VieNeu-TTS v3 Turbo on-device Python SDK (ONNX/CPU path); cache by text + voice.
3. Estimate editable Vietnamese viseme timing from each generated clip's duration, or use hand-authored per-line lip-sync cues.
4. Open each animated SVG in headless Chromium. At every output frame, advance SVG SMIL and Web Animations timelines and apply the active mouth shape to SVG nodes tagged with character/mouth data attributes.
5. Mix dialogue, music, ambience, and effects at their declared timeline offsets.
6. Encode H.264 video + AAC stereo audio in MP4 at 1920×1080, 24 fps by default, with yuv420p and fast-start metadata.
7. GitHub Actions uploads the final MP4 as a downloadable workflow artifact.

## SVG character mouth rig

For each character, create one group per mouth pose. Every pose must carry the same `data-character` ID and its pose in `data-mouth`:

```xml
<g data-character="an" data-mouth="rest">...</g>
<g data-character="an" data-mouth="A" style="display:none">...</g>
<g data-character="an" data-mouth="E" style="display:none">...</g>
<g data-character="an" data-mouth="O" style="display:none">...</g>
```

Supported poses: rest, closed, A, E, I, O, U, FV, L, M, wide. The renderer hides inactive poses and shows the selected pose for the current speaker. Keep the rig's coordinates and transforms aligned so the mouth does not jump between shapes.

## Timeline rules

- Scene order is the order in film.yaml.
- Dialogue start values are seconds from the beginning of their scene.
- Music/SFX track start values are seconds from the beginning of the film.
- Dialogue audio is generated once and cached under the film's ignored .animstudio/ folder.
- A hand-authored lipsync list on a dialogue line overrides estimated visemes; cue times are seconds from the start of that line's audio.

## TTS engine choice

The hosted VieNeu Cloud API retired its v3 engine. This project uses the official on-device Python SDK, whose default Turbo model is VieNeu v3 and supports CPU inference through ONNX. It does not require an API key. The SDK downloads its model assets on first use; Actions caches the Hugging Face model directory between runs.

## Boundaries

This repository is the reusable rendering engine. Story scripts, characters, locations, SVG scene art, and sound assets belong in each projects/<film-id>/ folder. Voice timing is an editable estimate rather than a forced-alignment phoneme recognizer.
