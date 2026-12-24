"""Schedule animation on an element placed in a scene."""

from typing import TYPE_CHECKING, Any, TypedDict, Unpack

if TYPE_CHECKING:
    from .scene import Scene


class Schedule(TypedDict, total=False):
    at: float
    after: float
    with_previous: bool
    easing: str


class ElementHandle:
    """Animate a placed element without drawing as the script executes."""

    def __init__(self, scene: "Scene", id: str, type: str) -> None:
        self._scene = scene
        self.id = id
        self.type = type

    def _add(
        self,
        name: str,
        duration: float,
        args: dict[str, Any],
        **timing: Unpack[Schedule],
    ) -> "ElementHandle":
        self._scene._schedule(self.id, self.type, name, duration, args, **timing)
        return self

    def enter(
        self, *, from_: str = "left", duration: float = 0.6, **timing: Unpack[Schedule]
    ) -> "ElementHandle":
        """Glide in from a direction."""
        return self._add("enter", duration, {"direction": from_}, **timing)

    def exit(
        self, *, to: str = "right", duration: float = 0.6, **timing: Unpack[Schedule]
    ) -> "ElementHandle":
        """Glide out toward a direction."""
        return self._add("exit", duration, {"direction": to}, **timing)

    def move_to(
        self,
        position: tuple[float, float],
        *,
        duration: float = 0.6,
        **timing: Unpack[Schedule],
    ) -> "ElementHandle":
        """Move toward scene coordinates."""
        return self._add("move_to", duration, {"position": list(position)}, **timing)

    def scale(
        self, value: float, *, duration: float = 0.6, **timing: Unpack[Schedule]
    ) -> "ElementHandle":
        """Animate toward an absolute scale factor."""
        return self._add("scale", duration, {"value": value}, **timing)

    def rotate(
        self, angle: float, *, duration: float = 0.6, **timing: Unpack[Schedule]
    ) -> "ElementHandle":
        """Animate toward an absolute angle in degrees."""
        return self._add("rotate", duration, {"value": angle}, **timing)

    def fade_in(
        self, *, duration: float = 0.4, **timing: Unpack[Schedule]
    ) -> "ElementHandle":
        """Fade from transparent to fully visible."""
        return self._add("fade_in", duration, {}, **timing)

    def fade_out(
        self, *, duration: float = 0.4, **timing: Unpack[Schedule]
    ) -> "ElementHandle":
        """Fade from fully visible to transparent."""
        return self._add("fade_out", duration, {}, **timing)
