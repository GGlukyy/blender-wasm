#!/bin/bash
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win
export Q WSLENV="Q${WSLENV:+:$WSLENV}"
cp "$(dirname "$0")/startup_time_test.mjs" "$W/"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node startup_time_test.mjs" 2>&1 | tr -d '\r' | tail -14
