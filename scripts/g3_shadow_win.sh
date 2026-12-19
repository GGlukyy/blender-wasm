#!/bin/bash
# G3 (measurement): heap cost of a 1M-tri mesh's draw batches (hidden → shown → edit → object → deleted). Q optional (default lean sim iPad).
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q WSLENV="Q${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/g3_shadow_test.py" "$ROOT/scripts/g3_shadow_test.mjs" "$W/"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node g3_shadow_test.mjs" 2>&1 | tr -d '\r' | grep -a "^G3\|^OPS g3"
