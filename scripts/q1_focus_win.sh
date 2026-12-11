#!/bin/bash
# Q1 proof (PASSIVE: never opens or activates a window — Lukáš may be in a game): run a test command and sample every 4 s the
# foreground window + visible windows of the TEST Chrome. Usage: scripts/q1_focus_win.sh <cmd...> → Q1FOCUS … ; Q1 PASS|FAIL
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}; cp "$(dirname "$0")/q1_fg.ps1" /mnt/c/Users/$U/p2win/
fg() { powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\\Users\\$U\\p2win\\q1_fg.ps1" 2>/dev/null | tr -d '\r' | tail -1; }
b=$(fg); "$@" > /tmp/q1_focus_cmd.log 2>&1 &
pid=$!; n=0; stolen=0; samples=0
while kill -0 $pid 2>/dev/null; do sleep 4; r=$(fg); f=${r##*|}; rest=${r%|*}; c=${rest##*|}; samples=$((samples+1))
  [ "${f:-0}" = 1 ] && stolen=$((stolen+1)); [ "${c:-0}" -gt "$n" ] && n=$c; done
a=$(fg); tail -2 /tmp/q1_focus_cmd.log
echo "Q1FOCUS before='${b%|*|*}' after='${a%|*|*}' samples=$samples fg_was_test_chrome=$stolen test_chrome_windows_max=$n"
[ "$stolen" = 0 ] && [ "$n" = 0 ] && echo "Q1 PASS" || echo "Q1 FAIL"
