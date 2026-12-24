"""Inspect local, self-contained 3D files before registering or rendering them."""

import json
from dataclasses import dataclass
from hashlib import sha256
from math import isfinite
from pathlib import Path
from struct import unpack_from
from typing import Any

from ..core.errors import ValidationError

MODEL_LIMIT = 32 * 1024**2


@dataclass(frozen=True, slots=True)
class ModelAsset:
    """A validated model, with a content digest for the renderer handoff."""

    path: Path
    format: str
    sha256: str
    parts: tuple[str, ...]
    unit: str | None
    up_axis: str
    groups: tuple[tuple[str, tuple[str, ...]], ...] = ()

    def manifest(self) -> dict[str, Any]:
        """Return a compact JSON-ready description."""
        return {
            "format": self.format,
            "sha256": self.sha256,
            "parts": list(self.parts),
            "unit": self.unit,
            "up_axis": self.up_axis,
            "groups": [
                {"name": name, "children": list(children)}
                for name, children in self.groups
            ],
        }


def read_model(path: Path) -> bytes:
    """Read a bounded regular file."""
    try:
        if not path.is_file() or not 0 < path.stat().st_size <= MODEL_LIMIT:
            raise ValidationError(f"Expected a nonempty model up to 32 MiB at {path}.")
        with path.open("rb") as stream:
            content = stream.read(MODEL_LIMIT + 1)
        if not 0 < len(content) <= MODEL_LIMIT:
            raise ValidationError(f"Invalid model size at {path}.")
        return content
    except OSError as error:
        raise ValidationError(f"Could not read model at {path}: {error}") from error


def inspect_model(path: str | Path, *, obj_unit: str | None = None) -> ModelAsset:
    """Validate the container and inventory mesh parts and named groups."""
    source = Path(path).resolve()
    content = read_model(source)
    extension = source.suffix.lower()[1:]
    try:
        if extension == "obj":
            parts, up_axis = _obj(content)
            return ModelAsset(
                source, extension, sha256(content).hexdigest(), parts, obj_unit, up_axis
            )
        if extension not in ("glb", "gltf"):
            raise ValueError("Expected GLB, glTF or OBJ.")
        doc = _gltf(content, extension)
        nodes = doc["nodes"]

        def name(index: int) -> str:
            if type(index) is not int or not 0 <= index < len(nodes):
                raise ValueError("Invalid node reference.")
            return str(nodes[index].get("name", f"node-{index}"))

        groups = tuple(
            (name(i), tuple(name(child) for child in node["children"]))
            for i, node in enumerate(nodes)
            if node.get("children")
        )
        parts = tuple(name(i) for i, node in enumerate(nodes) if "mesh" in node)
        if not parts:
            raise ValueError("No mesh nodes present.")
        return ModelAsset(
            source, extension, sha256(content).hexdigest(), parts, "m", "y", groups
        )
    except (
        ValueError,
        KeyError,
        TypeError,
        IndexError,
        RecursionError,
        AttributeError,
    ) as error:
        raise ValidationError(
            f"Invalid {extension.upper()} model {source.name}: {error}"
        ) from error


def _gltf(content: bytes, extension: str) -> dict[str, Any]:
    binary_length: int | None = None
    if extension == "glb":
        if len(content) < 20 or unpack_from("<4sII", content) != (
            b"glTF",
            2,
            len(content),
        ):
            raise ValueError("Invalid GLB 2 header or size.")
        length, kind = unpack_from("<I4s", content, 12)
        end = 20 + length
        if kind != b"JSON" or length % 4 or end > len(content):
            raise ValueError("Invalid GLB JSON chunk.")
        json_bytes = content[20:end]
        if end < len(content):
            if end + 8 > len(content):
                raise ValueError("Truncated GLB binary chunk.")
            binary_length, kind = unpack_from("<I4s", content, end)
            if (
                kind != b"BIN\0"
                or end + 8 + binary_length != len(content)
                or binary_length % 4
            ):
                raise ValueError("Invalid GLB binary chunk.")
    else:
        json_bytes = content
    doc = json.loads(json_bytes, parse_constant=_invalid_number)
    if doc["asset"]["version"] != "2.0":
        raise ValueError("Expected glTF 2.0.")
    if not doc.get("scenes") or not doc.get("buffers") or not doc.get("meshes"):
        raise ValueError("Expected a scene with mesh data.")
    for item in (*doc["buffers"], *doc.get("images", [])):
        uri = item.get("uri")
        if uri is not None and (
            not isinstance(uri, str) or not uri.startswith("data:")
        ):
            raise ValueError(
                "Use a self-contained model with embedded buffers and images."
            )
    if (
        binary_length is not None
        and not 0 <= binary_length - doc["buffers"][0]["byteLength"] <= 3
    ):
        raise ValueError("Binary buffer length does not match the GLB chunk.")
    if binary_length is None and any("uri" not in buffer for buffer in doc["buffers"]):
        raise ValueError("Missing embedded mesh data.")
    nodes = doc["nodes"]
    for node in nodes:
        index = node.get("mesh")
        if index is not None and (
            type(index) is not int or not 0 <= index < len(doc["meshes"])
        ):
            raise ValueError("Invalid mesh reference.")
    for mesh in doc["meshes"]:
        if not mesh.get("primitives"):
            raise ValueError("Empty mesh.")
        for primitive in mesh["primitives"]:
            index = primitive["attributes"]["POSITION"]
            if type(index) is not int or not 0 <= index < len(doc["accessors"]):
                raise ValueError("Invalid position accessor.")
            positions = doc["accessors"][index]
            if positions.get("type") != "VEC3" or positions.get("count", 0) < 3:
                raise ValueError("Geometry needs at least three vertices.")
    return doc


def _invalid_number(value: str) -> None:
    raise ValueError(f"Non-finite JSON number: {value}.")


def _obj(content: bytes) -> tuple[tuple[str, ...], str]:
    names: list[str] = []
    vertices = faces = 0
    up = "z"
    for line in content.decode("utf-8").splitlines():
        fields = line.split()
        if not fields:
            continue
        kind, *args = fields
        if kind == "mtllib":
            raise ValueError("OBJ material links require a self-contained GLB instead.")
        if line.lower().strip() == "# up: y":
            up = "y"
        if kind == "o" and args:
            names.append(" ".join(args))
        elif kind == "v":
            if len(args) < 3 or not all(isfinite(float(value)) for value in args[:3]):
                raise ValueError("Invalid OBJ vertex.")
            vertices += 1
        elif kind == "f":
            if len(args) < 3 or any(
                not -vertices <= (index := int(v.split("/")[0])) <= vertices
                or index == 0
                for v in args
            ):
                raise ValueError("Invalid OBJ face.")
            faces += 1
    if vertices < 3 or not faces:
        raise ValueError("No mesh faces present.")
    return tuple(names or ["mesh"]), up
