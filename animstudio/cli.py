"""Command line tools for film validation, voice catalogues and rendering."""

import argparse
from pathlib import Path

from animstudio.project import load_project, validate_project
from animstudio.renderer import render_project
from animstudio.tts.vieneu import VieNeuProvider
from animstudio.tts.preview import generate_voice_previews


def main() -> None:
    parser = argparse.ArgumentParser(prog="animstudio", description="SVG animation film production")
    commands = parser.add_subparsers(dest="command", required=True)

    validate = commands.add_parser("validate", help="Validate a film project")
    validate.add_argument("project", type=Path)

    render = commands.add_parser("render", help="Render the complete film to MP4")
    render.add_argument("project", type=Path)
    render.add_argument("--output", type=Path, default=Path("dist/film.mp4"))
    render.add_argument("--fps", type=int, default=None)
    render.add_argument("--skip-tts", action="store_true",
                        help="Preview without generating missing dialogue audio")

    commands.add_parser("voices", help="List all installed VieNeu v3 preset voices")

    previews = commands.add_parser(
        "preview-voices", help="Generate one audio sample for every installed VieNeu preset voice"
    )
    previews.add_argument("--output-dir", type=Path, default=Path("dist/voice-previews"))
    previews.add_argument(
        "--text",
        default="Chào mọi người! Hôm nay chúng ta cùng xem chuyện gì đang xảy ra ở khu phố nhé.",
    )

    args = parser.parse_args()
    try:
        if args.command == "voices":
            for voice in VieNeuProvider().voices():
                print(f"{voice['name']} ({voice['id']})")
            return

        if args.command == "preview-voices":
            generated = generate_voice_previews(args.output_dir, args.text)
            print(f"Generated {len(generated)} voice previews in {args.output_dir}")
            return

        project = load_project(args.project)
        validate_project(project)
        if args.command == "validate":
            print(
                f"Project OK: {project.title} | {len(project.scenes)} scenes | "
                f"{len(project.characters)} characters | {len(project.dialogue)} dialogue lines"
            )
            return
        output = render_project(project, args.output, fps=args.fps, synthesize=not args.skip_tts)
        print(f"MP4 ready: {output}")
    except (ValueError, FileNotFoundError, RuntimeError, KeyError) as exc:
        raise SystemExit(f"Error: {exc}") from exc


if __name__ == "__main__":
    main()
