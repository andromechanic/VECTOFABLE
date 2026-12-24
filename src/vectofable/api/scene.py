"""Assemble visuals and actions on a scene-local timeline."""

from copy import deepcopy
from math import isfinite
from pathlib import Path
from typing import Any

from ..assets import ModelAsset, inspect_model
from ..assets.scene import ModelHandle, vector3
from ..components.shapes import Text
from ..core.compiler import Action, Caption, SceneSource
from ..core.config import RenderConfig
from ..core.errors import ValidationError
from ..core.ids import element_id
from ..core.registry import ACTION_PROPERTIES, registry
from ..core.time import seconds
from .elements import Element
from .handles import ElementHandle


class Scene:
    """A mutable scene while its Video.scene() context is open."""

    def __init__(
        self, source: SceneSource, index: int, config: RenderConfig, project_root: Path
    ) -> None:
        self._source = source
        self._index = index
        self._config = config
        self._project_root = project_root
        self._open = True

    def _check_open(self) -> None:
        if not self._open:
            raise ValidationError("This scene is closed.")

    def add(
        self,
        element: Element,
        *,
        position: tuple[float, float] = (0, 0),
        scale: float = 1,
        rotation: float = 0,
        z_index: int = 0,
    ) -> ElementHandle:
        """Place a registered component at coordinates relative to the frame center."""
        self._check_open()
        info = registry.get(element.type)
        if len(position) != 2 or any(
            type(v) not in (float, int) or not isfinite(v)
            for v in (*position, scale, rotation)
        ):
            raise ValidationError("Element transforms must use finite numeric values.")
        if scale <= 0 or type(z_index) is not int:
            raise ValidationError(
                "Element scale must be positive and z_index must be an integer."
            )
        id = element_id(self._index, len(self._source.elements))
        self._source.elements.append(
            {
                "id": id,
                "type": info.id,
                "props": deepcopy(element.props),
                "transform": {
                    "position": list(position),
                    "scale": scale,
                    "rotation": rotation,
                },
                "z_index": z_index,
            }
        )
        return ElementHandle(self, id, info.id)

    def add_3d(
        self,
        model: ModelAsset | str | Path,
        *,
        position: tuple[float, float, float] = (0, 0, 0),
        rotation: tuple[float, float, float] = (0, 0, 0),
        scale: float = 1,
        z_index: int = 0,
    ) -> ModelHandle:
        """Register a local GLB/glTF model and compose it with other scene elements."""
        self._check_open()
        location = model.path if isinstance(model, ModelAsset) else Path(model)
        path = (self._project_root / location).resolve()
        if not path.is_relative_to(self._project_root):
            raise ValidationError("3D asset must be inside the video project root.")
        if path.suffix.lower() not in (".glb", ".gltf"):
            raise ValidationError(
                "Convert the model to self-contained GLB or glTF before rendering."
            )
        asset = inspect_model(path)
        if isinstance(model, ModelAsset) and asset.sha256 != model.sha256:
            raise ValidationError("The 3D model changed after generation.")
        asset_id = f"model-{asset.sha256}"
        node = self.add(
            Element(
                "model.3d",
                {"position": vector3(position), "rotation": vector3(rotation)},
            ),
            scale=scale,
            z_index=z_index,
        )
        self._source.elements[-1]["asset"] = asset_id
        self._source.assets.setdefault(
            asset_id,
            {
                "id": asset_id,
                "type": "model",
                "path": path.relative_to(self._project_root).as_posix(),
                "sha256": asset.sha256,
                "metadata": asset.manifest(),
            },
        )
        return ModelHandle(self, node.id, node.type)

    def _schedule(
        self,
        target: str,
        element_type: str,
        action: str,
        duration: float,
        args: dict[str, Any],
        *,
        at: float | None = None,
        after: float | None = None,
        with_previous: bool = False,
        easing: str = "ease-in-out",
    ) -> None:
        self._check_open()
        if (
            action not in ACTION_PROPERTIES
            and action not in registry.get(element_type).actions
        ):
            raise ValidationError(
                f"Component {element_type!r} does not support {action!r}."
            )
        if sum((at is not None, after is not None, with_previous)) > 1:
            raise ValidationError("Choose one of at, after, or with_previous.")
        start = self._source.cursor
        if at is not None:
            start = seconds(at, "at")
        elif after is not None:
            start += seconds(after, "after")
        elif with_previous:
            if not self._source.actions:
                raise ValidationError("with_previous requires an earlier action.")
            start = self._source.actions[-1].start
        duration = seconds(duration, "duration")
        self._check_end(start + duration)
        self._source.actions.append(
            Action(target, action, start, duration, easing, args)
        )
        self._source.cursor = max(self._source.cursor, start + duration)

    def _check_end(self, end: float) -> None:
        if self._source.duration is not None and end - self._source.duration > 1e-9:
            raise ValidationError(
                f"Time {end:g}s exceeds scene {self._source.name!r} duration."
            )

    def title(
        self, text: str, *, at: float | None = None, size: float = 64
    ) -> ElementHandle:
        """Add a prominent title, optionally introduced at an explicit time."""
        title = self.add(
            Text(
                text,
                size=size,
                weight=750,
                max_width=self._config.width * (1 - 2 * self._config.safe_margins),
            ),
            position=(0, -self._config.height * 0.33),
        )
        return title if at is None else title.fade_in(at=at, duration=0.25)

    def subtitle(
        self, text: str, *, at: float | None = None, size: float = 36
    ) -> ElementHandle:
        """Add a smaller supporting line under a scene title."""
        subtitle = self.add(
            Text(
                text,
                size=size,
                max_width=self._config.width * (1 - 2 * self._config.safe_margins),
            ),
            position=(0, -self._config.height * 0.22),
        )
        return subtitle if at is None else subtitle.fade_in(at=at, duration=0.25)

    def caption(self, text: str, *, duration: float, at: float | None = None) -> None:
        """Add a timed caption using scene-local seconds."""
        self._check_open()
        if not isinstance(text, str) or not text.strip():
            raise ValidationError("Caption text must be nonempty.")
        start = self._source.cursor if at is None else seconds(at, "at")
        end = start + seconds(duration, "duration")
        if end <= start:
            raise ValidationError("Caption duration must be positive.")
        self._check_end(end)
        self._source.captions.append(Caption(start, end, text))
        self._source.cursor = max(self._source.cursor, end)

    def wait(self, duration: float) -> None:
        """Advance the default action cursor."""
        self._check_open()
        end = self._source.cursor + seconds(duration, "duration")
        self._check_end(end)
        self._source.cursor = end

    def mark(self, name: str, *, at: float | None = None) -> None:
        """Record a named point on the scene timeline."""
        self._check_open()
        if not name.strip() or name in self._source.markers:
            raise ValidationError(
                "Marker names must be nonempty and unique within a scene."
            )
        time = self._source.cursor if at is None else seconds(at, "at")
        self._check_end(time)
        self._source.markers[name] = time
        self._source.cursor = max(self._source.cursor, time)

    def set_background(self, color: str) -> None:
        """Override the configured background for this scene."""
        self._check_open()
        self._source.background = color
