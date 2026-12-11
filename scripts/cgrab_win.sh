#!/bin/bash
# G1: continuous grab (Pointer Lock) while dragging a number field; PASS line. Q optional.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q T8SHOT T8DBG WSLENV="Q:T8SHOT:T8DBG${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/cgrab_test.mjs" "$W/"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node cgrab_test.mjs" 2>&1 | tr -d '\r' | grep -aE "PASS|FAIL|pointerLock|X před|PAGEERROR"
