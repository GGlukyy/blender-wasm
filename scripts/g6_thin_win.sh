#!/bin/bash
# G6: Solid box select in Edit Mode, thin box (5 cm / 1 cm) in top ortho + persp: only the 4 top vertices (back ones hidden);
# UV sphere front ortho + persp: all front vertices, no back ones (visible ones not falsely hidden). Q optional.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
export Q WSLENV="Q${WSLENV:+:$WSLENV}"
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); R=$ROOT/out/win/g6_thin_result.txt
cp "$ROOT/scripts/g6_thin_test.py" "$ROOT/scripts/ops_test.mjs" "$W/"
cd "$W" && cmd.exe /c "set OPS_PY=g6_thin_test.py&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r' > "$R"
grep -a "^OPS g6" "$R"
# 23. 12.: the answer of desktop 5.3.1 to the same script (run with desk_gui.sh), every number. The old check (5 boxes sel=4, no back vertex) was stricter than
# Blender: a 5 cm thin box in perspective selects 8 of 8 on desktop too, 32 vertices behind the outline of the sphere are visible.
D='OPS g6 cube_ortho thick=2.000 ortho sel=4 top=4 bottom=0
OPS g6 thin5cm_ortho thick=0.050 ortho sel=4 top=4 bottom=0
OPS g6 thin1cm_ortho thick=0.010 ortho sel=4 top=4 bottom=0
OPS g6 thin5cm_persp thick=0.050 persp sel=8 top=4 bottom=4
OPS g6 cube_persp thick=2.000 persp sel=4 top=4 bottom=0
OPS g6 sphere_front_ortho front 477/477 back 0/477
OPS g6 sphere_front_persp front 305/305 back 32/689'
if grep -q OPS_DONE "$R" && diff <(echo "$D") <(grep -a "^OPS g6" "$R" | uniq); then echo "PASS g6_thin (= desktop 5.3.1)"; else echo "FAIL g6_thin"; fi
