#!/bin/bash
# g16_select_test.py on desktop 5.3.1 (hidden, cached in out/desk_ref) and on the web: the same elements selected? A pixel on the border of an element may
# fall differently on another rasterizer, edges on the outline above all: 2 elements or 5 % per operation, 0.5 % in total may differ.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}; export Q WSLENV="Q${WSLENV:+:$WSLENV}"
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); D=$ROOT/out/win/g16_desktop.txt; R=$ROOT/out/win/g16_web.txt; cp "$ROOT/scripts/g16_select_test.py" "$ROOT/scripts/ops_test.mjs" "$W/"
(cd "$W" && NODE_OPTIONS= DESK_REF=g16_select:g16_select_test.py DESK_SEC=300 "$ROOT/scripts/desk_gui.sh" --factory-startup --window-geometry 0 0 1400 850 --python g16_select_test.py 2>&1 | tr -d '\r' | grep -a "^OPS g16\|^OPS ERR\|Traceback" > "$D")
(cd "$W" && cmd.exe /c "set OPS_PY=g16_select_test.py&& set OPS_LINE=90000&& set OPS_ALL=1&& set OPS_MAXS=300&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r' | grep -a "^OPS g16\|^OPS ERR\|OPS_DONE\|OPS_TIMEOUT\|Traceback" | sort -u > "$R")
python3 -I - "$D" "$R" <<'P'
import re, sys, collections
def load(p): return {m[1]: set(x for x in m[2].split(',') if x) for l in open(p, errors='replace') if (m := re.match(r'OPS g16 (\S+) n=\d+ ids=(\S*)', l))}
d, w = map(load, sys.argv[1:]); tot = sum(map(len, d.values())); bad = 0; diff = 0; g = collections.Counter()
for k, s in d.items():
    if k not in w: bad += 1; print('BAD', k, 'no answer'); continue
    x = s ^ w[k]; diff += len(x); g[k.rsplit('.', 2)[0]] += len(x)
    if len(x) > max(2, len(s) * .05): bad += 1; (bad < 40) and print('BAD', k, 'desktop', len(s), 'web', len(w[k]), 'only one side', len(x), sorted(x)[:6])
print('operations', len(d), 'selected on desktop', tot, 'different', diff, dict((k, v) for k, v in g.items() if v)); print('PASS g16_select' if len(d) > 400 and not bad and diff <= tot * .005 else 'FAIL g16_select')
P
