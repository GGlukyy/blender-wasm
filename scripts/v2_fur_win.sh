#!/bin/bash
# Lov chyb: Quick Fur (přibalené Essentials hair node assety) — stejné modifikátory jako desktop 5.3.0, chlupy vzniknou.
# Počty nesrovnává: Quick Fur je náhodný i na desktopu (132/156 vodicích bodů mezi běhy). Q volitelně.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
export Q WSLENV="Q${WSLENV:+:$WSLENV}"
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
cp "$ROOT/scripts/v2_fur_test.py" "$ROOT/scripts/ops_test.mjs" "$W/"; mkdir -p "$W/out"
cd "$W" && cmd.exe /c "set OPS_PY=v2_fur_test.py&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r' > "$ROOT/out/win/v2_fur_result.txt"
python3 - "$ROOT/out/win/v2_fur_result.txt" "$ROOT/scripts/v2_fur_desk.txt" <<'PY'
import sys, re, ast
def load(p):
    d = {}
    for l in open(p, encoding='utf-8', errors='replace'):
        m = re.search(r'OPS v2fur (\w+) (.*)$', l.strip())
        if m: d[m.group(1)] = m.group(2)
    return d
w, d = load(sys.argv[1]), load(sys.argv[2])
try: ev = ast.literal_eval(w.get('fur_eval', '()')); ok_ev = ev[1] > 500
except Exception: ok_ev = False
ok = w.get('fur_mods') == d.get('fur_mods') and ok_ev and 'OPS_DONE' in open(sys.argv[1], errors='replace').read()
print('v2fur web', w)
print('PASS v2_fur (modifiers = desktop, curves created)' if ok else 'FAIL v2_fur desk %s' % d)
PY
