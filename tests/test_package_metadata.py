import re

from vectofable import __version__


def test_version_is_available():
    assert re.fullmatch(r"\d+\.\d+\.\d+(?:[a-z]+\d+)?", __version__)
