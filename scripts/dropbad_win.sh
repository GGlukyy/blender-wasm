#!/bin/bash
# 4. 12.: lišta při neúspěšném importu přetaženého souboru (.abc/.usd); .obj dál projde bez lišty. Q volitelně.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q WSLENV="Q${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/dropbad_test.mjs" "$W/"; mkdir -p "$ROOT/out/win"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node dropbad_test.mjs" 2>&1 | tr -d '\r' | grep -a "^LOG\|^BAR\|PASS\|FAIL\|Error" | tee "$ROOT/out/win/dropbad.log"
