#!/bin/bash
# R1 (4. 12.): iPad sphere probe atlas 1024 (?probe1k=1) vs 2048 (?probe1k=0) in MP: screenshots + mean abs diff of the 3D view.
# Q = base query (default lean sim ipad). PASS if mean diff < 2.0/255 and no GPU errors.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); BQ=${Q:-cycles=0&webkit_sim=1&ipad=1}
cp "$ROOT/scripts/probe1k_test.mjs" "$W/"; mkdir -p "$W/out" "$ROOT/out/win"
for p in 0 1; do Q="$BQ&probe1k=$p"; export Q WSLENV="Q${WSLENV:+:$WSLENV}"
  (cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node probe1k_test.mjs p$p" 2>&1 | tr -d '\r' | grep -a "^P1K\|^ERR"); done
cp "$W"/out/p1k_p*.png "$ROOT/out/win/"
cp "$ROOT/scripts/imgdiff.mjs" "$W/"
R=$(cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node imgdiff.mjs out/p1k_p0.png out/p1k_p1.png 300 120 1050 700" 2>&1 | tr -d '\r' | grep -a "^IMGDIFF")
echo "$R"; M=$(echo "$R" | sed -n 's/.*mean=\([0-9.]*\).*/\1/p')
awk -v m="$M" 'BEGIN { exit !(m != "" && m < 2.0) }' && echo "PASS probe1k" || echo "FAIL probe1k"
