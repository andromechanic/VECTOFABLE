"""Scene IR schema and domain validation."""

import json
from copy import deepcopy
from functools import lru_cache
from importlib.resources import files
from math import isfinite
from pathlib import Path, PurePosixPath
from typing import Any

from jsonschema import Draft202012Validator

from ..core.config import RenderConfig
from ..core.errors import ValidationError
from ..core.registry import ACTION_PROPERTIES, registry

SCHEMA_VERSION = "1.0.0"


class SceneIR:
    """An isolated, validated version 1 scene document."""

    def __init__(self, data: dict[str, Any]) -> None:
        _validate(data)
        self._data = deepcopy(data)

    def to_dict(self) -> dict[str, Any]:
        """Return a copy of the normalized render document."""
        return deepcopy(self._data)

    @property
    def duration_frames(self) -> int:
        return _duration(self._data["scenes"])

    def to_json(self, path: str | Path, *, overwrite: bool = False) -> Path:
        """Write the IR as UTF-8 JSON."""
        target = Path(path)
        with target.open(
            "w" if overwrite else "x", encoding="utf-8", newline="\n"
        ) as stream:
            json.dump(self._data, stream, indent=2, ensure_ascii=False, allow_nan=False)
            stream.write("\n")
        return target

    @classmethod
    def from_json(cls, path: str | Path) -> "SceneIR":
        """Read and validate a UTF-8 scene document."""
        try:
            with Path(path).open(encoding="utf-8") as stream:
                return cls(json.load(stream, object_pairs_hook=_unique_keys))
        except (OSError, ValueError) as error:
            if isinstance(error, ValidationError):
                raise
            raise ValidationError(
                f"Could not read Scene IR at {path}: {error}"
            ) from error


def _unique_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValidationError("Scene JSON contains duplicate object keys.")
    return result


def validate_ir(data: dict[str, Any]) -> SceneIR:
    """Check the schema, renderer whitelist, and cross-field constraints."""
    return SceneIR(data)


@lru_cache(maxsize=1)
def _validator() -> Draft202012Validator:
    schema = json.loads(
        files("vectofable.ir")
        .joinpath("schema/scene-ir-v1.schema.json")
        .read_text(encoding="utf-8")
    )
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def _json_values(value: Any, depth: int = 0) -> None:
    if depth > 64:
        raise ValidationError("JSON exceeds the maximum scene nesting depth of 64.")
    if value is None or type(value) in (bool, str):
        return
    if (
        type(value) is int
        and abs(value) <= 2**53 - 1
        or type(value) is float
        and isfinite(value)
    ):
        return
    if isinstance(value, dict) and all(isinstance(key, str) for key in value):
        for item in value.values():
            _json_values(item, depth + 1)
    elif isinstance(value, list):
        for item in value:
            _json_values(item, depth + 1)
    else:
        raise ValidationError(
            "Scene IR data must contain JSON values and finite, JavaScript-safe numbers."
        )


def asset_path(path: str) -> PurePosixPath:
    """Accept relative portable asset paths and reject traversal."""
    parsed = PurePosixPath(path)
    if (
        "\\" in path
        or ":" in path
        or "\x00" in path
        or any(p in ("", ".", "..") for p in path.split("/"))
    ):
        raise ValidationError(
            f"Asset path must be relative to the project and cannot traverse: {path!r}."
        )
    return parsed


def _duration(scenes: list[dict[str, Any]]) -> int:
    return sum(
        scene["duration_frames"] - scene.get("transition", {}).get("duration_frames", 0)
        for scene in scenes
    )


