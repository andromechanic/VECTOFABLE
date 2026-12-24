"""Explicit provisioning and read-only diagnostics for the browser renderer."""

import json
import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from hashlib import sha256
from importlib.resources import files
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from platformdirs import user_cache_path

from .._version import __version__
from ..assets import Sculta, ScultaError
from ..core.errors import DependencyError, RendererUnavailableError

_NODE_INSTALL = "https://nodejs.org/en/download"
_FILES = (
    "package.json",
    "package-lock.json",
    "runner.mjs",
    "index.html",
    "bridge.js",
    "project.js",
    "scene.js",
    "layer.js",
    "timeline.js",
)


@dataclass(frozen=True, slots=True)
class Diagnostic:
    name: str
    status: str
    detail: str


def executable(name: str) -> str | None:
    """Resolve system commands, with explicit FFmpeg and FFprobe path overrides."""
    if name in ("ffmpeg", "ffprobe"):
        override = os.environ.get(name.upper())
        if override:
            path = Path(override)
            return str(path.resolve()) if path.is_file() else None
    return shutil.which("npm.cmd" if name == "npm" and os.name == "nt" else name)


def cache_root() -> Path:
    override = os.environ.get("VECTOFABLE_CACHE_DIR")
    return (
        Path(override).resolve()
        if override
        else user_cache_path("vectofable", appauthor=False)
    )


def _resources() -> Any:
    return files("vectofable").joinpath("resources", "renderer")


def runtime_path() -> Path:
    digest = sha256()
    for name in _FILES:
        digest.update(_resources().joinpath(name).read_bytes())
    return cache_root() / f"motion-canvas-{__version__}-{digest.hexdigest()[:16]}"


def _node_version(node: str | None) -> str | None:
    if not node:
        return None
    try:
        result = subprocess.run(
            [node, "--version"], capture_output=True, text=True, timeout=5, check=True
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout.strip()


def _supported_node(version: str | None) -> bool:
    return version is not None and re.fullmatch(r"v24\.\d+\.\d+", version) is not None


def runtime_environment() -> dict[str, str]:
    env = dict(os.environ)
    env.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(cache_root() / "browsers"))
    return env


def _ready(path: Path) -> bool:
    try:
        data = json.loads((path / "setup.json").read_text(encoding="utf-8"))
        return (
            data.get("runtime") == path.name
            and all(
                (path / "node_modules" / package / "package.json").is_file()
                for package in ("playwright", "three", "@motion-canvas/core", "vite")
            )
            and all((path / name).is_file() for name in _FILES)
        )
    except (OSError, ValueError, AttributeError):
        return False


def doctor() -> list[Diagnostic]:
    """Report required runtime tools and optional modelling tools without writing files."""
    import platform
    from importlib.util import find_spec

    version = _node_version(executable("node"))
    report = [
        Diagnostic("python", "ok", platform.python_version()),
        Diagnostic(
            "node",
            "ok" if _supported_node(version) else "error",
            version
            if _supported_node(version) and version
            else f"Install Node.js 24 LTS: {_NODE_INSTALL}",
        ),
    ]
    for name in ("npm", "ffmpeg", "ffprobe"):
        tool = executable(name)
        report.append(
            Diagnostic(
                name, "ok" if tool else "error", tool or f"{name} was not found."
            )
        )
    try:
        target = runtime_path()
        ready = _ready(target)
    except OSError:
        ready = False
    report.append(
        Diagnostic(
            "renderer",
            "ok" if ready else "error",
            "Motion Canvas runtime is provisioned."
            if ready
            else "Run vectofable setup.",
        )
    )
    try:
        sculta_version = Sculta(timeout=5).version()
    except ScultaError as error:
        report.append(Diagnostic("sculta", "optional", str(error)))
    else:
        report.append(Diagnostic("sculta", "ok", sculta_version))
    report.append(
        Diagnostic(
            "manim",
            "ok" if find_spec("manim") else "optional",
            "Available." if find_spec("manim") else "Manim is not installed.",
        )
    )
    return report


def _install_run(args: list[str], path: Path) -> None:
    try:
        process = subprocess.run(
            args, cwd=path, env=runtime_environment(), timeout=600, check=False
        )
    except (OSError, subprocess.SubprocessError) as error:
        raise DependencyError(
            f"Renderer setup could not run {Path(args[0]).name}: {error}"
        ) from error
    if process.returncode:
        raise DependencyError(
            f"Renderer setup failed in {Path(args[0]).name} with exit {process.returncode}."
        )


def setup(*, offline: bool = False) -> Path:
    """Install the locked renderer dependencies following explicit user consent."""
    path = runtime_path()
    if _ready(path):
        return path
    if offline:
        raise RendererUnavailableError(
            "Renderer cache is missing or incomplete. Run vectofable setup online."
        )
    node, npm = executable("node"), executable("npm")
    if not node or not npm or not _supported_node(_node_version(node)):
        raise DependencyError(f"Setup requires Node.js 24 LTS and npm: {_NODE_INSTALL}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="setup-", dir=path.parent) as temporary:
        staging = Path(temporary) / "runtime"
        staging.mkdir()
        for name in _FILES:
            (staging / name).write_bytes(_resources().joinpath(name).read_bytes())
        _install_run(
            [npm, "ci", "--omit=dev", "--ignore-scripts", "--no-audit", "--no-fund"],
            staging,
        )
        if not os.environ.get("CHROMIUM_PATH"):
            _install_run(
                [
                    node,
                    "node_modules/playwright/cli.js",
                    "install",
                    "--only-shell",
                    "chromium",
                ],
                staging,
            )
        _install_run([node, "runner.mjs", "--check"], staging)
        (staging / "setup.json").write_text(
            json.dumps({"runtime": path.name}), encoding="utf-8"
        )
        try:
            staging.rename(path)
        except OSError as error:
            if not _ready(path):
                raise DependencyError(
                    f"Could not publish the renderer cache at {path}: {error}"
                ) from error
    return path


def renderer_command() -> tuple[str, Path]:
    """Return a supported Node and a provisioned runtime without installing anything."""
    binary = executable("node")
    if not binary or not _supported_node(_node_version(binary)):
        raise RendererUnavailableError(
            f"Rendering requires Node.js 24 LTS: {_NODE_INSTALL}"
        )
    path = runtime_path()
    if not _ready(path):
        raise RendererUnavailableError(
            "Renderer cache is missing or incomplete. Run vectofable setup."
        )
    return binary, path
