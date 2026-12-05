#!/bin/bash
# RAM lever D (tardisk): 2 tabs with Blender, tab A still reads its assets after tab B wrote its own OPFS tar. Q volitelně.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q WSLENV="Q${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/tardisk2tab_test.mjs" "$W/"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node tardisk2tab_test.mjs" 2>&1 | tr -d '\r' | tail -4
