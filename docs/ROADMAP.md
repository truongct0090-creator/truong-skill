# Production capabilities

## Implemented in the engine

- [x] 16:9 Full HD 1920×1080 frame output
- [x] Scene-based SVG loading and validation
- [x] Headless Chromium frame rendering with SVG SMIL / CSS Web Animations
- [x] Scene timeline and ordered frame concatenation
- [x] VieNeu v3 Turbo local SDK adapter and real preset voice catalogue lookup
- [x] Per-character voice profiles and per-dialogue speaker routing
- [x] TTS WAV caching
- [x] Automatic editable Vietnamese viseme estimates and manual cue overrides
- [x] SVG mouth-rig switching using data-character / data-mouth attributes
- [x] Dialogue, music, ambience and SFX timeline mixing
- [x] H.264/AAC MP4 encoding and GitHub Actions artifact publishing
- [x] Project validation and automated tests

## Further quality improvements

- [ ] Forced phoneme alignment for tighter viseme timing
- [ ] Scene-level incremental rendering and content-addressed frame cache
- [ ] Subtitle generation and safe-area checks
- [ ] Visual preview contact sheets and render QA
- [ ] Optional GPU runner / self-hosted render runner for long productions
