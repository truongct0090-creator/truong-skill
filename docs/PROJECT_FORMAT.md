# Project format

Each film lives in projects/<film-id>/ with film.yaml, script/, characters/, locations/, scenes/, dialogue/, audio/, and references/.

film.yaml defines id, title, language, video width/height/fps, and an ordered scenes list. Each scene has a stable id, SVG path, and duration in seconds. Asset paths must stay inside the project directory. SVGs should use a 16:9 viewBox such as 1920x1080.

Future character profiles will include a stable character ID, visual rig, voice provider and confirmed voice ID, regional accent, delivery style, and mouth-shape mappings. Dialogue lines will include stable line ID, speaker ID, text, timing, generated audio reference, and optional phoneme/viseme cues.
