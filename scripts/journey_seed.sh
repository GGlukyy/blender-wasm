#!/bin/bash
# 13. 12.: WGSL seed top-up from the journey paths (like tour_seed.sh): SEEDOUT=1 exports live translations, merged into
# demo/public/wgsl-cache.json + web/. Q default = lean sim iPad; also run with Q=webkit_sim=0 (PC). Arg = journey list (default all).
ROOT=$(cd "$(dirname "$0")/.." && pwd); cd "$ROOT"
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}; W=/mnt/c/Users/$U/p2win
export Q="${Q:-cycles=0&webkit_sim=1&ipad=1}" SEEDOUT=1 WSLENV="SEEDOUT${WSLENV:+:$WSLENV}"
rm -f "$W/out/journey_seed.json"
scripts/journey_win.sh "${1:-all}" | grep -a -E "JOURNEY_MISS|JOURNEY_SEED|TABULKA"
[ -f "$W/out/journey_seed.json" ] || { echo "FAIL journey_seed: no export"; exit 1; }
python3 -I - "$W/out/journey_seed.json" demo/public/wgsl-cache.json <<'PY'
import json,sys,os,shutil
new=json.load(open(sys.argv[1])); dst=sys.argv[2]
old=json.load(open(dst)) if os.path.exists(dst) else []
m=dict(old); add=len([k for k,_ in new if k not in m]); m.update(dict(new)); json.dump(list(m.items()),open(dst,'w'))
shutil.copy(dst,"web/wgsl-cache.json")
print("seed: +%d new, total %d, %d bytes"%(add,len(m),os.path.getsize(dst)))
PY
