"""Diagnostics, project scaffolding, and local scene rendering."""

import argparse
import json
import runpy
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any

from .. import Video, __version__
from ..core.errors import ValidationError, VectofableError
from ..core.registry import registry
from ..render import runtime

_STARTER = """from vectofable import Video
from vectofable.components import Circle

video = Video("My first video")
with video.scene("Opening", duration=3) as scene:
    scene.title("My first video")
    scene.add(Circle(95)).move_to((320, 0), duration=2)

if __name__ == "__main__":
    video.render("video.mp4")
"""


def _script(path: Path) -> Video:
    if path.suffix.lower() != ".py" or not path.is_file():
        raise ValidationError(f"Expected a local Python authoring script: {path}")
    namespace = runpy.run_path(str(path.resolve()))
    video = namespace.get("video")
    if video is None and callable(namespace.get("build_video")):
        video = namespace["build_video"]()
    if not isinstance(video, Video):
        raise ValidationError(
            "The script must define video or build_video() returning a Video."
        )
    return video


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="vectofable")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)
    doctor = sub.add_parser("doctor")
    doctor.add_argument("--json", action="store_true")
    setup = sub.add_parser("setup")
    setup.add_argument("--yes", action="store_true")
    setup.add_argument("--offline", action="store_true")
    sub.add_parser("init").add_argument("directory", type=Path)
    for command in ("validate", "render", "preview"):
        entry = sub.add_parser(command)
        entry.add_argument("script", type=Path)
        if command != "validate":
            entry.add_argument("--output", type=Path)
            entry.add_argument("--overwrite", action="store_true")
        if command == "render":
            entry.add_argument(
                "--quality", choices=("draft", "standard", "high"), default="standard"
            )
            entry.add_argument("--format", choices=("mp4", "png"), default="mp4")
        if command == "preview":
            entry.add_argument("--scene")
    catalog = sub.add_parser("list")
    catalog.add_argument(
        "kind", choices=("components", "themes", "templates", "characters")
    )
    catalog.add_argument("--category")
    catalog.add_argument("--json", action="store_true")
    component = sub.add_parser("component").add_subparsers(
        dest="component_command", required=True
    )
    component.add_parser("show").add_argument("id")
    return parser


def _catalog(args: argparse.Namespace) -> list[dict[str, Any]]:
    if args.kind == "components":
        return [item.to_dict() for item in registry.list(args.category)]
    if args.category:
        raise ValidationError("--category is available for components.")
    if args.kind == "themes":
        return [
            {"id": name} for name in ("editorial_light", "studio_dark", "chalkboard")
        ]
    if args.kind == "templates":
        return [{"id": "starter", "description": "A local motion graphics project."}]
    return []


def main(argv: list[str] | None = None) -> int:
    """Run a local Vectofable command and return an exit status."""
    args = _parser().parse_args(argv)
    try:
        if args.command == "doctor":
            report = runtime.doctor()
            if args.json:
                print(json.dumps([asdict(item) for item in report]))
            else:
                for item in report:
                    print(f"{item.name:<10} {item.status:<8} {item.detail}")
            return int(any(item.status == "error" for item in report))
        if args.command == "setup":
            if not (args.yes or args.offline):
                print(
                    "Setup installs pinned npm dependencies and may download the Chromium headless browser."
                )
                if not sys.stdin.isatty() or input(
                    "Continue? [y/N] "
                ).strip().lower() not in ("y", "yes"):
                    print(
                        "Setup cancelled. Use --yes to approve downloads non-interactively.",
                        file=sys.stderr,
                    )
                    return 1
            print(runtime.setup(offline=args.offline))
        elif args.command == "init":
            if args.directory.exists():
                raise FileExistsError(
                    f"Project directory already exists: {args.directory}"
                )
            args.directory.mkdir(parents=True)
            with (args.directory / "video.py").open("x", encoding="utf-8") as stream:
                stream.write(_STARTER)
            print(args.directory / "video.py")
        elif args.command == "list":
            rows = _catalog(args)
            if args.json:
                print(json.dumps(rows))
            else:
                for row in rows:
                    print(row["id"])
        elif args.command == "component":
            print(json.dumps(registry.get(args.id).to_dict()))
        else:
            video = _script(args.script)
            if args.command == "validate":
                print(f"Validated {video.validate().duration_frames} frames.")
            elif args.command == "preview":
                print(
                    video.preview(
                        args.scene,
                        output=args.output or "preview.mp4",
                        overwrite=args.overwrite,
                    )
                )
            else:
                target = args.output or args.script.with_suffix(
                    ".mp4" if args.format == "mp4" else ".frames"
                )
                print(
                    video.render(
                        target,
                        quality=args.quality,
                        format=args.format,
                        overwrite=args.overwrite,
                    )
                )
    except KeyboardInterrupt:
        print("Cancelled.", file=sys.stderr)
        return 130
    except (VectofableError, OSError, SyntaxError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
