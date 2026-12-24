from copy import deepcopy

import pytest

from vectofable import ValidationError
from vectofable.core.time import to_frame
from vectofable.ir import SceneIR, validate_ir


@pytest.fixture
def data():
    return {
        "schema_version": "1.0.0",
        "project": {
            "title": "Example",
            "width": 640,
            "height": 360,
            "fps": 24,
            "theme": "editorial_light",
            "background": None,
            "safe_margins": 0.08,
            "color_space": "srgb",
            "seed": None,
        },
        "assets": [],
        "audio_tracks": [],
        "captions": [],
        "metadata": {},
        "scenes": [
            {
                "id": "scene-1",
                "name": "Opening",
                "duration_frames": 48,
                "elements": [
                    {
                        "id": "element-1",
                        "type": "shape.circle",
                        "props": {"radius": 30},
                        "transform": {"position": [0, 0], "scale": 1, "rotation": 0},
                        "z_index": 0,
                    }
                ],
                "events": [
                    {
                        "target": "element-1",
                        "action": "move_to",
                        "start_frame": 0,
                        "duration_frames": 24,
                        "easing": "ease-in-out",
                        "args": {"position": [75, 0]},
                    }
                ],
            }
        ],
    }


def test_valid_round_trip(data, tmp_path):
    result = validate_ir(data)
    path = tmp_path / "scene.json"
    result.to_json(path)
    assert SceneIR.from_json(path).to_dict() == data
    assert result.duration_frames == 48
    data["scenes"][0]["name"] = "Mutation"
    assert result.to_dict()["scenes"][0]["name"] == "Opening"


@pytest.mark.parametrize(
    "case",
    [
        "version",
        "duplicate",
        "action",
        "duration",
        "overflow",
        "nan",
        "asset",
        "traversal",
    ],
)
def test_invalid_scenes(case, data):
    scene = data["scenes"][0]
    element = scene["elements"][0]
    event = scene["events"][0]
    if case == "version":
        data["schema_version"] = "2.0.0"
    elif case == "duplicate":
        scene["elements"].append(deepcopy(element))
    elif case == "action":
        event["action"] = "unknown"
    elif case == "duration":
        scene["duration_frames"] = -1
    elif case == "overflow":
        event["duration_frames"] = 49
    elif case == "nan":
        element["props"]["radius"] = float("nan")
    elif case == "asset":
        element["asset"] = "unknown"
    else:
        data["assets"].append(
            {"id": "asset-1", "type": "audio", "path": "../missing.wav"}
        )
    with pytest.raises(ValidationError):
        validate_ir(data)


def test_frame_quantization():
    assert to_frame(0.05, 30) == 2
    assert to_frame(0.15, 30) == 5
    with pytest.raises(ValidationError):
        to_frame(float("inf"), 30)
