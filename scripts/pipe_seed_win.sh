#!/bin/bash
# Records the pipeline seed (PC build in demo/public, after the shader seed is final) -> demo/public/pipe-seed.json + manifest entry.
ROOT=$(cd "$(dirname "$0")/.." && pwd); cd "$ROOT"; U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}; W=/mnt/c/Users/$U/p2win; mkdir -p "$W/out"
cp demo/public/wgsl-cache.json "$W/out/wgsl-cache.json"; cp scripts/asyncpipe_scene.mjs "$W/"; rm -f "$W/out/pipe-seed.json"
Q= TEST=pipe_seed bash scripts/asyncpipe_win.sh || exit 1
cp "$W/out/pipe-seed.json" demo/public/pipe-seed.json && python3 -I - demo/public/manifest.json <<'PY'
import json,os,sys
p=sys.argv[1]; d=json.load(open(p)); d["pipe-seed.json"]=os.path.getsize(os.path.join(os.path.dirname(p),"pipe-seed.json")); json.dump(d,open(p+".tmp","w")); os.replace(p+".tmp",p); print(d)
PY
