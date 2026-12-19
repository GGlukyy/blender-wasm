# G2: CPU benchmark inside web Blender (link-flag comparison): boolean exact, voxel remesh, subsurf apply, python loop.
# Each op 3×, prints "OPS g2b <op> best_ms median_ms". Same script runs on desktop (DESK=1) for scale.
import bpy, time, sys, os, statistics
def out(*a): print(*a); sys.stdout.flush()
def clear():
    for c in (bpy.data.objects, bpy.data.meshes): [c.remove(x) for x in list(c)]
def ctx(ob):
    return bpy.context.temp_override(active_object=ob, object=ob, selected_objects=[ob], selected_editable_objects=[ob])
def boolean():
    clear(); bpy.ops.mesh.primitive_uv_sphere_add(segments=192, ring_count=96); a = bpy.context.view_layer.objects.active
    bpy.ops.mesh.primitive_uv_sphere_add(segments=192, ring_count=96, location=(0.6, 0.2, 0.1)); b = bpy.context.view_layer.objects.active
    m = a.modifiers.new('b', 'BOOLEAN'); m.object = b; m.solver = 'EXACT'
    t = time.perf_counter(); bpy.context.evaluated_depsgraph_get().update(); a.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); return t
def remesh():
    clear(); bpy.ops.mesh.primitive_monkey_add(); o = bpy.context.view_layer.objects.active
    o.data.remesh_voxel_size = 0.008
    t = time.perf_counter()
    with ctx(o): bpy.ops.object.voxel_remesh()
    return t
def subsurf():
    clear(); bpy.ops.mesh.primitive_monkey_add(); o = bpy.context.view_layer.objects.active
    o.modifiers.new('s', 'SUBSURF').levels = 5
    t = time.perf_counter()
    with ctx(o): bpy.ops.object.modifier_apply(modifier='s')
    return t
def pyloop():
    t = time.perf_counter(); s = 0
    for i in range(2_000_000): s += i * i % 7
    return t
def run():
    for name, f in (('boolean', boolean), ('remesh', remesh), ('subsurf', subsurf), ('pyloop', pyloop)):
        ms = []
        for _ in range(3):
            try: t = f(); ms.append((time.perf_counter() - t) * 1000)
            except Exception as e: out('OPS g2b', name, 'ERR', str(e)[:100]); break
        if ms: out('OPS g2b', name, '%.0f' % min(ms), '%.0f' % statistics.median(ms))
    out('OPS_DONE')
if os.environ.get('DESK') == '1': run()
else: bpy.app.timers.register(lambda: run(), first_interval=2.0)
