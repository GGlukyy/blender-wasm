#!/bin/bash
# RAM P0 (4. 12.): shadows OFF→ON in iPad-profile MP regrows the shadow pool. Screens out/win/shadow_off.png / shadow_on.png.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q WSLENV="Q${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/shadow_toggle_test.mjs" "$W/"; mkdir -p "$W/out" "$ROOT/out/win"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node shadow_toggle_test.mjs" 2>&1 | tr -d '\r' | grep -a "^SHT\|^PASS\|^FAIL\|^ERR"
cp "$W"/out/shadow_*.png "$ROOT/out/win/" 2>/dev/null
