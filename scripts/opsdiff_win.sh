#!/bin/bash
# opsdiff_win.sh <script.py> [filter]: the same Python script on the web and on desktop 5.3.1 (Linux build), differences of the "OPS ..." lines. Q optional. Output: out/win/opsdiff_{web,desk}.txt
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}; export Q WSLENV="Q${WSLENV:+:$WSLENV}"
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); O=$ROOT/out/win/opsdiff; cp "$1" "$W/opsdiff_test.py"; cp "$ROOT/scripts/ops_test.mjs" "$W/"
timeout 600 ~/ref/blender-linux/run.sh "$1" 2>&1 | grep -a "^OPS" | grep -v "OPS_DONE\|^OPS start" > ${O}_desk.txt
(cd "$W" && cmd.exe /c "set OPS_PY=opsdiff_test.py&& set OPS_LINE=2000&& set OPS_MAXS=${OPS_MAXS:-400}&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r' > ${O}_raw.txt)
grep -a "^OPS" ${O}_raw.txt | grep -v "OPS_DONE\|^OPS start\|OPS_TIMEOUT" > ${O}_web.txt; grep -a "OPS_TIMEOUT\|OPS_DEAD\|PAGEERR\|Traceback\|gpu_errors" ${O}_raw.txt | head -5
n=$(diff ${O}_desk.txt ${O}_web.txt | grep -c "^<"); diff ${O}_desk.txt ${O}_web.txt | head -${DIFFN:-40} | cut -c1-240; echo "OPSDIFF $(wc -l < ${O}_desk.txt) lines desktop, $(wc -l < ${O}_web.txt) web, $n different"
