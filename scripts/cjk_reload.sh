#!/bin/bash
# H62: see cjk_reload_test.py. Needs ~/ref/blender-linux (desktop Blender for comparison).
ROOT=$(cd "$(dirname "$0")/.." && pwd); D=$HOME/ref/blender-linux; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
cp -r "$D/blender-${BV:-5.3.1}-linux-x64/5.3/datafiles" "$T/"
MAIN_JS=${MAIN_JS:-$ROOT/demo/src/main.js} BLENDER_SYSTEM_DATAFILES=$T/datafiles "$D/run.sh" "$ROOT/scripts/cjk_reload_test.py" 2>&1 | grep -a "CJK_RELOAD\|Error\|File" | tee "$T/r.txt"; grep -q "^CJK_RELOAD PASS" "$T/r.txt"
