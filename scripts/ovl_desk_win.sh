#!/bin/bash
# Modeling overlays + Solid shading options = desktop 5.3.0 (8. 12., pravidlo 3b). Web (Q, default PC build) and desktop run
# scripts/ovl_desk_test.py, screenshot per step, imgdiff of the 3D view: n40 (pixels differing > 40) <= OVL_LIM (60) per step.
# Output: out/win/ovl_desk_result.txt, out/win/ovl/*.png (web), out/win/ovld/*.png (desktop; OVL_DESK=1 regenerates).
export Q WSLENV="Q${WSLENV:+:$WSLENV}"  # "&" v Q by cmd.exe rozdělilo
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
CH='set CHROME=C:\Program Files\Google\Chrome\Application\chrome.exe&& set PW=playwright-core'
cp "$ROOT/scripts/ovl_desk_test.py" "$ROOT/scripts/ops_test.mjs" "$ROOT/scripts/imgdiff.mjs" "$W/"
mkdir -p "$W/out/ovl" "$W/out/ovld" "$ROOT/out/win/ovl" "$ROOT/out/win/ovld"; rm -f "$W"/out/ovl/*.png
(cd "$W" && cmd.exe /c "set OPS_SHOTDIR=out\\ovl&& set OPS_ALL=1&& set OPS_LINE=300&& set OPS_PY=ovl_desk_test.py&& $CH&& node ops_test.mjs" 2>&1 | tr -d '\r' > "$ROOT/out/win/ovl_desk_result.txt")
rm -f "$W/capenv.json"; cp "$W"/out/ovl/*.png "$ROOT/out/win/ovl/" 2>/dev/null
R="$ROOT/out/win/ovl_desk_result.txt"
grep -a -E "OPS step" "$R" | head -60
# Desktop referenční snímky (1×, pak cache v out/ovld; OVL_DESK=1 vynutí nové).
B="/mnt/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"
if [ -x "$B" ] && { [ -n "$OVL_DESK" ] || [ ! -f "$W/out/ovld/obj_outline.png" ]; }; then
  (cd "$W" && { [ -f ovl_start.blend ] || "$B" -b --factory-startup --python-expr "import bpy; bpy.ops.wm.save_as_mainfile(filepath=r'C:\\Users\\$U\\p2win\\ovl_start.blend')" >/dev/null 2>&1; }
   rm -f out/ovld/*.png; H67_SHOTDIR="C:\\Users\\$U\\p2win\\out\\ovld" WSLENV=H67_SHOTDIR DESK_SEC=300 "$ROOT/scripts/desk_gui.sh" --factory-startup --window-geometry 0 0 1400 850 ovl_start.blend --python ovl_desk_test.py 2>&1 | tr -d '\r' | grep -a -E "ERR|OPS_DONE")
fi
cp "$W"/out/ovld/*.png "$ROOT/out/win/ovld/" 2>/dev/null
FAIL=0
grep -a -q "OPS_DONE" "$R" || { echo "FAIL ovl web run did not finish"; FAIL=1; }
for m in mod_subsurf_cage mod_mirror mod_bevel_harden edit_vert_half edit_face_half edit_edge_all edit_marks face_orient_edit statvis_overhang statvis_thickness statvis_distort statvis_sharp retopology normals xray_edit obj_outline obj_cavity obj_shadow obj_matcap obj_flat obj_random obj_xray obj_wireframe_ovl obj_face_orient obj_backface wireframe_shading; do
  [ -f "$W/out/ovld/$m.png" ] && [ -f "$W/out/ovl/$m.png" ] || { echo "FAIL ovl $m missing screenshot"; FAIL=1; continue; }
  D=$(cd "$W" && cmd.exe /c "$CH&& node imgdiff.mjs out/ovl/$m.png out/ovld/$m.png 50 60 1145 765" 2>&1 | tr -d '\r' | grep -a "^IMGDIFF")
  N=$(echo "$D" | sed -n 's/.*n40=\([0-9]*\).*/\1/p')
  LIM=${OVL_LIM:-60}; [ $m = normals ] && LIM=300  # hundreds of 1-px normal lines: AA differs (visually identical)
  if [ -n "$N" ] && [ "$N" -le $LIM ]; then echo "PASS ovl $m $D"; else echo "FAIL ovl $m $D"; FAIL=1; fi
done
[ $FAIL = 0 ] && echo "PASS ovl_desk (modeling overlays = desktop 5.3.0)" || { echo "FAIL ovl_desk"; exit 1; }
