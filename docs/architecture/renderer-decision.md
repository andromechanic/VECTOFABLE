# Renderer decision

Use Motion Canvas 3.17.2 behind the renderer adapter. It exports `Renderer` and `RendererResult` at the package root. The spike calls `Renderer.render()` and observes `onFinished` in a lightweight browser page. The pinned Vite plugin resolves scenes and serves the standard PNG sequence exporter. Playwright launches headless Chromium, and Node starts FFmpeg and FFprobe with explicit argument arrays. [Renderer source](https://github.com/motion-canvas/motion-canvas/blob/v3.17.2/packages/core/src/app/Renderer.ts) · [Rendering guide](https://motioncanvas.io/docs/rendering/)

The adapter must isolate the browser, Vite service, and frame export mechanism from the authoring API and Scene IR. Vite serves the spike only on loopback. The Motion Canvas tooling declares Vite 4 or 5 compatibility and emits a Node CJS API deprecation warning under Vite 5. Keep any dependency on this bridge isolated so it can be replaced independently. [Vite plugin package manifest](https://github.com/motion-canvas/motion-canvas/blob/v3.17.2/packages/vite-plugin/package.json)

| Environment | Result |
| --- | --- |
| Windows x64, Node 24.18.0, headless Google Chrome | All three smoke tests passed. FFprobe reported 640 × 360, 24 fps, 48 H.264 frames, and 2.000 seconds. The intentional exporter failure exited with status 1 and created no output directory. |
| Clean Ubuntu 24.04, Node 24.18.0, Playwright-managed Chromium | GitHub Actions passed the smoke suite, separately rendered the fixture, and uploaded the 48 PNG frames and the MP4. [Linux run](https://github.com/andromechanic/VECTOFABLE/actions/runs/51546940592) |

Node 22, 24, and 26 are LTS lines at the time of the spike. The spike pins the locally tested 24.18.0. Broader version support requires its own verification. [Node.js release schedule](https://nodejs.org/en/about/previous-releases)

The packaged renderer uses the same Motion Canvas frame-export path. The optional Sculta workflow hands model files to a browser-only Three.js layer within the composition. [Sculta integration decision](sculta.md)
