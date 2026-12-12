#!/bin/bash
# H78: quick workspace switch right after start (fresh profile) → live WGSL translations + Blender-thread stalls. H78 PASS|FAIL.
# Q optional (default lean sim iPad), H78SEQ / H78GAP_S / H78KEYS see the test.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q H78SEQ H78GAP_S H78KEYS H78EXPORT H78ENV H78LOG H78SEP H78PROF H78PROFILE WSLENV="Q:H78SEQ:H78GAP_S:H78KEYS:H78EXPORT:H78ENV:H78LOG:H78SEP:H78PROF:H78PROFILE${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/h78_ws_test.mjs" "$W/"; mkdir -p "$W/out"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node h78_ws_test.mjs" 2>&1 | tr -d '\r' | grep -E "^H78|PAGEERROR"
cp "$W/out/h78_end.png" "$W/out/h78_export.json" "$ROOT/out/win/" 2>/dev/null; mkdir -p "$ROOT/out/win/h78glsl"; mv "$W"/out/h78_glsl_*.glsl "$ROOT/out/win/h78glsl/" 2>/dev/null; true
