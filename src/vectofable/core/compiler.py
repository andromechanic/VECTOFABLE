"""Convert authored seconds to scene IR frame boundaries."""

from dataclasses import asdict, dataclass, field
from typing import Any

from .._version import __version__
from ..ir import SceneIR, validate_ir
from ..ir.models import SCHEMA_VERSION
from .config import RenderConfig
from .ids import scene_id
from .time import to_frame


@dataclass(frozen=True, slots=True)
class Action:
    target: str
    name: str
    start: float
    duration: float
    easing: str
    args: dict[str, Any]


@dataclass(frozen=True, slots=True)
class Caption:
    start: float
    end: float
    text: str


@dataclass(slots=True)
class SceneSource:
    name: str
    duration: float | None
    background: str | None = None
    transition: tuple[str, float] | None = None
    elements: list[dict[str, Any]] = field(default_factory=list)
    actions: list[Action] = field(default_factory=list)
    captions: list[Caption] = field(default_factory=list)
    markers: dict[str, float] = field(default_factory=dict)
    cursor: float = 0.0
    assets: dict[str, dict[str, Any]] = field(default_factory=dict)


def compile_video(
    title: str,
    config: RenderConfig,
    sources: list[SceneSource],
    *,
    assets: list[dict[str, Any]] | None = None,
    tracks: list[dict[str, Any]] | None = None,
) -> SceneIR:
    """Compile scene content, transitions, and caption times to frame indices."""
    fps = config.fps
    scenes: list[dict[str, Any]] = []
    captions: list[dict[str, Any]] = []
    video_start = 0
    registered = {asset["id"]: asset for asset in assets or []}
    for index, source in enumerate(sources):
        for asset_id, asset in source.assets.items():
            registered.setdefault(asset_id, asset)
        events = []
        for action in sorted(source.actions, key=lambda item: item.start):
            start = to_frame(action.start, fps)
            end = to_frame(action.start + action.duration, fps)
            events.append(
                {
                    "target": action.target,
                    "action": action.name,
                    "start_frame": start,
                    "duration_frames": end - start,
                    "easing": action.easing,
                    "args": action.args,
                }
            )
        scene_duration = to_frame(
            source.duration
            if source.duration is not None
            else max(source.cursor, 1 / fps),
            fps,
        )
        scene = {
            "id": scene_id(index),
            "name": source.name,
            "duration_frames": scene_duration,
            "elements": source.elements,
            "events": events,
        }
        if source.background is not None:
            scene["background"] = source.background
        if source.transition is not None:
            kind, seconds = source.transition
            overlap = to_frame(seconds, fps)
            scene["transition"] = {"type": kind, "duration_frames": overlap}
            video_start -= overlap
        if source.markers:
            scene["markers"] = [
                {"name": name, "frame": to_frame(time, fps)}
                for name, time in source.markers.items()
            ]
        for cue in source.captions:
            captions.append(
                {
                    "start_frame": video_start + to_frame(cue.start, fps),
                    "end_frame": video_start + to_frame(cue.end, fps),
                    "text": cue.text,
                }
            )
        scenes.append(scene)
        video_start += scene_duration
    return validate_ir(
        {
            "schema_version": SCHEMA_VERSION,
            "project": {"title": title, **asdict(config)},
            "scenes": scenes,
            "assets": list(registered.values()),
            "audio_tracks": tracks or [],
            "captions": sorted(captions, key=lambda cue: cue["start_frame"]),
            "metadata": {"authoring_version": __version__},
        }
    )
