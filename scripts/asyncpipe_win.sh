#!/bin/bash
# [TEST=asyncrisk] asyncpipe_test.mjs: BASE, Q like g13_win.sh; AP_FILE, LIMIT, MODES, SERIES, SHADING.
T=${TEST:-asyncpipe}; U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); export Q BASE G13_LOG AP_FILE LIMIT MODES SERIES SHADING WHY MIN ONLY WSLENV="Q:BASE:G13_LOG:AP_FILE:LIMIT:MODES:SERIES:SHADING:WHY:MIN:ONLY${WSLENV:+:$WSLENV}"
[[ "$T" = u4_ops || "$T" = retex ]] && { rm -rf "$W/u4files"; cp -r "$ROOT/scripts/testdata/u4" "$W/u4files"; }
mkdir -p "$ROOT/out/win"; cp "$ROOT"/scripts/{g13_lib,asyncpipe_scene,${T}_test}.mjs "$W/"; R=$ROOT/out/win/${T}_result.txt
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node ${T}_test.mjs" 2>&1 | stdbuf -oL tr -d '\r' | tee "$R"
grep -q "^PASS" "$R"
