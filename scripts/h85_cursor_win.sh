#!/bin/bash
# H85: software cursor while the pointer lock hides the OS cursor during Bevel / G (desktop shows the cursor). Q optional (default PC).
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q WSLENV="Q${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/h85_cursor_test.mjs" "$W/"; mkdir -p "$W/out"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node h85_cursor_test.mjs" 2>&1 | tr -d '\r' | grep -E "^H85|PAGEERROR"
