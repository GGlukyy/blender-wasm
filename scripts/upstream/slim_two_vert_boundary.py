# H64 diag 2: Minimum Stretch zero UVs — which cylinder variant fails (cap fill type, seam, vertex count).
import bpy, sys, math
def out(*a): print(*a); sys.stdout.flush()
C = bpy.context
def run(tag, verts, fill, seam, method='MINIMUM_STRETCH'):
    if C.object and C.object.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, end_fill_type=fill); o = C.object
    if seam:
        for e in o.data.edges:
            a, b = o.data.vertices[e.vertices[0]].co, o.data.vertices[e.vertices[1]].co
            e.use_seam = abs(a.x - b.x) < 1e-4 and abs(a.y - b.y) < 1e-4 and a.x > 0.9
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.unwrap(method=method, margin=0.01); bpy.ops.object.mode_set(mode='OBJECT')
    uv = o.data.uv_layers.active.data
    out('OPS h64b', tag, round(sum(d.uv.x + 2 * d.uv.y for d in uv), 2), any(math.isnan(d.uv.x) for d in uv))
def go():
    run('ngon_seam', 12, 'NGON', True)
    run('ngon_noseam', 12, 'NGON', False)
    run('fan_seam', 12, 'TRIFAN', True)
    run('none_seam', 12, 'NOTHING', True)
    run('ngon8_seam', 8, 'NGON', True)
    run('ngon32_seam', 32, 'NGON', True)
    run('none_noseam', 12, 'NOTHING', False)
    out('OPS_DONE')
if bpy.app.background: go()
else: bpy.app.timers.register(lambda: (go(), None)[1], first_interval=2.0)
