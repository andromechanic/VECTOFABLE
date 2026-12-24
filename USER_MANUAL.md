# Vectofable user manual

## Install and render

Use Python 3.11 or later, Node.js 24 LTS, FFmpeg with libx264, and FFprobe. Install from the checkout with `python -m pip install .`, run `vectofable doctor`, then run `vectofable setup` to approve the renderer downloads. [Installation](docs/installation.md)

```sh
vectofable init first-video
vectofable validate first-video/video.py
vectofable render first-video/video.py --output first-video/demo.mp4
```

Python scripts expose a module-level `video` or a `build_video()` function for the CLI. Pass your own trusted local scripts to the CLI. `Video.render()` writes an H.264 MP4 by default. Use `quality="draft"` for lower-resolution MP4 encoding, or `format="png"` with a fresh directory for source-resolution frames. `Video.preview(scene="Opening")` renders a selected scene with draft encoding.

## Generate and animate a model

Install native Sculta 0.5.0 separately and set `SCULTA_BIN` to its absolute path or place it on your PATH. Use `vectofable doctor` to verify detection.

```python
from pathlib import Path
from vectofable import RenderConfig, Video
from vectofable.assets import Sculta
from vectofable.assets.recipes import neural_network

root = Path("renders/my-network").resolve()
sculta = Sculta()
script = neural_network()
asset = sculta.generate(script, root / "network.glb")
sculta.preview(script, root / "network.png", view="iso")
print(asset.manifest())

video = Video("Neural network", RenderConfig(theme="studio_dark"), project_root=root)
with video.scene("Layers", duration=5) as scene:
    scene.title("Neural network")
    model = scene.add_3d(asset, z_index=-1)
    model.rotate_3d((0, 360, 0), duration=5, at=0)
    model.orbit_camera(azimuth=28, elevation=16, zoom=1.1, duration=2, at=0)
    model.light(3, duration=2, at=0.5)
video.render(root / "network.mp4")
```

The renderer keeps model parts and groups as exported. It fits each model around its geometry center, so authored metres define proportions inside the file. Composition position uses relative 3D stage coordinates, scale is a multiplier, and XYZ rotation uses degrees around the fitted center. The camera orbit has azimuth, elevation, and zoom. The light action controls the directional key light. Overlay titles and captions use the same timeline as the 3D layer. Each placed model has its own depth pass, and z-index governs composition with other layers.

Sculta script coordinates are right-handed Z-up. Sculta’s GLB/glTF exporter maps coordinates to right-handed Y-up and values to metres. Pass `unit="cm"` (or another supported unit) on generation. Supply `from_unit` and `from_up` when converting an OBJ with unknown metadata. Add the converted GLB/glTF to the video. [API reference](docs/api/sculta.md)

All generated files preserve an existing destination by default. Supply `overwrite=True` explicitly when rerunning an authoring script with fixed paths. `Sculta.inspect()` returns Sculta's topology report for the exported model. `inspect_model()` reads the model manifest without running Sculta.

## Templates and troubleshooting

The examples cover a neural network, vector displacement, and geometric solids. The recipe library includes a stack and heap for programming lessons. [Example gallery](docs/examples.md) · [Troubleshooting](docs/troubleshooting.md)
