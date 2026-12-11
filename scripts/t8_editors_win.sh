#!/bin/bash
# T8: 2-finger pan/pinch in 12 other editors (text, outliner, graph, dopesheet, VSE, spreadsheet, properties, NLA, console, info, clip, GN). T8 PASS|FAIL. Q optional.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q T8SHOT T8DBG WSLENV="Q:T8SHOT:T8DBG${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/t8_editors_test.mjs" "$W/"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node t8_editors_test.mjs" 2>&1 | tr -d '\r' | grep -E "^T8 |PAGEERROR"
