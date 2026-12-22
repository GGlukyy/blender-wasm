#!/bin/bash
# Interactive tools (real events) web = desktop 5.3.1. EV_ONLY=case,case; BASE, Q. Desktop answers are cached (out/desk_ref).
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); T=$( [ -n "$Q$SIM_Q" ] && echo sim || echo pc ); O=$ROOT/out/win; mkdir -p "$O"
export Q BASE EV_ONLY EV_SKIP WSLENV="Q:BASE:EV_ONLY:EV_SKIP${WSLENV:+:$WSLENV}"; cp "$ROOT"/scripts/evsim_test.{py,mjs} "$ROOT/scripts/g13_lib.mjs" "$W/"; cd "$W"
[ -z "$EV_ONLY" ] && export DESK_REF=evsim:evsim_test.py
NODE_OPTIONS= DESK_SEC=900 "$ROOT/scripts/desk_gui.sh" --factory-startup --enable-event-simulate --window-geometry 0 0 1400 850 --python evsim_test.py | grep -a "^EV" > "$O/evsim_desk.txt"
cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node evsim_test.mjs" 2>&1 | stdbuf -oL tr -d '\r' | grep -a "^EV\|rror" > "$O/evsim_$T.txt"
python3 -I "$ROOT/scripts/evsim_cmp.py" "$O/evsim_desk.txt" "$O/evsim_$T.txt" "$ROOT/scripts/evsim_known.txt"
