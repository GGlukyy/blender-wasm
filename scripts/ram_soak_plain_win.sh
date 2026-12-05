#!/bin/bash
# H66: idle soak in a PLAIN Chrome (no Playwright, no CDP/DevTools) — renderer + GPU process private memory every 30 s,
# slope (MB/min) from t>=120 s. Q = page query (default lean sim iPad), ?autostart=1 is added (main.js launches itself).
# ram_soak_plain_win.sh [minutes] ; SUF=name → out/win/ramplain_<SUF>.log
MIN=${1:-10}; ROOT=$(cd "$(dirname "$0")/.." && pwd); L="$ROOT/out/win/ramplain_${SUF:-x}.log"; mkdir -p "$ROOT/out/win"
PROF="h66plain$$"; URL="http://localhost:5173/?autostart=1&${Q:-cycles=0&webkit_sim=1&ipad=1}"
CH='C:\Program Files\Google\Chrome\Application\chrome.exe'
powershell.exe -NoProfile -c "Start-Process -FilePath '$CH' -ArgumentList '--user-data-dir=C:\\Users\\${WINUSER:-lukil}\\p2win\\$PROF','--no-first-run','--no-default-browser-check','--enable-unsafe-webgpu','--ignore-gpu-blocklist','--window-size=1500,950','--disable-backgrounding-occluded-windows','--disable-renderer-backgrounding','--disable-background-timer-throttling','$URL'" >/dev/null 2>&1
sample() { powershell.exe -NoProfile -c "\$r=0;\$g=0; Get-CimInstance Win32_Process -Filter \"name='chrome.exe'\" | Where-Object { \$_.CommandLine -like '*$PROF*' } | ForEach-Object { \$p=Get-Process -Id \$_.ProcessId -ErrorAction SilentlyContinue; if (\$p) { \$mb=[int](\$p.PrivateMemorySize64/1MB); if (\$_.CommandLine -like '*--type=renderer*' -and \$mb -gt \$r) { \$r=\$mb }; if (\$_.CommandLine -like '*--type=gpu-process*') { \$g+=\$mb } } }; Write-Output \"\$r \$g\"" 2>/dev/null | tr -d '\r'; }
echo "PLAIN t_s,renderer_priv(max),gpu_priv url=$URL" | tee "$L"
T0=$(date +%s)
while [ $(( $(date +%s) - T0 )) -lt $(( MIN * 60 )) ]; do sleep 30; S=$(sample); echo "PLAIN $(( $(date +%s) - T0 )),${S/ /,}" | tee -a "$L"; done
powershell.exe -NoProfile -c "Get-CimInstance Win32_Process -Filter \"name='chrome.exe'\" | Where-Object { \$_.CommandLine -like '*$PROF*' } | ForEach-Object { Stop-Process -Id \$_.ProcessId -Force -ErrorAction SilentlyContinue }" >/dev/null 2>&1
awk -F'[ ,]' '/^PLAIN [0-9]/ && $2>=120 { n++; x=$2/60; sx+=x; sy+=$3; sxx+=x*x; sxy+=x*$3; gy+=$4; sxg+=x*$4; if(!f){f=$3}; l=$3 }
  END { if (n<3) { print "SLOPE n/a"; exit } d=n*sxx-sx*sx; printf "SLOPE renderer_priv %.2f/min first=%d last=%d\nSLOPE gpu_priv %.2f/min\n", (n*sxy-sx*sy)/d, f, l, (n*sxg-sx*gy)/d }' "$L" | tee -a "$L"
