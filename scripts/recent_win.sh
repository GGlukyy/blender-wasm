#!/bin/bash
# 4. 12.: Open Recent po reloadu stránky (OPFS config). Q volitelně.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q WSLENV="Q${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/recent_test.mjs" "$W/"; mkdir -p "$ROOT/out/win"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node recent_test.mjs" 2>&1 | tr -d '\r' | grep -a "^R1\|^R2\|PASS\|FAIL\|Error" | tee "$ROOT/out/win/recent.log"
