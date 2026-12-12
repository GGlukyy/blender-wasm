#!/bin/bash
# H82 (13. 12.): Sky Texture world dark dots on the default cube. Runs h82_sky_test.mjs in Windows Chrome (Q default lean sim iPad).
# Env: H82SHADE=MATERIAL|RENDERED, H82PY (extra python, variants), H82TAG (screenshot name out/win/h82/h82_<tag>.png).
export Q="${Q:-cycles=0&webkit_sim=1&ipad=1}" H82SHADE H82PY H82TAG H82SETTLE WSLENV="Q:H82SHADE:H82PY:H82TAG:H82SETTLE${WSLENV:+:$WSLENV}"
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
cp "$ROOT/scripts/h82_sky_test.mjs" "$W/"; mkdir -p "$W/out" "$ROOT/out/win/h82"
R="$ROOT/out/win/h82_${H82TAG:-base}.txt"
(cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node h82_sky_test.mjs" 2>&1 | tr -d '\r' > "$R")
cp "$W"/out/h82_*.png "$ROOT/out/win/h82/" 2>/dev/null
grep -a -E "^H82|PAGEERROR" "$R"
grep -a -q "H82 DONE" "$R" || { echo "FAIL h82 run did not finish"; exit 1; }
