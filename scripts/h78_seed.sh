#!/bin/bash
# H78: WGSL seed top-up for "fresh start → switch straight to workspace X" (the long seed walk visits workspaces only in
# order, after other modes, so some first-time variants were never seen). Runs h78_ws_win.sh with H78EXPORT=1 per
# sequence and merges new WGSL into demo/public/wgsl-cache.json + web/wgsl-cache.json. Q default = lean sim iPad.
# Stall numbers printed here are NOT meaningful (WGSL export mode is slow); measure with plain h78_ws_win.sh.
# Usage: scripts/h78_seed.sh [seq ...]   (seq = comma list of workspaces, MP = Material Preview in the current 3D View)
ROOT=$(cd "$(dirname "$0")/.." && pwd); cd "$ROOT"
export Q="${Q:-cycles=0&webkit_sim=1&ipad=1}"
[ $# -eq 0 ] && set -- "Modeling" "Sculpting" "UV Editing" "Texture Paint" "Shading" "Animation" "Rendering" "Compositing" \
  "Geometry Nodes" "Scripting" "Texture Paint,Shading" "MP" "Sculpting,Shading" "UV Editing,Shading"
for s in "$@"; do
  rm -f out/win/h78_export.json
  H78EXPORT=1 H78SEQ="$s" H78GAP_S=6 scripts/h78_ws_win.sh | grep -E "seq="
  [ -s out/win/h78_export.json ] || continue
  python3 -I - out/win/h78_export.json demo/public/wgsl-cache.json <<'PY'
import json, shutil, sys
new = json.load(open(sys.argv[1])); dst = sys.argv[2]
m = dict(json.load(open(dst))); n0 = len(m); m.update(dict(new))
json.dump(list(m.items()), open(dst, "w")); shutil.copy(dst, "web/wgsl-cache.json")
print("  seed +%d (exported %d), total %d" % (len(m) - n0, len(new), len(m)))
PY
done
