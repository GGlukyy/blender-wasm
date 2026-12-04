import bpy, sys, math
def out(*a): print(*a); sys.stdout.flush()
def go():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for name, fn in (('grid', lambda: bpy.ops.mesh.primitive_grid_add(x_subdivisions=4, y_subdivisions=4)), ('cube', lambda: bpy.ops.mesh.primitive_cube_add())):
        fn(); o = bpy.context.object; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        for m in ('MINIMUM_STRETCH', 'ANGLE_BASED'):
            bpy.ops.uv.unwrap(method=m, margin=0.0); bpy.ops.object.mode_set(mode='OBJECT')
            uv = o.data.uv_layers.active.data
            out('OPS h64', name, m, round(sum(d.uv.x for d in uv), 3), any(math.isnan(d.uv.x) for d in uv), round(max(d.uv.x for d in uv), 3))
            bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.object.mode_set(mode='OBJECT'); bpy.data.objects.remove(o)
    out('OPS_DONE')
if bpy.app.background: go()
else: bpy.app.timers.register(lambda: (go(), None)[1], first_interval=2.0)
