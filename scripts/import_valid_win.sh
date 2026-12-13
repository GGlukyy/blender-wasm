#!/bin/bash
# 13. 12.: PLY + FBX round trip counts web vs desktop 5.3.1 (scripts/import_valid_test.py; desktop: ~/ref/blender-linux/run.sh, values below). Env Q.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
export Q OPS_PY=import_valid_test.py OPS_MAXS=150 WSLENV="Q:OPS_PY:OPS_MAXS${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/import_valid_test.py" "$ROOT/scripts/ops_test.mjs" "$W/"; mkdir -p "$W/out"
R=$(cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r')
echo "$R" | grep -a -E "OPS IMPV|OPS_TIMEOUT|PAGEERR|abort" | head -4
DESK="OPS IMPV ply=555/500/1968 fbx=507/500/1968"   # desktop 5.3.1 + 5.3.0 Linux, 13. 12.
echo "$R" | grep -a -q "^$DESK" && echo "PASS import_valid (= desktop 5.3.1)" || { echo "FAIL import_valid (desktop: $DESK)"; exit 1; }
