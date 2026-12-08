# Uploaded animation scenes

Upload complete animated HTML/SVG scene files into this folder.

## Run a scene

1. Open **Actions → Render film → Run workflow**.
2. Set **Render mode** to `uploaded-scene`.
3. Choose `canh-001.html` or `canh-002.html` from the **Scene file** dropdown.
4. Set the MP4 output filename and run the workflow.
5. Download the `animation-film-mp4` artifact when the workflow finishes.

The renderer reads the duration declared inside each HTML scene. There is no separate duration input. It opens the HTML in Chromium and asks the scene's own animation code to render each timestamp deterministically. The MP4 receives a code-generated shared background score for this story plus separate scene-specific Foley/SFX, mixed to the exact scene duration and encoded as AAC stereo alongside 1920×1080 H.264 video at 24 fps.

The soundtrack settings are isolated in [audio_profile.json](audio_profile.json). Both scenes use the same deterministic music seed and background-music settings; `canh-001.html` uses the street/manhole Foley profile, while `canh-002.html` uses the sewer-water/drips/tunnel profile. The generator is `animstudio/procedural_audio.py`; no downloaded music, samples, or external audio API are used.

## Adding more scenes

GitHub Actions' `workflow_dispatch` dropdown is static and cannot discover repository files dynamically. When uploading another HTML scene, add its filename to the `scene_file.options` list in `.github/workflows/render-film.yml`. The HTML file must expose a deterministic capture hook in the same format as the current scenes:

- Set `window.__ANIMSTUDIO_DURATION__` to the scene duration in seconds.
- Set `window.__animstudioRenderAt(timeSeconds)` to render the complete scene at that timestamp.
- When `window.__ANIMSTUDIO_CAPTURE__` is true, do not start a real-time `requestAnimationFrame` playback loop.

Add each new HTML filename to `audio_profile.json` as well, choosing an existing SFX profile or adding a new one in `animstudio/procedural_audio.py`. All scenes in this story should keep the same background music seed and settings.

Keep the normal real-time playback path for opening the HTML in a browser. The renderer executes the capture hook at 24 frames per second and uses the duration embedded in the HTML.
