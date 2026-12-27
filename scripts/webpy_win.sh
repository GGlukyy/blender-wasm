#!/bin/bash
# webpy_win.sh <file.blend> <script.py>: the file opened on the web and on desktop 5.3.1 (Linux, -b), "BB ..." lines the script prints on both sides. Q optional.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}; export Q WAIT WSLENV="Q:WAIT${WSLENV:+:$WSLENV}"
W=/mnt/c/Users/$U/p2win; S=$(cd "$(dirname "$0")" && pwd); B=$HOME/ref/blender-linux; cp "$1" "$W/webpy.blend"; cp "$2" "$W/webpy.py"; cp "$S/g13_lib.mjs" "$S/webpy_test.mjs" "$W/"
echo "== desktop"; LD_LIBRARY_PATH=$B/extra/usr/lib/x86_64-linux-gnu timeout 200 "$B/blender-5.3.1-linux-x64/blender" -b --factory-startup "$1" --python "$2" 2>&1 | grep -a "^BB"
echo "== web"; cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node webpy_test.mjs" 2>&1 | tr -d '\r'
