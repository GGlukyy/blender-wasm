#!/bin/bash
# Lov chyb: F12 EEVEE se shader uzly (procedurální textury, bump, normal map, glass, toon, math…) = desktop 5.3.0
# (průměr RGBA ve 3 oknech, tolerance 0,03 — GPU/šum). Q volitelně.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
export Q OPS_ALL OPS_MAXS WSLENV="Q:OPS_ALL:OPS_MAXS${WSLENV:+:$WSLENV}"
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
cp "$ROOT/scripts/v2_nodes2_test.py" "$ROOT/scripts/ops_test.mjs" "$W/"; mkdir -p "$W/out"
cd "$W" && cmd.exe /c "set OPS_PY=v2_nodes2_test.py&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r' > "$ROOT/out/win/v2_nodes2_result.txt"
python3 - "$ROOT/out/win/v2_nodes2_result.txt" "$ROOT/scripts/v2_nodes2_desk.txt" <<'PY'
import sys, ast, re
def load(p):
    d = {}
    for l in open(p, encoding='utf-8', errors='replace'):
        m = re.match(r'^OPS v2nd2 (\w+) (.*)$', l.strip())
        if m: d[m.group(1)] = m.group(2)
    return d
w, d = load(sys.argv[1]), load(sys.argv[2]); bad = []
for k, dv in d.items():
    wv = w.get(k)
    try: a, b = ast.literal_eval(dv), ast.literal_eval(wv)
    except Exception: bad.append((k, 'web', wv)); continue
    for win in a:
        diff = max(abs(x - y) for x, y in zip(a[win], b[win]))
        if diff > 0.03: bad.append((k, win, 'desk', a[win], 'web', b[win]))
    print('v2nd2', k, 'web', wv)
done = 'OPS_DONE' in open(sys.argv[1], encoding='utf-8', errors='replace').read()
KNOWN = {'wireframe'}  # H75 (BLOCKED): WebGPU has no barycentrics -> Wireframe node draws no lines; still printed, must stay different
known = [b for b in bad if b[0] in KNOWN]; bad = [b for b in bad if b[0] not in KNOWN]
for b in known: print('KNOWN H75', *b)
if not known: print('NOTE wireframe now = desktop -> close H75, remove KNOWN')
for b in bad: print('ROZDÍL', *b)
print('PASS v2_nodes2 (= desktop ±0,03, Wireframe = known H75)' if done and not bad else 'FAIL v2_nodes2')
PY
