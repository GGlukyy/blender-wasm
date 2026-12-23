#!/bin/bash
# viewcmp_win.sh <name>: scripts/<name>_test.py runs on the web (Q) and on desktop 5.3.1 (hidden, cached in out/win/viewcmp/<name>_desk, VC_DESK=1 = again),
# every "OPS shot <x>" = a picture of the 3D view, compared (mean difference < VC_LIM, default 3). Known differences: VC_KNOWN="name …".
N=${1:?test name}
export Q WSLENV="Q${WSLENV:+:$WSLENV}"
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}; W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); S=$ROOT/scripts; B=$HOME/ref/blender-linux
cp "$S"/{${N}_test.py,ops_test.mjs} "$W/"; OW=out/vcmp/$N; OD=out/vcmp/${N}_desk; RW=$ROOT/out/win/viewcmp/$N; RD=${RW}_desk; mkdir -p "$W/$OW" "$W/$OD" "$RW" "$RD"; rm -f "${W:?}/$OW"/*.png "${RW:?}"/*.png; LOG=$ROOT/out/win/viewcmp/$N.log
(cd "$W" && cmd.exe /c "set OPS_SHOTDIR=out\\vcmp\\$N&& set OPS_MAXS=${VC_MAXS:-600}&& set OPS_ALL=1&& set OPS_LINE=300&& set OPS_PY=${N}_test.py&& set PW=playwright-core&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node ops_test.mjs" 2>&1 | tr -d '\r' > "$LOG")
if [ -n "$VC_DESK" ] || [ ! -s "$RD/.done" ]; then
  (cd "$W"; export RT_DIR="C:\\Users\\$U\\p2win\\out\\vcmp\\${N}_desk" WSLENV=RT_DIR DESK_SEC=600; NODE_OPTIONS= "$S/desk_gui.sh" --factory-startup --window-geometry 0 0 1400 850 --python ${N}_test.py | grep -a "ERR\|DONE"); cp "$W/$OD"/*.png "$RD/" && touch "$RD/.done"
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
print('RT', ('FAIL $N' if bad else 'PASS $N') + ' (%d pictures)' % len('$NAMES'.split()))" 2>&1 | grep -a "^RT" | sed 's/^RT //' | tee "$ROOT/out/win/viewcmp/$N.cmp"
grep -q "^PASS" "$ROOT/out/win/viewcmp/$N.cmp"
