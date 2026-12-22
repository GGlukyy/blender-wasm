#!/bin/bash
# T8(b): navigation smoothness numbers (fps, frame ms, events per frame) for 1-finger orbit + 2-finger pinch/pan. Q, SHADING volitelně.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q SHADING H88 PHASES TRACE DEPTHNAV WSLENV="Q:SHADING:H88:PHASES:TRACE:DEPTHNAV${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/nav_perf_test.mjs" "$W/"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node nav_perf_test.mjs" 2>&1 | tr -d '\r' | grep NAVPERF
