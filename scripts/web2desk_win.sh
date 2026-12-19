#!/bin/bash
# H84 (release blocker): .blend saved on the WEB must open in DESKTOP Blender 5.3.1 (Linux + Windows) with the same data.
# Web (Windows Chrome, Q optional: Q="cycles=0&webkit_sim=1&ipad=1" = lean sim iPad) saves 5 files (default, all ID types,
# character; plain + zstd) → files pulled out as base64 → SDNA packed-size check (what desktop's reader checks) →
# desktop opens each file and prints the same report → must equal the web's report line for line.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
export Q WSLENV="Q${WSLENV:+:$WSLENV}"
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); T=${W2D_TAG:-$( [ -n "$Q$SIM_Q" ] && echo sim || echo pc )}
O=$ROOT/out/web2desk/$T; [ -z "$W2D_SKIPWEB" ] && rm -rf "$O"; mkdir -p "$O" "$W/out"; rm -f "$O"/*.raw  # W2D_SKIPWEB=1: desktop part only, on the last web result
R=$ROOT/out/win/web2desk_${T}_result.txt
cp "$ROOT/scripts/web2desk_test.py" "$ROOT/scripts/ops_test.mjs" "$W/"
[ -z "$W2D_SKIPWEB" ] && cd "$W" && cmd.exe /c "set OPS_PY=web2desk_test.py&& set OPS_MAXS=400&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r' > "$R"
cd "$ROOT"
grep -q OPS_DONE "$R" || { echo "FAIL web2desk $T: web run did not finish"; grep -a "OPS w2d\|OPS_TIMEOUT" "$R" | cut -c1-200 | tail -5; exit 1; }
python3 -I - "$R" "$O" <<'PY'
import sys, base64, collections
r, o = sys.argv[1:]; ch = collections.defaultdict(dict); n = {}
for l in open(r, encoding='utf-8', errors='replace'):
    p = l.rstrip('\n').split(' ')
    if l.startswith('OPS w2db '):
        if p[3] == 'end': n[p[2]] = int(p[4])
        else: ch[p[2]][int(p[3])] = p[4]
for t, c in ch.items():
    b = ''.join(c[i] for i in sorted(c))
    assert len(b) == n.get(t), 'truncated %s' % t
    open('%s/%s.blend' % (o, t), 'wb').write(base64.b64decode(b))
PY
grep -a "^OPS w2d " "$R" | sort > "$O/web.txt"
FAIL=0; ls "$O"/*.blend >/dev/null 2>&1 || { echo "FAIL web2desk $T: no files"; exit 1; }
D=$ROOT/../ref/blender-linux; [ -d "$D" ] || D=$HOME/ref/blender-linux
WB="/mnt/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"; WD=$W/out/w2d_$T; rm -rf "$WD"; mkdir -p "$WD"
for f in "$O"/*.blend; do
  t=$(basename "$f" .blend)
  python3 -I "$ROOT/scripts/h84/sdna_check.py" "$f" > "$O/$t.sdna" || { echo "FAIL sdna $t: $(grep MISMATCH "$O/$t.sdna" | head -3 | tr '\n' ' ')"; FAIL=1; }
  LD_LIBRARY_PATH=$D/extra/usr/lib/x86_64-linux-gnu W2D_DESK=1 timeout 120 "$D/blender-5.3.1-linux-x64/blender" -b --factory-startup "$f" \
    --python "$ROOT/scripts/web2desk_test.py" 2>&1 | grep -a "^OPS w2d \|ERROR\|Invalid" >> "$O/linux.raw"
  cp "$f" "$WD/"
  if [ -x "$WB" ] && [ -z "$W2D_NOWIN" ]; then
    (cd "$W" && cp "$ROOT/scripts/web2desk_test.py" . && W2D_DESK=1 WSLENV="W2D_DESK${WSLENV:+:$WSLENV}" timeout 180 "$WB" -b --factory-startup "out\\w2d_$T\\$t.blend" \
      --python web2desk_test.py 2>&1 | tr -d '\r' | grep -a "^OPS w2d \|ERROR\|Invalid" >> "$O/win.raw")
  fi
done
if grep -aq "ERROR\|Invalid" "$O/linux.raw" "$O/win.raw" 2>/dev/null; then grep -a "ERROR\|Invalid" "$O/linux.raw" "$O/win.raw" 2>/dev/null | head -5; FAIL=1; fi
for d in linux win; do
  [ -f "$O/$d.raw" ] || continue
  grep -a "^OPS w2d " "$O/$d.raw" | sort > "$O/$d.txt"
  if diff "$O/web.txt" "$O/$d.txt" > "$O/$d.diff"; then echo "OK desktop $d: $(wc -l < "$O/$d.txt") report lines = web"; else echo "FAIL desktop $d ≠ web:"; head -8 "$O/$d.diff"; FAIL=1; fi
done
[ "$(wc -l < "$O/web.txt")" -ge 25 ] || { echo "FAIL web2desk $T: web report incomplete ($(wc -l < "$O/web.txt") lines)"; FAIL=1; }
grep -a "OPS w2d .* ERR" "$O/web.txt" && FAIL=1
[ $FAIL = 0 ] && echo "PASS web2desk $T ($(ls "$O"/*.blend | wc -l) files: web save → desktop 5.3.1 Linux$( [ -f "$O/win.txt" ] && echo ' + Windows') = web)" || echo "FAIL web2desk $T"
