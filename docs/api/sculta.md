# Sculta and 3D assets API

| Python entry point | Behavior |
| --- | --- |
| `Sculta(executable=None, *, timeout=30)` | Select the native executable. Timeout is in seconds per CLI call. |
| `sculta.is_available()`, `sculta.version()` | Check native 0.5.0. `version()` raises `ScultaError` with the diagnostic if unavailable. |
| `sculta.generate(script, output, *, unit="m", strict=True, overwrite=False)` | Export all named parts to GLB, embedded glTF, or OBJ. Return `ModelAsset`. |
| `sculta.preview(script, output, *, unit="m", view="iso", size=512, overwrite=False)` | Produce PNG. Views include quad, front, back, left, right, top and iso. |
| `sculta.inspect(path)` | Return the native topology and dimensional report. Sculta reports its internal Z-up axes. |
| `sculta.convert(source, output, *, from_unit=None, to_unit=None, from_up="auto", to_up="auto", overwrite=False)` | Convert GLB, embedded glTF and OBJ. OBJ has no standard units. Choose an explicit unit for interchange. |
| `inspect_model(path, *, obj_unit=None)` | Validate a self-contained model container and inspect its parts, groups, units, axes and SHA-256 digest. |
| `scene.add_3d(model, *, position=(0,0,0), rotation=(0,0,0), scale=1, z_index=0)` | Register a GLB/glTF within `Video.project_root` and return a `ModelHandle`. |
| `handle.move_3d(position)`, `handle.rotate_3d(angles)` | Animate stage position and XYZ Euler angles. |
| `handle.orbit_camera(azimuth=..., elevation=..., zoom=1)`, `handle.light(intensity)` | Animate per-layer viewing angle, zoom, and directional key light. |

Animation methods accept `duration` in seconds and the same `at`, `after`, `with_previous`, and `easing` options as 2D handles. Cameras accept elevation from −85 to 85 degrees and zoom from 0.1 to 8. Light intensity ranges from 0 to 10. Use named assets inside the project directory and keep all glTF buffers and textures embedded in the file.

The validated authoring subset uses up to 128 named assignments with geometric primitives and pipes. Pass numerical units via the SDK. Model input supports independently named mesh nodes and GLB/glTF PBR materials understood by the installed Three.js GLTFLoader. Sculta exports static geometry. Current composition fits each asset around its bounding sphere and isolates depth between separately placed model layers. For an assembly that requires shared depth, export all parts as one asset.