def _validate(data: dict[str, Any]) -> None:
    _json_values(data)
    errors = next(_validator().iter_errors(data), None)
    if errors is not None:
        location = ".".join(map(str, errors.absolute_path)) or "scene document"
        raise ValidationError(f"{location}: {errors.message}")
    RenderConfig(
        **{key: value for key, value in data["project"].items() if key != "title"}
    )

    ids: set[str] = set()

    def register(item: dict[str, Any]) -> None:
        if item["id"] in ids:
            raise ValidationError(f"Duplicate ID {item['id']!r}.")
        ids.add(item["id"])

    assets = {}
    for asset in data["assets"]:
        register(asset)
        asset_path(asset["path"])
        assets[asset["id"]] = asset["type"]

    previous_duration = 0
    for scene in data["scenes"]:
        register(scene)
        duration = scene["duration_frames"]
        overlap = scene.get("transition", {}).get("duration_frames", 0)
        if overlap and (overlap >= duration or overlap >= previous_duration):
            raise ValidationError(
                f"Transition must fit both adjacent scenes: {scene['name']!r}."
            )
        previous_duration = duration
        elements = {}
        for element in scene["elements"]:
            register(element)
            elements[element["id"]] = registry.get(element["type"])
            if "asset" in element and element["asset"] not in assets:
                raise ValidationError(f"Unknown asset {element['asset']!r}.")
            if element["type"] == "model.3d":
                if assets.get(element.get("asset")) != "model":
                    raise ValidationError(
                        "A 3D element requires a registered model asset."
                    )
                for name in ("position", "rotation"):
                    _validate_vector3(element["props"].get(name))
        ends: dict[tuple[str, str], int] = {}
        for event in sorted(scene["events"], key=lambda event: event["start_frame"]):
            target, action = event["target"], event["action"]
            if target not in elements:
                raise ValidationError(
                    f"Unknown event target {target!r} in {scene['name']!r}."
                )
            if (
                action not in ACTION_PROPERTIES
                and action not in elements[target].actions
            ):
                raise ValidationError(
                    f"Unsupported action {action!r} for {elements[target].id!r}."
                )
            start = event["start_frame"]
            end = start + event["duration_frames"]
            if end > duration or start >= duration:
                raise ValidationError(
                    f"Event {action!r} exceeds scene {scene['name']!r}."
                )
            if start == end and action not in {
                "emote",
                "highlight",
                "show_activations",
                "pose",
            }:
                raise ValidationError(f"Action {action!r} requires at least one frame.")
            key = (target, ACTION_PROPERTIES.get(action, action))
            if start < ends.get(key, 0):
                raise ValidationError(f"Overlapping {key[1]!r} events on {target!r}.")
            ends[key] = end
            _validate_action(action, event["args"])
        if any(marker["frame"] > duration for marker in scene.get("markers", [])):
            raise ValidationError(f"A marker exceeds scene {scene['name']!r}.")

    total_frames = _duration(data["scenes"])
    for track in data["audio_tracks"]:
        if (
            assets.get(track["asset"]) != "audio"
            or track["start_frame"] >= total_frames
        ):
            raise ValidationError(
                "Audio track references an unknown asset or starts after the video."
            )
        if not -80 <= track["gain_db"] <= 24 or track.get(
            "trim_end_frame", float("inf")
        ) <= track.get("trim_start_frame", 0):
            raise ValidationError("Audio track gain or trim range is invalid.")
    for caption in data["captions"]:
        if not caption["start_frame"] < caption["end_frame"] <= total_frames:
            raise ValidationError(
                "Caption boundaries must fit the video and have positive duration."
            )


def _validate_action(action: str, arguments: dict[str, Any]) -> None:
    if action in ("move_3d", "rotate_3d", "camera_3d"):
        vector = _validate_vector3(arguments.get("value"))
        if action == "camera_3d" and not (
            -85 <= vector[1] <= 85 and 0.1 <= vector[2] <= 8
        ):
            raise ValidationError(
                "Camera elevation or zoom is outside its supported range."
            )
    if action == "light_3d":
        intensity = arguments.get("value")
        if (
            not isinstance(intensity, (int, float))
            or isinstance(intensity, bool)
            or not 0 <= intensity <= 10
        ):
            raise ValidationError("Light intensity must be between 0 and 10.")
    if action in {"enter", "exit"} and arguments.get("direction") not in (
        "left",
        "right",
        "top",
        "bottom",
    ):
        raise ValidationError(f"Invalid {action} direction.")
    if action == "move_to" and (
        not isinstance(arguments.get("position"), list)
        or len(arguments["position"]) != 2
        or any(
            type(coordinate) not in (float, int) for coordinate in arguments["position"]
        )
    ):
        raise ValidationError("move_to requires two numeric coordinates.")
    if action in {"scale", "rotate"} and type(arguments.get("value")) not in (
        int,
        float,
    ):
        raise ValidationError(f"{action} requires a numeric value.")
    if action == "scale" and arguments["value"] <= 0:
        raise ValidationError("scale must be positive.")


def _validate_vector3(value: Any) -> list[float]:
    if (
        not isinstance(value, list)
        or len(value) != 3
        or any(
            type(item) not in (int, float) or abs(item) > 1_000_000 for item in value
        )
    ):
        raise ValidationError("Expected a 3D vector with three numeric coordinates.")
    return value
