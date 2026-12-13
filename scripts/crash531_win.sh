#!/bin/bash
# 13. 12.: 5.3.1 crash fixes (rotation convert with empty Action, UV select after removing last UV map) web vs desktop 5.3.1 (scripts/crash531_test.py; desktop: ~/ref/blender-linux/run.sh, values below). Env Q.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
export Q OPS_PY=crash531_test.py OPS_MAXS=150 WSLENV="Q:OPS_PY:OPS_MAXS${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/crash531_test.py" "$ROOT/scripts/ops_test.mjs" "$W/"; mkdir -p "$W/out"
R=$(cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r')
echo "$R" | grep -a -E "OPS CRASH531|OPS_TIMEOUT|PAGEERR|abort" | head -4
DESK="OPS CRASH531 rot=QUATERNION uvsel=ok"   # desktop 5.3.1 -b: rot=QUATERNION (5.3.0 crashed); uvsel is UI-only (web)
echo "$R" | grep -a -q "^$DESK" && echo "PASS crash531 (no crash, = desktop 5.3.1)" || { echo "FAIL crash531 (desktop: $DESK)"; exit 1; }
