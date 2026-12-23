#!/bin/bash
# H62: see cjk_late_test.mjs (needs vite on :5173)
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export CASES LOG WSLENV="CASES:LOG${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/cjk_late_test.mjs" "$W/"; mkdir -p "$W/out" "$ROOT/out/win"
( cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node cjk_late_test.mjs" 2>&1 | tr -d '\r' ) | tee "$ROOT/out/win/cjk_late_result.txt"
cp "$W/out/cjk_late.png" "$ROOT/out/win/" 2>/dev/null; grep -q "^PASS" "$ROOT/out/win/cjk_late_result.txt"
