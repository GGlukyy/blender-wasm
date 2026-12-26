#!/bin/bash
# Speed of ~110 everyday operations on heavy meshes, web against desktop 5.3.1 Linux (same PC): scripts/opperf_win.sh  [OPS_BARGS="--threads 1"] [OPPERF_ONLY="a b"]
# Table out/win/opperf/<name>.tsv (task, desktop ms with 4 threads, web ms, factor). Usual factor 1.5-4, "SLOW" = above OPPERF_LIM (8) and more than 60 ms.
ROOT=$(cd "$(dirname "$0")/.." && pwd); W=/mnt/c/Users/$(ls /mnt/c/Users | grep -v -i -E "public|default|all users|desktop.ini" | head -1)/p2win; D=$ROOT/out/win/opperf; mkdir -p "$D"
export Q OPPERF_N OPS_HEAP WSLENV="Q:OPPERF_N:OPS_HEAP${WSLENV:+:$WSLENV}"; NAME=${OPPERF_NAME:-$([ -n "$SIM_Q" ] && echo sim || echo pc)}
sed "s/@ONLY@/$OPPERF_ONLY/; s/@CLEAN@/$OPPERF_CLEAN/" "$ROOT/scripts/opperf_test.py" > "$W/opperf_test.py"; cp "$ROOT/scripts/ops_test.mjs" "$W/"
if [ -z "$OPPERF_ONLY" ] && { [ ! -s "$D/desk4.txt" ] || [ "$ROOT/scripts/opperf_test.py" -nt "$D/desk4.txt" ]; }; then
  sed "s/@ONLY@//" "$ROOT/scripts/opperf_test.py" > /tmp/opperf_desk.py; for n in 4 16; do (NODE_OPTIONS= DESK=1 ~/ref/blender-linux/run.sh /tmp/opperf_desk.py --threads $n 2>&1 | grep -a "^OPS perf" > "$D/desk$n.txt"); done
fi
(cd "$W" && cmd.exe /c "set OPS_LIVE=opperf_live.txt&& set OPS_MAXS=${OPS_MAXS:-1500}&& set OPS_LINE=300&& set OPS_PY=opperf_test.py${OPS_BARGS:+&& set OPS_BARGS=$OPS_BARGS}&& set PW=playwright-core&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node ops_test.mjs" 2>&1 | tr -d '\r' > "$D/$NAME.log")
python3 - "$D" "$NAME" "${OPPERF_LIM:-8}" <<'PY'
import sys
d, n, lim = sys.argv[1], sys.argv[2], float(sys.argv[3])
def rd(p):
    r = {}
    for l in open(p, errors='replace'):
        f = l.split()
        if f[:2] == ['OPS', 'perf']: r[f[2]] = float(f[3]) if f[3] != 'ERR' else ' '.join(f[3:])
    return r
a, a16, w = rd(d + '/desk4.txt'), rd(d + '/desk16.txt'), rd(d + '/%s.log' % n); bad = 0; rows = []
for k, v in w.items():
    x = a.get(k)
    if isinstance(v, str) != isinstance(x, str): print('BAD ', k, 'web', v, 'desktop', x); bad = 1
    elif not isinstance(v, str): rows.append((v / max(x, .5), k, x, a16.get(k), v))
rows.sort(reverse=True); open(d + '/%s.tsv' % n, 'w').write(''.join('%.1f\t%s\t%s\t%s\t%s\n' % r for r in rows))
for r in rows:
    if r[0] > lim and r[4] > 60: print('SLOW %-14s %5.1fx  desktop %.1f ms (16 threads %s), web %.1f ms' % (r[1], r[0], r[2], r[3], r[4]))
miss = [k for k in a if k not in w]
if miss: print('BAD  did not run:', ' '.join(miss)); bad = 1
print('median factor %.1f' % (sorted(r[0] for r in rows)[len(rows) // 2] if rows else 0)); print('FAIL opperf' if bad else 'PASS opperf (%d operations)' % len(rows))
PY
