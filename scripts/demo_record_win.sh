#!/bin/bash
# L7: record + build the README demo (docs/media/demo.gif, demo.mp4). Needs vite on :5173, Windows Chrome, winget ffmpeg. Headless (Q1).
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
FF=$(ls /mnt/c/Users/$U/AppData/Local/Microsoft/WinGet/Packages/Gyan.FFmpeg*/ffmpeg-*/bin/ffmpeg.exe | head -1)
FFW=$(wslpath -w "$FF")
cp "$ROOT/scripts/demo_record_test.mjs" "$ROOT/scripts/demo_make_test.mjs" "$W/"
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node demo_record_test.mjs demo_frames $DEMO_URL" 2>&1 | tr -d '\r' | grep -a -E "^DEMO|PAGEERROR|Error"
cd "$W" && cmd.exe /c "set FFMPEG=$FFW&& node demo_make_test.mjs demo_frames demo_out" 2>&1 | tr -d '\r' | grep -a -E "^DEMO|rror"
mkdir -p "$ROOT/docs/media"; cp "$W/demo_out.gif" "$W/demo_out.mp4" "$ROOT/docs/media/" && mv "$ROOT/docs/media/demo_out.gif" "$ROOT/docs/media/demo.gif" && mv "$ROOT/docs/media/demo_out.mp4" "$ROOT/docs/media/demo.mp4"
ls -la "$ROOT/docs/media"
