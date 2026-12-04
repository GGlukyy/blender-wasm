# Upstream candidate: UV Edge Ring Select never terminates on a closed quad ring when the ring's UV edges
# don't share selection (sticky DISABLED). Run: blender -b --factory-startup --python uv_edge_ring_hang.py  (use a timeout!)
import bpy, bmesh, sys
def out(*a): print(*a); sys.stdout.flush()
ts = bpy.context.scene.tool_settings
ts.use_uv_select_sync = False
ts.uv_select_mode = 'EDGE'
ts.uv_sticky_select_mode = sys.argv[-1] if sys.argv[-1] in ('DISABLED', 'SHARED_LOCATION', 'SHARED_VERTEX') else 'DISABLED'
o = bpy.context.object  # default cube
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.reset()  # every face = its own full 0..1 UV square
bm = bmesh.from_edit_mesh(o.data)
out('sticky', ts.uv_sticky_select_mode, 'faces', len(bm.faces))
# click the middle of the bottom UV edge (0.5, 0.0) -> nearest edge of some side face
for area in [None]:
    out('calling uv.select_edge_ring')
    r = bpy.ops.uv.select_edge_ring(location=(0.5, 0.0), extend=False)
    out('returned', r)
