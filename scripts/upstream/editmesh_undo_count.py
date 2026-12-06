# Upstream candidate #1 (step 2): Undo Memory Limit in Edit Mode. 12 steps, each moves ALL verts (+0.1 x) of a 256x128 sphere
# (~33k verts -> ~0.4 MB positions per step, not dedup-able). Then undo until vertex 0 stops moving; count steps.
# Limit honoured at 1 MB -> only ~2 steps undoable; ignored -> 12. Run: blender -b --factory-startup --python x.py -- <limit_mb>
import bpy, sys, bmesh
def out(*a): print(*a); sys.stdout.flush()
limit = int(sys.argv[-1]) if sys.argv[-1].isdigit() else 1
p = bpy.context.preferences.edit; p.undo_memory_limit = limit; p.undo_steps = 256
bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.ed.undo_push(message='start')
me = bpy.context.object.data
def x0():
    bm = bmesh.from_edit_mesh(me); bm.verts.ensure_lookup_table(); return bm.verts[0].co.x
x_start = x0()
for i in range(12):
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.transform.translate(value=(0.1, 0, 0))
    bpy.ops.ed.undo_push(message='move %d' % i)
x_end = x0(); n = 0; prev = x_end
for _ in range(30):
    try:
        if bpy.ops.ed.undo() != {'FINISHED'}: break
    except RuntimeError: break
    x = x0()
    if abs(x - prev) < 1e-6: break
    n += 1; prev = x
out('UNDO_COUNT limit=%d moved=%.2f undos=%d x_back=%.2f (start %.2f)' % (limit, x_end - x_start, n, prev, x_start))
