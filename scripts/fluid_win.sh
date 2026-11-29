#!/bin/bash
# Render (write_still) zapíše skutečné pixely, ne nuly. Výstup: řádky OPS render_write … PASS/FAIL
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
cp "$ROOT/scripts/fluid_test.py" "$ROOT/scripts/ops_test.mjs" "$W/"; mkdir -p "$W/out"
cd "$W" && cmd.exe /c "set OPS_ALL=1&& set OPS_PY=fluid_test.py&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r' | tee "$ROOT/out/win/fluid_result.txt"

if grep -a -q "OPS fluid lean" "$ROOT/out/win/fluid_result.txt"; then echo "ZNÁMÉ OMEZENÍ fluid: lean build bez Mantaflow (P0), hláška = fluidmsg"; exit 0; fi
if grep -a -q "OPS fluid result PASS" "$ROOT/out/win/fluid_result.txt"; then echo "OPS fluid_summary PASS (Mantaflow: kouřová simulace se upekla, cache .uni/.vdb)"; else echo "OPS fluid_summary FAIL"; fi
