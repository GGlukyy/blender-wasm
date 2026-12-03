#!/bin/bash
# H50h: desktop Blender 5.3.0 RAM per phase (solid / MP / Rendered, 60 s each). Output: out/h50h_desktop.log
W=/mnt/c/Users/${WINUSER:-lukil}/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); B="/mnt/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"
cp "$ROOT/scripts/h50h_desktop.py" "$W/"; rm -f "$W/h50h_phase.txt"; L=$ROOT/out/h50h_desktop.log; : > "$L"
cd "$W" && ("$B" --factory-startup --python h50h_desktop.py > /dev/null 2>&1 &)
sleep 5
for t in $(seq 0 5 240); do
  ph=$(cat "$W/h50h_phase.txt" 2>/dev/null || echo boot); [ "$ph" = quit ] && break
  m=$(powershell.exe -NoProfile -Command "Get-Process blender -ErrorAction SilentlyContinue | % { '{0} {1} {2}' -f [int](\$_.WorkingSet64/1MB), [int](\$_.PrivateMemorySize64/1MB), \$_.Threads.Count }" | tr -d '\r' | head -1)
  v=$(nvidia-smi.exe --query-compute-apps=pid,used_memory --format=csv,noheader 2>/dev/null | tr -d '\r' | tr '\n' ' ')
  g=$(nvidia-smi.exe --query-gpu=memory.used --format=csv,noheader 2>/dev/null | tr -d '\r')
  echo "t=$t phase=$ph ws_priv_threads=$m gpu_used=$g" | tee -a "$L"
  sleep 5
done
