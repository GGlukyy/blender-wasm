#!/bin/bash
# All modes x shading x X-Ray x overlays on the web: no error from WebGPU (gpuerr_test.py). Q, BASE.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}; W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); L=$ROOT/out/win/gpuerr.txt
cp "$ROOT"/scripts/ops_test.mjs "$ROOT"/scripts/gpuerr_test.py "$W/"; cd "$W"; export Q BASE WSLENV="Q:BASE${WSLENV:+:$WSLENV}"
cmd.exe /c "set OPS_MAXS=900&& set OPS_ALL=1&& set OPS_LINE=300&& set OPS_PY=gpuerr_test.py&& set PW=playwright-core&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node ops_test.mjs" 2>&1 | tr -d '\r' > "$L"
awk '/OPS at /{sub(/.*OPS at /, ""); at = $0; n++} /WGPU_UNCAPTURED|PIPE_INVALID|WGPU_PIPE_BAD/{if (at != last) {print "BAD  " at ": " substr($0, 1, 230); last = at; b++}} /OPS ERR/{print} END{print n " combinations, " b + 0 " with GPU errors"}' "$L"
grep -q "OPS_DONE" "$L" && ! grep -q "WGPU_UNCAPTURED\|PIPE_INVALID\|WGPU_PIPE_BAD\|OPS ERR" "$L" && echo "PASS gpuerr" || echo "FAIL gpuerr"
