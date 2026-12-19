#!/bin/bash
# G1 (data loss): Save into a picked local folder must write the REAL folder: after save_as + 2 overwrites the folder holds
# scene.blend + .blend1 backup, no scene.blend@ temp; scene.blend on disk = the LAST save (desktop 5.3.1 opens it: Third).
# Also: overwrite an existing file (O_TRUNC → setSize; trapped before), unlink a file.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); R=$ROOT/out/win/g1_localdir_result.txt
cp "$ROOT/scripts/g1_localdir_test.py" "$ROOT/scripts/g1_localdir_test.mjs" "$W/"; mkdir -p "$W/out"; rm -f "$W/out/g1_disk_scene.blend"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node g1_localdir_test.mjs" 2>&1 | tr -d '\r' > "$R"
cd "$ROOT"; grep -a "^OPS g1\|PAGEERR\|OPS_TIMEOUT" "$R" | cut -c1-300
D=$HOME/ref/blender-linux; F=$W/out/g1_disk_scene.blend; DESK=
if [ -s "$F" ]; then
  DESK=$(LD_LIBRARY_PATH=$D/extra/usr/lib/x86_64-linux-gnu timeout 120 "$D/blender-5.3.1-linux-x64/blender" -b --factory-startup "$F" \
    --python-expr "import bpy; print('DESK', sorted(o.name for o in bpy.data.objects))" 2>&1 | grep -a "^DESK\|ERROR" | head -2)
  echo "desktop: $DESK"
fi
DISK=$(grep -a "^OPS g1 disk" "$R")
if echo "$DISK" | grep -q '"scene.blend:' && echo "$DISK" | grep -q '"scene.blend1:' && echo "$DISK" | grep -q '"keep.txt:5"' \
   && ! echo "$DISK" | grep -q 'scene.blend@\|gone.txt' && echo "$DESK" | grep -q "'Third'" \
   && grep -a "^OPS g1 reopen" "$R" | grep -q "'Third'" && ! grep -aq "OPS g1 ERR" "$R"; then echo "PASS g1_localdir (real folder: $DISK)"; else echo "FAIL g1_localdir"; fi
