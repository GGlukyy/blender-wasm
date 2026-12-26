#!/bin/bash
# A/B of the build in demo/public (window redraw ms, passes, memory): Q=… SH=SOLID,MATERIAL,MANYS,MANYM scripts/ab_win.sh. Deploy the other build in between, 2+ rounds.
ROOT=$(cd "$(dirname "$0")/.." && pwd); W=/mnt/c/Users/$(ls /mnt/c/Users | grep -v -i -E "public|default|all users|desktop.ini" | head -1)/p2win
cp "$ROOT/scripts/ab_test.mjs" "$W/"; cd "$W"
export Q=${Q:-cycles=0&webkit_sim=1&ipad=1} CHROME='C:\Program Files\Google\Chrome\Application\chrome.exe' WSLENV="Q:SH:ENVJ:SETTLE:IT:CHROME${WSLENV:+:$WSLENV}"
cmd.exe /c "node ab_test.mjs" 2>&1 | tr -d '\r'
