# Control for editmesh_undo_count.py: same 12 all-vertex moves in OBJECT mode (memfile undo). Limit honoured -> few undos.
import bpy, sys
def out(*a): print(*a); sys.stdout.flush()
limit = int(sys.argv[-1]) if sys.argv[-1].isdigit() else 1
p = bpy.context.preferences.edit; p.undo_memory_limit = limit; p.undo_steps = 256
bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128)
me = bpy.context.object.data
bpy.ops.ed.undo_push(message='start')
def x0(): return bpy.context.object.data.vertices[0].co.x
for i in range(12):
    for v in me.vertices: v.co.x += 0.1
    me.update(); bpy.ops.ed.undo_push(message='move %d' % i)
n = 0; prev = x0()
for _ in range(30):
    try:
        if bpy.ops.ed.undo() != {'FINISHED'}: break
    except RuntimeError: break
    x = x0()
    if abs(x - prev) < 1e-6: break
    n += 1; prev = x
out('OBJ_UNDO_COUNT limit=%d undos=%d x_back=%.2f' % (limit, n, prev))
