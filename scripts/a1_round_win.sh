#!/bin/bash
# A1 data-safety matrix: desktop 5.3.1 makes a project (linked library + override, relative / UDIM / sequence / packed images, custom
# normals, every attribute type, multires, NLA, caches on disk, sequencer…) → the web opens it and saves it in every way → desktop opens
# the results. Compared: EVERY RNA property of every ID (~32700 lines, a1_round_dump.py). BASE, Q like g13_win.sh.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q BASE G13_LOG WSLENV="Q:BASE:G13_LOG${WSLENV:+:$WSLENV}"
O=$ROOT/out/a1$( [ -n "$Q$SIM_Q" ] && echo _sim || echo _pc ); B=$HOME/ref/blender-linux; S=$ROOT/scripts; R=$ROOT/out/win/a1_round_result.txt
desk() { LD_LIBRARY_PATH=$B/extra/usr/lib/x86_64-linux-gnu timeout 250 "$B/blender-5.3.1-linux-x64/blender" -b --factory-startup "$@" 2>&1 | grep -aE "^A1_|Error:|ERROR|Traceback|cannot find|not find" ; }
rm -rf "$O" "$W/a1proj"; mkdir -p "$O/proj" "$ROOT/out/win"
A1_DIR=$O/proj desk --python "$S/a1_round_build.py" | grep -q A1_BUILT || { echo "FAIL a1_round: desktop could not build the project"; exit 1; }
cp -r "$O/proj" "$O/keep"; A1_OUT=$O/desk.txt desk "$O/keep/scene.blend" --python "$S/a1_round_dump.py" >/dev/null; sed -i "s#$O/keep#PROJ#g" "$O/desk.txt"
cp -r "$O/proj" "$O/ref"; desk "$O/ref/scene.blend" --python-expr "import bpy; bpy.ops.wm.save_as_mainfile(filepath='$O/ref/lib/moved.blend', compress=True)" >/dev/null
A1_OUT=$O/desk_moved.txt desk "$O/ref/lib/moved.blend" --python "$S/a1_round_dump.py" >/dev/null; sed -i "s#$O/ref#PROJ#g" "$O/desk_moved.txt" # desktop does the same Save As
cp -r "$O/proj" "$W/a1proj"; cp "$S/g13_lib.mjs" "$S/a1_round_test.mjs" "$S/a1_round_dump.py" "$W/"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node a1_round_test.mjs" 2>&1 | tr -d '\r' | tee "$R"
cp "$W"/out/a1/* "$O/"; cd "$ROOT"; FAIL=0; grep -q "^PASS" "$R" || FAIL=1
# not data: Outliner / particle edit bookkeeping of a Blender with windows (the desktop side runs -b); on the web also: no Cycles or FFmpeg in the lean build, iPad limits (put back when saving: the
# saved files are compared without this filter), last bits of computed normals
UI='sort_index|^collections.*override_library\.properties|particle_edit\.object'
cmpd() { local n; diff <(grep -Ev "$UI$3" "${4:-$O/desk.txt}") <(grep -Ev "$UI$3" "$1") > "$1.diff"; n=$(grep -c '^[<>]' "$1.diff"); if [ "$n" = 0 ]; then echo "ok   $2 = desktop ($(wc -l < "$1") lines)"; else echo "BAD  $2: $n different lines"; head -${DIFFN:-6} "$1.diff" | cut -c1-260; FAIL=1; fi; }
sed "s#/opfs/home/a1#PROJ#g" "$O/web.txt" > "$O/web_.txt"; cmpd "$O/web_.txt" "read on the web" '|cycles|normal|render\.(ffmpeg|threads|preview_pixel)|eevee\.(use_shadows|taa_samples|use_raytracing|use_volumetric_shadows|shadow_pool)'
for v in ctrls again autosave moved; do
  rm -rf "$O/p"; cp -r "$O/proj" "$O/p"; f=$O/p/scene.blend; [ $v = moved ] && f=$O/p/lib/moved.blend; cp "$O/$v.blend" "$f"
  A1_OUT=$O/$v.txt desk "$f" --python "$S/a1_round_dump.py" > "$O/$v.log"; grep -aE "rror|find" "$O/$v.log" | head -3
  sed -i "s#$O/p#PROJ#g" "$O/$v.txt"; ref=$O/desk.txt; [ $v = moved ] && ref=$O/desk_moved.txt
  cmpd "$O/$v.txt" "saved on the web ($v), read on desktop" "" "$ref"
done
[ $FAIL = 0 ] && echo "PASS a1_round" || echo "FAIL a1_round"
