#!/bin/bash
# Asset preview of an object ('Mark as Asset' → ed.lib_id_generate_preview → offscreen viewport read, H74 canvas) is not empty on web.
# Material icon previews are skipped on web by design (render_preview.cc, ?iconprev=1). Desktop reference is not used: in
# GUI desktop 5.3.0 run from a timer the object preview job never finished (material did). Q optional.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
export Q WSLENV="Q${WSLENV:+:$WSLENV}"
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
cp "$ROOT/scripts/asset_prev_test.py" "$ROOT/scripts/ops_test.mjs" "$W/"; mkdir -p "$W/out" "$ROOT/out/win"
cd "$W" && cmd.exe /c "set OPS_PY=asset_prev_test.py&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r' > "$ROOT/out/win/asset_prev_result.txt"
L=$(grep -a "^OPS aprev object" "$ROOT/out/win/asset_prev_result.txt"); echo "$L"
NZ=$(echo "$L" | sed -n 's/.*nonzero \([0-9.]*\).*/\1/p')
python3 -c "import sys; sys.exit(0 if float('${NZ:-0}') > 0.3 else 1)" && echo "PASS asset_prev (object preview not empty)" || echo "FAIL asset_prev"
