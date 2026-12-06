#!/bin/bash
# H70: long Python timers on web (no input events). OPS h70_timer PASS/FAIL. Q= as usual.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q WSLENV="Q${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/h70_timer_test.mjs" "$W/"; mkdir -p "$ROOT/out/win"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node h70_timer_test.mjs" 2>&1 | tr -d '\r' | grep -a "^CONSOLE\|^OPS\|Error" | tee "$ROOT/out/win/h70_timer.log"
