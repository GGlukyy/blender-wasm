#!/bin/bash
# T1: jednou nastaví p2win: node.cmd (cmd.exe ho najde dřív než node.exe v PATH, ale jen v p2win) + pw_preload.mjs.
# Q1 (11. 12.): default HEADLESS (no window, no focus steal). Old offscreen window: echo offscreen > p2win/pw_quiet.txt (position: pw_win_pos.txt, e.g. 2560,174). Visible: echo off > p2win/pw_quiet.txt or SHOW=1. Remove completely: delete p2win/node.cmd
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E "public|default|all users|desktop.ini" | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
NODE=$(cd "$W" && cmd.exe /c "where node.exe" 2>/dev/null | tr -d '\r' | head -1)
[ -n "$NODE" ] || { echo "node.exe na Windows nenalezen"; exit 1; }
cp "$ROOT/scripts/pw_preload.mjs" "$W/"
printf '@"%s" --import=file:///C:/Users/%s/p2win/pw_preload.mjs %%*\r\n' "$NODE" "$U" > "$W/node.cmd"
echo "OK $W/node.cmd -> $NODE"
