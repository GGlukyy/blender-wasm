#!/bin/bash
# .deploy_public.sh <dir> [pc] : atomically copy blender.js + blender.wasm.zst from <dir> into demo/public
# (as blender.* = lean, or blender-pc.* with "pc") and update manifest.json (unpacked size).
set -e; ROOT=/home/lukil/blender-wasm; P=$ROOT/demo/public; S=$1; N=blender; [ "$2" = pc ] && N=blender-pc
cp "$S/blender.js" "$P/.$N.js.tmp" && mv -f "$P/.$N.js.tmp" "$P/$N.js"
cp "$S/blender.wasm.zst" "$P/.$N.wasm.zst.tmp" && mv -f "$P/.$N.wasm.zst.tmp" "$P/$N.wasm.zst"
python3 - "$P" "$N" <<'PY'
import sys,json,subprocess,os
p,n=sys.argv[1],sys.argv[2]; s=json.load(open(os.path.join(p,"manifest.json")))
s[n+".wasm.zst"]=len(subprocess.run(["zstd","-dc",os.path.join(p,n+".wasm.zst")],capture_output=True).stdout)
open(os.path.join(p,".manifest.tmp"),"w").write(json.dumps(s)); os.replace(os.path.join(p,".manifest.tmp"),os.path.join(p,"manifest.json")); print("manifest",s)
PY
# L7: the exact source goes with the wasm (package_licenses.py stops when it is missing or does not match)
python3 - "$S/source.json" "$P/source.json" "$N" <<'PY'
import sys,json,os
s,p,n=sys.argv[1:]; d=json.load(open(p)) if os.path.exists(p) else {}
if os.path.exists(s): d[n]=json.load(open(s))["blender"]
else: d.pop(n,None); print("WARNING: no source stamp in",s)
json.dump(d,open(p,"w"),indent=1)
PY
