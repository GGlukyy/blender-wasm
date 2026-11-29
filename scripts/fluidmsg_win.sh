#!/bin/bash
# P0: lean bez Mantaflow → srozumitelná hláška (Physics ▸ Fluid, Quick Liquid/Smoke). Q volitelně (výchozí lean sim).
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
Q=${Q-cycles=0&webkit_sim=1&ipad=1}; export Q WSLENV="Q${WSLENV:+:$WSLENV}"
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
cp "$ROOT/scripts/fluidmsg_test.py" "$ROOT/scripts/ops_test.mjs" "$W/"; mkdir -p "$W/out" "$ROOT/out/win"
cd "$W" && cmd.exe /c "set OPS_PY=fluidmsg_test.py&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r' | grep -a "^OPS\|Error" | tee "$ROOT/out/win/fluidmsg_result.txt"
