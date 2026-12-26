#!/bin/bash
# Does the user ever look at an old picture? Screenshot after each interactive case = screenshot after a forced rebuild + redraw of everything (stale_test.py).
# EV_SET=2 = second set of cases, EV_SHADE=RENDERED|MATERIAL, EV_ONLY=case,case, EV_LIM=<pixels that may differ>, EV_KEEP=1 = save every picture, Q, BASE. Different pairs → out/win/stale/. Known harmless ones: BACKLOG "Dropped frames + stale pictures".
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); mkdir -p "$W/out"; rm -rf "$W/out/stale"
export Q BASE EV_ONLY EV_SKIP EV_SET WSLENV="Q:BASE:EV_ONLY:EV_SKIP:EV_SET:EV_FROM:EV_SHADE:EV_LIM:EV_KEEP:V${WSLENV:+:$WSLENV}"; cp "$ROOT"/scripts/{evsim_test,evsim2_cases,stale_test}.py "$ROOT"/scripts/{stale_test,g13_lib}.mjs "$W/"; cd "$W"
cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node stale_test.mjs" 2>&1 | tr -d '\r' | tee "$ROOT/out/win/stale.txt" | grep -a "^STALE\|ERR\|pageerror\|pairs\|STOPPED"
rm -rf "$ROOT/out/win/stale"; cp -r out/stale "$ROOT/out/win/stale" 2>/dev/null
grep -aq "pairs, 0 different" "$ROOT/out/win/stale.txt" && echo "PASS stale" || echo "FAIL stale"
