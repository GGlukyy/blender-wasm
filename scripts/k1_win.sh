#!/bin/bash
# K1: web inventory + Geometry Nodes smoke vs desktop 5.3.0 baselines (scripts/k1/). PASS/FAIL line. Q="cycles=0" = lean.
ROOT=$(cd "$(dirname "$0")/.." && pwd); cd "$ROOT"
N=${K1N:-r$$}
bash scripts/k1_web_win.sh inv_$N k1_inv.py; bash scripts/k1_web_win.sh gn_$N k1_gn.py
[ -f out/k1_inv_$N.json ] && [ -f out/k1_gn_$N.json ] || { echo "FAIL k1: web run produced no JSON"; exit 1; }
python3 scripts/k1_check.py out/k1_inv_$N.json out/k1_gn_$N.json
rm -f out/k1_inv_$N.json out/k1_gn_$N.json
