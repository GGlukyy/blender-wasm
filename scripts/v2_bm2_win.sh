#!/bin/bash
# Lov chyb: bmesh.ops dávka 2 (bisect, dissolve limit, beautify, symmetrize, inset individual, holes/grid fill, bridge, unsubdivide, split, offset loops) = desktop 5.3.0
# (počty a součty ±0,05 nebo 0,1 %). Q volitelně.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
export Q WSLENV="Q${WSLENV:+:$WSLENV}"
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
cp "$ROOT/scripts/v2_bm2_test.py" "$ROOT/scripts/ops_test.mjs" "$W/"; mkdir -p "$W/out"
cd "$W" && cmd.exe /c "set OPS_PY=v2_bm2_test.py&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r' > "$ROOT/out/win/v2_bm2_result.txt"
python3 - "$ROOT/out/win/v2_bm2_result.txt" "$ROOT/scripts/v2_bm2_desk.txt" <<'PY'
import sys, ast, re
def load(p):
    d = {}
    for l in open(p, encoding='utf-8', errors='replace'):
        m = re.match(r'^OPS v2bm2 (\w+) (.*)$', l.strip())
        if m: d[m.group(1)] = m.group(2)
    return d
w, d = load(sys.argv[1]), load(sys.argv[2]); bad = []
for k, dv in d.items():
    wv = w.get(k)
    try:
        a, b = ast.literal_eval(dv), ast.literal_eval(wv)
        ok = len(a) == len(b) and all(abs(x - y) <= max(0.05, 1e-3 * abs(x)) for x, y in zip(a, b))
    except Exception: ok = False
    if not ok: bad.append((k, 'desk', dv, 'web', wv))
    print('v2bm2', k, 'web', wv)
done = 'OPS_DONE' in open(sys.argv[1], encoding='utf-8', errors='replace').read()
for b in bad: print('ROZDÍL', *b)
print('PASS v2_bm2 (= desktop)' if done and not bad else 'FAIL v2_bm2')
PY
