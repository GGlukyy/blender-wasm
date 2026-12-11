#!/bin/bash
# T8: long popup menu over the 3D View: 2-finger scroll + 1-finger LMB drag. T8 PASS|FAIL. Q optional (T8MX = menu x).
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q T8SHOT T8DBG T8MX T8POP WSLENV="Q:T8SHOT:T8DBG:T8MX:T8POP${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/t8_menu_test.mjs" "$W/"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node t8_menu_test.mjs" 2>&1 | tr -d '\r' | grep -E "^T8 |PAGEERROR"
