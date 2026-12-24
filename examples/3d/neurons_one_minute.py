"""A 60-second Vectofable film about a signal traveling through a neuron."""

from itertools import pairwise
from math import atan2, degrees, dist, hypot
from pathlib import Path

from vectofable import RenderConfig, Video
from vectofable.assets import Sculta
from vectofable.components import Circle, Rectangle, Text

WIDTH, HEIGHT = 1920, 1080
INK = "#091218"
PAPER = "#f5eee0"
MUTED = "#aec4c5"
MINT = "#83edd8"
GOLD = "#f7c677"
BLUE = "#97b2fb"
TEAL = (0.27, 0.72, 0.67)
JADE = (0.39, 0.94, 0.80)
AMBER = (1.0, 0.68, 0.31)
LAVENDER = (0.46, 0.61, 0.93)


def sphere(name, center, size, color, group, scale=(1, 1, 1), *, glow=False):
    finish = f"color{color}"
    if glow:
        finish = (
            f'mat("Impulse", color={color}, emissive={color}, emissive_strength=0.6)'
        )
    return (
        f"{name} = sphere({size}, segs=24, rings=16) | scale{scale}"
        f' | move{center} | {finish} | group("{group}")'
    )


def branch(name, start, end, size, color, group):
    dx, dy, dz = (b - a for a, b in zip(start, end, strict=True))
    tilt = degrees(atan2(hypot(dx, dy), dz))
    heading = degrees(atan2(dy, dx))
    center = tuple(round((a + b) / 2, 5) for a, b in zip(start, end, strict=True))
    return (
        f"{name} = cyl({size}, {dist(start, end):.5f}, segs=12)"
        f' | rot(0, {tilt:.5f}, {heading:.5f}) | move{center} | color{color} | group("{group}")'
    )


def arbor(origin=(0, 0, 0)):
    """Original branched arbor with polished tapers and small dendritic spines."""
    stems = (
        (
            (-0.34, 0, 0.49),
            (-0.74, 0.02, 1.25),
            (-1.23, 0.16, 1.93),
            (-1.47, 0.2, 2.63),
        ),
        (
            (-0.63, 0.02, 0.31),
            (-1.45, -0.2, 0.80),
            (-2.16, -0.19, 0.99),
            (-2.94, -0.09, 1.39),
        ),
        (
            (-0.62, 0, -0.08),
            (-1.36, 0.15, -0.20),
            (-2.08, 0.22, -0.06),
            (-2.90, 0.08, -0.37),
        ),
        (
            (-0.51, 0, -0.45),
            (-1.04, -0.07, -1.04),
            (-1.71, -0.05, -1.42),
            (-2.60, -0.25, -1.50),
        ),
        (
            (-0.13, 0, -0.58),
            (-0.39, 0.1, -1.16),
            (-0.65, 0.18, -1.88),
            (-1.13, 0.07, -2.52),
        ),
    )

    def translate(point):
        return tuple(round(a + b, 5) for a, b in zip(point, origin, strict=True))

    lines = []
    for i, points in enumerate(stems):
        group = f"Dendrites/Branch {i + 1}"
        for j, (start, end) in enumerate(pairwise(points)):
            radius = (0.122, 0.082, 0.047)[j]
            lines.append(
                branch(
                    f"stem_{i}_{j}",
                    translate(start),
                    translate(end),
                    radius,
                    TEAL,
                    group,
                )
            )
            lines.append(sphere(f"joint_{i}_{j}", translate(end), radius, TEAL, group))
        for j in (1, 2, 3):
            x, y, z = points[j]
            sign = 1 if (j + i) % 2 else -1
            tip = (x - 0.43 - j * 0.072, y + sign * 0.15, z + sign * (0.49 + 0.081 * i))
            lines.append(
                branch(
                    f"twig_{i}_{j}",
                    translate(points[j]),
                    translate(tip),
                    0.033,
                    JADE,
                    group,
                )
            )
            lines.append(sphere(f"spine_{i}_{j}", translate(tip), 0.051, JADE, group))
    return lines


