#!/bin/bash
# S1: links / file names / scripts against the PUBLISHED build. Builds the page into out/pages_s1 (SRC = other checkout of demo/ for old FAIL).
unset NODE_OPTIONS # sim mode: a Windows path, breaks node and vite in Linux; these tests do not use the sim
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); P=$ROOT/out/pages_s1
(cd "${SRC:-$ROOT/demo}" && RELEASE=1 PAGES=1 npx vite build --outDir "$P" --emptyOutDir >/dev/null) || { echo "FAIL s1_links: build"; exit 1; }
node "$ROOT/scripts/pages_server.mjs" "$P" 4178 /blender-wasm/ >/tmp/pages_s1.log 2>&1 & SRV=$!; sleep 2
export BASE=http://localhost:4178/blender-wasm/ G13_LOG WSLENV="BASE:G13_LOG"
cp "$ROOT/scripts/g13_lib.mjs" "$ROOT/scripts/s1_links_test.mjs" "$W/"; mkdir -p "$ROOT/out/win"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node s1_links_test.mjs" 2>&1 | stdbuf -oL tr -d '\r' | tee "$ROOT/out/win/s1_links_result.txt"
kill $SRV; grep -q "^PASS" "$ROOT/out/win/s1_links_result.txt"
