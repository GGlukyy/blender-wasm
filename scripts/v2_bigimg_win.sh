#!/bin/bash
# F8: obří obrázky (images.new až 16384²) + im.pixels nesmí shodit web (wasm32 4 GB). Q="…" volitelně.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
export Q OPS_ALL OPS_MAXS WSLENV="Q:OPS_ALL:OPS_MAXS${WSLENV:+:$WSLENV}"
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
cp "$ROOT/scripts/v2_bigimg_test.py" "$ROOT/scripts/ops_test.mjs" "$W/"; mkdir -p "$W/out"
cd "$W" && cmd.exe /c "set OPS_PY=v2_bigimg_test.py&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r' | tee "$ROOT/out/win/v2_bigimg_result.txt"
R="$ROOT/out/win/v2_bigimg_result.txt"
if grep -q OPS_DONE "$R" && grep -q "^OPS v2big alive 8" "$R" && grep -q "^OPS v2big pixels 16384 16384 len 0 ok" "$R"; then echo "PASS v2_bigimg (nespadne, 16k pixels = prázdné)"; else echo "FAIL v2_bigimg"; fi
