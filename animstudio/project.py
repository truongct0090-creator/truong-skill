from dataclasses import dataclass
from pathlib import Path
from typing import Any
import yaml

@dataclass(frozen=True)
class Scene:
    id: str
    svg: Path
    duration: float

@dataclass(frozen=True)
class FilmProject:
    root: Path
    title: str
    width: int
    height: int
    fps: int
    scenes: tuple[Scene, ...]

def load_project(root: Path) -> FilmProject:
    root = root.resolve()
    config: dict[str, Any] = yaml.safe_load((root / "film.yaml").read_text(encoding="utf-8"))
    video = config.get("video", {})
    items = config.get("scenes", [])
    if not isinstance(items, list) or not items:
        raise ValueError("film.yaml must contain at least one scene")
    scenes = []
    for item in items:
        svg = (root / str(item.get("svg", ""))).resolve()
        if root not in svg.parents:
            raise ValueError("Scene asset must stay inside the project folder")
        scenes.append(Scene(str(item.get("id", f"scene-{len(scenes)+1}")), svg, float(item.get("duration", 0))))
    return FilmProject(root, str(config.get("title", root.name)), int(video.get("width", 1920)), int(video.get("height", 1080)), int(video.get("fps", 24)), tuple(scenes))

def validate_project(project: FilmProject) -> None:
    if (project.width, project.height) != (1920, 1080):
        raise ValueError("Output profile must be Full HD 1920x1080 (16:9)")
    if not 1 <= project.fps <= 60:
        raise ValueError("fps must be between 1 and 60")
    for scene in project.scenes:
        if scene.duration <= 0 or not scene.svg.is_file():
            raise ValueError(f"Invalid duration or missing SVG for {scene.id}")
        if "<svg" not in scene.svg.read_text(encoding="utf-8"):
            raise ValueError(f"Invalid SVG: {scene.svg}")
