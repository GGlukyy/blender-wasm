#!/bin/bash
# H82 (13. 12.): ?nantest=1 in Windows Chrome (no Blender start). iPad: Lukáš opens ?nantest=1 and reads the banner.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
export Q WSLENV="Q${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/h82_nantest_test.mjs" "$W/"; mkdir -p "$W/out" "$ROOT/out/win"
R=$(cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node h82_nantest_test.mjs" 2>&1 | tr -d '\r')
cp "$W/out/h82_nantest.png" "$ROOT/out/win/" 2>/dev/null
echo "$R" | grep -a -E "^H82NAN|PASS|FAIL"
echo "$R" | grep -a -q "^PASS h82_nantest" || exit 1
