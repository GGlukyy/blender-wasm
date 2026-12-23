#!/bin/bash
# rt_refl_test.py on the web (Q) and on desktop 5.3.1 (hidden, cached in out/win/rtd, RT_DESK=1 = again): viewport pictures compared. Raytraced
# reflections per denoise setting, raytracing mixed with fast GI, hair with Intercept / float / float2 / float3 attributes.
export Q WSLENV="Q${WSLENV:+:$WSLENV}"
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}; W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); S=$ROOT/scripts; B=$HOME/ref/blender-linux
cp "$S"/{rt_refl_test.py,ops_test.mjs} "$W/"; mkdir -p "$W/out/rt" "$W/out/rtd" "$ROOT/out/win/rt" "$ROOT/out/win/rtd"; NAMES="denoise spatial nodenoise nodenoise_full mix_gi hair"
for n in $NAMES; do rm -f "$W/out/rt/$n.png"; done
(cd "$W" && cmd.exe /c "set OPS_SHOTDIR=out\\rt&& set OPS_ALL=1&& set OPS_LINE=300&& set OPS_PY=rt_refl_test.py&& set PW=playwright-core&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node ops_test.mjs" 2>&1 | tr -d '\r' > "$ROOT/out/win/rt_refl_result.txt")
if [ -n "$RT_DESK" ] || [ ! -s "$ROOT/out/win/rtd/hair.png" ]; then
  (cd "$W"; export RT_DIR="C:\\Users\\$U\\p2win\\out\\rtd" WSLENV=RT_DIR DESK_SEC=200; NODE_OPTIONS= "$S/desk_gui.sh" --factory-startup --window-geometry 0 0 1400 850 --python rt_refl_test.py | grep -a "ERR\|DONE"); cp "$W"/out/rtd/*.png "$ROOT/out/win/rtd/"
fi
cp "$W"/out/rt/*.png "$ROOT/out/win/rt/"; grep -a "OPS ERR\|Traceback\|unresolved\|TIMEOUT" "$ROOT/out/win/rt_refl_result.txt" | sort | uniq -c | head
LD_LIBRARY_PATH=$B/extra/usr/lib/x86_64-linux-gnu NODE_OPTIONS= "$B/blender-5.3.1-linux-x64/blender" -b --factory-startup --python-expr "
import numpy as np, OpenImageIO as oi
def load(p): i = oi.ImageInput.open(p); a = i.read_image('uint8')[:, :, :3].astype(int); i.close(); return a[90:560, 60:1140]
bad = 0
for n in '$NAMES'.split():
    try: a, b = load('$ROOT/out/win/rt/' + n + '.png'), load('$ROOT/out/win/rtd/' + n + '.png')
    except Exception as e: print('RT BAD', n, 'no picture'); bad = 1; continue
    d = np.abs(a - b); m = [np.round(x.mean((0, 1)), 1).tolist() for x in (a, b)]; ok = d.mean() < ${RT_LIM:-3}; bad |= not ok
    print('RT', 'ok  ' if ok else 'BAD ', n, 'mean diff %.2f' % d.mean(), 'web', m[0], 'desktop', m[1])
print('RT', 'FAIL rt_refl' if bad else 'PASS rt_refl')" 2>&1 | grep -a "^RT" | sed 's/^RT //' | tee "$ROOT/out/win/rt_refl_cmp.txt"
grep -q "^PASS" "$ROOT/out/win/rt_refl_cmp.txt"
