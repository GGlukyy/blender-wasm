#!/bin/bash
# T9b: key bar collapses to a pill on hardware keyboard use. T9B PASS|FAIL. Q optional.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q T9IDLE_S T9TOL_MS WSLENV="Q:T9IDLE_S:T9TOL_MS${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/t9b_hwkbd_test.mjs" "$W/"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node t9b_hwkbd_test.mjs" 2>&1 | tr -d '\r' | grep -E "^T9B|PAGEERROR"
