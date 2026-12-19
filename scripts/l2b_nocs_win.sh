#!/bin/bash
# L2b: Czech browser → launcher Czech, but no Czech text in the shell UI while Blender runs (key bar, saved note, file-browser bar, Files panel). Q optional.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q WSLENV="Q${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/l2b_nocs_test.mjs" "$W/"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node l2b_nocs_test.mjs" 2>&1 | tr -d '\r' | grep -E "^L2B|PAGEERROR"
