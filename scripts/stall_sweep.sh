#!/bin/bash
# First-time stall sweep (H78 tool): fresh profile, one common action right after start, max Blender-thread stall.
# Lukáš's iPad freezes come from first-time costs (shader translation, sync jobs); anything >= 1 s on PC is ~3x on iPad.
# Output: SWEEP <max_gap> <misses> <action>. Q default lean sim iPad.
ROOT=$(cd "$(dirname "$0")/.." && pwd); cd "$ROOT"
export Q="${Q:-cycles=0&webkit_sim=1&ipad=1}" H78SEP='|' H78GAP_S=6
[ $# -eq 0 ] && set -- \
  "py:bpy.ops.object.mode_set(mode='EDIT')" \
  "py:bpy.ops.object.modifier_add(type='SUBSURF')" \
  "py:bpy.ops.object.modifier_add(type='BEVEL')" \
  "py:bpy.ops.object.modifier_add(type='MIRROR')" \
  "py:bpy.ops.node.new_geometry_nodes_modifier()" \
  "py:bpy.ops.mesh.primitive_monkey_add()" \
  "py:bpy.ops.object.mode_set(mode='EDIT');;bpy.ops.mesh.select_all(action='SELECT');;bpy.ops.uv.smart_project()" \
  "py:bpy.ops.object.mode_set(mode='WEIGHT_PAINT')" \
  "py:bpy.ops.object.mode_set(mode='VERTEX_PAINT')" \
  "py:bpy.ops.wm.call_menu(name='VIEW3D_MT_add')" \
  "py:bpy.ops.wm.open_mainfile('INVOKE_DEFAULT')" \
  "py:bpy.ops.screen.userpref_show()" \
  "py:[a for a in bpy.context.window.screen.areas if a.type == 'PROPERTIES'][0].spaces[0].context = 'MATERIAL'" \
  "py:[a for a in bpy.context.window.screen.areas if a.type == 'PROPERTIES'][0].spaces[0].context = 'MODIFIER'" \
  "py:bpy.context.space_data.shading.type = 'RENDERED'" \
  "py:bpy.context.space_data.shading.type = 'WIREFRAME'" \
  "py:bpy.ops.object.light_add(type='AREA')" \
  "py:bpy.ops.object.text_add()" \
  "py:bpy.ops.object.grease_pencil_add(type='STROKE')" \
  "Animation" "Geometry Nodes" "Compositing" "Scripting" "Rendering"
for s in "$@"; do
  r=$(H78SEQ="$s" scripts/h78_ws_win.sh | grep "seq=")
  g=$(echo "$r" | grep -o "max_gap=[0-9.]*" | cut -d= -f2); m=$(echo "$r" | grep -o "misses=[0-9]*" | cut -d= -f2)
  echo "SWEEP ${g:-?} ${m:-?} $s"
done
