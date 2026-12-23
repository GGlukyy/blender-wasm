#!/bin/bash
# P0: CJK font na iPadu (lean) líně: lean sim bez fontu → ja_JP → font dotažen, šířka japonského textu = PC build (font od startu).
# Výstup: řádek CJK PASS/FAIL + screenshoty out/win/cjk_{lean,pc}.png
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
cp "$ROOT/scripts/cjk_test.py" "$ROOT/scripts/ops_test.mjs" "$W/"; mkdir -p "$W/out" "$ROOT/out/win"
run() { (export Q="$1" OPS_ALL=1 WSLENV="Q:OPS_ALL${WSLENV:+:$WSLENV}"; cd "$W" && cmd.exe /c "set OPS_SHOT=out\\cjk_$2.png&& set OPS_PY=cjk_test.py&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r' | grep -aE "OPS|PAGEERR|WEB_CJK|Error|Traceback" | sed "s/^/$2: /"; cp "$W/out/cjk_$2.png" "$ROOT/out/win/" 2>/dev/null); }
R=$( run "${QL:-cycles=0&webkit_sim=1&ipad=1}" lean; run "${QP:-cycles=1}" pc; run "${QL:-cycles=0&webkit_sim=1&ipad=1}&cjk=1" opt ); echo "$R"
python3 - "$R" <<'PY'
import sys, re
t = sys.argv[1]
def g(tag, which):
    m = re.search(rf'^{tag}: OPS cjk {which} exists (\w+) w ([\d.]+)', t, re.M); return (m.group(1), float(m.group(2))) if m else (None, None)
lb, la, pb, pa, ob = g('lean', 'before'), g('lean', 'after'), g('pc', 'before'), g('pc', 'after'), g('opt', 'before')
ok = (lb[0] == 'False' and la[0] == 'True' and pb[0] == 'True' and ob[0] == 'True' and la[1] == pa[1] == ob[1] and lb[1] != la[1]
      and all(re.search(rf'^{k}: OPS cjk reload wrong raw \d+ fn 0 of 20', t, re.M) for k in ('lean', 'pc', 'opt'))
      and all(f'{k}: OPS_DONE' in t for k in ('lean', 'pc', 'opt')))
print('CJK', 'PASS' if ok else 'FAIL', 'lean before', lb, 'after', la, '| pc', pb, '| lean+cjk=1', ob, re.findall(r'reload wrong (.*)', t))
PY
