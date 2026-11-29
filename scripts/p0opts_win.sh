#!/bin/bash
# P0: přepínače plná verze / CJK na úvodní obrazovce (iPad sim). Výstup: řádek P0OPTS PASS/FAIL, out/win/p0opts.png
if [ -n "$SIM_Q" ]; then echo "ZNÁMÉ OMEZENÍ p0opts: v regress_sim nemá smysl (SIM_Q vnutí cycles=0 i plné verzi; test si iPad simuluje sám) — běží v regress_all"; exit 0; fi
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
cp "$ROOT/scripts/p0opts_test.mjs" "$W/"; mkdir -p "$W/out" "$ROOT/out/win"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node p0opts_test.mjs" 2>&1 | tr -d '\r'
cp "$W/out/p0opts.png" "$ROOT/out/win/" 2>/dev/null
