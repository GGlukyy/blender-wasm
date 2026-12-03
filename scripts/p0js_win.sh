#!/bin/bash
# WEEKEND P0 (H50i): JS heap per realm (main + workers). Q="cycles=0&webkit_sim=1&ipad=1" SUF=x p0js_win.sh mp|solid [secs]
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q WSLENV="Q${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/p0js_test.mjs" "$W/"; mkdir -p "$ROOT/out/win"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node p0js_test.mjs ${1:-mp} ${2:-30}" 2>&1 | tr -d '\r' | grep -a "^REALM\|^SUM\|^CONSOLE\|Error" | tee "$ROOT/out/win/p0js_${SUF:-x}.log" | cut -c1-400
