#!/bin/bash
# RAM P0 (4. 12.): GPU top-20 + OS memory, Solid then Material Preview. Q="cycles=0&webkit_sim=1&ipad=1" (default) SUF=x ram_top_win.sh [secs] [topN]
# Output out/win/ramtop_<SUF>.log: RAM / MEMTOP / MEMROW lines.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q CYCLE REDRAW CHROME_ARGS WSLENV="Q:CYCLE:REDRAW:CHROME_ARGS${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/ram_top_test.mjs" "$W/"; mkdir -p "$ROOT/out/win"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ram_top_test.mjs ${1:-30} ${2:-20}" 2>&1 | tr -d '\r' | grep -a "^SNAP\|^TEXC\|^STEP\|^RAM\|^MEMTOP\|^MEMROW\|^DONE\|^WARN\|^CONSOLE\|Error" | tee "$ROOT/out/win/ramtop_${SUF:-x}.log" | cut -c1-400
