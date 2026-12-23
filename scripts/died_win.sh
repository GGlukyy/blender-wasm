#!/bin/bash
# died_test.mjs: BASE, Q like g13_win.sh.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q BASE G13_LOG WSLENV="Q:BASE:G13_LOG${WSLENV:+:$WSLENV}"
mkdir -p "$ROOT/out/win"; cp "$ROOT"/scripts/{g13_lib,died_test}.mjs "$W/"; R=$ROOT/out/win/died_result.txt
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node died_test.mjs" 2>&1 | stdbuf -oL tr -d '\r' | tee "$R"
grep -q "^PASS" "$R"
