#!/bin/bash
# Random shader graphs, web = desktop 5.3.1: shfuzz_win.sh <seed> <pages> [only these pages ...]. 60 materials per page (shfuzz_test.py), compared as float pictures, sphere by sphere.
# Desktop runs with OpenGL and with Vulkan. BAD = SH_PIX % (default 3) more pixels differ (by more than SH_TOL = .02 relative to 1 + value) from both than between these two. SH_KNOWN="<seed>:<page>.<tile> ...". Desktop pictures are kept (SH_DESK=1 = again). SH_CMP=1 = compare only.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}; export Q OPS_MAXS WSLENV="Q:OPS_MAXS${WSLENV:+:$WSLENV}"
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); S=$ROOT/scripts; B=$HOME/ref/blender-linux; s=${1:-1}; R=$ROOT/out/win/shfuzz; mkdir -p "$R/desk" "$W/out/shfuzz" "$W/out/shfuzz_desk"
sed "s/'@SH@'/'$s ${*:2}'/" "$S/shfuzz_test.py" > "$W/shfuzz_test.py"; cp "$S/g13_lib.mjs" "$S/shfuzz_test.mjs" "$W/"
if [ -z "$SH_CMP" ]; then
  if [ -n "$SH_DESK" ] || ! cmp -s "$W/shfuzz_test.py" "$R/desk/$s.py"; then
    for g in opengl vulkan; do rm -f "$W"/out/shfuzz_desk/*; mkdir -p "$R/$g"; (cd "$W"; export RT_DIR="C:\\Users\\$U\\p2win\\out\\shfuzz_desk" WSLENV=RT_DIR DESK_SEC=900; NODE_OPTIONS= "$S/desk_gui.sh" --factory-startup --gpu-backend $g --window-geometry 0 0 800 600 --python shfuzz_test.py > "$R/$g/$s.log"); cp "$W"/out/shfuzz_desk/*.exr "$R/$g/"; done
    cp "$W/shfuzz_test.py" "$R/desk/$s.py"
  fi
  python3 "$S/shfuzz_q11.py" "$ROOT/demo/public/wgsl-cache.json" "$ROOT/demo/public/shfuzz_q11.json" || exit 1; trap 'rm -f "$ROOT/demo/public/shfuzz_q11.json"' EXIT; Q="${Q:+$Q&}wgslsub=shfuzz_q11.json" # ray tracing radiance rounded like on the desktop
  rm -f "$W"/out/shfuzz/*; (cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node shfuzz_test.mjs" 2>&1 | tr -d '\r' > "$R/$s.log"); cp "$W"/out/shfuzz/*.exr "$R/"
fi
grep -a "OPS EXC\|OPS_TIMEOUT\|^ERR" "$R/$s.log" "$R"/{opengl,vulkan}/$s.log | cut -c1-400 | head -5; grep -a -A6 "gpu_errors" "$R/$s.log" | cut -c1-400
LD_LIBRARY_PATH=$B/extra/usr/lib/x86_64-linux-gnu "$B/blender-5.3.1-linux-x64/blender" -b --factory-startup --python-expr "
import numpy as np, OpenImageIO as oi, glob, os, re
def load(p): i = oi.ImageInput.open(p); a = i.read_image('float'); i.close(); return a
G = {m[1]: m[2] for m in re.finditer(r'OPS sh (\S+) (.*)', open('$R/$s.log', errors='replace').read())}; DG = {m[1]: m[2] for m in re.finditer(r'OPS sh (\S+) (.*)', open('$R/opengl/$s.log', errors='replace').read())}
bad = n = rnd = 0; K = '$SH_KNOWN'.split()
for p in sorted(glob.glob('$R/opengl/sh${s}_*.exr')):
    f = os.path.basename(p); k = int(f[-6:-4]); w = '$R/' + f
    if not os.path.exists(w): print('RT BAD', f, 'no picture'); bad += 1; continue
    a, b, c = load(w), load(p), load('$R/vulkan/' + f)
    for i in range(60):
        y, x = i // 10 * 64, i % 10 * 64; u, v, z = (q[y:y + 64, x:x + 64].astype(np.float64) for q in (a, b, c)); n += 1; t = '%d.%02d' % (k, i)
        def part(u, v): fin = np.isfinite(u) & np.isfinite(v); return 100 * (np.where(fin, np.abs(u - v) / (1 + np.abs(v)) > ${SH_TOL:-.02}, np.isfinite(u) != np.isfinite(v))).any(2).mean()
        if G.get(t) != DG.get(t): print('RT BAD', t, 'other graph'); bad += 1; continue
        qs = part(u, v), part(u, z), part(v, z)
        if min(qs[:2]) > ${SH_PIX:-3} + qs[2]: kn = '$s:' + t in K; bad += not kn; m = [np.round(np.where(np.isfinite(q), q, 0).mean((0, 1))[:3], 3).tolist() for q in (u, v, z)]; print('RT', 'known' if kn else 'BAD ', t, 'web - GL %.0f%%, web - Vulkan %.0f%%, GL - Vulkan %.0f%% of pixels, mean %s %s %s, NaN / inf %s |' % (*qs, *m, [int((~np.isfinite(q)).any(2).sum()) for q in (u, v, z)]), G.get(t, '')[:700])
        elif max(qs) > ${SH_PIX:-3}: rnd += 1
print('RT SHFUZZ', 'FAIL' if bad or not n else 'PASS', n, 'materials, bad', bad, 'unstable (desktop with OpenGL and with Vulkan differ too)', rnd)" 2>&1 | grep -a "^RT" | sed 's/^RT //' | tee "$R/$s.cmp"
grep -q "SHFUZZ PASS" "$R/$s.cmp" && ! grep -aq "gpu_errors\|OPS_TIMEOUT" "$R/$s.log"
