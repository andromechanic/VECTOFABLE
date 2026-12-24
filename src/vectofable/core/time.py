"""Quantize public seconds with the same rule on all platforms."""

from decimal import ROUND_HALF_UP, Decimal
from math import isfinite

from .errors import ValidationError


def seconds(value: float, field: str = "time") -> float:
    """Validate a finite, nonnegative time representable in the scene IR."""
    if (
        type(value) not in (int, float)
        or value < 0
        or value > 1_000_000
        or not isfinite(value)
    ):
        raise ValidationError(
            f"{field} must be a finite number between 0 and 1000000 seconds."
        )
    return float(value)


def to_frame(value: float, fps: int) -> int:
    """Round to the nearest frame, rounding exact ties up."""
    return int(
        (Decimal(str(seconds(value))) * fps).to_integral_value(rounding=ROUND_HALF_UP)
    )
