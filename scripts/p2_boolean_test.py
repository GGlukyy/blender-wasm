# P2: exact boolean (GMP) = desktop 5.3.1: topology + volume per case, 3 runs of each (thread timing must not change the result).
import bpy, bmesh, math, random, sys, time
def out(*a): print(*a); sys.stdout.flush()
# (verts, edges, faces, volume) from desktop 5.3.1: ~/ref/blender-linux/run.sh scripts/p2_boolean_test.py
WANT = {
    'sphere-sphere-UNION': (5791, 11545, 5756, 6.073),
    'sphere-cube-DIFFERENCE': (3614, 7210, 3600, 1.953),
    'sphere-cyl-INTERSECT': (1997, 3879, 1884, 2.218),
    'cube-monkey-UNION': (441, 828, 387, 5.09),
    'cube-sphere-DIFFERENCE': (1709, 3309, 1600, 1.099),
    'cube-cube-INTERSECT': (8, 12, 6, 1.317),
    'cyl-torus-UNION': (1308, 2479, 1171, 5.423),
    'cyl-monkey-DIFFERENCE': (430, 724, 295, 3.921),
    'cyl-sphere-INTERSECT': (1837, 3598, 1763, 1.771),
    'torus-cyl-UNION': (1258, 2354, 1096, 5.311),
    'torus-torus-DIFFERENCE': (1696, 3315, 1619, 1.082),
    'torus-monkey-INTERSECT': (0, 0, 0, 0.0),
    'monkey-cube-UNION': (472, 911, 439, 4.7),
    'monkey-cyl-DIFFERENCE': (602, 1106, 506, 1.075),
    'monkey-torus-INTERSECT': (703, 1242, 543, 0.31),
}
def prim(kind, loc, rot):
    o = bpy.ops.mesh
    if kind == 'monkey': o.primitive_monkey_add(location=loc, rotation=rot)
    elif kind == 'torus': o.primitive_torus_add(location=loc, rotation=rot, major_segments=64, minor_segments=24)
    elif kind == 'cube': o.primitive_cube_add(size=1.5, location=loc, rotation=rot)
    elif kind == 'cyl': o.primitive_cylinder_add(vertices=64, radius=.7, depth=3, location=loc, rotation=rot)
    else: o.primitive_uv_sphere_add(segments=96, ring_count=48, location=loc, rotation=rot)
    return bpy.context.view_layer.objects.active
def result(ob):
    bm = bmesh.new(); bm.from_object(ob, bpy.context.evaluated_depsgraph_get())
    r = (len(bm.verts), len(bm.edges), len(bm.faces), round(bm.calc_volume(), 3)); bm.free(); return r
def run():
    random.seed(7); bad = 0; n = 0; t0 = time.perf_counter()
    kinds = ['sphere', 'cube', 'cyl', 'torus', 'monkey']
    for a in kinds:
        for op in ('UNION', 'DIFFERENCE', 'INTERSECT'):
            b = kinds[(kinds.index(a) + n) % 5]; n += 1
            for x in list(bpy.data.objects): bpy.data.objects.remove(x)
            A = prim(a, (0, 0, 0), (0, 0, 0)); B = prim(b, [random.uniform(.2, .6) for _ in range(3)], [random.uniform(0, 1) for _ in range(3)])
            m = A.modifiers.new('b', 'BOOLEAN'); m.object = B; m.operation = op; m.solver = 'EXACT'
            rs = []
            for _ in range(3): A.data.update_tag(); bpy.context.evaluated_depsgraph_get().update(); rs.append(result(A))
            k = '%s-%s-%s' % (a, b, op); ok = len(set(rs)) == 1 and (not WANT or rs[0] == WANT.get(k)); bad += not ok
            out('OPS p2bool', k, 'PASS' if ok else 'FAIL', rs if len(set(rs)) > 1 else rs[0], '' if ok else 'want %s' % (WANT.get(k),))
    out('OPS p2_boolean', 'FAIL' if bad else 'PASS', '%d cases, %d bad, %.1f s' % (n, bad, time.perf_counter() - t0)); out('OPS_DONE')
if bpy.app.background: run()
else: bpy.app.timers.register(run, first_interval=3.0)
