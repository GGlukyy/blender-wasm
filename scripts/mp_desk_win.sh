#!/bin/bash
# Modeling overlays + Solid shading options = desktop 5.3.0 (8. 12., pravidlo 3b). Web (Q, default PC build) and desktop run
# scripts/mp_desk_test.py, screenshot per step, imgdiff of the 3D view: n40 (pixels differing > 40) <= MP_LIM (100) per step.
# Output: out/win/mp_desk_result.txt, out/win/mp/*.png (web), out/win/mpd/*.png (desktop; MP_DESK=1 regenerates).
case "$Q $SIM_Q" in *ipad=1*) echo "SKIP mp_desk: iPad MP lite differs from desktop on purpose (PC only)"; exit 0;; esac
export Q WSLENV="Q${WSLENV:+:$WSLENV}"  # "&" v Q by cmd.exe rozdělilo
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
CH='set CHROME=C:\Program Files\Google\Chrome\Application\chrome.exe&& set PW=playwright-core'
cp "$ROOT/scripts/mp_desk_test.py" "$ROOT/scripts/ops_test.mjs" "$ROOT/scripts/imgdiff.mjs" "$W/"
mkdir -p "$W/out/mp" "$W/out/mpd" "$ROOT/out/win/mp" "$ROOT/out/win/mpd"; rm -f "$W"/out/mp/*.png
(cd "$W" && cmd.exe /c "set OPS_SHOTDIR=out\\mp&& set OPS_ALL=1&& set OPS_LINE=300&& set OPS_PY=mp_desk_test.py&& $CH&& node ops_test.mjs" 2>&1 | tr -d '\r' > "$ROOT/out/win/mp_desk_result.txt")
rm -f "$W/capenv.json"; cp "$W"/out/mp/*.png "$ROOT/out/win/mp/" 2>/dev/null
R="$ROOT/out/win/mp_desk_result.txt"
grep -a -E "OPS step" "$R" | head -60
# Desktop referenční snímky (1×, pak cache v out/mpd; MP_DESK=1 vynutí nové).
B="/mnt/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"
if [ -x "$B" ] && { [ -n "$MP_DESK" ] || [ ! -f "$W/out/mpd/mp_default.png" ]; }; then
  (cd "$W" && { [ -f mp_start.blend ] || "$B" -b --factory-startup --python-expr "import bpy; bpy.ops.wm.save_as_mainfile(filepath=r'C:\\Users\\$U\\p2win\\mp_start.blend')" >/dev/null 2>&1; }
   rm -f out/mpd/*.png; H67_SHOTDIR="C:\\Users\\$U\\p2win\\out\\mpd" WSLENV=H67_SHOTDIR DESK_SEC=300 "$ROOT/scripts/desk_gui.sh" --factory-startup --window-geometry 0 0 1400 850 mp_start.blend --python mp_desk_test.py 2>&1 | tr -d '\r' | grep -a -E "ERR|OPS_DONE")
fi
cp "$W"/out/mpd/*.png "$ROOT/out/win/mpd/" 2>/dev/null
FAIL=0
grep -a -q "OPS_DONE" "$R" || { echo "FAIL mp web run did not finish"; FAIL=1; }
for m in mp_default mp_red mp_metal mp_glass mp_emission mp_noise mp_scene_world rendered; do
  [ -f "$W/out/mpd/$m.png" ] && [ -f "$W/out/mp/$m.png" ] || { echo "FAIL mp $m missing screenshot"; FAIL=1; continue; }
  D=$(cd "$W" && cmd.exe /c "$CH&& node imgdiff.mjs out/mp/$m.png out/mpd/$m.png 50 60 1145 765" 2>&1 | tr -d '\r' | grep -a "^IMGDIFF")
  N=$(echo "$D" | sed -n 's/.*n40=\([0-9]*\).*/\1/p')
  LIM=${MP_LIM:-100}  # EEVEE viewport: TAA noise/convergence differs per pixel
  if [ -n "$N" ] && [ "$N" -le $LIM ]; then echo "PASS mp $m $D"; else echo "FAIL mp $m $D"; FAIL=1; fi
done
[ $FAIL = 0 ] && echo "PASS mp_desk (Material Preview / Rendered = desktop 5.3.0)" || { echo "FAIL mp_desk"; exit 1; }
