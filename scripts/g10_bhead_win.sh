#!/bin/bash
# G10 #3: unique block addresses in a big .blend from the 32-bit build. BASE = server (default :5173), N = objects.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export N BASE WSLENV="N:BASE${WSLENV:+:$WSLENV}"
mkdir -p "$W/blends" "$ROOT/out/win"; cp "$ROOT/scripts/testdata/blend64_ref.blend" "$W/blends/"; cp "$ROOT/scripts/g10_bhead_test.mjs" "$W/"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node g10_bhead_test.mjs" 2>&1 | tr -d '\r' | tee "$ROOT/out/win/g10_bhead_result.txt"