def whole_neuron():
    lines = arbor()
    lines.append(sphere("soma", (0, 0, 0), 0.72, TEAL, "Soma", (1.12, 0.92, 1.04)))
    lines.append(
        sphere("nucleus", (-0.09, -0.57, 0.12), 0.29, AMBER, "Soma", glow=True)
    )
    lines.append(branch("axon", (0.56, 0, 0), (4.62, 0, 0.07), 0.105, JADE, "Axon"))
    for i in range(6):
        x = 1.10 + i * 0.51
        lines.append(
            sphere(
                f"myelin_{i}",
                (round(x, 3), 0, 0.015),
                0.20,
                LAVENDER,
                "Myelin",
                (1.24, 0.94, 0.98),
            )
        )
    for i, z in enumerate((-1.10, -0.60, 0.47, 0.98)):
        offset = round(0.12 * (i - 1), 3)
        end = (round(5.07 + offset / 2, 3), offset, z)
        pivot = (4.66, offset, round(z * 0.38, 3))
        lines.append(
            branch(
                f"terminal_base_{i}", (4.42, 0, 0.07), pivot, 0.075, TEAL, "Terminals"
            )
        )
        lines.append(branch(f"terminal_tip_{i}", pivot, end, 0.045, JADE, "Terminals"))
        lines.append(sphere(f"bouton_{i}", end, 0.138, AMBER, "Terminals", glow=True))
    return "\n".join(lines)


def dendrites():
    lines = arbor((1.2, 0, -0.14))
    lines.append(
        sphere(
            "cell_body", (1.20, 0, -0.14), 0.77, TEAL, "Cell body", (1.12, 0.94, 1.1)
        )
    )
    return "\n".join(lines)


def soma():
    pieces = [
        sphere("cell_body", (0, 0, 0), 1.23, TEAL, "Cell body", (1.1, 0.82, 1.04)),
        sphere(
            "nucleus", (-0.18, -0.76, 0.22), 0.52, LAVENDER, "Nucleus", (1, 0.72, 0.94)
        ),
        sphere("nucleolus", (-0.24, -1.12, 0.26), 0.16, AMBER, "Nucleus", glow=True),
        branch(
            "initial_segment",
            (0.84, 0, -0.27),
            (2.1, 0, -0.29),
            0.25,
            JADE,
            "Initial segment",
        ),
        branch(
            "dendrite_a", (-0.88, 0, 0.73), (-1.62, 0, 1.47), 0.21, TEAL, "Dendrites"
        ),
        branch(
            "dendrite_b", (-0.98, 0, -0.44), (-1.67, 0, -1.08), 0.24, TEAL, "Dendrites"
        ),
        branch(
            "dendrite_c",
            (-0.38, 0, 0.94),
            (-0.76, -0.12, 1.76),
            0.21,
            TEAL,
            "Dendrites",
        ),
    ]
    return "\n".join(pieces)


def axon():
    pieces = [branch("axon_fiber", (-4.5, 0, 0), (4.5, 0, 0), 0.12, JADE, "Axon")]
    for i in range(7):
        x = round((i - 3) * 1.22, 3)
        pieces.append(
            sphere(f"myelin_{i}", (x, 0, 0), 0.38, LAVENDER, "Myelin", (1.34, 1, 1))
        )
        if i < 6:
            pieces.append(
                sphere(f"node_{i}", (round(x + 0.61, 3), 0, 0), 0.139, JADE, "Nodes")
            )
    return "\n".join(pieces)


