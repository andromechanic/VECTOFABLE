# Troubleshooting

- **Sculta missing or unsupported**. Run `vectofable doctor` and check `SCULTA_BIN` points to the native 0.5.0 executable. Inspect upstream installation checksums before extracting. [Installation](installation.md)
- **Script validation fails**. Keep the script to named assignments and the supported Sculta-Pipe operations. Use the `unit` parameter for units. Native Sculta errors include its stderr diagnostic and exit code. [API reference](api/sculta.md)
- **GLB contains only one part**. Give each geometry object its own public name. Use `group("name")` for hierarchy. The SDK exports the whole scene with `--scene`.
- **Model size or orientation is unexpected**. Sculta authors in Z-up and exports glTF in Y-up metres. Check the native inspection report and OBJ unit and axis parameters. Adjust the 3D stage scale to change its display size.
- **Renderer rejects an asset**. Use a self-contained GLB or glTF inside the project directory. Regenerate the asset before registering it again. The browser log path accompanies renderer errors, including unsupported compression or WebGL initialization failures.
- **Chromium, Node or FFmpeg missing**. Run `vectofable doctor`, provision the pinned runtime with `vectofable setup`, and confirm FFmpeg includes libx264. A local Chrome or Chromium can be selected with `CHROMIUM_PATH`.
- **Existing output**. Choose a fresh output path or explicitly pass `overwrite=True` for model files and MP4 when replacement is intended.
