#!/bin/bash
# L6c: Python op wm.web_launcher (Help ▸ Launcher & settings…) → confirm → ?splash=1. Needs vite :5173. PASS l6c_help.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q WSLENV="Q${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/l6c_help_test.mjs" "$W/"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node l6c_help_test.mjs" 2>&1 | tr -d '\r' | grep -a -E "^C:|^L6C|PAGEERROR"
