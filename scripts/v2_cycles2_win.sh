#!/bin/bash
# Lov chyb: F12 Cycles CPU (stíny, objem, SSS, průhlednost, emise, DoF, film transparent) = desktop 5.3.0 — jen PC build
# (průměr RGBA ve 3 oknech, tolerance 0,03 — GPU/šum). Q volitelně.
if [ -n "$SIM_Q" ]; then echo "ZNÁMÉ OMEZENÍ v2_cycles2: lean (iPad) build nemá Cycles — běží jen v regress_all (PC)"; exit 0; fi
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
export Q OPS_ALL OPS_MAXS WSLENV="Q:OPS_ALL:OPS_MAXS${WSLENV:+:$WSLENV}"
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
cp "$ROOT/scripts/v2_cycles2_test.py" "$ROOT/scripts/ops_test.mjs" "$W/"; mkdir -p "$W/out"
cd "$W" && cmd.exe /c "set OPS_PY=v2_cycles2_test.py&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r' > "$ROOT/out/win/v2_cycles2_result.txt"
python3 - "$ROOT/out/win/v2_cycles2_result.txt" "$ROOT/scripts/v2_cycles2_desk.txt" <<'PY'
import sys, ast, re
def load(p):
    d = {}
    for l in open(p, encoding='utf-8', errors='replace'):
        m = re.match(r'^OPS v2cy2 (\w+) (.*)$', l.strip())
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
    print('v2cy2', k, 'web', wv)
done = 'OPS_DONE' in open(sys.argv[1], encoding='utf-8', errors='replace').read()
for b in bad: print('ROZDÍL', *b)
print('PASS v2_cycles2 (= desktop ±0,03)' if done and not bad else 'FAIL v2_cycles2')
PY
