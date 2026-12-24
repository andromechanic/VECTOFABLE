import json

from vectofable.cli.main import main
from vectofable.render import runtime


def test_doctor_is_read_only_with_missing_tools(monkeypatch, tmp_path, capsys):
    cache = tmp_path / "missing cache"
    monkeypatch.setenv("VECTOFABLE_CACHE_DIR", str(cache))
    for tool_override in ("FFMPEG", "FFPROBE", "SCULTA_BIN"):
        monkeypatch.delenv(tool_override, raising=False)
    monkeypatch.setattr(runtime.shutil, "which", lambda _: None)
    assert main(["doctor", "--json"]) == 1
    rows = {item["name"]: item for item in json.loads(capsys.readouterr().out)}
    assert rows["node"]["status"] == "error"
    assert rows["ffmpeg"]["status"] == "error"
    assert rows["manim"]["status"] != "error"
    assert rows["sculta"]["status"] == "optional"
    assert not cache.exists()


def test_init_never_overwrites_a_project(tmp_path, capsys):
    path = tmp_path / "project λ"
    assert main(["init", str(path)]) == 0
    authoring_script = path / "video.py"
    authoring_script.write_text("# own script", encoding="utf-8")
    assert main(["init", str(path)]) == 1
    assert authoring_script.read_text(encoding="utf-8") == "# own script"
    assert "exists" in capsys.readouterr().err


def test_components_catalog(capsys):
    assert main(["list", "components", "--category", "motion", "--json"]) == 0
    assert any(
        item["id"] == "shape.circle" for item in json.loads(capsys.readouterr().out)
    )
