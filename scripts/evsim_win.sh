#!/bin/bash
# Interactive tools (real events) web = desktop 5.3.1. EV_ONLY=case,case; EV_SET=2 = second set (evsim2_cases.py: toolbar, gizmos, pies, fields, areas, paint); EV_FAST=1 = no rest between the events; EV_UNDO=1 = also 2x undo + 2x redo after each case (set 2); EV_SEED=<n> [EV_N=100] = random cases (evsim3_cases.py). BASE, Q. Desktop answers are cached (out/desk_ref).
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); N=evsim$EV_SET${EV_FAST:+f}${EV_UNDO:+u}; [ -n "$EV_SEED" ] && { EV_SET=2; N=evsim3_$EV_SEED${EV_FAST:+f}${EV_UNDO:+u}; }; T=$( [ -n "$Q$SIM_Q" ] && echo sim || echo pc ); O=$ROOT/out/win; mkdir -p "$O"
export Q BASE EV_ONLY EV_SKIP EV_SET WSLENV="Q:BASE:EV_ONLY:EV_SKIP:EV_SET:EV_FROM:EV_FAST:EV_UNDO${WSLENV:+:$WSLENV}"; cp "$ROOT"/scripts/evsim_test.{py,mjs} "$ROOT"/scripts/evsim2_cases.py "$ROOT/scripts/g13_lib.mjs" "$W/"; cd "$W"
[ -n "$EV_SEED" ] && sed "s/@SEED@/$EV_SEED/; s/@N@/${EV_N:-100}/" "$ROOT/scripts/evsim3_cases.py" >> evsim2_cases.py; KNOWN=$ROOT/scripts/evsim$( [ -n "$EV_SEED" ] && echo 3 || echo "$EV_SET" )_known.txt
# Both sides go on with the next case after a crash (desktop 5.3.1 sometimes dies in the allocator after ~200 cases with popups).
until_done() { export EV_FROM=; : > "$1"; for i in 1 2 3 4 5 6; do "$2" >> "$1"; grep -qa "^EV_DONE" "$1" && break; L=$(grep -a "^EV_TRY" "$1" | tail -1 | cut -d' ' -f2); [ -z "$L" ] || [ "$L" = "$EV_FROM" ] && break; echo "EV_CRASH after $L" >> "$1"; export EV_FROM=$L; done; }
desk() { NODE_OPTIONS= DESK_SEC=2000 "$ROOT/scripts/desk_gui.sh" --factory-startup --enable-event-simulate --window-geometry 0 0 1400 850 --python evsim_test.py | grep -a "^EV"; }
web() { cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node evsim_test.mjs" 2>&1 | stdbuf -oL tr -d '\r' | grep -a "^EV\|rror"; }
C=$ROOT/out/desk_ref/${N}_$(cat evsim_test.py evsim2_cases.py | tr -d '\r' | sha1sum | cut -c1-10).txt; mkdir -p "$ROOT/out/desk_ref"
if [ -z "$EV_ONLY" ] && [ -s "$C" ]; then cp "$C" "$O/${N}_desk.txt"; else until_done "$O/${N}_desk.txt" desk; [ -z "$EV_ONLY" ] && grep -qa "^EV_DONE" "$O/${N}_desk.txt" && cp "$O/${N}_desk.txt" "$C"; fi
[ "$EV_DESK" = 1 ] && exit; until_done "$O/${N}_$T.txt" web
CMP="python3 -I $ROOT/scripts/evsim_cmp.py"; $CMP "$O/${N}_desk.txt" "$O/${N}_$T.txt" "$KNOWN" > "$O/${N}_$T.cmp"
# What differs runs once more on both sides: desktop in a hidden window sometimes draws too slowly for gizmos and pies.
B=$(awk '/^BAD/{print $2}' "$O/${N}_$T.cmp" | paste -sd,)
if [ -n "$B" ] && [ -z "$EV_ONLY" ]; then echo "again: $B"; export EV_ONLY=$B
  until_done "$O/${N}_desk2.txt" desk; $CMP --merge "$O/${N}_desk.txt" "$O/${N}_desk2.txt"; cp "$O/${N}_desk.txt" "$C"
  until_done "$O/${N}_${T}2.txt" web; $CMP --merge "$O/${N}_$T.txt" "$O/${N}_${T}2.txt"
  $CMP "$O/${N}_desk.txt" "$O/${N}_$T.txt" "$KNOWN" > "$O/${N}_$T.cmp"
fi
cat "$O/${N}_$T.cmp"
