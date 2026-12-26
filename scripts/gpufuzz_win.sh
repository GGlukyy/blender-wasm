#!/bin/bash
# Random walk (gpufuzz_test.py) on the web: no WebGPU error, no crash. gpufuzz_win.sh [seed] [scenes] [steps]; FUZZ_ONLY=<scene> = only that scene of the walk. Q, BASE.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}; W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); L=$ROOT/out/win/gpufuzz.txt
cp "$ROOT"/scripts/ops_test.mjs "$W/"; { echo "FUZZ = '${1:-1} ${2:-40} ${3:-30}'"; cat "$ROOT/scripts/gpufuzz_test.py"; } > "$W/gpufuzz_test.py"; [ -n "$FUZZ_ONLY" ] && sed -i "s/^st = {'sc': 0/st = {'sc': $((FUZZ_ONLY - 1))/; s/^SEED, NSC, NST = \(.*\); O = /SEED, NSC, NST = \1; NSC = $FUZZ_ONLY; O = /" "$W/gpufuzz_test.py"
cd "$W"; export Q BASE WSLENV="Q:BASE${WSLENV:+:$WSLENV}"
cmd.exe /c "set OPS_MAXS=${FUZZ_MAXS:-1500}&& set OPS_ALL=1&& set OPS_LINE=${OPS_LINE:-400}&& set OPS_PY=gpufuzz_test.py&& set PW=playwright-core&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node ops_test.mjs" 2>&1 | tr -d '\r' | awk '$0 != p || !/^OPS/; {p = $0}' > "$L"
awk '/OPS (at|try) /{sub(/.*OPS (at|try) /, ""); at = $0; n++} /WGPU_UNCAPTURED|PIPE_INVALID|WGPU_PIPE_BAD|WGPU_BG (unresolved|ALIAS-SKIP)|translate FAILED|tint-read FAIL|shaderc FAIL|PAGEERR/{if (at != last && b < 40) {print "BAD  " at ": " substr($0, 1, 260); b++} last = at} END{print n / 2 " steps, " b + 0 " with GPU errors"}' "$L"
grep -a "OPS EXC" "$L" | cut -d' ' -f4- | sort | uniq -c | sort -rn | head -${EXC:-3}
grep -q "OPS_DONE" "$L" && ! grep -q "WGPU_UNCAPTURED\|PIPE_INVALID\|WGPU_PIPE_BAD\|WGPU_BG unresolved\|ALIAS-SKIP\|translate FAILED\|tint-read FAIL\|shaderc FAIL\|PAGEERR" "$L" && echo "PASS gpufuzz" || echo "FAIL gpufuzz (last: $(grep -a 'OPS try' "$L" | tail -1))"
