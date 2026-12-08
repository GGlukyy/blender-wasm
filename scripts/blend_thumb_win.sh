#!/bin/bash
# .blend thumbnail on save (camera preview, AUTO) on web = desktop 5.3.0 (scripts/blend_thumb_desk.txt; THUMB_DESK=1 regenerates).
# Mean RGB ±0.02, 4x4 luminance grid ±0.05. Q optional (e.g. 'cycles=0&webkit_sim=1&ipad=1').
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
export Q OPS_ALL OPS_MAXS WSLENV="Q:OPS_ALL:OPS_MAXS${WSLENV:+:$WSLENV}"
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
cp "$ROOT/scripts/blend_thumb_test.py" "$ROOT/scripts/ops_test.mjs" "$W/"; mkdir -p "$W/out" "$ROOT/out/win"
if [ -n "$THUMB_DESK" ]; then
  (cd "$W" && VPR_DIR="C:\\Users\\$U\\p2win" WSLENV=VPR_DIR timeout 120 "/mnt/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe" --factory-startup --window-geometry 0 0 1400 850 --python blend_thumb_test.py 2>&1 | tr -d '\r' | grep -a -E "^OPS" > "$ROOT/scripts/blend_thumb_desk.txt")
fi
cd "$W" && cmd.exe /c "set OPS_PY=blend_thumb_test.py&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r' > "$ROOT/out/win/blend_thumb_result.txt"
python3 - "$ROOT/out/win/blend_thumb_result.txt" "$ROOT/scripts/blend_thumb_desk.txt" <<'PY'
import sys, re
def load(p):
    d = {}
    for l in open(p, encoding='utf-8', errors='replace'):
        m = re.match(r'^OPS (thumb|thumbgrid) ()(.*)$', l.strip())
        if m and 'ERR' not in m.group(3) and 'FAIL' not in m.group(3): d[(m.group(1), m.group(2))] = [float(x) for x in re.findall(r'-?\d+\.\d+', m.group(3))]
    return d
w, d = load(sys.argv[1]), load(sys.argv[2]); bad = []
for k, dv in d.items():
    wv = w.get(k); tol = 0.02 if k[0] == 'thumb' else 0.05
    ok = wv is not None and len(wv) == len(dv) and all(abs(a - b) <= tol for a, b in zip(dv, wv))
    print('thumb', k[0], 'web', wv, 'desk', dv if not ok else '=')
    if not ok: bad.append(k)
print('PASS blend_thumb (= desktop)' if d and not bad else 'FAIL blend_thumb %s' % bad)
PY
