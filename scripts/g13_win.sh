#!/bin/bash
# G13 data loss tests: g13_win.sh update|autosave|localdir. BASE = server (default :5173), Q = query, G13_LOG=1 = console lines.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q BASE G13_LOG WSLENV="Q:BASE:G13_LOG${WSLENV:+:$WSLENV}"
mkdir -p "$ROOT/out/win"; cp "$ROOT/scripts/g13_lib.mjs" "$ROOT/scripts/g13_$1_test.mjs" "$W/"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node g13_$1_test.mjs" 2>&1 | stdbuf -oL tr -d '\r' | tee "$ROOT/out/win/g13_$1_result.txt"
grep -q "^PASS" "$ROOT/out/win/g13_$1_result.txt"
