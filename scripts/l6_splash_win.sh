#!/bin/bash
# L6 (12. 12.): launch screen variants → out/launch_screen/l6_<variant>_<view>.png + PASS/FAIL per shot (button/status visible).
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
export L6V L6VIEW PW_LANG="${PW_LANG:-en-US}" WSLENV="L6V:L6VIEW:PW_LANG${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/l6_splash_test.mjs" "$W/"; mkdir -p "$W/out" "$ROOT/out/launch_screen"; rm -f "$W"/out/l6_*.png
(cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node l6_splash_test.mjs" 2>&1 | tr -d '\r' | grep -a -E "^L6|PAGEERROR|Error")
cp "$W"/out/l6_*.png "$ROOT/out/launch_screen/" 2>/dev/null
