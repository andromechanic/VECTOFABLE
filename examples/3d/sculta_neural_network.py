"""Generate a multi-part neural network and render an animated teaching clip."""

from pathlib import Path

from vectofable import RenderConfig, Video
from vectofable.assets import Sculta
from vectofable.assets.recipes import neural_network
from vectofable.components import Circle, Rectangle, Text


def build_video(output: Path = Path("renders/sculta")) -> Video:
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    model = Sculta().generate(neural_network(), output / "network.glb", overwrite=True)
    video = Video(
        "Anatomy of a neural network",
        RenderConfig(width=960, height=540, theme="studio_dark"),
        project_root=output,
    )
    with video.scene("Layers", duration=6) as scene:
        scene.add(
            Text("Anatomy of a neural network", size=42, weight=700),
            position=(0, -202),
            z_index=3,
        )
        scene.add(
            Rectangle(64, 3, fill="#f1a775", radius=1), position=(0, -157), z_index=3
        )
        for x, label, color in (
            (-190, "Input layer", "#77c9e7"),
            (0, "Hidden layer", "#f1b76a"),
            (190, "Output layer", "#a5dbbd"),
        ):
            scene.add(Circle(5, fill=color), position=(x - 57, 161), z_index=3)
            scene.add(Text(label, size=19), position=(x + 11, 161), z_index=3)
        network = scene.add_3d(model, position=(0, -0.03, 0))
        network.rotate_3d((0, 360, 0), at=0, duration=5.8, easing="ease-in-out")
        network.orbit_camera(azimuth=28, elevation=12, zoom=1.42, at=0, duration=1.8)
        network.light(3.3, at=0.4, duration=2)
        scene.caption(
            "Inputs feed a hidden layer. Its activations feed the output layer.",
            duration=3,
            at=0,
        )
        scene.caption(
            "Each line represents a trainable weight between two neurons.",
            duration=3,
            at=3,
        )
    return video


if __name__ == "__main__":
    root = Path("renders/sculta")
    print(
        build_video(root).render(
            root / "neural-network.mp4", quality="high", overwrite=True, progress=print
        )
    )
