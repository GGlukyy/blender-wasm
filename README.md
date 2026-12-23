# Blender Web — unofficial port

[![Try it on itch.io](https://img.shields.io/badge/Try_it-itch.io-FA5C5C?logo=itchdotio&logoColor=white)](https://ggluki.itch.io/blender-web-unofficial-test)
![Blender 5.3.1](https://img.shields.io/badge/Blender-5.3.1-555)
![WebGPU](https://img.shields.io/badge/WebGPU-WebAssembly-654FF0?logo=webassembly&logoColor=white)
![Chrome](https://img.shields.io/badge/Chrome-supported-4285F4?logo=googlechrome&logoColor=white)
![iPad Safari](https://img.shields.io/badge/iPad_Safari-beta-000000?logo=apple&logoColor=white)
![License GPL](https://img.shields.io/badge/license-GPL-blue)

Real Blender compiled to WebAssembly + WebGPU. No install, runs in the browser — on desktop and on iPad (beta: touch, Apple Pencil, keyboard).

![Blender running in a browser tab: launcher, Launch, Suzanne, subdivision, Material Preview](docs/media/demo.gif)
*Recorded on a PC in Chrome (frame drawn around the capture; loading sped up). [MP4 version](docs/media/demo.mp4).*

<!-- iPad recording slot: ![Blender on iPad Safari](docs/media/ipad.gif) -->

## Works
Modeling · Edit Mode · Sculpt · Geometry Nodes · UV · Texture Paint · Grease Pencil · Solid / Material Preview / Rendered (EEVEE) · open, save, import, export · add-ons from disk

## Limits
- Heavy scenes in Material Preview / Rendered can be slow on iPad
- Long session → switching to Rendered can freeze. Save first.
- "Out of memory" on iPad: close the tab completely and open it again
- Cycles, fluid simulation and video export (MP4 without sound) only in the full build: default on computers with more than 4 GB RAM, opt-in on iPad
- No sound · Blender UI in English only · needs WebGPU (Chrome/Edge, Safari on iPadOS 26+)

## Next
Own name + icon · faster iPad viewport · less memory on iPad · launcher with optional auto-launch is in (⚙ in the start screen; back to it via Help ▸ Launcher & settings)

## Bugs
Open an [issue](https://github.com/GGlukyy/blender-wasm/issues) or comment on itch.io: device + browser, steps, screenshot.
If desktop Blender does the same, it's a Blender bug, not this port.

## Build
Linux or WSL2, takes hours. The steps are collected from the scripts; a build from an empty folder has not been repeated recently, please report what fails.
```bash
make toolchain blender blender-assets deps dep-python dep-numpy
for d in fftw3 libwebp openjpeg libharu sqlite_bz2 ffmpeg; do make dep-$d; done   # ffmpeg + x264: full build only
ln -s blender blender-5.3                                  # path used by the link script
make configure-blender && ninja -C build-blender blender   # its last link step fails, that is expected
BUILD=$PWD/build-blender bash scripts/.link53.sh           # the real link → demo/public
cd demo && pnpm install && pnpm dev
```
iPad build: also `-DWITH_MOD_FLUID=OFF`. Full build: options in `scripts/cycles_pc_build.sh`.
Blender source with the WebGPU backend: [GGlukyy/blender](https://github.com/GGlukyy/blender), branch `ipad-5.3.1`; the exact commit is `BLENDER_REF` in the `Makefile`. The published page shows the commits it was built from (ⓘ ▸ Source, "Licences and source code").

---
Unofficial, not affiliated with the Blender Foundation. "Blender" is their trademark.
Based on [HeyPuter/blender-wasm](https://github.com/heyputer/blender-wasm) and [HeyPuter/blender](https://github.com/heyputer/blender) — thanks for the original port. Modified 2026. GPL licensed; libraries and other sources: [docs/THIRD_PARTY.md](docs/THIRD_PARTY.md).
