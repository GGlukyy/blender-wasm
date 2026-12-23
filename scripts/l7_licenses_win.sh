#!/bin/bash
# L7: licences + exact source in the package. 1. package_licenses.py must refuse a broken package, 2. launcher links (l7_licenses_test.mjs). SKIP_BUILD=1 = out/pages as it is.
unset NODE_OPTIONS # sim mode: a Windows path, breaks node and vite in Linux; this test does not use the sim
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); P=$ROOT/out/pages_l7; bad=0
(cd "$ROOT/demo" && RELEASE=1 PAGES=1 npx vite build --outDir "$P" --emptyOutDir >/dev/null) || { echo "FAIL l7_licenses: build"; exit 1; }
no() { # name, python edit of source.json, expected text
  cp "$ROOT/demo/public/source.json" "$P/source.json"; python3 -c "import json;p='$P/source.json';d=json.load(open(p));$2;json.dump(d,open(p,'w'))"
  out=$(python3 "$ROOT/scripts/package_licenses.py" "$P" 2>&1) && { echo "BAD  packager accepts: $1"; bad=1; return; }
  grep -q "$3" <<<"$out" && echo "ok   packager refuses: $1" || { echo "BAD  $1: $out"; bad=1; }; }
no "unknown library" "d['blender']['libs'].append('libfoo.a')" "libfoo.a is linked but has 0 entries"
no "wasm from another build" "d['blender']['sha256']='0'" "belongs to another wasm"
no "uncommitted source" "d['blender-pc']['fork']+='-dirty'" "uncommitted source"
no "missing stamp" "d.pop('blender-pc')" "no source stamp"
cp "$ROOT/demo/public/source.json" "$P/source.json"; python3 "$ROOT/scripts/package_licenses.py" "$P" || bad=1
node "$ROOT/scripts/pages_server.mjs" "$P" 4183 /blender-wasm/ >/dev/null 2>&1 & SRV=$!; sleep 1
export BASE=http://localhost:4183/blender-wasm/ WSLENV="BASE"
cp "$ROOT/scripts/l7_licenses_test.mjs" "$W/"; mkdir -p "$W/out" "$ROOT/out/win"
( cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node l7_licenses_test.mjs" 2>&1 | tr -d '\r' ) | tee "$ROOT/out/win/l7_licenses_result.txt"
kill $SRV; cp "$W"/out/l7_*.png "$ROOT/out/win/" 2>/dev/null; [ $bad = 0 ] && grep -q "^PASS" "$ROOT/out/win/l7_licenses_result.txt"
