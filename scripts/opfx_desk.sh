#!/bin/bash
# desktop side of opfx_test.py: opfx_desk.sh build|tasks|run|detail  (env OPFX_DIR, OPFX_KINDS, OPFX_START, OPFX_OUT)
B=$HOME/ref/blender-linux; export OPFX=$1 LD_LIBRARY_PATH=$B/extra/usr/lib/x86_64-linux-gnu
exec "$B/blender-5.3.1-linux-x64/blender" -b --factory-startup --python "$(dirname "$0")/opfx_test.py" 2>&1
