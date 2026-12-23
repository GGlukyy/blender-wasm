#!/bin/bash
# G12 #10 / #20: see g12_pool_test.mjs (needs vite on :5173; measurement only)
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); cp "$ROOT/scripts/g12_pool_test.mjs" "$W/"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node g12_pool_test.mjs" 2>&1 | tr -d '\r' | tee "$ROOT/out/win/g12_pool_result.txt"
