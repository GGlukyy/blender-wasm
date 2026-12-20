#!/bin/bash
# H87: pose-mode bone rotate on 63k-tri skinned mesh, web (Windows Chrome). Perf lines only (no FAIL threshold yet).
# Env: Q (URL params), H87N (steps), H87SUB=1 (Subdivision after Armature), OPS_BARGS (e.g. "-t 1"); passed to Python via OPS_PRE globals.
export Q OPS_BARGS OPS_PRE="H87N=${H87N:-40}; H87SUB=${H87SUB:-0}; H87GPU=${H87GPU:-0}" WSLENV="Q:OPS_BARGS:OPS_PRE${WSLENV:+:$WSLENV}"
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
cp "$ROOT/scripts/h87_pose_perf.py" "$ROOT/scripts/ops_test.mjs" "$W/"; mkdir -p "$W/out"
cd "$W" && cmd.exe /c "set OPS_PY=h87_pose_perf.py&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r' | grep "OPS h87\|DONE\|TIMEOUT\|Error"
