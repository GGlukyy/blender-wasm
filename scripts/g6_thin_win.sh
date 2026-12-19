#!/bin/bash
# G6: Solid box select in Edit Mode, thin box (5 cm / 1 cm) in top ortho + persp: only the 4 top vertices (back ones hidden);
# UV sphere front ortho + persp: all front vertices, no back ones (visible ones not falsely hidden). Q optional.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
export Q WSLENV="Q${WSLENV:+:$WSLENV}"
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); R=$ROOT/out/win/g6_thin_result.txt
cp "$ROOT/scripts/g6_thin_test.py" "$ROOT/scripts/ops_test.mjs" "$W/"
cd "$W" && cmd.exe /c "set OPS_PY=g6_thin_test.py&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r' > "$R"
grep -a "^OPS g6" "$R"
n=$(grep -ac "^OPS g6 .* sel=4 top=4 bottom=0" "$R")
s=$(grep -a "^OPS g6 sphere" "$R" | awk '{split($5,f,"/"); split($7,b,"/"); if (f[1]==f[2] && f[2]>0 && b[1]==0) c++} END {print c+0}')
if grep -q OPS_DONE "$R" && [ "$n" = 5 ] && [ "$s" = 2 ]; then echo "PASS g6_thin (5/5 boxes: only the 4 top vertices; 2/2 spheres: every front vertex, no back one)"; else echo "FAIL g6_thin (boxes $n/5, spheres $s/2)"; fi
