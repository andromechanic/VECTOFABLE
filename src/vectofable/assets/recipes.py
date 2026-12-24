"""Original educational Sculta-Pipe models in right-handed Z-up coordinates."""

import itertools
from math import atan2, degrees, hypot


def _beam(
    name: str,
    x1: float,
    z1: float,
    x2: float,
    z2: float,
    radius: float,
    color: tuple[float, float, float],
    group: str,
) -> str:
    dx, dz = x2 - x1, z2 - z1
    angle = degrees(atan2(dx, dz))
    return (
        f"{name} = cyl({radius}, {hypot(dx, dz):.6f}, segs=12) | rot(0, {angle:.6f}, 0)"
        f" | move({(x1 + x2) / 2:.6f}, 0, {(z1 + z2) / 2:.6f})"
        f' | color({color[0]}, {color[1]}, {color[2]}) | group("{group}")'
    )


def neural_network() -> str:
    """Three layers of neurons and original color-coded connections."""
    layers = [
        (-2.75, (-1.10, 0, 1.10)),
        (0, (-1.55, -0.52, 0.52, 1.55)),
        (2.75, (-0.68, 0.68)),
    ]
    colors = ((0.29, 0.72, 0.89), (0.93, 0.69, 0.33), (0.53, 0.84, 0.70))
    roles = ("input", "hidden", "output")
    statements = []
    for layer, (x, heights) in enumerate(layers):
        r, g, b = colors[layer]
        for index, z in enumerate(heights):
            statements.append(
                f"{roles[layer]}_{index + 1} = sphere(0.26, segs=32, rings=18)"
                f' | move({x}, 0, {z}) | color({r}, {g}, {b}) | group("{roles[layer]}")'
            )
    for layer, ((x1, heights1), (x2, heights2)) in enumerate(
        itertools.pairwise(layers)
    ):
        for i, z1 in enumerate(heights1):
            for j, z2 in enumerate(heights2):
                statements.append(
                    _beam(
                        f"link_{layer}_{i}_{j}",
                        x1,
                        z1,
                        x2,
                        z2,
                        0.043,
                        (0.33, 0.43, 0.57),
                        "connections",
                    )
                )
    return "\n".join(statements)


def coordinate_study() -> str:
    """A reference plane, three axes, a sphere, and a displacement vector."""
    return """plane = box(4.5, 4.5, 0.06) | color(0.30, 0.38, 0.48) | group("reference")
x_axis = box(5, 0.055, 0.055) | move(0, 0, 0.06) | color(0.96, 0.57, 0.48) | group("reference")
y_axis = box(0.055, 5, 0.055) | move(0, 0, 0.06) | color(0.49, 0.86, 0.72) | group("reference")
z_axis = box(0.045, 0.045, 3.6) | move(0, 0, 1.4) | color(0.46, 0.69, 0.95) | group("reference")
origin = sphere(0.12) | color(0.94, 0.91, 0.83)
point = sphere(0.27) | move(1.22, 0, 1.53) | color(0.98, 0.76, 0.37)
""" + _beam("vector", 0, 0, 1.22, 1.53, 0.085, (0.98, 0.76, 0.37), "displacement")


def solid_gallery() -> str:
    """Original faceted solids on a shared display base."""
    return """base = box(5.8, 2.4, 0.25, z0=0) | color(0.29, 0.38, 0.52)
sphere_form = icosphere(0.75, subdiv=1) | move(-1.82, 0, 1.05) | color(0.37, 0.74, 0.93)
column_form = cyl(0.67, 1.66, segs=10, z0=0.25) | color(0.97, 0.70, 0.35)
cube_form = box(1.22, 1.22, 1.22, z0=0.25) | rot(0, 0, 27) | move(1.82, 0, 0) | color(0.63, 0.85, 0.68)
"""


def stack_and_heap() -> str:
    """A stack of activation records beside two heap allocations."""
    return """stack_base = box(1.4, 1.3, 0.14, z0=0) | move(-1, 0, 0) | color(0.34, 0.43, 0.63) | group("stack")
main_frame = box(1.12, 1.0, 0.34, z0=0.18) | move(-1, 0, 0) | color(0.37, 0.63, 0.88) | group("stack")
caller_frame = box(1.12, 1.0, 0.34, z0=0.58) | move(-1, 0, 0) | color(0.40, 0.74, 0.91) | group("stack")
callee_frame = box(1.12, 1.0, 0.34, z0=0.98) | move(-1, 0, 0) | color(0.54, 0.83, 0.96) | group("stack")
object_a = box(0.85, 0.95, 0.74, z0=0) | move(0.75, 0, 0) | color(0.90, 0.65, 0.32) | group("heap")
object_b = box(0.93, 0.66, 0.44, z0=0) | move(1.8, 0.2, 0) | color(0.88, 0.74, 0.46) | group("heap")
"""


def transformer_attention() -> str:
    """Show tokens routed through parallel heads and combined by a projection."""
    statements = [
        'head_a = box(0.92, 0.72, 0.68) | move(0, 0, 0.85) | color(0.96, 0.68, 0.36) | group("attention")',
        'head_b = box(0.92, 0.72, 0.68) | move(0, 0, -0.85) | color(0.96, 0.68, 0.36) | group("attention")',
        "projection = box(1, 0.77, 1.68) | move(2.05, 0, 0) | color(0.49, 0.83, 0.71)",
    ]
    for i, z in enumerate((-1.15, 0, 1.15)):
        statements.append(
            f"token_{i} = box(0.64, 0.66, 0.50) | move(-2.2, 0, {z})"
            ' | color(0.37, 0.73, 0.89) | group("tokens")'
        )
        for j, height in enumerate((-0.85, 0.85)):
            statements.append(
                _beam(
                    f"input_{i}_{j}",
                    -2.2,
                    z,
                    0,
                    height,
                    0.041,
                    (0.37, 0.49, 0.64),
                    "token routes",
                )
            )
    for j, height in enumerate((-0.85, 0.85)):
        statements.append(
            _beam(
                f"merge_{j}",
                0,
                height,
                2.05,
                0,
                0.055,
                (0.54, 0.70, 0.66),
                "projection routes",
            )
        )
    return "\n".join(statements)


def embedding_space() -> str:
    """Show three illustrative clusters of points in a shared embedding space."""
    points = (
        (
            "word",
            (0.33, 0.71, 0.90),
            ((-1.45, 0.1, 0.75), (-1.1, 0.5, 1.25), (-1.65, 0.55, 1.42)),
        ),
        (
            "image",
            (0.99, 0.72, 0.34),
            ((0.92, -0.7, 0.5), (1.5, -0.32, 0.64), (1.15, -0.51, 1.07)),
        ),
        (
            "audio",
            (0.58, 0.82, 0.71),
            ((0.35, 1.1, 1.32), (-0.05, 1.4, 1.82), (0.52, 1.55, 1.69)),
        ),
    )
    statements = ["reference_plane = box(4.1, 4.1, 0.055) | color(0.29, 0.37, 0.48)"]
    for group, (r, g, b), coordinates in points:
        for i, (x, y, z) in enumerate(coordinates):
            statements.append(
                f"{group}_{i} = sphere(0.15, segs=24) | move({x}, {y}, {z})"
                f' | color({r}, {g}, {b}) | group("{group}")'
            )
    return "\n".join(statements)
