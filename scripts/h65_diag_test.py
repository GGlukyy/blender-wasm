# H65 diag: Smart UV Project on 12-vert cylinder web vs desktop — split projection vs packing.
import bpy, sys
def out(*a): print(*a); sys.stdout.flush()
C = bpy.context
def fresh():
    if C.object and C.object.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12); o = C.object
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); return o
def sig(o):
    bpy.ops.object.mode_set(mode='OBJECT'); uv = o.data.uv_layers.active.data
    s = round(sum(d.uv.x + 2 * d.uv.y for d in uv), 2)
    # per-face bounds (faces = islands-ish for smart project of cylinder)
    fb = []
    for p in o.data.polygons:
        xs = [uv[i].uv.x for i in p.loop_indices]; ys = [uv[i].uv.y for i in p.loop_indices]
        fb.append('%d:%.3f,%.3f,%.3f,%.3f' % (p.index, min(xs), min(ys), max(xs), max(ys)))
    return s, fb
def run(tag, fn):
    o = fresh()
    try: fn()
    except Exception as e: out('OPS h65', tag, 'ERR', e); return
    s, fb = sig(o); out('OPS h65', tag, s); out('OPS h65f', tag, ' '.join(fb))
def go():
    run('smart', lambda: bpy.ops.uv.smart_project(angle_limit=0.6))
    run('smart_m0', lambda: bpy.ops.uv.smart_project(angle_limit=0.6, island_margin=0.0))
    run('smart_norot', lambda: bpy.ops.uv.smart_project(angle_limit=0.6, rotate_method='AXIS_ALIGNED'))
    run('smart_noscale', lambda: bpy.ops.uv.smart_project(angle_limit=0.6, scale_to_bounds=True))
    run('smart_66', lambda: bpy.ops.uv.smart_project())
    def pk(**kw):
        def f(): bpy.ops.uv.unwrap(method='ANGLE_BASED', margin=0.0); bpy.ops.uv.pack_islands(**kw)
        return f
    run('pack_def', pk())
    run('pack_bbox', pk(shape_method='AABB'))
    run('pack_convex', pk(shape_method='CONVEX'))
    run('pack_norot', pk(rotate=False))
    run('pack_concave', pk(shape_method='CONCAVE'))
    out('OPS_DONE')
if bpy.app.background: go()
else: bpy.app.timers.register(lambda: (go(), None)[1], first_interval=2.0)
