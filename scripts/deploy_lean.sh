#!/bin/bash
# Nasadí ${PUBDIR:-out/publean} (výstup lean_build.sh, iPad build) do demo/public jako blender.* a opraví manifest.json (klíč blender.wasm.zst). Záloha do out/bak_pre_deploy_lean. assets/seed beze změny.
cd "$(dirname "$0")/.." || exit 1
S=${PUBDIR:-out/publean}
mkdir -p out/bak_pre_deploy_lean && cp -a demo/public/blender.js demo/public/blender.wasm.zst demo/public/manifest.json out/bak_pre_deploy_lean/
cp $S/blender.js demo/public/blender.js.new && cp $S/blender.wasm.zst demo/public/blender.wasm.zst.new || exit 1
SZ=$(python3 -I -c "import json,sys; print(json.load(open(sys.argv[1]))['blender.wasm.zst'])" $S/manifest.json) || exit 1
python3 -I - "$SZ" <<'P'
import json,os,sys
p='demo/public/manifest.json'; m=json.load(open(p)); m['blender.wasm.zst']=int(sys.argv[1])
json.dump(m,open(p+'.tmp','w'))
os.replace('demo/public/blender.js.new','demo/public/blender.js'); os.replace('demo/public/blender.wasm.zst.new','demo/public/blender.wasm.zst'); os.replace(p+'.tmp',p)
print(m)
P
