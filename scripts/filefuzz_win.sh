#!/bin/bash
# Damaged mesh / font / sound files (OBJ PLY STL SVG FBX glTF BVH WAV WOFF2): web = desktop 5.3.1, nothing may crash (scripts/filefuzz_test.py). filefuzz_win.sh [damaged copies per file]. FF_ONLY, FF_KNOWN="names".
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}; export Q WSLENV="Q${WSLENV:+:$WSLENV}"
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); R=$ROOT/out/win/filefuzz.txt; D=$ROOT/out/win/filefuzz_desk.txt
sed "s/'@N@'.replace('@N@', '25')/'${1:-25}'/; s/'@ONLY@'\.split/'${FF_ONLY:-@ONLY@}'.split/" "$ROOT/scripts/filefuzz_test.py" > "$W/filefuzz_test.py"; cp "$ROOT/scripts/ops_test.mjs" "$W/"; cp "$W/filefuzz_test.py" "$ROOT/out/win/filefuzz_run.py"
timeout 600 ~/ref/blender-linux/run.sh "$ROOT/out/win/filefuzz_run.py" > "$D" 2>&1
cd "$W" && cmd.exe /c "set OPS_PY=filefuzz_test.py&& set OPS_ALL=1&& set OPS_LINE=400&& set OPS_MAXS=${FF_MAXS:-240}&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r' > "$R"
python3 - "$R" "$D" "$FF_KNOWN" <<'PY'
import re, sys
def load(p): return {m[1]: m[2].strip() for m in re.finditer(r'OPS file (\S+) (.*)', open(p, errors='replace').read())}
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
print('FILEFUZZ', 'PASS' if d and not bad else 'FAIL', '%d files, bad %d' % (len(d), bad)); sys.exit(1 if bad or not d else 0)
PY
rc=$?; grep -a "OPS_TIMEOUT\|Aborted\|terminate" "$R" | head -5; grep -q OPS_DONE "$R" || { echo "FAIL filefuzz: page died after $(grep -a "OPS try" "$R" | tail -1)"; rc=1; }; exit $rc
