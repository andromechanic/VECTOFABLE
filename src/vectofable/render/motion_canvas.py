"""Render a validated scene document with the packaged Motion Canvas bridge."""

import json
import os
import signal
import subprocess
import sys
from base64 import b64encode
from collections.abc import Callable
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory

from ..assets.mesh import read_model
from ..core.errors import DependencyError, RenderError, ValidationError
from ..ir import SceneIR
from .runtime import executable, renderer_command, runtime_environment


def _run(args: list[str], *, cwd: Path, timeout: float) -> None:
    creation_flags = 0
    if sys.platform == "win32":
        creation_flags = subprocess.CREATE_NEW_PROCESS_GROUP
    with NamedTemporaryFile(
        prefix="vectofable-render-", suffix=".log", delete=False
    ) as log:
        log_path = Path(log.name)
        try:
            with subprocess.Popen(
                args,
                cwd=cwd,
                env=runtime_environment(),
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=subprocess.STDOUT,
                start_new_session=os.name != "nt",
                creationflags=creation_flags,
            ) as process:
                try:
                    status = process.wait(timeout)
                except (KeyboardInterrupt, subprocess.TimeoutExpired) as error:
                    if sys.platform == "win32":
                        subprocess.run(
                            ["taskkill.exe", "/pid", str(process.pid), "/t", "/f"],
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                            check=False,
                        )
                        process.kill()
                    else:
                        try:
                            os.killpg(process.pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                    if isinstance(error, KeyboardInterrupt):
                        raise
                    raise RenderError(
                        f"{Path(args[0]).name} timed out. Log: {log_path}"
                    ) from error
        except OSError as error:
            raise RenderError(
                f"Could not run {Path(args[0]).name}: {error}. Log: {log_path}"
            ) from error
    if status != 0:
        with log_path.open("rb") as stream:
            stream.seek(max(0, log_path.stat().st_size - 2400))
            detail = stream.read().decode("utf-8", errors="replace").strip()
        raise RenderError(
            f"{Path(args[0]).name} failed (exit {status}). Log: {log_path}\n{detail}"
        )
    log_path.unlink(missing_ok=True)


def _model_payload(ir: dict, root: Path) -> dict[str, str]:
    result = {}
    references = {
        element["asset"]
        for scene in ir["scenes"]
        for element in scene["elements"]
        if element["type"] == "model.3d"
    }
    size = 0
    for asset in ir["assets"]:
        if asset["id"] not in references:
            continue
        model = (root / asset["path"]).resolve()
        if not model.is_relative_to(root) or model.suffix.lower() not in (
            ".glb",
            ".gltf",
        ):
            raise ValidationError(
                f"Model path must resolve to a GLB or glTF inside the project: {asset['path']}."
            )
        content = read_model(model)
        size += len(content)
        if size > 64 * 1024**2:
            raise RenderError(
                "The composition exceeds the total model data budget of 64 MiB."
            )
        if sha256(content).hexdigest() != asset.get("sha256"):
            raise ValidationError(
                f"Model file no longer matches its registered digest: {asset['path']}."
            )
        result[asset["id"]] = b64encode(content).decode("ascii")
    return result


def render(
    ir: SceneIR,
    output: str | Path,
    *,
    root: Path,
    quality: str = "standard",
    format: str = "mp4",
    overwrite: bool = False,
    progress: Callable[[str], None] | None = None,
) -> Path:
    """Render a video or numbered PNG sequence with the installed runtime."""
    if format not in ("mp4", "png") or quality not in ("draft", "standard", "high"):
        raise ValidationError(
            "Use format mp4 or png and quality draft, standard or high."
        )
    target = Path(output).absolute()
    if format == "mp4" and target.suffix.lower() != ".mp4":
        raise ValidationError("MP4 output path must end in .mp4.")
    if (target.exists() or target.is_symlink()) and (not overwrite or format == "png"):
        raise FileExistsError(f"Output already exists: {target}")
    node, runtime = renderer_command()
    encoder, probe = executable("ffmpeg"), executable("ffprobe")
    if format == "mp4" and (not encoder or not probe):
        raise DependencyError("MP4 output requires FFmpeg with libx264 and FFprobe.")
    document = ir.to_dict()
    if document["audio_tracks"]:
        raise RenderError(
            "The current Motion Canvas adapter does not yet support audio tracks."
        )
    project = document["project"]
    if quality == "draft":
        # Preserve authored coordinates, font sizes, and framing. Downscale during encoding.
        output_width, output_height = (
            max(2, project[key] // 4 * 2) for key in ("width", "height")
        )
    else:
        output_width, output_height = project["width"], project["height"]
    if format == "png":
        output_width, output_height = project["width"], project["height"]
    fps, frames = project["fps"], ir.duration_frames
    if frames > 43200:
        raise RenderError("The renderer supports up to 43,200 frames per composition.")
    payload = {
        "ir": document,
        "assets": _model_payload(document, root),
        "frames": frames,
    }
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".vectofable-render-", dir=target.parent) as folder:
        staging = Path(folder)
        source = staging / "job.json"
        source.write_text(
            json.dumps(payload, ensure_ascii=False, allow_nan=False), encoding="utf-8"
        )
        if progress:
            progress("Rendering Motion Canvas frames")
        _run(
            [node, "runner.mjs", str(source), str(staging)],
            cwd=runtime,
            timeout=max(120, frames * 2),
        )
        if format == "png":
            (staging / "frames").rename(target)
            return target
        assert encoder and probe
        if progress:
            progress("Encoding and verifying MP4")
        candidate = staging / "encoded.mp4"
        args = [
            encoder,
            "-hide_banner",
            "-loglevel",
            "error",
            "-framerate",
            str(fps),
            "-i",
            str(staging / "frames" / "%06d.png"),
            "-an",
        ]
        if (output_width, output_height) != (project["width"], project["height"]):
            args.extend(["-vf", f"scale={output_width}:{output_height}"])
        args.extend(
            [
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-crf",
                {"draft": "25", "standard": "20", "high": "16"}[quality],
                "-movflags",
                "+faststart",
                str(candidate),
            ]
        )
        _run(args, cwd=staging, timeout=max(120, frames))
        _verify(probe, candidate, output_width, output_height, fps, frames)
        if overwrite:
            os.replace(candidate, target)
        else:
            os.link(candidate, target)
    return target


def _verify(
    probe: str, candidate: Path, width: int, height: int, fps: int, frames: int
) -> None:
    try:
        result = subprocess.run(
            [
                probe,
                "-v",
                "error",
                "-show_streams",
                "-show_format",
                "-of",
                "json",
                str(candidate),
            ],
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        )
        document = json.loads(result.stdout)
        [stream] = document["streams"]
        duration = float(document["format"]["duration"])
        if (
            stream["codec_name"],
            stream["width"],
            stream["height"],
            stream["avg_frame_rate"],
            int(stream["nb_frames"]),
        ) != ("h264", width, height, f"{fps}/1", frames) or not abs(
            duration - frames / fps
        ) <= 1 / fps:
            raise ValueError(
                "unexpected stream dimensions, codec, frame rate, frame count or duration"
            )
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as error:
        raise RenderError(
            f"FFprobe did not validate the encoded MP4: {error}"
        ) from error
