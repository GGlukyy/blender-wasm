#!/bin/bash
# pick.sh <log> test... : run listed scripts/<t>_win.sh like regress_all (uses Q from env)
cd /home/lukil/blender-wasm; L=$1; shift; : > $L
for t in "$@"; do echo "=== $t" >> $L; timeout 900 bash scripts/${t}_win.sh 2>&1 | tail -${TAILN:-4} >> $L; done
echo "=== PICK_DONE" >> $L
