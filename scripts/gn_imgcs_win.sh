#!/bin/bash
# 13. 12.: GN Image Texture byte colorspace (5.3.1 fix a8fbf5fbdb6) web vs desktop 5.3.1 (scripts/gn_imgcs_test.py; desktop: ~/ref/blender-linux/run.sh, values below). Env Q.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
export Q OPS_PY=gn_imgcs_test.py OPS_MAXS=150 WSLENV="Q:OPS_PY:OPS_MAXS${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/gn_imgcs_test.py" "$ROOT/scripts/ops_test.mjs" "$W/"; mkdir -p "$W/out"
R=$(cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r')
echo "$R" | grep -a -E "OPS GNCS|OPS_TIMEOUT|PAGEERR|abort" | head -4
DESK="OPS GNCS sRGB=0.216,0.051,0.521,1.0 Non-Color=0.502,0.251,0.749,1.0 Linear Rec.709=0.502,0.251,0.749,1.0"   # desktop 5.3.1 Linux, 13. 12. (5.3.0 gave sRGB=0.502,0.251,0.749 = bug)
echo "$R" | grep -a -q "^$DESK" && echo "PASS gn_imgcs (= desktop 5.3.1)" || { echo "FAIL gn_imgcs (desktop: $DESK)"; exit 1; }
