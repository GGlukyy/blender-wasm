#!/bin/bash
# G14: touch / Pencil / keyboard sequences of docs/INPUT_AUDIT.md. BASE, Q, G13_LOG as g13_win.sh.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q BASE G13_LOG WSLENV="Q:BASE:G13_LOG${WSLENV:+:$WSLENV}"
mkdir -p "$ROOT/out/win"; cp "$ROOT/scripts/g13_lib.mjs" "$ROOT/scripts/g14_input_test.mjs" "$W/"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node g14_input_test.mjs" 2>&1 | stdbuf -oL tr -d '\r' | tee "$ROOT/out/win/g14_input_result.txt"
grep -q "^PASS" "$ROOT/out/win/g14_input_result.txt"
