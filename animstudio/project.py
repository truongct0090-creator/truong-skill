"""Film project loading, data models, and strict validation."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from animstudio.lipsync import MouthCue, validate_cues


@dataclass(frozen=True)
class Scene:
    id: str
    svg: Path
    duration: float


@dataclass(frozen=True)
class DialogueLine:
    id: str
    scene_id: str
    speaker: str
    text: str
    start: float
    audio: Path | None = None
    gain: float = 1.0
    lipsync: tuple[dict[str, Any], ...] = ()


@dataclass(frozen=True)
class FilmProject:
    root: Path
    title: str
    width: int
    height: int
    fps: int
    scenes: tuple[Scene, ...]
    characters: dict[str, dict[str, Any]]
    dialogue: tuple[DialogueLine, ...]
    audio_tracks: tuple[dict[str, Any], ...]


def _yaml_mapping(path: Path, *, required: bool = True) -> dict[str, Any]:
    if not path.is_file():
        if required:
            raise FileNotFoundError(f"Required project file not found: {path}")
        return {}
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ValueError(f"Expected a YAML mapping in {path}")
    return value


def _safe_project_path(root: Path, value: str, label: str) -> Path:
    candidate = (root / value).resolve()
    if candidate != root and root not in candidate.parents:
        raise ValueError(f"{label} must stay inside the film project: {value}")
    return candidate


def load_project(root: Path) -> FilmProject:
    root = root.resolve()
    config = _yaml_mapping(root / "film.yaml")
    video = config.get("video") or {}
    if not isinstance(video, dict):
        raise ValueError("film.yaml: video must be a mapping")
    scenes_data = config.get("scenes")
    if not isinstance(scenes_data, list) or not scenes_data:
        raise ValueError("film.yaml must define a non-empty scenes list")

    scenes: list[Scene] = []
    seen_scene_ids: set[str] = set()
    for item in scenes_data:
        if not isinstance(item, dict):
            raise ValueError("Each scene entry must be a mapping")
        scene_id = str(item.get("id", f"scene-{len(scenes) + 1}"))
        if scene_id in seen_scene_ids:
            raise ValueError(f"Duplicate scene id: {scene_id}")
        seen_scene_ids.add(scene_id)
        svg = _safe_project_path(root, str(item.get("svg", "")), f"Scene {scene_id} SVG")
        scenes.append(Scene(scene_id, svg, float(item.get("duration", 0))))

    characters: dict[str, dict[str, Any]] = {}
    character_dir = root / "characters"
    if character_dir.is_dir():
        for profile_path in sorted(character_dir.glob("*.y*ml")):
            profile = _yaml_mapping(profile_path)
            character_id = str(profile.get("id", profile_path.stem))
            if character_id in characters:
                raise ValueError(f"Duplicate character id: {character_id}")
            characters[character_id] = profile

    dialogue_config = _yaml_mapping(
        root / str(config.get("dialogue_file", "dialogue/dialogue.yaml")), required=False
    )
    lines_data = dialogue_config.get("lines", [])
    if not isinstance(lines_data, list):
        raise ValueError("dialogue file: lines must be a list")
    dialogue: list[DialogueLine] = []
    seen_line_ids: set[str] = set()
    for item in lines_data:
        if not isinstance(item, dict):
            raise ValueError("Each dialogue line must be a mapping")
        line_id = str(item.get("id", f"line-{len(dialogue) + 1}"))
        if line_id in seen_line_ids:
            raise ValueError(f"Duplicate dialogue line id: {line_id}")
        seen_line_ids.add(line_id)
        audio_value = item.get("audio")
        audio_path = _safe_project_path(root, str(audio_value), f"Dialogue {line_id} audio") if audio_value else None
        cues = item.get("lipsync", [])
        if not isinstance(cues, list):
            raise ValueError(f"Dialogue {line_id}: lipsync must be a list")
        dialogue.append(DialogueLine(
            id=line_id,
            scene_id=str(item.get("scene_id", "")),
            speaker=str(item.get("speaker", "")),
            text=str(item.get("text", "")),
            start=float(item.get("start", 0)),
            audio=audio_path,
            gain=float(item.get("gain", 1.0)),
            lipsync=tuple(cues),
        ))

    audio_config = config.get("audio") or {}
    if not isinstance(audio_config, dict):
        raise ValueError("film.yaml: audio must be a mapping")
    tracks = audio_config.get("tracks", [])
    if not isinstance(tracks, list):
        raise ValueError("film.yaml: audio.tracks must be a list")
    safe_tracks = []
    for index, track in enumerate(tracks):
        if not isinstance(track, dict) or not track.get("file"):
            raise ValueError(f"Audio track {index + 1} must define a file")
        safe_tracks.append({
            **track,
            "path": _safe_project_path(root, str(track["file"]), f"Audio track {index + 1}"),
        })

    return FilmProject(
        root=root,
        title=str(config.get("title", root.name)),
        width=int(video.get("width", 1920)),
        height=int(video.get("height", 1080)),
        fps=int(video.get("fps", 24)),
        scenes=tuple(scenes),
        characters=characters,
        dialogue=tuple(dialogue),
        audio_tracks=tuple(safe_tracks),
    )


def validate_project(project: FilmProject) -> None:
    if (project.width, project.height) != (1920, 1080):
        raise ValueError("Output profile must be Full HD 1920x1080 (16:9)")
    if not 1 <= project.fps <= 60:
        raise ValueError("fps must be between 1 and 60")
    scene_map = {scene.id: scene for scene in project.scenes}
    for scene in project.scenes:
        if scene.duration <= 0:
            raise ValueError(f"Scene {scene.id} duration must be greater than zero")
        if not scene.svg.is_file() or scene.svg.suffix.lower() != ".svg":
            raise FileNotFoundError(f"Missing SVG scene asset: {scene.svg}")
        if "<svg" not in scene.svg.read_text(encoding="utf-8"):
            raise ValueError(f"Invalid SVG document: {scene.svg}")

    line_ids: set[str] = set()
    for line in project.dialogue:
        if line.id in line_ids:
            raise ValueError(f"Duplicate dialogue line id: {line.id}")
        line_ids.add(line.id)
        if line.scene_id not in scene_map:
            raise ValueError(f"Dialogue {line.id} references unknown scene: {line.scene_id}")
        if line.speaker not in project.characters:
            raise ValueError(f"Dialogue {line.id} references unknown character: {line.speaker}")
        if not line.text.strip():
            raise ValueError(f"Dialogue {line.id} has empty text")
        if line.start < 0 or line.start >= scene_map[line.scene_id].duration:
            raise ValueError(f"Dialogue {line.id} start must be inside its scene")
        if line.gain < 0:
            raise ValueError(f"Dialogue {line.id} gain cannot be negative")
        if line.audio is not None and not line.audio.is_file():
            raise FileNotFoundError(f"Dialogue audio file not found: {line.audio}")
        if line.audio is None:
            voice = project.characters[line.speaker].get("voice") or {}
            if not isinstance(voice, dict) or not (voice.get("name") or voice.get("id")):
                raise ValueError(f"Character '{line.speaker}' needs voice.name or voice.id")
        if line.lipsync:
            cues = [MouthCue(float(c["start"]), float(c["end"]), str(c["shape"])) for c in line.lipsync]
            validate_cues(cues)

    for track in project.audio_tracks:
        if not track["path"].is_file():
            raise FileNotFoundError(f"Audio track not found: {track['path']}")
        if float(track.get("start", 0)) < 0 or float(track.get("volume", 1)) < 0:
            raise ValueError("Audio track start and volume must be non-negative")
