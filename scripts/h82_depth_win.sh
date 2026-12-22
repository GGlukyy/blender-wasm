#!/bin/bash
# H82 (22. 12.): WebKit does not keep the pre-pass and G-buffer depth bit-identical → DEPTH_EQUAL loses random samples (iPad dark dots).
# Proof on PC: BLENDER_WEB_DEPTH_JITTER adds that rounding noise to the G-buffer vertices. noise + EQUAL (old) must show dots, noise + bias
# (?depthbias=1, default on WebKit/iPad) none; without noise the bias must not change the picture.
cd "$(dirname "$0")/.." || exit 1
OBJ="exec('''
import bpy
bpy.ops.mesh.primitive_monkey_add(size=2.6, location=(0,0,0)); o=bpy.context.active_object; bpy.data.objects['Cube'].hide_set(True)
o.modifiers.new('s','SUBSURF').levels=2
m=bpy.data.materials.new('m'); m.use_nodes=True; o.data.materials.append(m)
''')"
LEAN="cycles=0&webkit_sim=1&ipad=1"
run() { H82SHADE=MATERIAL H82SETTLE=${H82SETTLE:-12} H82PY="$OBJ" H82TAG=$1 Q="$LEAN&$2" bash scripts/h82_sky_win.sh | grep -a "tag=\|FAIL\|PAGEERR\|BIAS"; }
run d_old "depthbias=0"; run d_new "depthbias=1"
run d_jit_old "depthbias=1&env=BLENDER_WEB_DEPTH_JITTER=1"; run d_jit_new "depthbias=1&env=BLENDER_WEB_DEPTH_JITTER=2"
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}; W=/mnt/c/Users/$U/p2win
cp scripts/imgdiff.mjs "$W/"
n40() { (cd "$W" && cmd.exe /c "set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node imgdiff.mjs out/h82_d_old.png out/h82_$1.png 350 200 800 650" 2>&1 | tr -d '\r' | tee /dev/stderr | sed -n 's/^IMGDIFF.* n40=//p'); }
A=$(n40 d_new); B=$(n40 d_jit_old); C=$(n40 d_jit_new)
echo "H82D n40 vs old, no noise: bias=$A | noise+EQUAL=$B | noise+bias=$C"
if [ -n "$A" ] && [ -n "$B" ] && [ -n "$C" ] && [ "$A" -le 20 ] && [ "$B" -gt 200 ] && [ "$C" -le 20 ]; then echo "PASS h82_depth"; else echo "FAIL h82_depth"; exit 1; fi
