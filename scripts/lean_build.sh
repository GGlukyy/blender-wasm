#!/bin/bash
# Lean (iPad) build: build-5.3 musí být strom BEZ Cycles (grep WITH_CYCLES:BOOL build-5.3/CMakeCache.txt).
# P0 (Lukáš 28. 11.): bez Mantaflow (WITH_MOD_FLUID=OFF) — kapaliny jsou v plné verzi (blender-pc). Výstup: out/publean/.
set -e
ROOT=$(cd "$(dirname "$0")/.." && pwd); cd "$ROOT"; export PATH=$ROOT/emsdk/upstream/emscripten:$PATH
grep -q "WITH_CYCLES:BOOL=OFF" build-5.3/CMakeCache.txt || { echo "build-5.3 není lean strom"; exit 1; }
cmake -DWITH_MOD_FLUID=OFF build-5.3
ninja -C build-5.3 -j${NJ:-12} blender || true   # cmake link selže na wasmfs/bz2 symbolech (normální), link dělá .link53.sh
mkdir -p out/publean; OUT=$ROOT/out/publean bash scripts/.link53.sh
