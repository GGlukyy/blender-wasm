#!/bin/bash
# H77: build A → (new version.json + changed wgsl-cache.json on the server, max-age=600 like GitHub Pages) → after the auto-update
# the worker must load the NEW seed and old persistent leftovers must be gone. SKIP_BUILD=1 = use existing out/pages.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); P="$ROOT/out/pages"
[ "${SKIP_BUILD:-0}" = 1 ] || bash "$ROOT/scripts/package_pages.sh" >/dev/null || exit 1
cp "$ROOT/scripts/update_stale_test.mjs" "$W/"; rm -rf "$W/stale_profile"
cp "$P/version.json" /tmp/h77_v.json; cp "$P/wgsl-cache.json" /tmp/h77_seed.json
node "$ROOT/scripts/pages_server.mjs" "$P" 4176 /blender-wasm/ >/tmp/pages_srv_h77.log 2>&1 &
SRV=$!; sleep 2; URL=http://localhost:4176/blender-wasm/
run() { ( cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& set WANT_N=$2&& node update_stale_test.mjs $1 $URL stale_profile" 2>&1 | tr -d '\r' | tail -${TAILN:-6} ); }
run first 0 | tee /tmp/h77_1.txt
N1=$(grep -oP '^PASS first \K\d+' /tmp/h77_1.txt)
echo "{\"v\":$(( $(date +%s) * 1000 ))}" > "$P/version.json"
python3 - "$P/wgsl-cache.json" <<'PY'
import sys; p = sys.argv[1]; s = open(p).read().rstrip(); assert s.endswith("]]"), s[-20:]
open(p, "w").write(s[:-1] + ',["v1:vert:h77_marker:1","// h77"]]')
PY
run second $(( ${N1:-0} + 1 )) | tee /tmp/h77_2.txt
kill $SRV; cp /tmp/h77_v.json "$P/version.json"; cp /tmp/h77_seed.json "$P/wgsl-cache.json"
grep -q "^PASS first" /tmp/h77_1.txt && grep -q "^PASS second" /tmp/h77_2.txt && echo "UPDATE_STALE PASS" || echo "UPDATE_STALE FAIL"
