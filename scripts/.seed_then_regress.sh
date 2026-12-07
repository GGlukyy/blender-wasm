#!/bin/bash
cd /home/lukil/blender-wasm
echo "== seed pc"; bash scripts/wgsl_seed_win.sh seed 2>&1 | tail -3
echo "== seed ipad"; Q='cycles=0&webkit_sim=1&ipad=1' bash scripts/wgsl_seed_win.sh seed 2>&1 | tail -3
echo "== verify pc"; bash scripts/wgsl_seed_win.sh verify 2>&1 | tail -3
echo "== verify ipad"; Q='cycles=0&webkit_sim=1&ipad=1' bash scripts/wgsl_seed_win.sh verify 2>&1 | tail -3
echo "== regress"; bash scripts/regress_all.sh > out/regress_all_final.out 2>&1
echo "== ALL_DONE"
