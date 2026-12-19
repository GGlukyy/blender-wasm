#!/bin/bash
# T9f: compact hardware-keyboard bar (numpad/Esc/F-keys) + ⚙ Emulate Numpad. T9F PASS|FAIL. Q optional.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q T9FSHOT WSLENV="Q:T9FSHOT${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/t9f_hwbar_test.mjs" "$W/"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node t9f_hwbar_test.mjs" 2>&1 | tr -d '\r' | grep -E "^T9F|PAGEERROR"
