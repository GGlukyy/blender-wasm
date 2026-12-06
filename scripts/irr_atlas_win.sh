#!/bin/bash
# irr_atlas_test: TAG=old|new irr_atlas_win.sh -> out/win/irr_<TAG>_{cube,nobake,bake}.png
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q TAG BLEND WSLENV="Q:TAG:BLEND${WSLENV:+:$WSLENV}"
cp "$ROOT/scripts/irr_atlas_test.mjs" "$ROOT/scripts/testdata/irr_baked.blend" "$W/"; mkdir -p "$ROOT/out/win" "$W/out"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node irr_atlas_test.mjs" 2>&1 | tr -d '\r' | grep -a "^CONSOLE\|^SHOT\|^DONE\|Error" | tee "$ROOT/out/win/irr_${TAG:-x}.log"
cp "$W"/out/irr_${TAG:-x}_*.png "$ROOT/out/win/" 2>/dev/null
