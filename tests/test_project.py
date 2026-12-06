from pathlib import Path
from animstudio.project import load_project, validate_project

ROOT = Path(__file__).parents[1]

def test_example_project_is_valid():
    project = load_project(ROOT / "projects" / "example")
    validate_project(project)
    assert (project.width, project.height) == (1920, 1080)
    assert len(project.scenes) == 1
