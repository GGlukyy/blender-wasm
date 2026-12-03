#!/bin/bash
# WEEKEND P0 (H50i): Mac Safari footprint per worker profile. Runs ON THE MAC (Lukáš), needs
# Safari ▸ Develop ▸ "Allow JavaScript from Apple Events" ON. Usage: bash mac_measure.sh [base_url]
# Each variant: new Safari window → Launch → ?auto=mp (Material Preview, 60 s) → `footprint` of the new WebContent → close.
# Output: ~/Desktop/blender_mem.txt (summary lines MEM …) + ~/Desktop/blender_mem_<variant>.txt (full footprint).
# Hypothesis: Mac default runs pool 32 + threads=all (≈48 workers, each its own JS VM); iPad runs pool 8 + threads 4.
# If workers dominate WebKit Malloc (1.3 GB), B/C/D drop it by ~(48−8)×N MB.
BASE=${1:-https://gglukyy.github.io/blender-pages/}
OUT=~/Desktop/blender_mem.txt
VARIANTS=("A_default|auto=mp" "B_pool8_t4|auto=mp&pool=8&threads=4" "C_ipad|auto=mp&ipad=1&pool=8" "D_pool4_t2|auto=mp&pool=4&threads=2")
js() { osascript -e "tell application \"Safari\" to do JavaScript \"$1\" in current tab of front window" 2>/dev/null; }
wc_pids() { pgrep -f com.apple.WebKit.WebContent | sort; }
echo "# mac_measure $(date '+%F %T') base=$BASE" >> "$OUT"
for v in "${VARIANTS[@]}"; do
  name=${v%%|*}; q=${v#*|}
  before=$(wc_pids)
  osascript -e "tell application \"Safari\" to make new document with properties {URL:\"$BASE?$q\"}" >/dev/null
  for i in $(seq 1 120); do [ "$(js "(document.getElementById('start-btn')&&!document.getElementById('start-btn').disabled)?1:0")" = 1 ] && break; sleep 1; done
  js "var a=document.getElementById('gpu-ack'); if(a&&!a.checked){a.click()} document.getElementById('start-btn').click(); 1" >/dev/null
  for i in $(seq 1 300); do [ -n "$(js "window.__AUTO_DONE||''")" ] && break; sleep 2; done
  sleep 5
  pid=$(comm -13 <(echo "$before") <(wc_pids) | head -1)
  # fallback: the WebContent process with the biggest footprint
  [ -z "$pid" ] && pid=$(for p in $(wc_pids); do echo "$(ps -o rss= -p $p) $p"; done | sort -rn | head -1 | awk '{print $2}')
  footprint -p "$pid" > ~/Desktop/blender_mem_$name.txt 2>&1
  heap=$(js "(window.Module&&Module.HEAPU8)?Math.round(Module.HEAPU8.buffer.byteLength/1048576):-1")
  done_=$(js "window.__AUTO_DONE||'timeout'")
  sum=$(grep -E "phys_footprint:|phys_footprint_peak:|WebKit Malloc|IOAccelerator|WebAssembly|JS JIT|JavaScriptCore|TOTAL" ~/Desktop/blender_mem_$name.txt | awk '{$1=$1};1' | tr '\n' ';' | cut -c1-600)
  echo "MEM $name pid=$pid auto=$done_ wasm_heap_mb=$heap | $sum" | tee -a "$OUT"
  osascript -e 'tell application "Safari" to close front window' >/dev/null
  sleep 8
done
echo "done → $OUT (send the MEM lines)"
