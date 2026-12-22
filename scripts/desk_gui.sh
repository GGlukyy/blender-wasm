#!/bin/bash
# desk_gui.sh <blender args…>: desktop Blender 5.3.1 (Steam) with a window, run in the current p2win folder; prints its output.
# Q2 (22. 12.): on a hidden Windows desktop, a test must not grab Lukáš's mouse or focus (before: --window-geometry 0 0 on his screen).
# DESK_REF=<name>:<file,file…> = the answer is cached in out/desk_ref/ (key: Blender build + those files); delete the file to run it again.
ROOT=$(cd "$(dirname "$0")/.." && pwd); B="/mnt/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"; W=$(pwd)
if [ -n "$DESK_REF" ]; then
  C=$ROOT/out/desk_ref/${DESK_REF%%:*}_$( (stat -c %s-%Y "$B"; F=${DESK_REF#*:}; cat ${F//,/ } | tr -d '\r') | sha1sum | cut -c1-10).txt
  [ -s "$C" ] && { cat "$C"; exit 0; }
fi
cp "$ROOT/scripts/desk_gui.ps1" "$W/"; O=desk_gui_$$.log; A=""; for x in "$@"; do case "$x" in *" "*) A="$A \\\"$x\\\"";; *) A="$A $x";; esac; done
powershell.exe -NoProfile -ExecutionPolicy Bypass -File desk_gui.ps1 -Exe "$(wslpath -w "$B")" -Cwd "$(wslpath -w "$W")" -Out "$(wslpath -w "$W")\\$O" -Sec "${DESK_SEC:-200}" -Stall "${DESK_STALL:-90}" -ArgLine "$A" | tr -d '\r'
tr -d '\r' < "$O"; [ -n "$DESK_REF" ] && ! grep -qa "Traceback\|TIMEOUT" "$O" && [ -s "$O" ] && { mkdir -p "$ROOT/out/desk_ref"; tr -d '\r' < "$O" > "$C"; }; rm -f "$O"
