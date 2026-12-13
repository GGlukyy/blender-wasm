#!/bin/bash
# H82 (13. 12.): GPU check of the isnan/isinf emulation in the WebGPU GLSL preamble (scripts/h82_isnan_test.py via ops_test.mjs).
# Env Q (page query). PASS = every pixel channel 1.0 (NaN/inf/finite classified right, scalar + vector forms).
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
export Q OPS_PY=h82_isnan_test.py OPS_MAXS=150 WSLENV="Q:OPS_PY:OPS_MAXS${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/h82_isnan_test.py" "$ROOT/scripts/ops_test.mjs" "$W/"; mkdir -p "$W/out" "$ROOT/out/win"
R=$(cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r')
echo "$R" | grep -a -E "H82ISNAN|OPS_TIMEOUT|PAGEERR" | head -5
echo "$R" | grep -a -q "OPS H82ISNAN ok" && echo "PASS h82_isnan" || { echo "FAIL h82_isnan"; exit 1; }
