import os
import subprocess
import sys

import pytest

from vectofable import RenderConfig, ValidationError, __version__


def test_import_without_external_runtime():
    result = subprocess.run(
        [sys.executable, "-c", "import vectofable; print(vectofable.__version__)"],
        env={**os.environ, "PATH": ""},
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.strip() == __version__


@pytest.mark.parametrize(
    ("preset", "dimensions"),
    [
        ("1080p", (1920, 1080)),
        ("4k", (3840, 2160)),
        ("vertical_1080", (1080, 1920)),
        ("square_1080", (1080, 1080)),
    ],
)
def test_standard_presets(preset, dimensions):
    config = RenderConfig.preset(preset)
    assert (config.width, config.height, config.fps) == (*dimensions, 30)


@pytest.mark.parametrize(
    "overrides",
    [
        {"width": 0},
        {"fps": True},
        {"height": 641},
        {"safe_margins": float("inf")},
        {"theme": "unknown"},
    ],
)
def test_invalid_config(overrides):
    with pytest.raises(ValidationError):
        RenderConfig(**overrides)
