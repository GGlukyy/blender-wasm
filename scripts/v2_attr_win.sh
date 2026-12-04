#!/bin/bash
# Lov chyb: atributy (attribute add/convert, color attribute add/convert/duplicate, UV mapy) = desktop 5.3.0
# (ERR řádky se porovnávají jen typem chyby — liší se cestou souboru). Q volitelně.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
export Q WSLENV="Q${WSLENV:+:$WSLENV}"
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
cp "$ROOT/scripts/v2_attr_test.py" "$ROOT/scripts/ops_test.mjs" "$W/"; mkdir -p "$W/out"
cd "$W" && cmd.exe /c "set OPS_PY=v2_attr_test.py&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r' > "$ROOT/out/win/v2_attr_result.txt"
python3 - "$ROOT/out/win/v2_attr_result.txt" "$ROOT/scripts/v2_attr_desk.txt" <<'PY'
import sys, re
def load(p):
    d = {}
    for l in open(p, encoding='utf-8', errors='replace'):
        m = re.search(r'OPS v2attr (\w+) (.*)$', l.strip())
        if m:
            v = m.group(2); e = re.search(r'(\w+Error)', v)
            d[m.group(1)] = 'ERR ' + e.group(1) if v.startswith('ERR') and e else v
    return d
w, d = load(sys.argv[1]), load(sys.argv[2]); bad = [(k, d[k], w.get(k)) for k in d if d[k] != w.get(k)]
for b in bad: print('ROZDÍL', *b)
ok = not bad and 'OPS_DONE' in open(sys.argv[1], errors='replace').read()
print('PASS v2_attr (= desktop)' if ok else 'FAIL v2_attr')
PY
