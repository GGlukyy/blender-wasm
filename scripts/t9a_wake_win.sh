#!/bin/bash
# T9a: first touch latency after idle / page freeze. T9A PASS|FAIL. Q optional, T9IDLE_S, T9TOL_MS.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q T9IDLE_S T9TOL_MS WSLENV="Q:T9IDLE_S:T9TOL_MS${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/t9a_wake_test.mjs" "$W/"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node t9a_wake_test.mjs" 2>&1 | tr -d '\r' | grep -E "^T9A|PAGEERROR"
