# Authoring reference

Use a local Python script that exposes a module-level `video` or a `build_video()` function. List the available components with `vectofable list components --json` and inspect one with `vectofable component show model.3d`.

```python
from vectofable import RenderConfig, Video
from vectofable.components import Circle

video = Video("Orbit", RenderConfig(width=960, height=540, theme="studio_dark"))
with video.scene("Opening", duration=3) as scene:
    scene.title("Orbit", size=42)
    dot = scene.add(Circle(36), position=(-240, 0))
    dot.move_to((240, 0), at=0, duration=2)
video.validate()
```

Scene timing uses seconds and compiles to frame indices. Give actions the same `at` value to run in parallel on different properties. Use `after` to delay the scene cursor, or `with_previous=True` to start with the previous action. Keep each action within its scene duration.

Run `vectofable validate video.py` before rendering. Use `vectofable preview video.py --scene Opening` for a draft of one scene and `vectofable render video.py --output video.mp4` for the full composition.

For externally generated models, keep a self-contained GLB or glTF file under the video project root. Use `scene.add_3d()` to register it, then schedule its position, rotation, camera, and lighting. [3D API](api/sculta.md) · [Examples](examples.md)
