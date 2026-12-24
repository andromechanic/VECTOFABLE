"""Inspect and animate three original educational solids."""

from pathlib import Path

from vectofable import RenderConfig, Video
from vectofable.assets import Sculta
from vectofable.assets.recipes import solid_gallery


def build_video(output: Path = Path("renders/sculta")) -> Video:
    output = output.resolve()
    model = Sculta().generate(solid_gallery(), output / "solids.glb", overwrite=True)
    video = Video(
        "Comparing geometric solids",
        RenderConfig(width=960, height=540, theme="studio_dark"),
        project_root=output,
    )
    with video.scene("Solids", duration=5) as scene:
        scene.title("Comparing geometric solids", size=42)
        solids = scene.add_3d(model, position=(0, -0.3, 0), z_index=-1)
        solids.rotate_3d((0, 360, 0), duration=5, at=0)
        scene.caption(
            "A faceted sphere, a prism, and a cube reveal different cross sections.",
            duration=5,
            at=0,
        )
    return video


if __name__ == "__main__":
    print(build_video().render("renders/sculta/solids.mp4", overwrite=True))
