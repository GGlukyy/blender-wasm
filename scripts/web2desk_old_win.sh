#!/bin/bash
# H84 back-compat: the current web build opens .blend files saved by an OLD web build (scripts/h84/old_web, from
# web2desk_win.sh run on the old build) and reports the same data the old web reported for them. Q/SIM_Q as web2desk_win.sh.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); S=${OLDDIR:-$ROOT/scripts/h84/old_web}  # fixtures: saved by web build f67313b5521 (before H84), + its own report
export Q WSLENV="Q${WSLENV:+:$WSLENV}"
ls "$S"/*.blend >/dev/null 2>&1 || { echo "FAIL web2desk_old: no old files in $S"; exit 1; }
python3 -I - "$S" "$W/web2desk_old_test.py" "$ROOT/scripts/web2desk_test.py" <<'PY'
import sys, glob, os, base64
s, o, t = sys.argv[1:]
old = {os.path.basename(f)[:-6]: base64.b64encode(open(f, 'rb').read()).decode() for f in glob.glob(s + '/*.blend')}
open(o, 'w').write('OLD = %r\n' % old + open(t).read())
PY
cp "$ROOT/scripts/ops_test.mjs" "$W/"; R=$ROOT/out/win/web2desk_old_result.txt
cd "$W" && cmd.exe /c "set OPS_PY=web2desk_old_test.py&& set OPS_MAXS=400&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r' > "$R"
grep -a "^OPS w2d " "$R" | sort > /tmp/w2d_old_new.txt
T=$(cd "$S" && ls *.blend | sed 's/\.blend$//' | tr '\n' '|' | sed 's/|$//')
grep -a -E "^OPS w2d ($T) " "$S/web.txt" | sort > /tmp/w2d_old_ref.txt
if grep -q OPS_DONE "$R" && [ -s /tmp/w2d_old_ref.txt ] && diff /tmp/w2d_old_ref.txt /tmp/w2d_old_new.txt; then echo "PASS web2desk_old ($(wc -l < /tmp/w2d_old_ref.txt) lines: old web files → new web = old web)"; else echo "FAIL web2desk_old"; fi
