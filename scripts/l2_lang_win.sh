#!/bin/bash
# L2 (12. 12.): web-shell UI language cs/en (navigator.language + ?lang=). Needs the dev server :5173.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
cp "$ROOT/scripts/l2_lang_test.mjs" "$W/"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node l2_lang_test.mjs" 2>&1 | tr -d '\r' | grep -a -E "^(PASS|FAIL)|Error"
