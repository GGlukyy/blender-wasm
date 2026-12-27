#!/bin/bash
# Random projects (scripts/savefuzz_build.py: every ID / modifier / constraint / node / strip type ... with random settings, ~50000 properties each) made by desktop 5.3.1 →
# web opens + saves them (plain, compressed) → desktop opens the result. Every RNA property (~120000 lines, a1_round_dump.py) = the same file saved again by desktop. savefuzz_win.sh <seed> ... (default 1 2). BASE, Q like g13_win.sh.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export A1_NOEVAL=1 Q BASE G13_LOG WSLENV="Q:BASE:G13_LOG${WSLENV:+:$WSLENV}"; S=$ROOT/scripts; O=$ROOT/out/savefuzz; B=$HOME/ref/blender-linux; FAIL=0
desk() { LD_LIBRARY_PATH=$B/extra/usr/lib/x86_64-linux-gnu timeout 60 "$B/blender-5.3.1-linux-x64/blender" -b --factory-startup "$@" 2>&1; }
rm -rf "$O" "$W/savefuzz"; mkdir -p "$O" "$W/savefuzz"; [ $# = 0 ] && set -- 1 2
for s; do
  SF_SEED=$s SF_OUT=$O/$s.blend desk --python "$S/savefuzz_build.py" > "$O/$s.build.log"; grep -a "^SF_BUILT" "$O/$s.build.log" || { echo "SKIP seed $s: desktop itself could not build it"; grep -a -A3 "^Traceback\|^Fatal" "$O/$s.build.log" | cut -c1-200; continue; }
  desk "$O/$s.blend" --python-expr "import bpy; bpy.ops.wm.save_as_mainfile(filepath='$O/${s}d.blend', relative_remap=False)" > /dev/null
  for v in "" d; do A1_OUT=$O/$s$v.txt desk "$O/$s$v.blend" --python "$S/a1_round_dump.py" > "$O/$s$v.log"; done
  grep -aq "^A1_DUMPED" "$O/${s}d.log" || { echo "SKIP seed $s: desktop crashed while reading its own file"; continue; }
  cp "$O/$s.blend" "$W/savefuzz/"
done
ls "$W"/savefuzz/*.blend > /dev/null 2>&1 || { echo "FAIL savefuzz: no file"; exit 1; }
cp "$S/g13_lib.mjs" "$S/savefuzz_test.mjs" "$S/a1_round_dump.py" "$W/"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node savefuzz_test.mjs" 2>&1 | tr -d '\r' | tee "$O/web.log"; grep -q "^PASS" "$O/web.log" || FAIL=1
cp "$W"/savefuzz/* "$O/"
cmpd() { local n; diff <(grep -aEv "$3" "$1") <(grep -aEv "$3" "$2") > "$2.diff"; n=$(grep -ac '^[<>]' "$2.diff"); if [ "$n" = 0 ]; then echo "ok   $4 ($(wc -l < "$2") lines)"; else echo "BAD  $4: $n different lines"; head -${DIFFN:-8} "$2.diff" | cut -c1-260; FAIL=1; fi; }
for s; do [ -e "$W/savefuzz/$s.blend" ] || continue
  # sort_index = bookkeeping of the Outliner. On the web only: no Cycles add-on in the lean build, limits of the iPad profile (put back when saving), last bits of normals and matrices; boxes depend on when they are asked first (Subdivision, CJK font), on desktop too
  [ -s "$O/${s}web.txt" ] && cmpd "$O/$s.txt" "$O/${s}web.txt" "sort_index|${SF_WEBSKIP:-cycles|CYCLES|BLENDER_EEVEE|use_spherical_stereo|studio_light\.path|bound_box|\.dimensions = \(|texspace_|matrix_local|normal|domain_settings\.(\w+_grid|openvdb_cache_compress_type) |render\.(ffmpeg|threads|preview_pixel)|eevee\.(use_shadows|taa_samples|use_raytracing|use_volumetric_shadows|shadow_pool)}" "seed $s read on the web = desktop"
  for v in w z; do A1_OUT=$O/$s$v.txt desk "$O/$s$v.blend" --python "$S/a1_round_dump.py" > "$O/$s$v.log"; cmpd "$O/${s}d.txt" "$O/$s$v.txt" "sort_index" "seed $s saved on the web ($v), read on desktop = saved by desktop"; done
done
[ $FAIL = 0 ] && echo "PASS savefuzz" || echo "FAIL savefuzz"; exit $FAIL
