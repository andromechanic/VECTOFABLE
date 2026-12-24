"""Explain a vector in a coordinate system with a Sculta model."""

from pathlib import Path

from vectofable import RenderConfig, Video
from vectofable.assets import Sculta
from vectofable.assets.recipes import coordinate_study
from vectofable.components import Text


def build_video(output: Path = Path("renders/sculta")) -> Video:
    output = output.resolve()
    model = Sculta().generate(
        coordinate_study(), output / "coordinate-study.glb", overwrite=True
    )
    video = Video(
        "Displacement in three dimensions",
        RenderConfig(width=960, height=540, theme="studio_dark"),
        project_root=output,
    )
    with video.scene("Axes and displacement", duration=5) as scene:
        scene.title("Displacement in three dimensions", size=38)
        for x, label, color in (
            (-100, "x axis", "#f5937a"),
            (0, "y axis", "#8adbc0"),
            (100, "z axis", "#89b8ef"),
        ):
            scene.add(Text(label, size=18, color=color), position=(x, 181))
        model_view = scene.add_3d(model, position=(0, -0.3, 0), z_index=-1)
        model_view.orbit_camera(azimuth=75, elevation=31, zoom=1.25, at=0, duration=5)
        scene.caption(
            "The yellow vector starts at the origin and ends at the marked point.",
            duration=5,
            at=0,
        )
    return video


if __name__ == "__main__":
    print(build_video().render("renders/sculta/coordinate-study.mp4", overwrite=True))
