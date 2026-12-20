#!/bin/bash
# H87 interactive: real mouse drags (R/G bone in Pose Mode, MMB orbit, G mesh in Object Mode) on a 63k-tri skinned mesh.
# Perf lines only: "OPS h87 drag <modal>:<mode> frames med_ms p90_ms fps". Env: Q, H87SUB=1, OPS_BARGS ("-t 1").
export Q OPS_BARGS OPS_PRE="H87DRAG=1; H87SUB=${H87SUB:-0}; H87GPU=${H87GPU:-0}; H87SIMP=${H87SIMP:-0}" WSLENV="Q:OPS_BARGS:OPS_PRE${WSLENV:+:$WSLENV}"
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
cp "$ROOT/scripts/h87_pose_perf.py" "$ROOT/scripts/h87_drag_test.mjs" "$W/"; mkdir -p "$W/out"
cd "$W" && cmd.exe /c "set OPS_PY=h87_pose_perf.py&& set OPS_MAXS=120&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node h87_drag_test.mjs" 2>&1 | tr -d '\r' | grep "OPS h87\|DONE\|TIMEOUT\|Error\|PAGEERR"
