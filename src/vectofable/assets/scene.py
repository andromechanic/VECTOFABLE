"""A Vectofable timeline handle for a 3D model."""

from math import isfinite
from typing import Unpack

from ..api.handles import ElementHandle, Schedule
from ..core.errors import ValidationError


def vector3(value: tuple[float, float, float]) -> list[float]:
    if (
        not isinstance(value, (list, tuple))
        or len(value) != 3
        or any(
            type(component) not in (int, float)
            or abs(component) > 1_000_000
            or not isfinite(component)
            for component in value
        )
    ):
        raise ValidationError("Expected three finite 3D coordinates.")
    return list(value)


class ModelHandle(ElementHandle):
    """Animate an imported model on the scene timeline."""

    def move_3d(
        self,
        position: tuple[float, float, float],
        *,
        duration: float = 0.6,
        **timing: Unpack[Schedule],
    ) -> "ModelHandle":
        """Move to a point in the model's relative stage coordinates."""
        self._add("move_3d", duration, {"value": vector3(position)}, **timing)
        return self

    def rotate_3d(
        self,
        angles: tuple[float, float, float],
        *,
        duration: float = 0.6,
        **timing: Unpack[Schedule],
    ) -> "ModelHandle":
        """Animate XYZ Euler angles in degrees."""
        self._add("rotate_3d", duration, {"value": vector3(angles)}, **timing)
        return self

    def orbit_camera(
        self,
        *,
        azimuth: float,
        elevation: float,
        zoom: float = 1,
        duration: float = 0.6,
        **timing: Unpack[Schedule],
    ) -> "ModelHandle":
        """Animate the camera orbit and zoom for this 3D layer."""
        values = vector3((azimuth, elevation, zoom))
        if not -85 <= elevation <= 85 or not 0.1 <= zoom <= 8:
            raise ValidationError(
                "Camera elevation must be ±85 degrees and zoom must be 0.1–8."
            )
        self._add("camera_3d", duration, {"value": values}, **timing)
        return self

    def light(
        self, intensity: float, *, duration: float = 0.6, **timing: Unpack[Schedule]
    ) -> "ModelHandle":
        """Animate the directional light intensity."""
        if type(intensity) not in (float, int) or not 0 <= intensity <= 10:
            raise ValidationError("Light intensity must be between 0 and 10.")
        self._add("light_3d", duration, {"value": intensity}, **timing)
        return self
