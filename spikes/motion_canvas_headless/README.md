# Headless Motion Canvas spike

Use Node.js 24.18.0, npm, FFmpeg with `libx264`, and FFprobe. Run the following from this directory.

```sh
npm ci --ignore-scripts
npx --no-install playwright install --only-shell chromium
npm test
node render.mjs sample.json output
```

On a clean Ubuntu runner, add `--with-deps` to the browser installation command. Set `CHROMIUM_PATH` to use a locally installed Chrome or Chromium. Set `FFMPEG` and `FFPROBE` to absolute executable paths when those tools are outside `PATH`.

The runner accepts a small scene document and a new output directory. It writes `vectofable-spike/000000.png` through `vectofable-spike/000047.png` and `sample.mp4` with the default fixture. The fixture animates a circle past a label for two seconds. The renderer verifies the frame sequence and probes the encoded file before reporting success.

To exercise error handling, pass `--force-failure` and use a fresh output path. The run uses an unregistered exporter ID to exercise Motion Canvas’s failure event and exits with status 1.

See the [renderer decision](../../docs/architecture/renderer-decision.md) for the integration boundary and verification status.
