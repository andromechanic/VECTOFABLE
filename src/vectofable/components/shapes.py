"""Visual primitives."""

from math import isfinite

from ..api.elements import Element
from ..core.errors import ValidationError


def _positive(value: float, name: str) -> float:
    if type(value) not in (int, float) or not 0 < value <= 16384 or not isfinite(value):
        raise ValidationError(f"{name} must be a positive number up to 16384.")
    return value


def Circle(radius: float = 64, *, fill: str | None = None) -> Element:
    """Create a circle with a radius in scene coordinates."""
    return Element(
        "shape.circle", {"radius": _positive(radius, "radius"), "fill": fill}
    )


def Rectangle(
    width: float, height: float, *, fill: str | None = None, radius: float = 0
) -> Element:
    """Create a rectangle with optional corner rounding."""
    width, height = _positive(width, "width"), _positive(height, "height")
    if type(radius) not in (float, int) or not 0 <= radius <= min(width, height) / 2:
        raise ValidationError("Corner radius must fit the rectangle.")
    return Element(
        "shape.rect", {"width": width, "height": height, "radius": radius, "fill": fill}
    )


def Text(
    text: str,
    *,
    size: float = 42,
    color: str | None = None,
    weight: int = 500,
    max_width: float | None = None,
) -> Element:
    """Create a text label with optional line wrapping."""
    if not isinstance(text, str) or not text.strip():
        raise ValidationError("Text must contain at least one visible character.")
    if type(weight) is not int or not 100 <= weight <= 900:
        raise ValidationError("weight must be an integer between 100 and 900.")
    return Element(
        "text",
        {
            "text": text,
            "size": _positive(size, "size"),
            "color": color,
            "weight": weight,
            "max_width": _positive(max_width, "max_width")
            if max_width is not None
            else None,
        },
    )
