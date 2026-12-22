#!/bin/bash
# L6/L6b (13. 12.): launch screen v2 + old → out/launch_screen/v2_*.png + PASS/FAIL (fold, popovers, auto-launch, crash guard).
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
export L6V L6VIEW L6AUTO PW_LANG="${PW_LANG:-en-US}" WSLENV="L6V:L6VIEW:L6AUTO:PW_LANG${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/l6_splash_test.mjs" "$W/"; mkdir -p "$W/out" "$ROOT/out/launch_screen"; rm -f "$W"/out/v2_*.png
(cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node l6_splash_test.mjs" 2>&1 | tr -d '\r' | grep -a -E "^L6|PAGEERROR|Error") | tee "$ROOT/out/win/l6_splash.txt"
cp "$W"/out/v2_*.png "$ROOT/out/launch_screen/" 2>/dev/null
[ -n "$L6V$L6VIEW$L6AUTO" ] || { grep -q "^L6 PASS all" "$ROOT/out/win/l6_splash.txt" && echo "PASS l6_splash" || { echo "FAIL l6_splash"; exit 1; }; }
