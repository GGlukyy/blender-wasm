#!/bin/bash
# P4: exceptions from libraries (EXR, VDB, std::) on bad files are still caught (Blender code mostly built with -fignore-exceptions) = desktop 5.3.1. Env Q.
# Reference scripts/testdata/p4_errpath.txt: ~/ref/blender-linux/run.sh scripts/p4_errpath_test.py | grep "^OPS P4"
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
export Q OPS_PY=p4_errpath_test.py OPS_MAXS=200 WSLENV="Q:OPS_PY:OPS_MAXS${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/p4_errpath_test.py" "$ROOT/scripts/ops_test.mjs" "$W/"; mkdir -p "$W/out"
R=$(cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r')
echo "$R" | grep -a -E "OPS_TIMEOUT|PAGEERR|abort" | sort -u | head -4
diff <(echo "$R" | grep -a "^OPS P4") "$ROOT/scripts/testdata/p4_errpath.txt" && echo "PASS p4_errpath (= desktop 5.3.1)" || { echo "FAIL p4_errpath (< web, > desktop)"; exit 1; }
