#!/bin/bash
# viewcmp_win.sh <name>: scripts/<name>_test.py runs on the web (Q) and on desktop 5.3.1 (hidden, cached in out/win/viewcmp/<name>_desk, VC_DESK=1 = again),
# VC_ONLY="a b" = only these scenes (scripts/vclib.py), VC_SKIPDESK=1 = never run desktop. every "OPS shot <x>" = a picture of the 3D view, compared (mean difference < VC_LIM, default 3). Known differences: VC_KNOWN="name …".
N=${1:?test name}
export Q WSLENV="Q${WSLENV:+:$WSLENV}"
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}; W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); S=$ROOT/scripts; B=$HOME/ref/blender-linux
cp "$S/ops_test.mjs" "$W/"; python3 -I -c "import sys,base64; s=open(sys.argv[1]).read(); s=(open(sys.argv[4]).read().replace('@ONLY@',sys.argv[5])+chr(10)+s) if s.startswith('#VCLIB') else s; s=s.replace('@IRR@', base64.b64encode(open(sys.argv[3],'rb').read()).decode()) if '@IRR@' in s else s; open(sys.argv[2],'w').write(s)" "$S/${N}_test.py" "$W/${N}_test.py" "$S/testdata/irr_baked.blend" "$S/vclib.py" "$VC_ONLY"; OW=out/vcmp/$N; OD=out/vcmp/${N}_desk; RW=$ROOT/out/win/viewcmp/$N; RD=${RW}_desk; mkdir -p "$W/$OW" "$W/$OD" "$RW" "$RD"; rm -f "${W:?}/$OW"/*.png "${RW:?}"/*.png; LOG=$ROOT/out/win/viewcmp/$N.log
(cd "$W" && cmd.exe /c "set OPS_SHOTDIR=out\\vcmp\\$N&& set OPS_MAXS=${VC_MAXS:-600}&& set OPS_ALL=1&& set OPS_LINE=${OPS_LINE:-300}&& set OPS_PY=${N}_test.py${OPS_BARGS:+&& set OPS_BARGS=$OPS_BARGS}&& set PW=playwright-core&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node ops_test.mjs" 2>&1 | tr -d '\r' > "$LOG")
[ -n "$VC_ONLY" ] && [ -z "$VC_DESK" ] && VC_SKIPDESK=1
if [ -z "$VC_SKIPDESK" ] && { [ -n "$VC_DESK" ] || [ ! -e "$RD/.done" ] || [ "$S/${N}_test.py" -nt "$RD/.done" ]; }; then
  (cd "$W"; export RT_DIR="C:\\Users\\$U\\p2win\\out\\vcmp\\${N}_desk" WSLENV=RT_DIR DESK_SEC=600; NODE_OPTIONS= "$S/desk_gui.sh" --factory-startup $OPS_BARGS --window-geometry 0 0 1400 850 --python ${N}_test.py | tee "$RD/desk${VC_ONLY:+_only}.log" | grep -a "ERR\|DONE"); cp "$W/$OD"/*.png "$RD/" && [ -z "$VC_ONLY" ] && touch "$RD/.done"
fi
cp "$W/$OW"/*.png "$RW/"; NAMES=$(grep -ao "OPS shot [A-Za-z0-9_]*" "$LOG" | cut -d" " -f3 | grep -v "^warm$" | sort -u | tr "\n" " ")
grep -a "OPS ERR\|Traceback\|unresolved\|OPS_TIMEOUT\|translate FAILED\|DISPATCH skipped" "$LOG" | sort | uniq -c | head
LD_LIBRARY_PATH=$B/extra/usr/lib/x86_64-linux-gnu NODE_OPTIONS= "$B/blender-5.3.1-linux-x64/blender" -b --factory-startup --python-expr "
import numpy as np, OpenImageIO as oi
def load(p): i = oi.ImageInput.open(p); a = i.read_image('uint8')[:, :, :3].astype(int); i.close(); return a[90:560, 60:1140]
bad = 0; K = '$VC_KNOWN'.split()
for n in '$NAMES'.split():
    try: a, b = load('$RW/' + n + '.png'), load('$RD/' + n + '.png')
    except Exception as e: print('RT BAD', n, 'no picture'); bad = 1; continue
    d = np.abs(a - b); m = [np.round(x.mean((0, 1)), 1).tolist() for x in (a, b)]; ok = d.mean() < ${VC_LIM:-3}; bad |= not ok and n not in K
    print('RT', 'ok  ' if ok else 'known' if n in K else 'BAD ', n, 'mean diff %.2f' % d.mean(), 'web', m[0], 'desktop', m[1])
    # A small part that is wrong (cut curve widget: mean 0.4) does not show in the mean: worst 24 px block. Only a hint to look at the picture.
    B = [z[:456, :1080].reshape(19, 24, 45, 24, 3).mean((1, 3)) for z in (a, b)]; t = np.abs(B[0] - B[1]).max(2); y, x = np.unravel_index(t.argmax(), t.shape)
    if ok and t.max() > 12 and n not in K: print('RT look', n, 'block %.0f at %d,%d (%d blocks)' % (t.max(), x * 24 + 60, y * 24 + 90, (t > 8).sum()))
# 'OPS num <name> n <count> moved <count> sum <x> max <y>' lines: web = desktop within VC_NUM (default 5 %)
import re, os
def nums(p): return {m[1]: [float(x) for x in m[2].replace('moved', '').replace('sum', '').replace('max', '').split()] for m in re.finditer(r'OPS num (.+?) n (\d.*)', open(p, errors='replace').read())} if os.path.exists(p) else {}
W, D = nums('$LOG'), nums('$RD/desk.log') or nums('$RD/desk_only.log'); T = ${VC_NUM:-.05}
for n in W:
    w, d = W[n], D.get(n); near = d and all(abs(x - y) <= T * max(abs(x), abs(y)) + 1e-3 * (i == 3) + 3 * (i == 1) for i, (x, y) in enumerate(zip(w, d)))
    if not near: known = n.replace(' ', '_') in K; bad |= not known; print('RT', 'known' if known else 'BAD ', 'num', n, 'web', w, 'desktop', d)
print('RT', ('FAIL $N' if bad else 'PASS $N') + ' (%d pictures)' % len('$NAMES'.split()))" 2>&1 | grep -a "^RT" | sed 's/^RT //' | tee "$ROOT/out/win/viewcmp/$N.cmp"
grep -a -A3 "gpu_errors FAIL" "$LOG" | cut -c1-220
grep -q "^PASS" "$ROOT/out/win/viewcmp/$N.cmp" && ! grep -a -q "gpu_errors FAIL" "$LOG"
