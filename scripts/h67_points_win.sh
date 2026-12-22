#!/bin/bash
# H67: body ve všech módech, které je kreslí (lattice, curve, surface, GP, particle, weight/vpaint vsel, mesh, UV…)
# = desktop 5.3.0 (pravidlo 3b). Web (Q, výchozí PC build) i desktop projdou scripts/h67_points_test.py, screenshot
# po každém kroku, pak imgdiff 3D view: n40 (pixely s rozdílem > 40) ≤ 60 na mód (pointcloud 400 bodů ≤ 200). Před opravou: lattice/UV body 1 px.
# Výjimky: curves_random (náhodná data) = jen log expanze; mball (bez bodů) jen info.
# RAM 6. 12.: wire_obj / wire_overlay = overlay wireframe still drawn (depth copy skipped only when empty).
# H68: armature (klouby = TRI_FAN koule) a spot_cone (kužel = TRI_FAN) taky ≤ 60; starý build armature n40≈3750.
# Výstup: out/win/h67_points_result.txt, out/win/h67/*.png (web), out/win/h67d/*.png (desktop); řádky PASS/FAIL.
export Q WSLENV="Q${WSLENV:+:$WSLENV}"  # "&" v Q by cmd.exe rozdělilo
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
CH='set CHROME=C:\Program Files\Google\Chrome\Application\chrome.exe&& set PW=playwright-core'
cp "$ROOT/scripts/h67_points_test.py" "$ROOT/scripts/ops_test.mjs" "$ROOT/scripts/imgdiff.mjs" "$W/"
mkdir -p "$W/out/h67" "$W/out/h67d" "$ROOT/out/win/h67" "$ROOT/out/win/h67d"; rm -f "$W"/out/h67/*.png
echo '{"WGPU_LOG_POINTS":"1"}' > "$W/capenv.json"
(cd "$W" && cmd.exe /c "set OPS_SHOTDIR=out\\h67&& set OPS_ALL=1&& set OPS_LINE=300&& set OPS_PY=h67_points_test.py&& $CH&& node ops_test.mjs" 2>&1 | tr -d '\r' > "$ROOT/out/win/h67_points_result.txt")
rm -f "$W/capenv.json"; cp "$W"/out/h67/*.png "$ROOT/out/win/h67/" 2>/dev/null
R="$ROOT/out/win/h67_points_result.txt"
grep -a -E "OPS step|WGPU_PTS.*(expand '|NOT)" "$R" | awk '!seen[$0]++' | head -60
# Desktop referenční snímky (1×, pak cache v out/h67d; H67_DESK=1 vynutí nové).
B="/mnt/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"
if [ -x "$B" ] && { [ -n "$H67_DESK" ] || [ ! -f "$W/out/h67d/wire_overlay.png" ]; }; then
  (cd "$W" && { [ -f h67_start.blend ] || "$B" -b --factory-startup --python-expr "import bpy; bpy.ops.wm.save_as_mainfile(filepath=r'C:\\Users\\$U\\p2win\\h67_start.blend')" >/dev/null 2>&1; }
   rm -f out/h67d/*.png; H67_SHOTDIR="C:\\Users\\$U\\p2win\\out\\h67d" WSLENV=H67_SHOTDIR DESK_SEC=300 "$ROOT/scripts/desk_gui.sh" --factory-startup --window-geometry 0 0 1400 850 h67_start.blend --python h67_points_test.py 2>&1 | tr -d '\r' | grep -a -E "ERR|OPS_DONE")
fi
cp "$W"/out/h67d/*.png "$ROOT/out/win/h67d/" 2>/dev/null
FAIL=0
grep -a -q "OPS_DONE" "$R" || { echo "FAIL h67 web run did not finish"; FAIL=1; }
grep -a -q "NOT expanded" "$R" && { echo "FAIL h67 some point draw NOT expanded"; FAIL=1; }
grep -a -q "expand 'overlay_edit_curves_point'\|batch 'overlay_edit_curves_point' expand=1" "$R" || { echo "FAIL h67 curves points not expanded"; FAIL=1; }
for m in lattice bezier nurbs surface gpencil particle weight_vsel vpaint_vsel mesh_edit uv pointcloud armature spot_cone wire_obj wire_overlay mball; do
  [ -f "$W/out/h67d/$m.png" ] && [ -f "$W/out/h67/$m.png" ] || { echo "FAIL h67 $m missing screenshot"; FAIL=1; continue; }
  D=$(cd "$W" && cmd.exe /c "$CH&& node imgdiff.mjs out/h67/$m.png out/h67d/$m.png 50 60 1145 765" 2>&1 | tr -d '\r' | grep -a "^IMGDIFF")
  N=$(echo "$D" | sed -n 's/.*n40=\([0-9]*\).*/\1/p')
  case $m in mball) echo "INFO h67 $m $D"; continue;; esac
  LIM=60; [ $m = pointcloud ] && LIM=200  # 400 bodů: hranové pixely (~70); starý build 1 px body = tisíce
  if [ -n "$N" ] && [ "$N" -le $LIM ]; then echo "PASS h67 $m $D"; else echo "FAIL h67 $m $D"; FAIL=1; fi
done
[ $FAIL = 0 ] && echo "PASS h67_points (all point modes = desktop 5.3.0)" || { echo "FAIL h67_points"; exit 1; }
