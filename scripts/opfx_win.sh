#!/bin/bash
# Operator effect parity, web side + comparison (see opfx_test.py). opfx_win.sh run     = all tasks on the web → out/opfx_web.json
#   OPFX_ADDONS=<dir of .zip> + OPFX_DIR=<own dir> = the operators of these add-ons only (Stage 6.3, scripts/addons_run.sh)
#   opfx_win.sh detail  = full state of the tasks in /tmp/opfx/detail.json, web + desktop → out/opfx_{web,desk}_detail/
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); D=${OPFX_DIR:-/tmp/opfx}; export Q BASE G13_LOG OPFX_START OPFX_ADDONS WSLENV="Q:BASE:G13_LOG:OPFX_START:OPFX_ADDONS${WSLENV:+:$WSLENV}"
rm -rf "$W/opfx"; mkdir -p "$W/opfx" "$W/out"; cp "$D"/*.blend "$D"/tasks.json "$W/opfx/"; cp "$D/detail.json" "$W/opfx/" 2>/dev/null; [ -n "$OPFX_ADDONS" ] && { mkdir "$W/opfx/addons"; cp "$OPFX_ADDONS"/*.zip "$W/opfx/addons/"; }; cp "$ROOT"/scripts/{g13_lib.mjs,opfx_test.mjs,opfx_test.py} "$W/"
[ "$1" = detail ] && [ -z "$NODESK" ] && { rm -rf "$ROOT/out/opfx_desk_detail"; (cd /tmp && OPFX_OUT=$ROOT/out/opfx_desk_detail python3 "$ROOT/scripts/opfx_desk.py" detail "$D/desk_detail.json" | tail -1); }
cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node opfx_test.mjs $1" 2>&1 | stdbuf -oL tr -d "\r"
if [ "$1" = detail ]; then rm -rf "$ROOT/out/opfx_web_detail"; cp -r "$W/out/opfx_detail" "$ROOT/out/opfx_web_detail"; else cp "$W/out/opfx_web.json" "$ROOT/out/"; fi
