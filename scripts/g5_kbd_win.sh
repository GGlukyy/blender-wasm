#!/bin/bash
# G5: iPad text field via the soft-keyboard sink: Cmd+A/C = Ctrl, Tab keeps focus, iOS callout paste lands. Q optional (default lean sim iPad).
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q WSLENV="Q${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/g5_kbd_test.mjs" "$W/"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node g5_kbd_test.mjs" 2>&1 | tr -d '\r' | grep -E "^G5|PAGEERROR"
