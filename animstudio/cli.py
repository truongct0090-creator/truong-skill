import argparse
from pathlib import Path
from animstudio.project import load_project, validate_project
from animstudio.renderer import render_project

def main() -> None:
    parser = argparse.ArgumentParser(prog="animstudio")
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("validate")
    check.add_argument("project", type=Path)
    render = commands.add_parser("render")
    render.add_argument("project", type=Path)
    render.add_argument("--output", type=Path, default=Path("dist/film.mp4"))
    args = parser.parse_args()
    try:
        project = load_project(args.project)
        validate_project(project)
        if args.command == "validate":
            print(f"Project OK: {project.root} ({len(project.scenes)} scenes)")
        else:
            print(f"Rendered: {render_project(project, args.output)}")
    except (ValueError, FileNotFoundError, RuntimeError) as exc:
        raise SystemExit(f"Error: {exc}") from exc

if __name__ == "__main__":
    main()
