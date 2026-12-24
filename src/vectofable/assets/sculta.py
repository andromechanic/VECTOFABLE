"""Use a separately installed Sculta CLI to produce local model files."""

import ast
import json
import os
import re
import shutil
import subprocess
from dataclasses import replace
from math import isfinite
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from textwrap import dedent
from typing import Any

from ..core.errors import ValidationError, VectofableError
from .mesh import ModelAsset, inspect_model

UNITS = ("m", "cm", "mm", "um", "in", "ft")
_FORMATS = (".glb", ".gltf", ".obj")
_VIEWS = ("quad", "front", "back", "right", "left", "top", "iso")
_OPERATIONS = {
    "box",
    "sphere",
    "icosphere",
    "cyl",
    "cone",
    "torus",
    "move",
    "rot",
    "scale",
    "color",
    "mat",
    "group",
    "pivot",
    "smooth",
}


class ScultaError(VectofableError):
    """The external executable or one of its outputs failed verification."""


def _validate_script(source: str) -> str:
    if (
        not isinstance(source, str)
        or not source.strip()
        or len(source) > 16_384
        or "\\" in source
    ):
        raise ValidationError(
            "Sculta script must contain 1–16384 characters and use unescaped literals."
        )
    source = dedent(source).strip() + "\n"
    try:
        tree = ast.parse(source, mode="exec")
    except (SyntaxError, RecursionError, ValueError) as error:
        raise ValidationError(f"Invalid Sculta-Pipe syntax: {error}") from error
    if len(tree.body) > 128 or sum(1 for _ in ast.walk(tree)) > 4096:
        raise ValidationError(
            "Sculta script exceeds the supported statement or expression limit."
        )
    names = {"true", "false"}

    def check(node: ast.AST) -> None:
        if isinstance(node, ast.Constant):
            value = node.value
            if (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and abs(value) <= 1_000_000
            ):
                return
            if isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9 _/-]{1,96}", value):
                return
        elif isinstance(node, ast.Name) and node.id in names:
            return
        elif isinstance(node, ast.UnaryOp) and isinstance(
            node.op, (ast.UAdd, ast.USub)
        ):
            check(node.operand)
            return
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
            check(node.left)
            check(node.right)
            return
        elif isinstance(node, (ast.Tuple, ast.List)) and len(node.elts) <= 16:
            for member in node.elts:
                check(member)
            return
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in _OPERATIONS
        ):
            for arg in node.args:
                check(arg)
            for keyword in node.keywords:
                if keyword.arg is None:
                    raise ValidationError("Unsupported unpacking in Sculta-Pipe call.")
                check(keyword.value)
            return
        raise ValidationError(
            f"Unsupported Sculta-Pipe expression at line {getattr(node, 'lineno', '?')}."
        )

    for statement in tree.body:
        if (
            isinstance(statement, ast.Assign)
            and len(statement.targets) == 1
            and isinstance(statement.targets[0], ast.Name)
        ):
            name = statement.targets[0].id
            if (
                name in _OPERATIONS
                or name in {"units", "true", "false"}
                or not re.fullmatch(r"[a-zA-Z_]\w{0,39}", name, re.ASCII)
            ):
                raise ValidationError(f"Invalid Sculta part name: {name}.")
            check(statement.value)
            names.add(name)
        else:
            raise ValidationError(
                "Unsupported statement. Use named assignments and the unit argument."
            )
    return source


def _destination(
    output: str | Path, extensions: tuple[str, ...], overwrite: bool
) -> Path:
    target = Path(output).absolute()
    if target.suffix.lower() not in extensions:
        raise ValidationError(
            f"Output extension must be one of {', '.join(extensions)}."
        )
    if not overwrite and (target.exists() or target.is_symlink()):
        raise FileExistsError(f"Output already exists: {target}")
    return target


