#!/bin/bash
# Stage 6.3: popular add-ons (dir of .zip from extensions.blender.org, not in git) on the web = on desktop? Installed from disk, reload, then every
# operator they bring runs with its defaults and with each option changed in Object / Edit Mode / UV editor; what it did to the file must be the same.
# addons_run.sh <dir of .zip> [tasks|desk|web|cmp|detail …]
ROOT=$(cd "$(dirname "$0")/.." && pwd); Z=$(realpath "${1:?dir}"); shift; export OPFX_DIR=/tmp/opfx_add OPFX_ADDONS=$Z OPFX_KINDS=object,mesh_v,mesh_e,mesh_f,uv
export BLENDER_USER_RESOURCES=/tmp/opfx_add/user; mkdir -p $OPFX_DIR/user; cd /tmp; S=$ROOT/scripts
for step in ${@:-tasks desk web cmp detail}; do case $step in
  tasks) rm -rf $OPFX_DIR/user; mkdir -p $OPFX_DIR/user; "$S/opfx_desk.sh" build > $OPFX_DIR/build.log; "$S/opfx_desk.sh" tasks | tee $OPFX_DIR/tasks.log | grep "OPFX_ADDON\|OPFX_POLL";;
  desk) python3 "$S/opfx_desk.py" run $OPFX_DIR/desk.json;;
  web) "$S/opfx_win.sh" run | tee $OPFX_DIR/web.log;;
  cmp) python3 "$S/opfx_cmp.py" $OPFX_DIR/desk.json "$ROOT/out/opfx_web.json" $OPFX_DIR/detail.json;;
  detail) (cd "$ROOT"; "$S/opfx_win.sh" detail | tail -2; python3 "$S/opfx_diff.py");; esac; done
