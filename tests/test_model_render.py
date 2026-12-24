import json
import os
import subprocess
from pathlib import Path

import pytest

from vectofable import RenderConfig, RenderError, Video
from vectofable.assets import Sculta, inspect_model
from vectofable.render.runtime import executable

pytestmark = pytest.mark.skipif(
    not os.environ.get("SCULTA_BIN") or not os.environ.get("VECTOFABLE_TEST_RENDER"),
    reason="Set SCULTA_BIN and VECTOFABLE_TEST_RENDER to exercise native 3D rendering.",
)

_SCRIPT = (
    "base = box(2, 0.5, 1) | color(0.2, 0.7, 0.8)\ntop = sphere(0.5) | move(0, 0, 1.1)"
)


def _video(root: Path, model: Path) -> Video:
    video = Video(
        "Motion Canvas and Sculta",
        RenderConfig(width=320, height=180, fps=12),
        project_root=root,
    )
    with video.scene("Original model", duration=2) as scene:
        scene.title("Model", size=18)
        handle = scene.add_3d(model)
        handle.rotate_3d((0, 140, 0), at=0, duration=2)
        handle.orbit_camera(azimuth=25, elevation=20, zoom=1.2, at=0, duration=2)
        handle.light(1.8, at=0, duration=2)
    return video


@pytest.mark.parametrize("extension", ["glb", "gltf"])
def test_model_scene_renders_to_mp4(tmp_path, extension):
    model = Sculta().generate(_SCRIPT, tmp_path / f"two parts.{extension}")
    video = _video(tmp_path, model.path)
    path = video.render(tmp_path / "animation.mp4")
    probe = executable("ffprobe")
    assert probe
    report = subprocess.check_output(
        [
            probe,
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_streams",
            "-of",
            "json",
            str(path),
        ],
        text=True,
    )
    [stream] = json.loads(report)["streams"]
    assert (stream["width"], stream["height"], stream["nb_frames"]) == (320, 180, "24")
    encoder = executable("ffmpeg")
    assert encoder
    motion = subprocess.check_output(
        [encoder, "-v", "error", "-i", str(path), "-f", "framemd5", "-"], text=True
    )
    hashes = [
        row.rsplit(",", 1)[-1].strip()
        for row in motion.splitlines()
        if not row.startswith("#")
    ]
    assert len(set(hashes)) > 12


def test_renderer_rejects_model_requiring_unavailable_decoder(tmp_path):
    model = Sculta().generate(_SCRIPT, tmp_path / "compressed.gltf")
    document = json.loads(model.path.read_text(encoding="utf-8"))
    document["extensionsUsed"] = document["extensionsRequired"] = [
        "KHR_draco_mesh_compression"
    ]
    document["meshes"][0]["primitives"][0]["extensions"] = {
        "KHR_draco_mesh_compression": {"bufferView": 0, "attributes": {"POSITION": 0}}
    }
    model.path.write_text(json.dumps(document), encoding="utf-8")
    asset = inspect_model(model.path)
    video = _video(tmp_path, asset.path)
    target = tmp_path / "broken.mp4"
    with pytest.raises(RenderError, match="Renderer could not import 3D asset"):
        video.render(target)
    assert not target.exists()
