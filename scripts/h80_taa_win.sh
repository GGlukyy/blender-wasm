#!/bin/bash
# H80 (12. 12.): MP lite static noise vs eevee.taa_samples (lean sim iPad default). Runs h80_taa_test.mjs (N = H80N,
# last = reference), then imgdiff of each N vs the reference inside the 3D view. Output: out/win/h80_result.txt + H80 lines.
export Q="${Q:-cycles=0&webkit_sim=1&ipad=1}" H80N="${H80N:-1,4,8,16,64}" H80SHADE WSLENV="Q:H80N:H80SHADE${WSLENV:+:$WSLENV}"
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
CH='set CHROME=C:\Program Files\Google\Chrome\Application\chrome.exe&& set PW=playwright-core'
cp "$ROOT/scripts/h80_taa_test.mjs" "$ROOT/scripts/imgdiff.mjs" "$W/"; mkdir -p "$W/out" "$ROOT/out/win/h80"; rm -f "$W"/out/h80_*.png
R="$ROOT/out/win/h80_result.txt"
(cd "$W" && cmd.exe /c "$CH&& node h80_taa_test.mjs" 2>&1 | tr -d '\r' > "$R")
cp "$W"/out/h80_*.png "$ROOT/out/win/h80/" 2>/dev/null
grep -a -E "^H80|PAGEERROR" "$R"
REF=${H80N##*,}
for n in ${H80N//,/ }; do
  [ "$n" = "$REF" ] && continue
  D=$(cd "$W" && cmd.exe /c "$CH&& node imgdiff.mjs out/h80_$n.png out/h80_$REF.png 50 60 1145 765" 2>&1 | tr -d '\r' | grep -a "^IMGDIFF")
  echo "H80DIFF N=$n vs $REF $D"
done | tee "$R.diff"
grep -a -q "H80 DONE" "$R" || { echo "FAIL h80 run did not finish"; exit 1; }
# Check (lean sim iPad default): MP lite applies 16 samples; static noise at 16 vs reference within mp_desk's n40 limit (100);
# the viewport goes idle after accumulating (no redraws in 4 s) for every N.
FAIL=0
case "$Q" in *ipad=1*) grep -a -q "H80 default_taa=16" "$R" || { echo "FAIL h80 MP lite taa_samples is not 16: $(grep -a default_taa "$R")"; FAIL=1; };; esac
grep -a -q "^H80 FAIL" "$R" && { echo "FAIL h80 $(grep -a "^H80 FAIL" "$R" | head -1)"; FAIL=1; }
grep -a "^H80 N=" "$R" | grep -v -q "idle_frames_4s=0" && { echo "FAIL h80 viewport keeps redrawing after accumulation"; FAIL=1; }
N16=$(grep -a "^H80DIFF N=16 " "$R.diff" 2>/dev/null | sed -n 's/.*n40=\([0-9]*\).*/\1/p')
[ -n "$N16" ] && [ "$N16" -le 100 ] || { echo "FAIL h80 noise at 16 samples n40=$N16 > 100"; FAIL=1; }
[ $FAIL = 0 ] && echo "PASS h80 (MP lite 16 samples: clean static image, idle after accumulation)" || exit 1
