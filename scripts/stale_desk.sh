#!/bin/bash
# The pictures of stale_win.sh from desktop 5.3.1 (same env: EV_SET, EV_ONLY, EV_SHADE) → out/win/stale_desk/<case>_<a|b|c|d>.png: is a "STALE" also on desktop?
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}; W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
(sed '/^bpy\.app\.timers\.register(tick,/d' "$ROOT/scripts/evsim_test.py"; cat "$ROOT/scripts/stale_test.py") > "$W/stale_desk.py"; cp "$ROOT/scripts/evsim2_cases.py" "$W/"; cd "$W"; rm -rf out/stale_desk
export EV_ONLY EV_SKIP EV_SET EV_FROM EV_SHADE WSLENV="EV_ONLY:EV_SKIP:EV_SET:EV_FROM:EV_SHADE${WSLENV:+:$WSLENV}"
DESK_SEC=${DESK_SEC:-2000} "$ROOT/scripts/desk_gui.sh" --factory-startup --enable-event-simulate --window-geometry 0 0 1400 850 --python stale_desk.py | grep -a "ERR\|EXCEPTION\|EV_DONE"
rm -rf "$ROOT/out/win/stale_desk"; cp -r out/stale_desk "$ROOT/out/win/stale_desk"