def synapse():
    pieces = [
        branch(
            "axon", (-3.0, 0, 0.2), (-1.5, 0, 0), 0.34, TEAL, "Presynaptic terminal"
        ),
        sphere(
            "terminal",
            (-1.3, 0, 0),
            0.96,
            TEAL,
            "Presynaptic terminal",
            (0.95, 0.90, 1.27),
        ),
        sphere(
            "recipient",
            (1.37, 0, 0),
            0.94,
            LAVENDER,
            "Receiving cell",
            (1.02, 0.91, 1.46),
        ),
        branch(
            "recipient_branch",
            (1.75, 0, 0),
            (2.72, 0, -0.55),
            0.29,
            LAVENDER,
            "Receiving cell",
        ),
    ]
    for i, (x, z) in enumerate(
        ((-1.59, 0.45), (-1.38, -0.50), (-1.15, 0.13), (-1.02, 0.63))
    ):
        pieces.append(sphere(f"vesicle_{i}", (x, -0.72, z), 0.21, AMBER, "Vesicles"))
    for i in range(5):
        z = round((i - 2) * 0.36, 3)
        pieces.append(
            sphere(
                f"receptor_{i}",
                (0.55, -0.25, z),
                0.126,
                JADE,
                "Receptors",
                (1.15, 1, 1.25),
            )
        )
    return "\n".join(pieces)


def line(scene, start, end, shade, *, width=2.5, z=3):
    x, y = ((a + b) / 2 for a, b in zip(start, end, strict=True))
    size = hypot(start[0] - end[0], start[1] - end[1])
    return scene.add(
        Rectangle(size, width, fill=shade, radius=width / 2),
        position=(x, y),
        rotation=degrees(atan2(end[1] - start[1], end[0] - start[0])),
        z_index=z,
    )


def label(scene, text, pos, *, size=30, color=PAPER, weight=500, max_width=None, z=5):
    return scene.add(
        Text(text, size=size, color=color, weight=weight, max_width=max_width),
        position=pos,
        z_index=z,
    )


def grid(scene, active):
    """A subtle checked ground and a fixed film-wide navigation system."""
    for row in range(9):
        for col in range(16):
            if (row + col) % 2:
                receptive = col >= 6 and 1 <= row <= 7
                scene.add(
                    Rectangle(120, 120, fill="#102027" if receptive else "#0d1b22"),
                    position=(-900 + col * 120, -480 + row * 120),
                    z_index=-12,
                )
    line(scene, (-812, -394), (812, -394), "#3a5058", width=1.3)
    label(
        scene,
        "B I O L O G Y   /   N E R V O U S   S Y S T E M",
        (-512, -432),
        size=19,
        color=MUTED,
        weight=700,
    )
    label(scene, "SIGNAL PATH", (700, -432), size=22, color=MINT, weight=700)
    for i, word in enumerate(("Receive", "Combine", "Conduct", "Transmit")):
        x = -460 + 305 * i
        foreground = MINT if i == active else "#7f9da0"
        line(
            scene,
            (x - 128, 450),
            (x + 128, 450),
            foreground if i == active else "#2e444d",
            width=2.2,
        )
        label(scene, word, (x, 477), size=23, color=foreground, weight=650)


def chapter(scene, name, summary, *, active):
    grid(scene, active)
    scene.add(
        Rectangle(626, 445, fill="#0b181fea", radius=23),
        position=(-435, -47),
        z_index=1,
    )
    line(scene, (-661, 93), (-209, 93), "#37565d")
    label(scene, name, (-435, -97), size=79, weight=750, max_width=564)
    label(scene, summary, (-435, 17), size=30, color=MUTED, max_width=522)


def cue(scene, text, at, duration):
    scene.caption(text, at=at, duration=duration)


def pulse(scene, start, finish, at, duration, *, color=GOLD, radius=9):
    for size, shade in (
        (radius * 3.0, "#f7c67728"),
        (radius * 1.7, "#f7c67757"),
        (radius, color),
    ):
        dot = scene.add(Circle(size, fill=shade), position=start, z_index=4)
        dot.fade_in(at=at, duration=0.18)
        dot.move_to(finish, at=at, duration=duration, easing="linear")
        dot.fade_out(at=at + duration - 0.17, duration=0.17)


