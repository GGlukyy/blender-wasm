#!/bin/bash
# previews_test.mjs: Preview panels of light + material, node previews. BASE, Q like g13_win.sh.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q BASE G13_LOG WSLENV="Q:BASE:G13_LOG${WSLENV:+:$WSLENV}"
mkdir -p "$ROOT/out/win"; cp "$ROOT"/scripts/{g13_lib,previews_test}.mjs "$W/"; R=$ROOT/out/win/previews_result.txt
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node previews_test.mjs" 2>&1 | stdbuf -oL tr -d '\r' | tee "$R"
grep -q "^PASS" "$R"
