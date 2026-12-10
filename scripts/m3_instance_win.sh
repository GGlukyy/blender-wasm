#!/bin/bash
# M3: 2 tabs, iPad warning + "close the other" (save + closed.html) + restore in the new tab. Q volitelně.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q WSLENV="Q${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/m3_instance_test.mjs" "$W/"; mkdir -p "$W/out"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node m3_instance_test.mjs" 2>&1 | tr -d '\r' | tail -30
cp "$W/out/m3_warn.png" "$W/out/m3_b.png" "$ROOT/out/" 2>/dev/null
