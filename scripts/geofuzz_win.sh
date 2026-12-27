#!/bin/bash
# Random modeling, numbers web = desktop 5.3.1 (Linux build, runs here in seconds): geofuzz_win.sh <seed> <cases> [steps]. GF_ONLY="c0012 …" = these cases only (prints every step that differs). Q optional.
# Desktop runs 3x on Linux and once on Windows (cached) and once with the start mesh moved by 2e-7, a case stops at the first step where these differ. Per case the first step that differs counts (later steps start from different geometry). Tolerance 2e-3 relative. GF_KNOWN="1:c0012 …" = known <seed>:<case>. 2:c0898 = mesh shrunk to points, Laplacian Smooth collapses it on desktop only. 1:c0327 2:c0405 = differ from run to run on desktop too. 2:c0129 = Extrude Edges makes the same faces in another order (hash table of the operator keyed by address: 32 bit), Un-Subdivide then merges other UV corners (0.25 %). 2:c0667 = Skin: same vertices, hull triangles in memory order, area 18.74-18.81 (differs on desktop from run to run too). 1:c0559 = web input into the Linux build gives the web number (rounding of the Lattice modifier decides which UV wins).
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}; export Q WSLENV="Q${WSLENV:+:$WSLENV}"
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); A="${1:-1} ${2:-300} ${3:-8}"; R=$ROOT/out/win/geofuzz_${1:-1}.txt; D=$ROOT/out/win/geofuzz_${1:-1}_desk.txt
sed "s/'@GF@'/'$A'/; s/'@ONLY@'\.split/'${GF_ONLY:-@ONLY@}'.split/; s/if '@ONLY@'\[0:2\]/if '${GF_ONLY:-@ONLY@}'[0:2]/" "$ROOT/scripts/geofuzz_test.py" > "$W/geofuzz_test.py"; cp "$ROOT/scripts/ops_test.mjs" "$W/"; cp "$W/geofuzz_test.py" "$ROOT/out/win/geofuzz_run.py"
for i in "" 2 3; do timeout 900 ~/ref/blender-linux/run.sh "$ROOT/out/win/geofuzz_run.py" > "$D$i" 2>&1; done; sed "s/^GF = '[^']*/& jitter/" "$ROOT/out/win/geofuzz_run.py" > "$ROOT/out/win/geofuzz_runj.py"; timeout 900 ~/ref/blender-linux/run.sh "$ROOT/out/win/geofuzz_runj.py" > "${D}j" 2>&1
(cd "$W" && DESK_SEC=600 DESK_REF=geofuzz${1:-1}:geofuzz_test.py "$ROOT/scripts/desk_gui.sh" --factory-startup --window-geometry 0 0 800 600 --python geofuzz_test.py > "$D"w)
cd "$W" && cmd.exe /c "set OPS_PY=geofuzz_test.py&& set OPS_ALL=1&& set OPS_LINE=2000&& set OPS_MAXS=${GF_MAXS:-900}&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r' > "$R"
python3 - "$R" "$D" "${GF_KNOWN:-1:c0559 1:c0327 2:c0405 2:c0898 2:c0129 2:c0667}" "$GF_ONLY" "${1:-1}" <<'PY'
import re, sys
def load(p):
    d = {}
    for l in open(p, errors='replace'):
        m = re.search(r'OPS geo (c\d+)\.(\w+) (.*?) \| ?(.*)', l)
        if m: d.setdefault(m[1], {})[m[2]] = (m[3].strip(), m[4].split())
    return d
w, k, bad, n = load(sys.argv[1]), [x.split(':')[1] for x in sys.argv[3].split() if x.split(':')[0] == sys.argv[5]], 0, 0; d = load(sys.argv[2]); more = [load(sys.argv[2] + x) for x in '23wj']; rnd = []
def same(a, b):
    if len(a) != len(b): return False
    for x, y in zip(a, b):
        if x == y: continue
        try: x, y = float(x), float(y)
        except ValueError: return False
        if not abs(x - y) <= 2e-3 * max(abs(x), abs(y)) + 1e-4: return False
    return True
for c in sorted(d):
    for i in d[c]:
        if any(i not in e.get(c, {}) or e[c][i][0] != d[c][i][0] or not same(e[c][i][1], d[c][i][1]) for e in more): rnd.append(c + '.' + i); break # Linux 3x, Windows, noise 2e-7: these differ = depends on memory order or rounding there too
        n += 1; a, b = w.get(c, {}).get(i, ('missing', [])), d[c][i]
        if a[0][:1500] == b[0][:1500] and same(a[1], b[1]): continue
        bad += c not in k; print('known' if c in k else 'BAD  ', c + '.' + i, b[0][:400] if a[0][:1500] == b[0][:1500] else 'WHAT web: %s || desktop: %s' % (a[0][:300], b[0][:300])); print('      web', ' '.join(a[1])); print('      dsk', ' '.join(b[1]))
        if not sys.argv[4]: break
print('GEOFUZZ', 'FAIL' if bad or not n else 'PASS', '%d cases, %d steps, bad %d, random on desktop too: %s' % (len(d), n, bad, ' '.join(rnd))); sys.exit(1 if bad or not n else 0)
PY
rc=$?; grep -a "gpu_errors FAIL\|OPS_TIMEOUT\|Traceback\|RuntimeError\|Aborted" "$R" | head -5; exit $rc
