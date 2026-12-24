"""Public exception types."""


class VectofableError(Exception):
    """Base class for errors reported by the SDK."""


class ValidationError(VectofableError, ValueError):
    """Authoring data could not be compiled or validated."""


class DependencyError(VectofableError):
    """A required runtime dependency is missing or incompatible."""


class RenderError(VectofableError):
    """Frame rendering or media post-processing failed."""


class RendererUnavailableError(DependencyError):
    """The selected renderer is unavailable in the current environment."""
