# Uploaded SVG scenes

Upload individual animated SVG files into this folder.

When starting **Actions → Render film → Run workflow**:
1. Set **Render mode** to `uploaded-svg`.
2. Choose the SVG filename from the **SVG file** dropdown.
3. Set the scene duration in seconds and the MP4 output filename.
4. Run the workflow and download the `animation-film-mp4` artifact.

The GitHub Actions `workflow_dispatch` form only supports static dropdown choices; it cannot populate a dropdown dynamically from files in the repository. Whenever you add an SVG with a new filename, add that filename to the `svg_file.options` list in `.github/workflows/render-film.yml`. The dropdown includes `scene-001.svg` through `scene-020.svg`. Upload your files using one of these filenames to select them immediately. For a different filename, add it to the `svg_file.options` list in `.github/workflows/render-film.yml`.

Uploaded-SVG mode renders the selected SVG as one scene for the configured duration, with a silent audio track. It does not load a film project's dialogue, character profiles, or music tracks.
