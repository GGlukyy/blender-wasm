# H65 ties: Smart UV Project on cylinders with/without equal-area faces. Prediction: if root cause = qsort tie order
# (smart_project_exec sorts faces by area with libc qsort, unstable: MSVC vs musl), jittered meshes (no ties) = desktop.
import bpy, sys
def out(*a): print(*a); sys.stdout.flush()
C = bpy.context
def run(tag, verts, jitter, angle=0.6):
    if C.object and C.object.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts); o = C.object
    if jitter:
        for i, v in enumerate(o.data.vertices):
            v.co.z += jitter * ((i * 7919) % 13 - 6) / 6.0
            v.co.x += jitter * ((i * 104729) % 11 - 5) / 5.0
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=angle); bpy.ops.object.mode_set(mode='OBJECT')
    uv = o.data.uv_layers.active.data
    out('OPS h65t', tag, round(sum(d.uv.x + 2 * d.uv.y for d in uv), 2))
def go():
    for n in (8, 12, 16):
        run('c%d_exact' % n, n, 0.0)
        run('c%d_jit' % n, n, 0.01)
        run('c%d_jit2' % n, n, 0.03)
    run('c12_jit_a1', 12, 0.01, 1.15)
    out('OPS_DONE')
if bpy.app.background: go()
else: bpy.app.timers.register(lambda: (go(), None)[1], first_interval=2.0)
