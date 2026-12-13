#!/bin/bash
# 13. 12.: Shape key Apply to Basis (5.3.1 fix 87a46a9a99f) web vs desktop 5.3.1 (scripts/shapekey_basis_test.py; desktop: ~/ref/blender-linux/run.sh, values below). Env Q.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
export Q OPS_PY=shapekey_basis_test.py OPS_MAXS=150 WSLENV="Q:OPS_PY:OPS_MAXS${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/shapekey_basis_test.py" "$ROOT/scripts/ops_test.mjs" "$W/"; mkdir -p "$W/out"
R=$(cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r')
echo "$R" | grep -a -E "OPS SHAPEKEY|OPS_TIMEOUT|PAGEERR|abort" | head -4
DESK="OPS SHAPEKEY keys=Basis,Key2 basis_z=3.6 eval=3.6"   # desktop 5.3.1 Linux, 13. 12.
echo "$R" | grep -a -q "^$DESK" && echo "PASS shapekey_basis (= desktop 5.3.1)" || { echo "FAIL shapekey_basis (desktop: $DESK)"; exit 1; }
