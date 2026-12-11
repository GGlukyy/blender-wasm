#!/bin/bash
# Hunt 11. 12.: modeling transforms (auto-merge, X-mirror, slides, proportional, to sphere, shear, push/pull, snap, origin_set, skin resize) = desktop 5.3.0. Q optional.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
export Q OPS_ALL OPS_MAXS WSLENV="Q:OPS_ALL:OPS_MAXS${WSLENV:+:$WSLENV}"
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
cp "$ROOT/scripts/v2_ops9_test.py" "$ROOT/scripts/ops_test.mjs" "$W/"; mkdir -p "$W/out"
cd "$W" && cmd.exe /c "set OPS_PY=v2_ops9_test.py&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r' | tee "$ROOT/out/win/v2_ops9_result.txt"
R="$ROOT/out/win/v2_ops9_result.txt"; grep -a "^OPS v2ops9" "$R" | sort > /tmp/v2ops9_web.txt; grep -a "^OPS v2ops9" "$ROOT/scripts/v2_ops9_desk.txt" | sort > /tmp/v2ops9_d.txt
if grep -q OPS_DONE "$R" && [ -s /tmp/v2ops9_d.txt ] && diff /tmp/v2ops9_d.txt /tmp/v2ops9_web.txt; then echo "PASS v2_ops9 (= desktop)"; else echo "FAIL v2_ops9"; fi
