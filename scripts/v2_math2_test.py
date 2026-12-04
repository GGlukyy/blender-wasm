# Lov chyb (4. 12.): další mathutils (addony) vs desktop 5.3.0: BVHTree ray_cast/find_nearest/overlap/FromObject, KDTree find_n/range,
# geometry.intersect_* (line_line, line_plane, sphere_sphere_2d, point_line), tessellate_polygon, box_pack_2d, normal, Matrix/Quaternion ops.
import bpy, sys, math
from mathutils import Vector, Matrix, Quaternion, Euler, geometry, kdtree, noise
from mathutils.bvhtree import BVHTree
def out(*a): print(*a); sys.stdout.flush()
def r(x, n=4):
    if isinstance(x, (int, float)): return round(x, n) + 0.0
    if x is None: return None
    return tuple(r(y, n) for y in x)
def go():
    res = {}
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.mesh.primitive_monkey_add(); o = bpy.context.object
    dg = bpy.context.evaluated_depsgraph_get(); bvh = BVHTree.FromObject(o, dg)
    hit = bvh.ray_cast(Vector((0.1, -3, 0.2)), Vector((0, 1, 0))); res['ray'] = (r(hit[0]), hit[2], r(hit[3]))
    nn = bvh.find_nearest(Vector((0.5, 0.5, 0.5))); res['nearest'] = (r(nn[0]), nn[2], r(nn[3]))
    bpy.ops.mesh.primitive_cube_add(size=0.6, location=(0.3, 0, 0)); c = bpy.context.object; dg = bpy.context.evaluated_depsgraph_get()
    res['overlap'] = len(bvh.overlap(BVHTree.FromObject(c, dg)))
    kd = kdtree.KDTree(len(o.data.vertices))
    for v in o.data.vertices: kd.insert(v.co, v.index)
    kd.balance(); res['kd_n'] = [i for _, i, _ in kd.find_n((0.2, 0.1, 0.3), 5)]; res['kd_range'] = len(kd.find_range((0, 0, 0), 0.5))
    res['line_line'] = r(geometry.intersect_line_line(Vector((0, 0, 0)), Vector((1, 1, 0)), Vector((0, 1, 0.1)), Vector((1, 0, 0.1))))
    res['line_plane'] = r(geometry.intersect_line_plane(Vector((0, 0, 2)), Vector((1, 1, -1)), Vector((0, 0, 0)), Vector((0.1, 0, 1))))
    res['sph_sph2d'] = r(geometry.intersect_sphere_sphere_2d(Vector((0, 0)), 1.0, Vector((1.2, 0.3)), 0.8))
    res['pt_line'] = r(geometry.intersect_point_line(Vector((0.3, 1, 0)), Vector((0, 0, 0)), Vector((2, 0, 0))))
    res['tess'] = sorted(tuple(sorted(t)) for t in geometry.tessellate_polygon([[Vector((math.cos(a), math.sin(a) * (0.5 if i % 2 else 1), 0)) for i, a in enumerate([k * 0.6283 for k in range(10)])]]))
    res['box_pack'] = r(geometry.box_pack_2d([[0, 0, 0.3 + 0.1 * i, 0.2 + 0.05 * i] for i in range(6)])[:2])
    q = Quaternion((1, 0.2, 0.3, 0.1)).normalized(); m = Matrix.LocRotScale(Vector((1, 2, 3)), q, Vector((1, 2, 0.5)))
    res['matrix'] = (r(m.inverted().to_euler()), r(m.decompose()[2]), r(q.slerp(Quaternion(), 0.3)), r(m.determinant()))
    res['noise'] = r([noise.hetero_terrain(Vector((0.3 * i, 0.1, 0.7)), 1.0, 2.0, 4, 0.5) for i in range(5)])
    for k in sorted(res): out('OPS v2math2', k, res[k])
    out('OPS_DONE')
if bpy.app.background: go()
else: bpy.app.timers.register(lambda: (go(), None)[1], first_interval=2.0)
