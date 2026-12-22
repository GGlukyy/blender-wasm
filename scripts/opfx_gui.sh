#!/bin/bash
# opfx_gui.sh run|detail → /tmp/opfx/gui[_detail].json (+ out/opfx_gui_detail/)
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); D=/tmp/opfx; export OPFX_MODE=$1 OPFX_START=0 WSLENV="OPFX_MODE:OPFX_START${WSLENV:+:$WSLENV}"
rm -rf "$W/opfx" "$W/out/opfx_gui_detail"; mkdir -p "$W/opfx"; cp $D/*.blend $D/*.json "$W/opfx/"; cp "$ROOT"/scripts/opfx_{test,gui}.py "$W/"; cd "$W"; L=$D/gui_$1.log; : > $L
while :; do
  DESK_SEC=${DESK_SEC:-2400} "$ROOT/scripts/desk_gui.sh" --factory-startup --window-geometry 0 0 1400 850 --python opfx_gui.py > $D/gui_part.log 2>&1; cat $D/gui_part.log >> $L
  grep -qa "^OPFX_END" $D/gui_part.log && break
  N=$(python3 -I - $D "$1" <<'PY'
import re, json, sys
D, mode = sys.argv[1:]; s = open(D + '/gui_part.log', errors='replace').read(); t = re.findall(r'^OPFX_TRY (\d+)', s, re.M); ids = json.load(open(D + '/detail.json')) if mode == 'detail' else None
print(-1 if not t else (ids.index(int(t[-1])) if ids else int(t[-1])) + 1)
PY
); [ "$N" = -1 ] && { echo "no start"; break; }
  echo "OPFX_CRASH $((N-1))" | tee -a $L; export OPFX_START=$N
done
python3 -I - $L $D/gui$( [ "$1" = detail ] && echo _detail ).json <<'PY'
import re, json, sys
s = open(sys.argv[1], errors='replace').read(); r = {m[0]: m[1] for m in re.findall(r'^OPFX (\d+)\t(.*)$', s, re.M)}
for i in re.findall(r'^OPFX_TRY (\d+)', s, re.M): r.setdefault(i, 'CRASH')
json.dump(r, open(sys.argv[2], 'w')); print(len(r), 'results', sum(v == 'CRASH' for v in r.values()), 'crashes')
PY
[ "$1" = detail ] && { rm -rf "$ROOT/out/opfx_gui_detail"; cp -r "$W/out/opfx_gui_detail" "$ROOT/out/"; }
