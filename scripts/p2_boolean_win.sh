#!/bin/bash
# P2: exact boolean (per-thread GMP cache, demo/web_stubs.cpp) = desktop 5.3.1 in 15 cases × 3 runs. Env Q.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
export Q OPS_PY=p2_boolean_test.py OPS_MAXS=200 WSLENV="Q:OPS_PY:OPS_MAXS${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/p2_boolean_test.py" "$ROOT/scripts/ops_test.mjs" "$W/"; mkdir -p "$W/out"
R=$(cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r')
echo "$R" | grep -a -E "OPS p2bool .*FAIL|OPS p2_boolean|OPS_TIMEOUT|PAGEERR|abort" | sort -u | head -8
echo "$R" | grep -a -q "^OPS p2_boolean PASS" && echo "PASS p2_boolean (= desktop 5.3.1)" || { echo "FAIL p2_boolean"; exit 1; }
