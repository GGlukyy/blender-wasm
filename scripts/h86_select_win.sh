#!/bin/bash
# H86: Edit Mode vertex select parity web vs desktop 5.3.1 (box/circle/click; own faces + other object occlusion; X-ray; ortho/persp).
# Same Python on desktop (Steam blender.exe GUI, DESKTOP=0 skips) and web (ops_test.mjs). PASS = identical selected sets per case.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
export Q WSLENV="Q${WSLENV:+:$WSLENV}"
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); D=$ROOT/out/win/h86_desktop.txt; R=$ROOT/out/win/h86_web.txt; mkdir -p "$ROOT/out/win"
B="/mnt/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"
cp "$ROOT/scripts/h86_select_test.py" "$ROOT/scripts/ops_test.mjs" "$W/"
if [ "$DESKTOP" != "0" ]; then (cd "$W" && DESK_REF=h86_select:h86_select_test.py DESK_SEC=200 "$ROOT/scripts/desk_gui.sh" --factory-startup --window-geometry 0 0 1400 850 --python h86_select_test.py 2>&1 | tr -d '\r' | grep -a "^OPS h86\|Error\|Traceback" > "$D"); fi
cd "$W" && cmd.exe /c "set OPS_PY=h86_select_test.py&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r' | grep -a "^OPS h86\|OPS_DONE\|OPS_TIMEOUT\|Error" > "$R"
diff <(grep -a "^OPS h86" "$D") <(grep -a "^OPS h86" "$R") > "$ROOT/out/win/h86_diff.txt"; nd=$(grep -c "^<" "$ROOT/out/win/h86_diff.txt"); nc=$(grep -ac "^OPS h86" "$D")
cat "$ROOT/out/win/h86_diff.txt"
if grep -q OPS_DONE "$R" && [ "$nc" -gt 30 ] && [ "$nd" = 0 ]; then echo "PASS h86_select ($nc lines = desktop)"; else echo "FAIL h86_select ($nd of $nc desktop lines differ)"; fi
