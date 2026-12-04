#!/bin/bash
# RAM step 2 (4. 12.): memory-infra allocator split, 1 min vs end of soak, lean sim iPad profile by default. Q=... SUF=x ram_soak_win.sh [minutes]. Output out/win/ramtrace_<SUF>.log
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q WSLENV="Q${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/ram_trace_test.mjs" "$W/"; mkdir -p "$ROOT/out/win"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ram_trace_test.mjs ${1:-15}" 2>&1 | tr -d '\r' | grep -a "^ALLOC\|^DUMP\|^CONSOLE_STATS\|^SOAK\|^SLOPE\|^PY\|^ERR" | tee "$ROOT/out/win/ramtrace_${SUF:-x}.log"
