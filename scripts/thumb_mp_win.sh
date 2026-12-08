#!/bin/bash
# H74c: manual save in Material Preview (iPad profile) must not add GPU memory (thumbnail in Solid). PASS/FAIL thumb_mp.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q WSLENV="Q${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/thumb_mp_test.mjs" "$W/"; mkdir -p "$W/out" "$ROOT/out/win"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node thumb_mp_test.mjs" 2>&1 | tr -d '\r' | grep -a "^SHT\|^PASS\|^FAIL\|^ERR"
cp "$W"/out/shadow_*.png "$ROOT/out/win/" 2>/dev/null
