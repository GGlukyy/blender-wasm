#!/bin/bash
# A1: big .blend (129 MB: 811801 vertices + 4 packed 2K noise images) through Open → edit → Ctrl+S → desktop 5.3.1.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q BASE G13_LOG WSLENV="Q:BASE:G13_LOG${WSLENV:+:$WSLENV}"; B=/tmp/a1big; mkdir -p $B
[ -s $B/big.blend ] || LD_LIBRARY_PATH= timeout 200 ~/ref/blender-linux/run.sh "$ROOT/scripts/a1_big_build.py" >/dev/null 2>&1
NODE_OPTIONS= node -e 'const fs=require("fs");require("http").createServer((q,r)=>{r.writeHead(200,{"Access-Control-Allow-Origin":"*","Cross-Origin-Resource-Policy":"cross-origin"});fs.createReadStream(process.argv[1]).pipe(r);}).listen(4181)' $B/big.blend & SRV=$!
cp "$ROOT"/scripts/{g13_lib,a1_big_test}.mjs "$W/"; rm -f "$W/out/big_out.blend" $B/out.blend; R=$ROOT/out/win/a1_big_result.txt; cd "$W"
cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node a1_big_test.mjs" 2>&1 | stdbuf -oL tr -d '\r' | tee "$R"; kill $SRV; cp out/big_out.blend $B/out.blend
D=$(LD_LIBRARY_PATH=~/ref/blender-linux/extra/usr/lib/x86_64-linux-gnu ~/ref/blender-linux/blender-5.3.1-linux-x64/blender -b --factory-startup $B/out.blend --python-expr "import bpy;print('DESK',sorted(o.name for o in bpy.data.objects),len(bpy.data.objects['BIG'].data.vertices),[i.packed_file.size > 1e7 for i in bpy.data.images if i.packed_file])" 2>&1 | grep -a "^DESK\|rror"); echo "$D"
grep -q "^PASS" "$R" && echo "$D" | grep -q "'G13_BIG'.* 811801 \[True, True, True, True\]" && echo "PASS a1_big" || echo "FAIL a1_big"
