#!/bin/bash
# H87: GPU subdivision = CPU subdivision on the web, one screenshot pair per step (h87_subdiv_test.py). Env: Q, ONLY=step,step
# H87CPU=1: expect the CPU fallback (Q with env=WGPU_CAP_SSBO_STAGE=8, limited device).
# SEEDOUT=1: merge the live WGSL translations into demo/public + web wgsl-cache.json (run in both modes after a key change); SEEDMISS must be 0.
# n40 (pixels differing > 40) <= LIM. Worst clean steps: wireframe line AA 74, SIMPLE normals 65; a real difference (weight -1 marker) = 4690. Output: out/win/h87s[_sim]/{cpu,gpu}_<step>.png, out/win/h87_subdiv[_sim].txt
export Q SEEDOUT OPS_PRE="H87ONLY='${ONLY:-}'" WSLENV="Q:SEEDOUT:OPS_PRE${WSLENV:+:$WSLENV}"
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); T=$( [ -n "$Q$SIM_Q" ] && echo _sim ); D=$ROOT/out/win/h87s$T; R=$ROOT/out/win/h87_subdiv$T.txt   # own output per mode: both regresses run at once
CH='set CHROME=C:\Program Files\Google\Chrome\Application\chrome.exe&& set PW=playwright-core'
cp "$ROOT/scripts/h87_subdiv_test.py" "$ROOT/scripts/ops_test.mjs" "$ROOT/scripts/imgdiff.mjs" "$W/"
mkdir -p "$W/out/h87s" "$D"; find "$W/out/h87s" "$D" -name '*.png' -delete
(cd "$W" && cmd.exe /c "set OPS_SHOTDIR=out\\h87s&& set OPS_ALL=1&& set OPS_LINE=400&& set OPS_PY=h87_subdiv_test.py&& $CH&& node ops_test.mjs" 2>&1 | tr -d '\r' > "$R")
cp "$W"/out/h87s/*.png "$D/"; FAIL=0
grep -a -q "OPS_DONE" "$R" || { echo "FAIL h87_subdiv run did not finish"; FAIL=1; }
grep -a "OPS ERR" "$R" && FAIL=1
grep -a -i -E "unresolved|validation error|Invalid (Buffer|BindGroup|CommandBuffer|ComputePipeline|RenderPipeline)|PAGEERR" "$R" | head -5 | grep . && FAIL=1
G=$(grep -a -c "WGPU_IBUP.* data=0 " "$R")   # index buffers filled by a compute shader = GPU path used
if [ -n "$H87CPU" ]; then [ "$G" = 0 ] || { echo "FAIL h87_subdiv: GPU path used, wanted the CPU fallback"; FAIL=1; }
else [ "$G" -gt 0 ] || { echo "FAIL h87_subdiv: GPU path not used"; FAIL=1; }; fi
for f in "$D"/cpu_*.png; do s=$(basename "$f" .png); s=${s#cpu_}
  X=$(cd "$W" && cmd.exe /c "$CH&& node imgdiff.mjs out/h87s/cpu_$s.png out/h87s/gpu_$s.png 50 60 1145 765" 2>&1 | tr -d '\r' | grep -a "^IMGDIFF")
  N=$(echo "$X" | sed -n 's/.*n40=\([0-9]*\).*/\1/p')
  if [ -n "$N" ] && [ "$N" -le "${LIM:-100}" ]; then echo "PASS h87s $s $X"; else echo "FAIL h87s $s $X"; FAIL=1; fi
done
grep -a "^SEEDMISS" "$R"; [ -n "$SEEDOUT" ] || grep -a -q "^SEEDMISS 0$" "$R" || { echo "FAIL h87_subdiv: WGSL seed holes"; FAIL=1; }
[ -n "$SEEDOUT" ] && python3 -I - "$W/out/ops_seed.json" "$ROOT/demo/public/wgsl-cache.json" "$ROOT/web/wgsl-cache.json" <<'PY'
import json,shutil,sys
new=json.load(open(sys.argv[1])); dst=sys.argv[2]; m=dict(json.load(open(dst))); n=len(m); m.update(dict(new))
json.dump(list(m.items()),open(dst,'w')); shutil.copy(dst,sys.argv[3]); print("seed: +%d new, total %d"%(len(m)-n,len(m)))
PY
[ $FAIL = 0 ] && echo "PASS h87_subdiv" || { echo "FAIL h87_subdiv"; exit 1; }
