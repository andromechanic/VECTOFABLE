"""Output dimensions, frame rate, and visual defaults."""

import re
from dataclasses import dataclass
from math import isfinite
from typing import ClassVar, Literal, TypedDict, Unpack

from .errors import ValidationError

ThemeName = Literal["editorial_light", "studio_dark", "chalkboard"]
ColorSpace = Literal["srgb", "display-p3"]


class _ConfigOptions(TypedDict, total=False):
    width: int
    height: int
    fps: int
    background: str | None
    theme: ThemeName
    safe_margins: float
    color_space: ColorSpace
    seed: int | None


@dataclass(frozen=True, slots=True)
class RenderConfig:
    """Configure an output frame. Safe margins are a fraction of each axis."""

    width: int = 1920
    height: int = 1080
    fps: int = 30
    background: str | None = None
    theme: ThemeName = "editorial_light"
    safe_margins: float = 0.08
    color_space: ColorSpace = "srgb"
    seed: int | None = None

    _PRESETS: ClassVar[dict[str, tuple[int, int]]] = {
        "1080p": (1920, 1080),
        "4k": (3840, 2160),
        "vertical_1080": (1080, 1920),
        "square_1080": (1080, 1080),
    }

    def __post_init__(self) -> None:
        for name, size in (("width", self.width), ("height", self.height)):
            if type(size) is not int or not 2 <= size <= 4096 or size % 2:
                raise ValidationError(
                    f"{name} must be an even integer between 2 and 4096."
                )
        if type(self.fps) is not int or not 1 <= self.fps <= 120:
            raise ValidationError("fps must be an integer between 1 and 120.")
        if self.theme not in ("editorial_light", "studio_dark", "chalkboard"):
            raise ValidationError(f"Unknown theme {self.theme!r}.")
        if self.color_space not in ("srgb", "display-p3"):
            raise ValidationError(f"Unsupported color space {self.color_space!r}.")
        if (
            type(self.safe_margins) not in (int, float)
            or not isfinite(self.safe_margins)
            or not 0 <= self.safe_margins < 0.5
        ):
            raise ValidationError("safe_margins must be a fraction from 0 up to 0.5.")
        if self.seed is not None and (
            type(self.seed) is not int or abs(self.seed) > 2**53 - 1
        ):
            raise ValidationError("seed must be a JavaScript-safe integer.")
        if self.background is not None and (
            not isinstance(self.background, str)
            or not re.fullmatch(r"#[\da-fA-F]{6}", self.background, re.ASCII)
        ):
            raise ValidationError(
                "background must be a six-digit hexadecimal color such as '#ffffff'."
            )

    @classmethod
    def preset(cls, name: str, **options: Unpack[_ConfigOptions]) -> "RenderConfig":
        """Build a standard preset or supply explicit dimensions and fps for custom output."""
        if name == "custom":
            if not {"width", "height", "fps"}.issubset(options):
                raise ValidationError(
                    "The custom preset requires width, height and fps."
                )
        elif name in cls._PRESETS:
            width, height = cls._PRESETS[name]
            options.setdefault("width", width)
            options.setdefault("height", height)
        else:
            raise ValidationError(f"Unknown render preset {name!r}.")
        return cls(**options)
