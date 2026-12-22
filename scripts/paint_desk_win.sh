#!/bin/bash
# Paint / sculpt / UV display = desktop 5.3.0 (8. 12., pravidlo 3b): weight + vertex paint, sculpt mask, texture paint, UV editor + stretch. Web (Q, default PC build) and desktop run
# scripts/paint_desk_test.py, screenshot per step, imgdiff of the 3D view: n40 (pixels differing > 40) <= PNT_LIM (60) per step.
# Output: out/win/paint_desk_result.txt, out/win/pnt/*.png (web), out/win/pntd/*.png (desktop; PNT_DESK=1 regenerates).
export Q WSLENV="Q${WSLENV:+:$WSLENV}"  # "&" v Q by cmd.exe rozdělilo
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
CH='set CHROME=C:\Program Files\Google\Chrome\Application\chrome.exe&& set PW=playwright-core'
cp "$ROOT/scripts/paint_desk_test.py" "$ROOT/scripts/ops_test.mjs" "$ROOT/scripts/imgdiff.mjs" "$W/"
mkdir -p "$W/out/pnt" "$W/out/pntd" "$ROOT/out/win/pnt" "$ROOT/out/win/pntd"; rm -f "$W"/out/pnt/*.png
(cd "$W" && cmd.exe /c "set OPS_SHOTDIR=out\\pnt&& set OPS_ALL=1&& set OPS_LINE=300&& set OPS_PY=paint_desk_test.py&& $CH&& node ops_test.mjs" 2>&1 | tr -d '\r' > "$ROOT/out/win/paint_desk_result.txt")
rm -f "$W/capenv.json"; cp "$W"/out/pnt/*.png "$ROOT/out/win/pnt/" 2>/dev/null
R="$ROOT/out/win/paint_desk_result.txt"
grep -a -E "OPS step" "$R" | head -60
# Desktop referenční snímky (1×, pak cache v out/pntd; PNT_DESK=1 vynutí nové).
B="/mnt/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"
if [ -x "$B" ] && { [ -n "$PNT_DESK" ] || [ ! -f "$W/out/pntd/weight_paint.png" ]; }; then
  (cd "$W" && { [ -f pnt_start.blend ] || "$B" -b --factory-startup --python-expr "import bpy; bpy.ops.wm.save_as_mainfile(filepath=r'C:\\Users\\$U\\p2win\\pnt_start.blend')" >/dev/null 2>&1; }
   rm -f out/pntd/*.png; H67_SHOTDIR="C:\\Users\\$U\\p2win\\out\\pntd" WSLENV=H67_SHOTDIR DESK_SEC=300 "$ROOT/scripts/desk_gui.sh" --factory-startup --window-geometry 0 0 1400 850 pnt_start.blend --python paint_desk_test.py 2>&1 | tr -d '\r' | grep -a -E "ERR|OPS_DONE")
fi
cp "$W"/out/pntd/*.png "$ROOT/out/win/pntd/" 2>/dev/null
FAIL=0
grep -a -q "OPS_DONE" "$R" || { echo "FAIL pnt web run did not finish"; FAIL=1; }
for m in weight_paint vertex_paint sculpt_mask texture_paint uv_edit uv_stretch_angle uv_stretch_area; do
  [ -f "$W/out/pntd/$m.png" ] && [ -f "$W/out/pnt/$m.png" ] || { echo "FAIL pnt $m missing screenshot"; FAIL=1; continue; }
  D=$(cd "$W" && cmd.exe /c "$CH&& node imgdiff.mjs out/pnt/$m.png out/pntd/$m.png 50 60 1145 765" 2>&1 | tr -d '\r' | grep -a "^IMGDIFF")
  N=$(echo "$D" | sed -n 's/.*n40=\([0-9]*\).*/\1/p')
  LIM=${PNT_LIM:-60}
  if [ -n "$N" ] && [ "$N" -le $LIM ]; then echo "PASS pnt $m $D"; else echo "FAIL pnt $m $D"; FAIL=1; fi
done
[ $FAIL = 0 ] && echo "PASS paint_desk (paint/sculpt/UV display = desktop 5.3.0)" || { echo "FAIL paint_desk"; exit 1; }
