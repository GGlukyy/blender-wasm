#!/bin/bash
# Random scenes (generators of gpufuzz_test.py), one picture each, web against desktop 5.3.1: fuzzcmp_win.sh <seed> <scenes> [changes per scene]. VC_LIM (default 3), VC_ONLY="s012" = these scenes only. Q as in viewcmp_win.sh.
# TAIL=fuzzf12_tail.py = the same scenes rendered with F12, random film / camera / compositor nodes (names fz<seed>f12).
# Log out/win/viewcmp/fz<seed>.log ("OPS at <scene> <what was set>"), pictures beside it. The same text on both sides = the same scene.
S=$(cd "$(dirname "$0")" && pwd); R=$S/../out/win/viewcmp; N=fz${1:-1}${TAIL:+f12}; T=$S/${N}_test.py; trap 'rm -f "$T"' EXIT
{ echo "#VCLIB"; echo "FUZZ = '${1:-1} ${2:-40} ${3:-6}'"; sed "/^bpy.context.preferences.view.show_splash/,\$d; s/; D = bpy.data$//; s/\bD\./bpy.data./g" "$S/gpufuzz_test.py"; if [ -n "$TAIL" ]; then sed "/^_view = view/,\$d" "$S/fuzzcmp_tail.py"; cat "$S/$TAIL"; else cat "$S/fuzzcmp_tail.py"; fi; } > "$T.new"
cmp -s "$T.new" "$R/$N.py" || cp "$T.new" "$R/$N.py"; rm "$T.new"; cp -p "$R/$N.py" "$T"
OPS_LINE=2000 VC_MAXS=${VC_MAXS:-2400} bash "$S/viewcmp_win.sh" "$N"; rc=$?
at() { grep -ao "OPS at .*" "$1" | sed "s/ *$//" | sort -u; }; [ -e "$R/${N}_desk/desk.log" ] && diff <(at "$R/$N.log") <(at "$R/${N}_desk/desk.log") | grep "^[<>]" | cut -c1-230 | head -20
exit $rc
