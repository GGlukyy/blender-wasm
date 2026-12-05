#!/bin/bash
# RAM step 2 (4. 12.): leak/growth soak, lean sim iPad profile by default. Q=... SUF=x ram_soak_win.sh [minutes]. Output out/win/ramsoak_<SUF>.log
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q SOAK_NOMP SOAK_IDLE SOAK_NOWK SOAK_NOTEL SOAK_NOCONSOLE WSLENV="Q:SOAK_NOMP:SOAK_IDLE:SOAK_NOWK:SOAK_NOTEL:SOAK_NOCONSOLE${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/ram_soak_test.mjs" "$W/"; mkdir -p "$ROOT/out/win"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ram_soak_test.mjs ${1:-15}" 2>&1 | tr -d '\r' | grep -a "^UNDO_KEYS\|^CONSOLE_STATS\|^SOAK\|^SOAK_AFTER\|^SLOPE\|^PY\|^ERR" | tee "$ROOT/out/win/ramsoak_${SUF:-x}.log"
