import pytest

from vectofable import ValidationError, Video
from vectofable.components import Circle, Text


def test_exception_rolls_back_scene_and_nested_scene_is_rejected():
    video = Video("Example")
    with pytest.raises(ValueError, match="abort"), video.scene("discard") as scene:
        scene.add(Circle(72))
        with (
            pytest.raises(ValidationError, match="already open"),
            video.scene("nested"),
        ):
            pass
        raise ValueError("abort")
    with video.scene("keep", duration=2) as scene:
        scene.add(Text("Safe"))
    result = video.validate().to_dict()
    assert [scene["id"] for scene in result["scenes"]] == ["scene-1"]
    assert result["scenes"][0]["name"] == "keep"
    with pytest.raises(ValidationError, match="closed"):
        scene.add(Text("Too late"))


def test_frames_sequence_and_transition():
    video = Video("Example")
    with video.scene("opening", duration=2) as scene:
        handle = scene.add(Circle(72))
        handle.move_to((32, 0), duration=0.5, at=0.1)
        handle.rotate(15, duration=0.25, with_previous=True)
        handle.scale(0.5, duration=0.25, after=0.2)
    with video.scene("second", duration=2, transition=("fade", 0.5)) as scene:
        scene.caption("A caption", duration=0.5, at=0)
    result = video.validate()
    data = result.to_dict()
    assert [event["start_frame"] for event in data["scenes"][0]["events"]] == [3, 3, 24]
    assert data["captions"] == [
        {"start_frame": 45, "end_frame": 60, "text": "A caption"}
    ]
    assert result.duration_frames == 105
