#!/bin/bash
# 13. 12.: WGSL seed top-up from the tour (?auto=tour): every live translation during the 75 steps is exported (SEEDOUT=1)
# and merged into demo/public/wgsl-cache.json + web/wgsl-cache.json. Q default = lean sim iPad; run also with Q=webkit_sim=0 (PC).
ROOT=$(cd "$(dirname "$0")/.." && pwd); cd "$ROOT"
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}; W=/mnt/c/Users/$U/p2win
export Q="${Q:-cycles=0&webkit_sim=1&ipad=1}" SEEDOUT=1 WSLENV="Q:SEEDOUT${WSLENV:+:$WSLENV}"
cp scripts/tour_test.mjs "$W/"; mkdir -p "$W/out"; rm -f "$W/out/tour_seed.json"
(cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node tour_test.mjs" 2>&1 | tr -d '\r' | grep -a -E "TOUR_MISS|TOUR_SEED|RESULT")
[ -f "$W/out/tour_seed.json" ] || { echo "FAIL tour_seed: no export"; exit 1; }
python3 -I - "$W/out/tour_seed.json" demo/public/wgsl-cache.json <<'PY'
import json,sys,os,shutil
new=json.load(open(sys.argv[1])); dst=sys.argv[2]
old=json.load(open(dst)) if os.path.exists(dst) else []
m=dict(old); add=len([k for k,_ in new if k not in m]); m.update(dict(new)); json.dump(list(m.items()),open(dst,'w'))
shutil.copy(dst,"web/wgsl-cache.json")
print("seed: +%d new, total %d, %d bytes"%(add,len(m),os.path.getsize(dst)))
PY
