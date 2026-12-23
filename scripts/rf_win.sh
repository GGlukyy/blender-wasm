#!/bin/bash
# Stage 6.1 real files: rf_win.sh <name> <file.blend>. Desktop 5.3.1 reference (cached in out/rf/<name>/desk: dump + screenshots, RF_DESK=1 = again),
# then the web (Q / SIM_Q like g13_win.sh), then compare: dump on the web = desktop, file saved on the web read by desktop = original.
# Output out/rf/<name>/{desk,pc,sim}, table docs/REALFILES.md. Files: only from download.blender.org/demo, in out/demo_files (not in git).
set -u
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); S=$ROOT/scripts; N=${1:?name}; F=$(realpath "${2:?file}"); B=$HOME/ref/blender-linux
M=pc; case "${Q:-}${SIM_Q:-}" in *webkit_sim*) M=sim;; esac; O=$ROOT/out/rf/$N; mkdir -p "$O/desk" "$W/rf"
RUN=$N-$M-$(date +%d%H%M%S) # a new folder per run: nothing has to be deleted
desk() { RF_OUT=$1 LD_LIBRARY_PATH=$B/extra/usr/lib/x86_64-linux-gnu NODE_OPTIONS= timeout 900 "$B/blender-5.3.1-linux-x64/blender" -b --factory-startup "$2" --python "$S/rf_dump.py" > "${1%.txt}.log" 2>&1; }
if [ -n "${RF_DESK:-}" ] || ! grep -qs RF_DUMPED "$O/desk/desk_saved.log"; then desk "$O/desk/desk.txt" "$F"; grep -q RF_DUMPED "$O/desk/desk.log" || { echo "FAIL rf $N: desktop dump"; tail -5 "$O/desk/desk.log"; }
  LD_LIBRARY_PATH=$B/extra/usr/lib/x86_64-linux-gnu NODE_OPTIONS= "$B/blender-5.3.1-linux-x64/blender" -b --factory-startup "$F" --python-expr "import bpy; bpy.ops.wm.save_as_mainfile(filepath='$O/desk/saved.blend', copy=True, compress=True)" > /dev/null 2>&1
  desk "$O/desk/desk_saved.txt" "$O/desk/saved.blend"; fi # what desktop's own save keeps (unused data is dropped)
if [ -n "${RF_DESK:-}" ] || [ ! -s "$O/desk/rendered.png" ]; then
  cp "$F" "$W/rf/$N.blend"; cp "$S/rf_view.py" "$W/"; mkdir -p "$W/rf/$RUN-d"
  (cd "$W"; export RF_BLEND="C:\\Users\\$U\\p2win\\rf\\$N.blend" RF_SHOTS="C:\\Users\\$U\\p2win\\rf\\$RUN-d" WSLENV=RF_BLEND:RF_SHOTS DESK_SEC=600 DESK_STALL=200; NODE_OPTIONS= "$S/desk_gui.sh" --factory-startup --window-geometry 0 0 1400 850 --python rf_view.py) > "$O/desk/gui.log" 2>&1
  cp "$W/rf/$RUN-d"/*.png "$O/desk/"; rm -f "$W/rf/$N.blend"; grep -a "^RFD" "$O/desk/gui.log" | grep -av "alive\|shot"
fi
[ -n "${RF_DESKONLY:-}" ] && exit 0
for p in $(pgrep -x node); do tr '\0' ' ' < /proc/$p/cmdline | grep -q 'listen(4182)' && kill $p; done; NODE_OPTIONS= node -e 'const fs=require("fs");require("http").createServer((q,r)=>{r.writeHead(200,{"Access-Control-Allow-Origin":"*","Cross-Origin-Resource-Policy":"cross-origin"});fs.createReadStream(process.argv[1]).pipe(r);}).listen(4182)' "$F" & SRV=$!
export RF_NAME=$N RF_OUTDIR="rf\\$RUN" WSLENV="Q:BASE:G13_LOG:RF_NAME:RF_OUTDIR:RF_STOP${WSLENV:+:$WSLENV}"; cp "$S"/{g13_lib,rf_test,hang_stack}.mjs "$S/rf_view.py" "$S/rf_dump.py" "$W/"
D=$O/$M; [ -d "$D" ] && mv "$D" "$O/old-$RUN"; mkdir -p "$D"; R=$D/result.txt
(cd "$W" && timeout 1500 cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& node rf_test.mjs" 2>&1 | stdbuf -oL tr -d '\r' > "$R"); kill $SRV
cp "$W/rf/$RUN"/* "$D/"; grep -v "^RF console\|^STACK\|^   " "$R"; FAIL=0; grep -q "^PASS" "$R" || FAIL=1
norm() { sed -E "s#$(dirname "$F")|/uploads|$D|$O/desk#DIR#g; s#$(basename "$F")|$N\.blend|saved\.blend#FILE#g; s#(//)?(\.\./)*(\.\.)?(demo_files/[^/]*|DIR)/#P/#g; s#//(\.\./)+#//^/#g; s#FILEcache#blendcache#g" "$1"; }
UI='sort_index|particle_edit\.object|cycles\.(preview_)?denoiser|bake_id|is_icon_visible|color_srgb|\.dimensions$|parent\.(height|width)$|selected_studio_light\.path'; UI2=""; case "${Q:-}${SIM_Q:-}" in *cycles=0*) UI2="|cycles|ffmpeg";; esac; [ $M = sim ] && UI2='|render\.(threads|preview_pixel)|eevee\.(use_shadows|taa_samples|use_raytracing|use_volumetric_shadows|shadow_pool)|cycles|ffmpeg'
cmpd() { python3 "$S/rf_cmp.py" <(norm "$O/desk/$4") <(norm "$1") "$UI$3" > "$1.cmp" && echo "ok   $2 = desktop: $(head -1 "$1.cmp")" || { echo "BAD  $2 differs"; cut -c1-300 "$1.cmp" | head -${DIFFN:-40}; FAIL=1; }; }
[ -s "$D/web.txt" ] && cmpd "$D/web.txt" "read on the web" "$UI2" desk.txt || FAIL=1
[ -s "$D/saved.blend" ] && { desk "$D/saved.txt" "$D/saved.blend"; cmpd "$D/saved.txt" "saved on the web, read on desktop" "" desk_saved.txt; }
[ $FAIL = 0 ] && echo "PASS rf $N $M" || echo "FAIL rf $N $M"
