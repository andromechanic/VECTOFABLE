"""Stable component identifiers shared with the renderer."""

from dataclasses import asdict, dataclass
from typing import Any

from .errors import ValidationError


@dataclass(frozen=True, slots=True)
class ComponentInfo:
    """Catalog entry for an authoring component."""

    id: str
    category: str
    description: str
    actions: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


ACTION_PROPERTIES = {
    "enter": "visibility",
    "exit": "visibility",
    "fade_in": "visibility",
    "fade_out": "visibility",
    "move_to": "position",
    "scale": "scale",
    "rotate": "rotation",
}

MODEL_ACTIONS = ("move_3d", "rotate_3d", "camera_3d", "light_3d")


class ComponentRegistry:
    """Look up component metadata and permitted component-specific actions."""

    def __init__(self, entries: tuple[ComponentInfo, ...]) -> None:
        self._entries = {entry.id: entry for entry in entries}
        if len(entries) != len(self._entries):
            raise ValueError("Duplicate registry entries.")

    def get(self, component_id: str) -> ComponentInfo:
        """Resolve a canonical ID or raise a validation error."""
        try:
            return self._entries[component_id]
        except KeyError as error:
            raise ValidationError(f"Unknown component {component_id!r}.") from error

    def list(self, category: str | None = None) -> tuple[ComponentInfo, ...]:
        """List registered components, optionally filtered by category."""
        return tuple(
            entry
            for entry in self._entries.values()
            if category is None or entry.category == category
        )


registry = ComponentRegistry(
    (
        ComponentInfo("shape.circle", "motion", "A filled or outlined circle."),
        ComponentInfo(
            "shape.rect", "motion", "A rectangle with optional rounded corners."
        ),
        ComponentInfo("text", "motion", "A text label, title, or subtitle."),
        ComponentInfo("model.3d", "3d", "A self-contained glTF model.", MODEL_ACTIONS),
    )
)
