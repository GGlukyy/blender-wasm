#!/bin/bash
# gpfill_test: GP Fill tool on web (H71 readback). OPS gpfill PASS/FAIL
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q TAG BLEND WSLENV="Q:TAG:BLEND${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/gpfill_test.mjs" "$W/"; mkdir -p "$ROOT/out/win" "$W/out"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node gpfill_test.mjs" 2>&1 | tr -d '\r' | grep -a "^CONSOLE\|^SHOT\|^DONE\|Error" | tee "$ROOT/out/win/gpfill.log"
cp "$W"/out/gpfill.png "$ROOT/out/win/" 2>/dev/null