def model(
    scene, asset, duration, *, x=1.4, y=0.26, scale=1.10, azimuth=16, elevation=10
):
    handle = scene.add_3d(asset, position=(x, y, 0), scale=scale, z_index=2)
    handle.orbit_camera(
        azimuth=azimuth,
        elevation=elevation,
        zoom=1.15,
        at=0,
        duration=duration,
        easing="ease-in-out",
    )
    handle.light(3.3, at=0.2, duration=duration - 0.2)
    return handle


def build_video(output: Path = Path("renders/neurons")):
    output = output.resolve()
    sculta = Sculta(timeout=60)
    anatomy = {
        name: sculta.generate(
            recipe(), output / "models" / f"{name}.glb", overwrite=True
        )
        for name, recipe in (
            ("neuron", whole_neuron),
            ("dendrites", dendrites),
            ("soma", soma),
            ("axon", axon),
            ("synapse", synapse),
        )
    }
    video = Video(
        "Neurons — How a signal travels",
        RenderConfig(
            width=WIDTH,
            height=HEIGHT,
            fps=30,
            background=INK,
            theme="studio_dark",
            safe_margins=0.10,
        ),
        project_root=output,
    )
    dissolve = ("fade", 0.5)

    with video.scene("The neuron", duration=10.5) as scene:
        grid(scene, -1)
        hero = model(
            scene,
            anatomy["neuron"],
            10.5,
            x=0.08,
            y=-0.42,
            scale=1.15,
            azimuth=8,
            elevation=5,
        )
        hero.rotate_3d((0, -9, 0), at=0, duration=9.8)
        label(scene, "Neurons", (0, -263), size=126, weight=780, max_width=1250)
        label(
            scene,
            "H O W   A   S I G N A L   T R A V E L S",
            (0, -167),
            size=27,
            color=MINT,
            weight=730,
        )
        cue(
            scene, "A neuron is a cell built to receive and send information.", 1.0, 4.2
        )
        cue(scene, "Follow one signal, from a branch to the next cell.", 5.7, 4.2)

    with video.scene("Receive", duration=10.5, transition=dissolve) as scene:
        chapter(
            scene,
            "Dendrites",
            "Branching extensions\nreceive incoming signals.",
            active=0,
        )
        branches = model(
            scene,
            anatomy["dendrites"],
            10.5,
            x=1.24,
            y=0.16,
            scale=0.99,
            azimuth=5,
            elevation=8,
        )
        branches.rotate_3d((0, -12, -4), at=0, duration=10.2)
        label(scene, "INCOMING SIGNALS", (510, -296), size=21, color=GOLD, weight=720)
        for start, finish, time in (
            ((130, -210), (437, -73), 1.3),
            ((98, 33), (463, -22), 2.7),
            ((133, 175), (473, 14), 4.0),
            ((139, -105), (493, -18), 5.7),
        ):
            pulse(scene, start, finish, time, 1.18)
        cue(scene, "Dendrites receive signals from other cells.", 0.9, 3.8)
        cue(
            scene,
            "Those signals can make the neuron more or less likely to fire.",
            5.0,
            5.1,
        )

    with video.scene("Combine", duration=10.5, transition=dissolve) as scene:
        chapter(
            scene,
            "Cell body",
            "Incoming signals combine.\nTheir net effect matters.",
            active=1,
        )
        body = model(
            scene,
            anatomy["soma"],
            10.5,
            x=1.34,
            y=0.32,
            scale=1.15,
            azimuth=12,
            elevation=11,
        )
        body.rotate_3d((0, 13, 6), at=0, duration=10.2)
        line(scene, (210, 212), (718, 212), "#406166", width=2)
        line(scene, (531, 157), (531, 248), MINT, width=3)
        label(scene, "FIRING THRESHOLD", (530, 274), size=19, color=MINT, weight=740)
        label(scene, "Net input", (260, 261), size=21, color=MUTED)
        pulse(scene, (230, 212), (657, 212), 4.7, 2.25, radius=10)
        cue(
            scene,
            "The neuron combines these inputs near the start of its axon.",
            0.75,
            4.3,
        )
        cue(
            scene,
            "If the combined effect reaches threshold, an electrical impulse begins.",
            5.4,
            4.7,
        )

    with video.scene("Conduct", duration=12.5, transition=dissolve) as scene:
        chapter(
            scene, "Axon", "An electrical impulse\ntravels along the axon.", active=2
        )
        fiber = model(
            scene,
            anatomy["axon"],
            12.5,
            x=1.40,
            y=0.45,
            scale=1.13,
            azimuth=5,
            elevation=6,
        )
        fiber.rotate_3d((0, -8, -4), at=0, duration=12.3)
        label(scene, "MYELIN", (471, -235), size=23, color=BLUE, weight=730)
        line(scene, (270, 159), (723, 159), "#365860", width=3)
        for i in range(6):
            scene.add(Circle(5, fill=MINT), position=(275 + 88 * i, 159), z_index=3)
        for start in (1.7, 5.0, 8.4):
            pulse(scene, (268, 159), (719, 159), start, 2.0)
        label(
            scene,
            "DIRECTION OF THE IMPULSE",
            (494, 215),
            size=21,
            color=MUTED,
            weight=700,
        )
        cue(scene, "The impulse is called an action potential.", 0.9, 3.8)
        cue(
            scene,
            "On many axons, a fatty insulation called myelin helps it travel faster.",
            5.3,
            5.9,
        )

    with video.scene("Transmit", duration=12.5, transition=dissolve) as scene:
        chapter(scene, "Synapse", "Chemical messengers\ncross a tiny gap.", active=3)
        connection = model(
            scene,
            anatomy["synapse"],
            12.5,
            x=1.33,
            y=0.23,
            scale=1.26,
            azimuth=6,
            elevation=3,
        )
        connection.rotate_3d((0, -11, 1), at=0, duration=12.2)
        label(scene, "AXON TERMINAL", (255, -286), size=20, color=MINT, weight=730)
        label(scene, "RECEIVING CELL", (643, -286), size=20, color=BLUE, weight=730)
        label(scene, "SYNAPTIC CLEFT", (453, 250), size=20, color=GOLD, weight=730)
        for i in range(13):
            dy = ((i * 47) % 107) - 53
            pulse(
                scene,
                (328 + (i % 3) * 8, -31 + dy),
                (454 + (i % 4) * 9, -24 + dy * 0.77),
                2.65 + i * 0.39,
                0.95 + (i % 4) * 0.12,
                radius=4.0 + (i % 3),
            )
        cue(
            scene,
            "At a chemical synapse, the impulse triggers the release of neurotransmitters.",
            0.75,
            5.4,
        )
        cue(
            scene,
            "They cross the gap and bind to receptors on the receiving cell.",
            6.5,
            5.2,
        )

    with video.scene("Signal path", duration=6, transition=dissolve) as scene:
        grid(scene, 3)
        final = model(
            scene,
            anatomy["neuron"],
            6,
            x=0.05,
            y=-0.20,
            scale=1.07,
            azimuth=1,
            elevation=6,
        )
        final.rotate_3d((0, -14, 0), at=0, duration=5.8)
        label(scene, "One signal. Then the next.", (0, -265), size=81, weight=750)
        label(
            scene,
            "DENDRITES   →   CELL BODY   →   AXON   →   SYNAPSE",
            (0, 303),
            size=27,
            color=MINT,
            weight=700,
        )
        cue(
            scene,
            "Neurons receive, combine, and pass on signals. That is how neural circuits communicate.",
            0.65,
            5.0,
        )
    return video


if __name__ == "__main__":
    folder = Path("renders/neurons")
    film = build_video(folder)
    assert film.validate().duration_frames == 1800
    print(
        film.render(
            folder / "neurons.mp4", quality="high", overwrite=True, progress=print
        )
    )