def _publish(source: Path, target: Path, overwrite: bool) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=target.parent, delete=False) as temporary:
        staged = Path(temporary.name)
    try:
        shutil.copyfile(source, staged)
        if overwrite:
            os.replace(staged, target)
        else:
            os.link(staged, target)
    finally:
        staged.unlink(missing_ok=True)


class Sculta:
    """Generate and inspect geometry with the native Sculta 0.5.0 CLI."""

    supported_version = "0.5.0"

    def __init__(
        self, executable: str | Path | None = None, *, timeout: float = 30
    ) -> None:
        if (
            type(timeout) not in (int, float)
            or not isfinite(timeout)
            or not 0 < timeout <= 300
        ):
            raise ValidationError("Sculta timeout must be between 0 and 300 seconds.")
        self._executable = os.fspath(executable) if executable is not None else None
        self.timeout = timeout

    def _binary(self) -> str:
        configured = self._executable or os.environ.get("SCULTA_BIN")
        path = shutil.which("sculta") if configured is None else configured
        if not path or not Path(path).is_file():
            raise ScultaError(
                "Sculta executable missing. Install the native release or set SCULTA_BIN."
            )
        resolved = Path(path).resolve()
        if os.name == "nt" and resolved.suffix.lower() != ".exe":
            raise ScultaError("Select the native Sculta .exe on Windows.")
        return str(resolved)

    def _run(self, args: list[str], cwd: Path, *, binary: str) -> str:
        try:
            result = subprocess.run(
                [binary, *args],
                cwd=cwd,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=self.timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as error:
            raise ScultaError(
                f"Sculta {args[0]} timed out after {self.timeout:g}s."
            ) from error
        except OSError as error:
            raise ScultaError(f"Could not start Sculta at {binary}: {error}") from error
        if result.returncode:
            detail = (
                result.stderr.strip() or result.stdout.strip() or "No diagnostics."
            )[-2000:]
            raise ScultaError(
                f"Sculta {args[0]} failed (exit {result.returncode}): {detail}"
            )
        return result.stdout

    def _checked_binary(self, cwd: Path) -> str:
        binary = self._binary()
        output = self._run(["--version"], cwd, binary=binary).strip()
        if output != f"sculta {self.supported_version}":
            raise ScultaError(
                f"Unsupported Sculta version {output!r}; use native {self.supported_version}."
            )
        return binary

    def is_available(self) -> bool:
        """Return whether the supported native CLI is available."""
        try:
            self.version()
        except ScultaError:
            return False
        return True

    def version(self) -> str:
        """Check the native CLI and return its supported version string."""
        self._checked_binary(Path.cwd())
        return self.supported_version

    def _evaluate(
        self,
        command: str,
        script: str,
        staged: Path,
        unit: str,
        strict: bool,
        opts: list[str],
    ) -> None:
        if unit not in UNITS:
            raise ValidationError(f"Unknown Sculta unit {unit!r}.")
        root = staged.parent
        script_path = root / "model.sculta"
        script_path.write_text(_validate_script(script), encoding="utf-8")
        binary = self._checked_binary(root)
        args = [
            command,
            "--dialect",
            "pipe",
            "--no-fs",
            "--scene",
            "--unit",
            unit,
            "--strict" if strict else "--no-strict",
            *opts,
            "--out",
            str(staged),
            str(script_path),
        ]
        self._run(args, root, binary=binary)
        if not staged.is_file():
            raise ScultaError(
                f"Sculta {command} reported success but produced no output."
            )

    def generate(
        self,
        script: str,
        output: str | Path,
        *,
        unit: str = "m",
        strict: bool = True,
        overwrite: bool = False,
    ) -> ModelAsset:
        """Generate and validate a GLB, self-contained glTF, or OBJ file."""
        target = _destination(output, _FORMATS, overwrite)
        with TemporaryDirectory(prefix="vectofable-sculta-") as folder:
            staged = Path(folder) / f"export{target.suffix.lower()}"
            self._evaluate("eval", script, staged, unit, strict, [])
            model = inspect_model(staged, obj_unit=unit)
            _publish(staged, target, overwrite)
        return replace(model, path=target.resolve())

    def preview(
        self,
        script: str,
        output: str | Path,
        *,
        unit: str = "m",
        view: str = "iso",
        size: int = 512,
        overwrite: bool = False,
    ) -> Path:
        """Render a verified PNG preview from the same modelling script."""
        target = _destination(output, (".png",), overwrite)
        if view not in _VIEWS or type(size) is not int or not 64 <= size <= 1024:
            raise ValidationError(
                "Preview view must be a Sculta preset and size must be 64–1024 pixels."
            )
        with TemporaryDirectory(prefix="vectofable-sculta-") as folder:
            staged = Path(folder) / "preview.png"
            self._evaluate(
                "render",
                script,
                staged,
                unit,
                True,
                ["--view", view, "--size", str(size)],
            )
            data = staged.read_bytes()
            if (
                len(data) < 45
                or not data.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
                or data[-12:-4] != b"\x00\x00\x00\x00IEND"
                or not all(data[i : i + 4] != b"\0" * 4 for i in (16, 20))
            ):
                raise ScultaError("Sculta produced an invalid PNG.")
            _publish(staged, target, overwrite)
        return target

    def inspect(self, path: str | Path) -> dict[str, Any]:
        """Return native Sculta's geometry and topology report."""
        asset = inspect_model(path)
        with TemporaryDirectory(prefix="vectofable-sculta-") as folder:
            cwd = Path(folder)
            report = self._run(
                ["inspect", "--json", str(asset.path)],
                cwd,
                binary=self._checked_binary(cwd),
            )
        try:
            value = json.loads(report)
            if not isinstance(value, dict) or "invariants" not in value:
                raise ValueError("Missing invariants.")
            return value
        except ValueError as error:
            raise ScultaError(f"Invalid Sculta inspection report: {error}") from error

    def convert(
        self,
        source: str | Path,
        output: str | Path,
        *,
        from_unit: str | None = None,
        to_unit: str | None = None,
        from_up: str = "auto",
        to_up: str = "auto",
        overwrite: bool = False,
    ) -> ModelAsset:
        """Convert self-contained GLB/glTF/OBJ with explicit units and axes."""
        asset = inspect_model(source)
        target = _destination(output, _FORMATS, overwrite)
        if target.resolve() == asset.path:
            raise ValidationError("Conversion requires a different output path.")
        if any(unit is not None and unit not in UNITS for unit in (from_unit, to_unit)):
            raise ValidationError("Invalid conversion unit.")
        if any(axis not in ("auto", "y", "z") for axis in (from_up, to_up)):
            raise ValidationError("Up axis must be auto, y, or z.")
        options = ["--from-up", from_up, "--to-up", to_up]
        if from_unit is not None:
            options.extend(["--from-unit", from_unit])
        if to_unit is not None:
            options.extend(["--to-unit", to_unit])
        with TemporaryDirectory(prefix="vectofable-sculta-") as folder:
            cwd = Path(folder)
            staged = cwd / f"export{target.suffix.lower()}"
            self._run(
                ["convert", *options, str(asset.path), str(staged)],
                cwd,
                binary=self._checked_binary(cwd),
            )
            if not staged.is_file():
                raise ScultaError(
                    "Sculta convert reported success but produced no output."
                )
            if staged.suffix == ".obj" and to_up != "auto":
                # Sculta 0.5.0 rotates OBJ vertices but can leave the default Z-up comment.
                content = staged.read_bytes()
                header = f"# up: {to_up.upper()}".encode("ascii")
                content, changed = re.subn(
                    rb"(?im)^# up: [yz](?=\r?$)", header, content, count=1
                )
                staged.write_bytes(content if changed else header + b"\n" + content)
            model = inspect_model(staged, obj_unit=to_unit or from_unit or asset.unit)
            _publish(staged, target, overwrite)
        return replace(model, path=target.resolve())
