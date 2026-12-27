#!/bin/bash
# Image files made by pure Python + randomly damaged copies: web = desktop 5.3.1 (Linux build), scripts/imgfuzz_test.py. imgfuzz_win.sh [damaged copies per file]. IMG_ONLY="x.psd …" = these only. Q optional. IMG_KNOWN="name …".
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}; export Q WSLENV="Q${WSLENV:+:$WSLENV}"
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); R=$ROOT/out/win/imgfuzz.txt; D=$ROOT/out/win/imgfuzz_desk.txt
sed "s/'@N@'.replace('@N@', '10')/'${1:-10}'/; s/'@ONLY@'\.split/'${IMG_ONLY:-@ONLY@}'.split/" "$ROOT/scripts/imgfuzz_test.py" > "$W/imgfuzz_test.py"; cp "$ROOT/scripts/ops_test.mjs" "$W/"; cp "$W/imgfuzz_test.py" "$ROOT/out/win/imgfuzz_run.py"
timeout 600 ~/ref/blender-linux/run.sh "$ROOT/out/win/imgfuzz_run.py" > "$D" 2>&1
cd "$W" && cmd.exe /c "set OPS_PY=imgfuzz_test.py&& set OPS_ALL=1&& set OPS_LINE=400&& set OPS_MAXS=${IMG_MAXS:-240}&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r' > "$R"
python3 - "$R" "$D" "$IMG_KNOWN" <<'PY'
import re, sys
def load(p): return {m[1]: m[2].strip() for m in re.finditer(r'OPS img (\S+) (.*)', open(p, errors='replace').read())}
w, d, k = load(sys.argv[1]), load(sys.argv[2]), sys.argv[3].split(); bad = 0
def same(a, b):
    if a == b: return True
    x, y = a.split(), b.split()
    if len(x) != len(y): return False
    for i, j in zip(x, y):
        if i == j: continue
        try:
            if abs(float(i) - float(j)) > 2e-3 * max(abs(float(i)), abs(float(j)), 1): return False
        except ValueError: return False
    return True
for n in sorted(d):
    if same(w.get(n, 'missing'), d[n]): continue
    bad += n not in k; print('known' if n in k else 'BAD  ', n, '\n      web', w.get(n, 'missing'), '\n      dsk', d[n])
print('IMGFUZZ', 'PASS' if d and not bad else 'FAIL', '%d files, bad %d' % (len(d), bad)); sys.exit(1 if bad or not d else 0)
PY
rc=$?; grep -a "OPS_TIMEOUT\|Traceback\|RuntimeError\|Aborted\|terminate" "$R" | head -5; grep -q OPS_DONE "$R" || { echo "FAIL imgfuzz: page died after $(grep -a "OPS try" "$R" | tail -1)"; rc=1; }; exit $rc
