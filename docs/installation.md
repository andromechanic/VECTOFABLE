# Installation

From the source checkout, install Python 3.11+, Node.js 24 LTS, and FFmpeg with libx264 and FFprobe. Put the executable tools on PATH, or set `FFMPEG` and `FFPROBE` to absolute paths.

```sh
python -m pip install .
vectofable doctor
vectofable setup
```

`setup` asks before provisioning the versioned user cache using the pinned npm lockfile and Playwright Chromium. `--yes` approves those downloads non-interactively and `--offline` uses an already provisioned runtime. On Linux use Playwright's documented system libraries or a compatible local browser. `CHROMIUM_PATH` selects a compatible installed browser. [Node.js downloads](https://nodejs.org/en/download) · [FFmpeg downloads](https://www.ffmpeg.org/download.html) · [Playwright browsers](https://playwright.dev/docs/browsers)

## Optional native Sculta 0.5.0

- **Windows x64**. Download `sculta-windows-x86_64.zip` and its matching checksum file. Run `Get-FileHash -Algorithm SHA256 ./sculta-windows-x86_64.zip` and compare the digest with the upstream value before extracting. Set `$env:SCULTA_BIN = 'C:/your-tools/sculta.exe'` for the current session.
- **Linux x64 or ARM64**. Select the matching `sculta-linux-*-musl.tar.gz` archive. Compare `sha256sum ARCHIVE` against the matching checksum before extracting. Set `export SCULTA_BIN="/your/tools/sculta"` in the current session.
- **macOS Intel or Apple silicon**. Select `sculta-macos-x86_64.tar.gz` or `sculta-macos-aarch64.tar.gz`. Compare `shasum -a 256 ARCHIVE` against the matching checksum before extracting. Set `export SCULTA_BIN="/your/tools/sculta"` in the current session.

Check the native executable with `sculta --version` when it is on PATH, or run `vectofable doctor` to check `SCULTA_BIN`. The verified compatibility target is 0.5.0. [Official release binaries and checksums](https://github.com/wrong-nebula/sculta/releases/tag/v0.5.0)

Sculta is GPL-3.0-or-later. Install it separately for local model generation. Vectofable's distribution boundary is model files produced by the native executable. [Architecture and licensing](architecture/sculta.md)
