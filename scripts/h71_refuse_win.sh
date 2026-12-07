#!/bin/bash
# H71: web refuses Bake Light Probe Volume with a hint ("bake on desktop"). OPS h71 PASS/FAIL. Q optional.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
export Q WSLENV="Q${WSLENV:+:$WSLENV}"
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
cp "$ROOT/scripts/h71_refuse_test.py" "$ROOT/scripts/ops_test.mjs" "$W/"; mkdir -p "$W/out" "$ROOT/out/win"
cd "$W" && cmd.exe /c "set OPS_PY=h71_refuse_test.py&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r' > "$ROOT/out/win/h71_refuse_result.txt"
grep -a "OPS h71" "$ROOT/out/win/h71_refuse_result.txt"
grep -a -q "OPS h71 PASS" "$ROOT/out/win/h71_refuse_result.txt" && grep -a -q "render_after PASS" "$ROOT/out/win/h71_refuse_result.txt" && echo "PASS h71_refuse" || echo "FAIL h71_refuse"
