#!/bin/bash
# eyedrop_test: colour eyedropper on web. STAGE=shot FIELD=x,y TARGET=x,y
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q STAGE FIELD TARGET WSLENV="Q:STAGE:FIELD:TARGET${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/eyedrop_test.mjs" "$W/"; mkdir -p "$ROOT/out/win" "$W/out"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node eyedrop_test.mjs" 2>&1 | tr -d '\r' | grep -a "^CONSOLE\|^SHOT\|^DONE\|Error" | tee "$ROOT/out/win/eyedrop.log"
cp "$W"/out/eyedrop_*.png "$ROOT/out/win/" 2>/dev/null
