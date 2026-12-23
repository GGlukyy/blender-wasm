#!/bin/bash
# G15: boot on a bad network / unsupported browser. Same package as s1_links (SKIP_BUILD=1 = use the last one; SRC = other demo/).
unset NODE_OPTIONS # sim mode: a Windows path, breaks node and vite in Linux; these tests do not use the sim
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); P=$ROOT/out/pages_s1
[ "$SKIP_BUILD" = 1 ] || (cd "${SRC:-$ROOT/demo}" && RELEASE=1 PAGES=1 npx vite build --outDir "$P" --emptyOutDir >/dev/null) || { echo "FAIL g15_boot: build"; exit 1; }
node "$ROOT/scripts/pages_server.mjs" "$P" 4179 /blender-wasm/ >/tmp/pages_g15.log 2>&1 & SRV=$!
node -e 'const fs=require("fs");require("http").createServer((q,r)=>{const b=fs.readFileSync(process.argv[1]);r.writeHead(200,{"Content-Type":"application/octet-stream","Content-Length":b.length,"Access-Control-Allow-Origin":"*","Cross-Origin-Resource-Policy":"cross-origin"});r.write(b.subarray(0,1<<20));}).listen(4180)' "$P/assets.tar.zst" & SRV2=$!; sleep 2
export BASE=http://localhost:4179/blender-wasm/ STALL=http://localhost:4180/x WSLENV="BASE:STALL"
cp "$ROOT/scripts/g15_boot_test.mjs" "$W/"; mkdir -p "$ROOT/out/win"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node g15_boot_test.mjs" 2>&1 | stdbuf -oL tr -d '\r' | tee "$ROOT/out/win/g15_boot_result.txt"
kill $SRV $SRV2; grep -q "^PASS" "$ROOT/out/win/g15_boot_result.txt"
