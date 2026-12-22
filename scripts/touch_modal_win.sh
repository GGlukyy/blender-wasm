#!/bin/bash
# Modal pad prstem (Windows Chrome). Vyžaduje běžící vite na :5173.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
cp "$ROOT/scripts/touch_modal_test.mjs" "$W/"; mkdir -p "$W/out"
mkdir -p "$ROOT/out/win"; cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node touch_modal_test.mjs" 2>&1 | tr -d '\r' | tail -12 | tee "$ROOT/out/win/touch_modal.txt"
mkdir -p "$ROOT/out/win"; cp "$W"/out/tmodal.png "$ROOT/out/win/" 2>/dev/null
grep -q "^PASS: touch modal" "$ROOT/out/win/touch_modal.txt"
