"""Author educational videos with Vectofable."""

from ._version import __version__
from .api.handles import ElementHandle
from .api.scene import Scene
from .api.video import Video
from .core.config import RenderConfig
from .core.errors import (
    DependencyError,
    RenderError,
    RendererUnavailableError,
    ValidationError,
    VectofableError,
)

__all__ = [
    "DependencyError",
    "ElementHandle",
    "RenderConfig",
    "RenderError",
    "RendererUnavailableError",
    "Scene",
    "ValidationError",
    "VectofableError",
    "Video",
    "__version__",
]
