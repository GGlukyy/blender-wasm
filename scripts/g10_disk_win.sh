#!/bin/bash
# G10 #5/#18: save into a picked folder: failed close() = error + good file kept; two folders of the same name. BASE = server (default :5173).
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q BASE G10_LOG WSLENV="Q:BASE:G10_LOG${WSLENV:+:$WSLENV}"
mkdir -p "$W/blends" "$ROOT/out/win"; cp "$ROOT/scripts/testdata/blend64_ref.blend" "$W/blends/"; cp "$ROOT/scripts/g10_disk_test.mjs" "$W/"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node g10_disk_test.mjs" 2>&1 | tr -d '\r' | tee "$ROOT/out/win/g10_disk_result.txt"
