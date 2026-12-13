#!/bin/bash
# L6b (13. 12.): "Clear data…" on the Pages build (out/pages, server without COOP/COEP, SW isolates) → page comes back isolated + Launch enabled.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
cp "$ROOT/scripts/l6_clear_pages_test.mjs" "$W/"; rm -rf "$W/clr_profile"
node "$ROOT/scripts/pages_server.mjs" "$ROOT/out/pages" 4174 /blender-wasm/ >/tmp/pages_srv_clr.log 2>&1 &
SRV=$!; sleep 2
R=$(cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node l6_clear_pages_test.mjs http://localhost:4174/blender-wasm/ clr_profile" 2>&1 | tr -d '\r')
kill $SRV
echo "$R" | grep -a -E "L6CLEAR|PASS|FAIL|Error" | cut -c1-400
echo "$R" | grep -a -q "^PASS l6_clear_pages"
