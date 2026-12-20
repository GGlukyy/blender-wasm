#!/bin/bash
# A1: .blend files saved by DESKTOP Blender 5.3.1 (Linux, same scene builders as web2desk: default, all ID types, rig + packed
# image + anim, Save Copy, Ctrl+S re-save, shape keys/driver/GN/custom props; plain + zstd) open on the web with the SAME report.
# Reuses web2desk_old_win.sh (web opens fixtures + compares with their report). Q optional (lean sim: Q="cycles=0&webkit_sim=1&ipad=1").
ROOT=$(cd "$(dirname "$0")/.." && pwd); F=$ROOT/out/desk2web
rm -rf "$F"; mkdir -p "$F"
W2D_LOCAL=1 W2D_DIR=$F timeout 300 ~/ref/blender-linux/run.sh "$ROOT/scripts/web2desk_test.py" 2>&1 | grep -a "^OPS w2d " > "$F/web.txt"
grep -aq ERR "$F/web.txt" && { echo "FAIL desk2web: desktop builder error"; grep -a ERR "$F/web.txt" | head -3; exit 1; }
OLDDIR=$F "$ROOT/scripts/web2desk_old_win.sh" | sed 's/web2desk_old/desk2web/; s/old web files → new web = old web/desktop 5.3.1 files → web = desktop/'
