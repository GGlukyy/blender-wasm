#!/bin/bash
# K1: inventory of web Blender. Q="cycles=0" (lean) or empty (PC build). k1_web_win.sh <name> [script.py] → out/k1_<name>.json
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q WSLENV="Q${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/k1_web_test.mjs" "$ROOT/scripts/k1_inv.py" "$ROOT/scripts/k1_gn.py" "$ROOT/scripts/k1_rc.py" "$W/"; mkdir -p "$ROOT/out"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node k1_web_test.mjs k1_$1.json ${2:-k1_inv.py}" 2>&1 | tr -d '\r' | grep -a "^K1WEB\|^CONSOLE"
cp "$W/k1_$1.json" "$ROOT/out/" 2>/dev/null
