from pathlib import Path

from animstudio.procedural_audio import generate_procedural_audio


def test_shared_music_is_identical_across_scene_ids(tmp_path: Path) -> None:
    first = generate_procedural_audio(
        tmp_path / "music-a.wav",
        duration=2.5,
        sample_rate=8000,
        scene_id="generic",
        include_music=True,
        include_sfx=False,
        seed=1234,
    )
    second = generate_procedural_audio(
        tmp_path / "music-b.wav",
        duration=2.5,
        sample_rate=8000,
        scene_id="canh-002",
        include_music=True,
        include_sfx=False,
        seed=1234,
    )
    assert first.read_bytes() == second.read_bytes()


def test_scene_effect_profiles_are_distinct_and_repeatable(tmp_path: Path) -> None:
    first = generate_procedural_audio(
        tmp_path / "scene-a.wav",
        duration=2.5,
        sample_rate=8000,
        scene_id="canh-001",
        include_music=False,
        include_sfx=True,
        seed=1234,
    )
    second = generate_procedural_audio(
        tmp_path / "scene-b.wav",
        duration=2.5,
        sample_rate=8000,
        scene_id="canh-002",
        include_music=False,
        include_sfx=True,
        seed=1234,
    )
    repeat = generate_procedural_audio(
        tmp_path / "scene-a-repeat.wav",
        duration=2.5,
        sample_rate=8000,
        scene_id="canh-001",
        include_music=False,
        include_sfx=True,
        seed=1234,
    )
    assert first.read_bytes() != second.read_bytes()
    assert first.read_bytes() == repeat.read_bytes()


def test_uploaded_html_renderer_script_compiles() -> None:
    import ast

    renderer = Path("scripts/render_uploaded_html.py")
    ast.parse(renderer.read_text(encoding="utf-8"))
