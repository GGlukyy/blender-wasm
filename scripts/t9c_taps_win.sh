#!/bin/bash
# T9c: 2-finger tap = Undo, 3-finger tap = Redo. T9C PASS|FAIL. Q optional.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q T9CDBG WSLENV="Q:T9CDBG${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/t9c_taps_test.mjs" "$W/"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node t9c_taps_test.mjs" 2>&1 | tr -d '\r' | grep -E "^T9C|PAGEERROR"
