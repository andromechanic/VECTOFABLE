import json
import os
import subprocess

import pytest

from vectofable import Video
from vectofable.assets import Sculta, ScultaError, inspect_model, recipes
from vectofable.core.errors import ValidationError


def test_missing(monkeypatch):
    monkeypatch.delenv("SCULTA_BIN", raising=False)
    monkeypatch.setattr("shutil.which", lambda _: None)
    assert not Sculta().is_available()
    with pytest.raises(ScultaError, match="Install"):
        Sculta().version()


@pytest.fixture
def adapter(tmp_path, monkeypatch):
    binary = tmp_path / "Sculta tool.exe"
    binary.touch()
    adapter = Sculta(binary, timeout=1)

    def process(args, **kwargs):
        return subprocess.CompletedProcess(args, 0, "sculta 0.5.0\n", "")

    monkeypatch.setattr(subprocess, "run", process)
    return adapter


def test_version(adapter):
    assert adapter.is_available()
    assert adapter.version() == "0.5.0"


def test_unsupported(adapter, monkeypatch):
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda args, **_: subprocess.CompletedProcess(args, 0, "sculta 0.6.0", ""),
    )
    assert not adapter.is_available()
    with pytest.raises(ScultaError, match="Unsupported"):
        adapter.version()


@pytest.mark.parametrize("code", [2, 3, 4])
def test_errors_preserve_cli_diagnostic(adapter, monkeypatch, tmp_path, code):
    def process(args, **kwargs):
        if args[-1] == "--version":
            return subprocess.CompletedProcess(args, 0, "sculta 0.5.0", "")
        return subprocess.CompletedProcess(args, code, "", "sculta diagnostic marker")

    monkeypatch.setattr(subprocess, "run", process)
    with pytest.raises(ScultaError, match="sculta diagnostic marker"):
        adapter.generate("shape = sphere(1)", tmp_path / "model.glb")
    assert not (tmp_path / "model.glb").exists()


def test_missing_output(adapter, tmp_path):
    with pytest.raises(ScultaError, match="no output"):
        adapter.generate("shape = sphere(1)", tmp_path / "model.glb")


def test_timeout(adapter, monkeypatch, tmp_path):
    def process(args, **kwargs):
        if args[-1] == "--version":
            return subprocess.CompletedProcess(args, 0, "sculta 0.5.0", "")
        raise subprocess.TimeoutExpired(args, kwargs["timeout"])

    monkeypatch.setattr(subprocess, "run", process)
    with pytest.raises(ScultaError, match="timed out"):
        adapter.generate("shape = sphere(1)", tmp_path / "model.glb")


def test_rejects_file_operations(adapter, tmp_path):
    with pytest.raises(ValidationError, match="Unsupported"):
        adapter.generate('shape = load("secrets.glb")', tmp_path / "model.glb")


def test_corrupt_glb(tmp_path):
    path = tmp_path / "bad.glb"
    path.write_bytes(b"glTFbad")
    with pytest.raises(ValidationError, match="GLB"):
        inspect_model(path)


@pytest.mark.skipif(
    not os.environ.get("SCULTA_BIN"), reason="Set SCULTA_BIN to run native integration"
)
@pytest.mark.parametrize(
    "recipe",
    [
        recipes.neural_network,
        recipes.coordinate_study,
        recipes.solid_gallery,
        recipes.stack_and_heap,
        recipes.transformer_attention,
        recipes.embedding_space,
    ],
)
def test_native_recipes_generate_meshes(recipe, tmp_path):
    asset = Sculta().generate(recipe(), tmp_path / "lesson.glb")
    assert len(asset.parts) > 2


@pytest.mark.skipif(
    not os.environ.get("SCULTA_BIN"), reason="Set SCULTA_BIN to run native integration"
)
def test_native_multipart_units_and_preview(tmp_path):
    sculta = Sculta()
    script = 'base = box(1,2,3) | group("assembly")\ntip = sphere(1) | move(0, 0, 5) | group("assembly")'
    for suffix in ("glb", "gltf", "obj"):
        exported = sculta.generate(script, tmp_path / f"parts.{suffix}", unit="cm")
        assert set(exported.parts) == {"base", "tip"}
    glb = tmp_path / "parts.glb"
    manifest = inspect_model(glb).manifest()
    assert {"name": "assembly", "children": ["base", "tip"]} in manifest["groups"]
    assert manifest["unit"] == "m" and manifest["up_axis"] == "y"
    assert (
        sculta.preview(script, tmp_path / "preview.png", size=256).stat().st_size > 100
    )
    report = sculta.inspect(glb)
    assert report["invariants"]["bbox_max"][2] == pytest.approx(0.06)
    obj = sculta.convert(glb, tmp_path / "converted.obj", to_unit="cm", to_up="z")
    assert obj.parts
    assert obj.up_axis == "z"
    y_up = sculta.convert(glb, tmp_path / "converted-y.obj", to_unit="cm", to_up="y")
    assert y_up.up_axis == "y"
    xyz = [
        tuple(map(float, line.split()[1:4]))
        for line in y_up.path.read_text(encoding="utf-8").splitlines()
        if line.startswith("v ")
    ]
    assert max(y for _, y, _ in xyz) == pytest.approx(6)
    video = Video("Registration", project_root=tmp_path)
    with video.scene("view", duration=2) as scene:
        scene.add_3d(glb).rotate_3d((0, 180, 0), duration=2)
    ir = video.validate().to_dict()
    assert ir["assets"][0]["path"] == "parts.glb"
    assert ir["scenes"][0]["elements"][0]["asset"] == ir["assets"][0]["id"]
    assert json.loads(json.dumps(manifest)) == manifest
