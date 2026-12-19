#!/bin/bash
# G5: soft keyboard for Text Editor / 3D text edit (blender_web_text_area). G5T PASS|FAIL. Q optional.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q G5TSHOT WSLENV="Q:G5TSHOT${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/g5_textarea_test.mjs" "$W/"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node g5_textarea_test.mjs" 2>&1 | tr -d '\r' | grep -E "^G5T |PAGEERROR"
