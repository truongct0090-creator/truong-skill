from pathlib import Path

import pytest

from animstudio.project import load_project, validate_project


def test_minimal_project_is_valid(tmp_path):
    (tmp_path / "scenes").mkdir()
    (tmp_path / "scenes" / "scene.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg"/>', encoding="utf-8"
    )
    (tmp_path / "film.yaml").write_text(
        "title: Temporary test project\n"
        "video: {width: 1920, height: 1080, fps: 24}\n"
        "scenes:\n  - {id: scene-001, svg: scenes/scene.svg, duration: 1}\n",
        encoding="utf-8",
    )
    project = load_project(tmp_path)
    validate_project(project)
    assert (project.width, project.height) == (1920, 1080)
    assert len(project.scenes) == 1


def test_project_rejects_duplicate_scene_ids(tmp_path):
    (tmp_path / "scenes").mkdir()
    (tmp_path / "scenes" / "a.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg"/>')
    (tmp_path / "film.yaml").write_text(
        "video: {width: 1920, height: 1080, fps: 24}\n"
        "scenes:\n  - {id: same, svg: scenes/a.svg, duration: 1}\n"
        "  - {id: same, svg: scenes/a.svg, duration: 1}\n"
    )
    with pytest.raises(ValueError, match="Duplicate scene id"):
        load_project(tmp_path)


def test_project_rejects_path_traversal(tmp_path):
    (tmp_path / "film.yaml").write_text(
        "video: {width: 1920, height: 1080, fps: 24}\n"
        "scenes:\n  - {id: bad, svg: ../outside.svg, duration: 1}\n"
    )
    with pytest.raises(ValueError, match="stay inside"):
        load_project(tmp_path)
