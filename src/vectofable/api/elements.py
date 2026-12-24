"""Values passed to Scene.add()."""

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class Element:
    """A registered visual and its JSON-compatible properties."""

    type: str
    props: dict[str, Any] = field(default_factory=dict)
