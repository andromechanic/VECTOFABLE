# Third-party notices

Vectofable's Python package uses JSON Schema and platformdirs. The user-provisioned npm runtime installs the lockfile's dependency set. Its direct dependencies are Motion Canvas 3.17.2 (MIT), Playwright 1.66.1 (Apache-2.0), Three.js 0.188.0 (MIT), and Vite 5.4.21 (MIT). npm packages carry their own notices. Chromium is provided through Playwright or by the user's browser installation. [Runtime lockfile](src/vectofable/resources/renderer/package-lock.json)

Sculta 0.5.0 is a separately installed, optional GPL-3.0-or-later executable. Sculta-assisted example geometry is authored in Vectofable's original recipes. The package ships the Python adapter and recipes. [Sculta license](https://github.com/wrong-nebula/sculta/blob/v0.5.0/LICENSE) · [Integration decision](docs/architecture/sculta.md)

FFmpeg and FFprobe are user-provided executables. Licensing varies by build and enabled libraries. The MP4 path uses a build that exposes the libx264 encoder. [FFmpeg licensing](https://ffmpeg.org/legal.html)
