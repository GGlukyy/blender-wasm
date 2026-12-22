#!/bin/bash
# U4: import ops open the system picker at once (cancel, no-activation fallback, Append bar). U4 PASS|FAIL. Q optional (default PC).
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q U4SHOT WSLENV="Q:U4SHOT${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/u4_direct_test.mjs" "$W/"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node u4_direct_test.mjs" 2>&1 | tr -d '\r' | grep -E "^U4 |^LOG |PAGEERROR" | tee "$ROOT/out/win/u4_direct.txt"
grep -q "^U4 PASS" "$ROOT/out/win/u4_direct.txt" && echo "PASS u4_direct" || { echo "FAIL u4_direct"; exit 1; }
