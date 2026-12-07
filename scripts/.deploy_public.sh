#!/bin/bash
# deploy.sh <dir> : atomically copy blender.js + blender.wasm.zst into demo/public + manifest
set -e; ROOT=/home/lukil/blender-wasm; P=$ROOT/demo/public; S=$1
cp "$S/blender.js" "$P/.blender.js.tmp" && mv -f "$P/.blender.js.tmp" "$P/blender.js"
cp "$S/blender.wasm.zst" "$P/.blender.wasm.zst.tmp" && mv -f "$P/.blender.wasm.zst.tmp" "$P/blender.wasm.zst"
python3 - "$P" <<'PY'
import sys,json,subprocess,os
p=sys.argv[1]; s=json.load(open(os.path.join(p,"manifest.json")))
s["blender.wasm.zst"]=len(subprocess.run(["zstd","-dc",os.path.join(p,"blender.wasm.zst")],capture_output=True).stdout)
open(os.path.join(p,".manifest.tmp"),"w").write(json.dumps(s)); os.replace(os.path.join(p,".manifest.tmp"),os.path.join(p,"manifest.json")); print("manifest",s)
PY
