# Blender Web — unofficial port

[![Try it on itch.io](https://img.shields.io/badge/Try_it-itch.io-FA5C5C?logo=itchdotio&logoColor=white)](https://ggluki.itch.io/blender-web-unofficial-test)
![Blender 5.3.1](https://img.shields.io/badge/Blender-5.3.1-555)
![WebGPU](https://img.shields.io/badge/WebGPU-WebAssembly-654FF0?logo=webassembly&logoColor=white)
![Chrome](https://img.shields.io/badge/Chrome-supported-4285F4?logo=googlechrome&logoColor=white)
![iPad Safari](https://img.shields.io/badge/iPad_Safari-supported-000000?logo=apple&logoColor=white)
![License GPL](https://img.shields.io/badge/license-GPL-blue)

Real Blender compiled to WebAssembly + WebGPU. No install, runs in the browser — on desktop and on iPad (touch, Apple Pencil, keyboard).

![Blender running in a browser tab: launcher, Launch, Suzanne, subdivision, Material Preview](docs/media/demo.gif)
*Recorded on a PC in Chrome (frame drawn around the capture; loading sped up). [MP4 version](docs/media/demo.mp4).*

<!-- iPad recording slot: ![Blender on iPad Safari](docs/media/ipad.gif) -->

## Works
Modeling · Edit Mode · Sculpt · Geometry Nodes · UV · Texture Paint · Grease Pencil · Solid / Material Preview / Rendered (EEVEE) · open, save, import, export · add-ons from disk

## Limits
- Heavy scenes in Material Preview / Rendered can be slow on iPad
- Long session → switching to Rendered can freeze. Save first.
- "Out of memory" on iPad: close the tab completely and open it again
- Cycles only in the full build (desktop default, iPad opt-in) · Blender UI in English only · needs WebGPU (Chrome/Edge, Safari on iPadOS 26+)

## Next
Own name + icon · faster iPad viewport · less memory on iPad · launcher with optional auto-launch is in (⚙ in the start screen; back to it via Help ▸ Launcher & settings)

## Bugs
Open an [issue](https://github.com/GGlukyy/blender-wasm/issues) or comment on itch.io: device + browser, steps, screenshot.
If desktop Blender does the same, it's a Blender bug, not this port.

## Build
```bash
make all && make blender-web
cd demo && pnpm dev
```
Blender source with the WebGPU backend: [GGlukyy/blender](https://github.com/GGlukyy/blender) (branch `ipad`). Dev notes in `docs/` are in Czech.

---
Unofficial, not affiliated with the Blender Foundation. "Blender" is their trademark.
Based on [HeyPuter/blender-wasm](https://github.com/heyputer/blender-wasm) — thanks for the original port. GPL licensed.
