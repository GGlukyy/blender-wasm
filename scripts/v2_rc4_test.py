# Lov chyb (8. 12.): scene queries (ray_cast, closest_point_on_mesh, world_to_camera_view, evaluated bbox, mesh analysis: volume/area, normals calc, edge/loop tris, bvh from object, bmesh calc_volume/tris, mesh.calc_loop_triangles, vertex normals) (noise, kdtree, bvhtree, geometry, Matrix/Quaternion/Euler/Color, interpolate) = desktop 5.3.0.
import bpy, sys, math
def out(*a): print(*a); sys.stdout.flush()
def r3(v): return tuple(round(x, 3) + 0.0 for x in v)
def wipe():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for d in list(bpy.data.meshes): bpy.data.meshes.remove(d)
sc = bpy.context.scene
def stat(o, uv=False, nor=False):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh()
    vs = [v.co for v in me.vertices]; n = len(vs)
    r = [n, len(me.polygons)]
    if n:
        r += [r3(tuple(sum(v[i] for v in vs) / n for i in range(3))), r3(tuple(max(v[i] for v in vs) for i in range(3)))]
    if uv and me.uv_layers.active:
        u = [l.uv for l in me.uv_layers.active.data]; r.append(r3((sum(x[0] for x in u) / len(u), sum(x[1] for x in u) / len(u))))
    if nor:
        cn = me.corner_normals; r.append(r3(tuple(sum(c.vector[i] for c in cn) / len(cn) for i in range(3))))
    e.to_mesh_clear(); return r
def grid(n=10, **k):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=n, y_subdivisions=n, size=2, **k); return bpy.context.object
def case(name, fn):
    try: wipe(); sc.frame_set(1); out('OPS v2r4', name, fn())
    except Exception as e: out('OPS v2r4', name, 'ERR', type(e).__name__, str(e)[:60])

import bmesh
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
def setup():
    wipe(); bpy.ops.mesh.primitive_monkey_add(location=(0.2, 0.1, 0)); o = bpy.context.object; o.rotation_euler = (0.3, 0.2, 0.7); o.scale = (1.2, 0.9, 1.1); bpy.ops.object.modifier_add(type='SUBSURF'); bpy.context.view_layer.update(); return o
def q_ray():
    o = setup(); dg = bpy.context.evaluated_depsgraph_get(); r = []
    for d in ((0, 0, -1), (0.1, 0.05, -1), (0.3, -0.2, -1), (1, 1, -1)):
        h = sc.ray_cast(dg, (0, 0, 5), d); r.append([h[0], r3(tuple(h[1])) if h[0] else None, r3(tuple(h[2])) if h[0] else None, h[3] if h[0] else None])
    return r
def q_closest():
    o = setup(); r = []
    for p in ((0, 0, 3), (2, 0.5, 0), (0.2, 0.1, 0.1)):
        h = o.closest_point_on_mesh(o.matrix_world.inverted() @ Vector(p)); r.append([h[0], r3(tuple(h[1])), r3(tuple(h[2]))])
    return r
def q_w2c():
    o = setup(); bpy.ops.object.camera_add(location=(4, -5, 3), rotation=(1.1, 0, 0.8)); cam = bpy.context.object; sc.camera = cam; bpy.context.view_layer.update()
    return [r3(tuple(world_to_camera_view(sc, cam, Vector(p)))) for p in ((0, 0, 0), (1, 1, 1), (-2, 3, 0.5))]
def q_dim():
    r = []
    wipe(); bpy.ops.mesh.primitive_monkey_add(); o = bpy.context.object; r.append(['nomod', r3(tuple(o.dimensions))])
    bpy.ops.object.modifier_add(type='SUBSURF'); r.append(['sub_noupdate', r3(tuple(o.dimensions))])
    bpy.context.view_layer.update(); r.append(['sub_update', r3(tuple(o.dimensions))])
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); r.append(['sub_eval', r3(tuple(o.dimensions)), r3(tuple(e.dimensions)), r3(tuple(e.bound_box[6]))])
    me = e.to_mesh(); r.append(['evmesh', len(me.vertices), r3((max(v.co.x for v in me.vertices), max(v.co.y for v in me.vertices), max(v.co.z for v in me.vertices)))]); e.to_mesh_clear()
    o.modifiers[0].levels = 2; bpy.context.view_layer.update(); r.append(['lvl2', r3(tuple(o.dimensions))])
    o.modifiers[0].show_viewport = False; bpy.context.view_layer.update(); r.append(['off', r3(tuple(o.dimensions))])
    return r
def q_closest():
    o = setup(); r = []
    for p in ((0, 0, 3), (2, 0.5, 0), (0.2, 0.1, 0.1)):
        h = o.closest_point_on_mesh(o.matrix_world.inverted() @ Vector(p)); r.append([h[0], r3(tuple(h[1])), r3(tuple(h[2]))])
    return r
def q_w2c():
    o = setup(); bpy.ops.object.camera_add(location=(4, -5, 3), rotation=(1.1, 0, 0.8)); cam = bpy.context.object; sc.camera = cam; bpy.context.view_layer.update()
    return [r3(tuple(world_to_camera_view(sc, cam, Vector(p)))) for p in ((0, 0, 0), (1, 1, 1), (-2, 3, 0.5))]
def q_bbox():
    o = setup(); dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); return [r3(tuple(v)) for v in (e.bound_box[0], e.bound_box[6])] + [r3(tuple(o.dimensions))]
def q_bm():
    o = setup(); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm, faces=bm.faces[:]); r = [round(bm.calc_volume(), 4), len(bm.calc_loop_triangles()), round(sum(f.calc_area() for f in bm.faces), 3), round(sum(f.calc_perimeter() for f in bm.faces), 3)]; bm.free(); return r
def q_looptri():
    o = setup(); me = o.data; me.calc_loop_triangles(); return [len(me.loop_triangles), round(sum(t.area for t in me.loop_triangles), 3), r3(tuple(sum((t.normal for t in me.loop_triangles), Vector()) / len(me.loop_triangles)))]
def q_normals():
    o = setup(); me = o.data; vn = me.vertex_normals; fn = me.polygon_normals
    return [r3(tuple(sum((Vector(n.vector) for n in vn), Vector()) / len(vn))), r3(tuple(sum((Vector(n.vector) for n in fn), Vector()) / len(fn))), round(sum(p.area for p in me.polygons), 3), round(sum(e.length if hasattr(e, 'length') else 0 for e in me.edges), 3)]
def q_measure():
    o = setup(); dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh(); bm = bmesh.new(); bm.from_mesh(me); r = [len(bm.verts), round(bm.calc_volume(), 3), round(sum(f.calc_area() for f in bm.faces), 3)]; bm.free(); e.to_mesh_clear(); return r
def q_bvhobj():
    from mathutils.bvhtree import BVHTree
    o = setup(); dg = bpy.context.evaluated_depsgraph_get(); t = BVHTree.FromObject(o, dg); h = t.ray_cast(Vector((0, 0, 5)), Vector((0.1, 0.05, -1))); n = t.find_nearest(Vector((2, 0.5, 0))); return [r3(tuple(h[0])) if h[0] else None, r3(tuple(n[0])), round(n[3], 3)]
def q_mat_world():
    o = setup(); p = bpy.data.objects.new('p', None); sc.collection.objects.link(p); p.location = (1, 2, 3); p.rotation_euler = (0.4, 0.1, -0.2); o.parent = p; bpy.context.view_layer.update(); return [[round(x, 3) + 0.0 for r in o.matrix_world for x in r], [round(x, 3) + 0.0 for r in o.matrix_parent_inverse for x in r]]
def q_snap():
    o = setup(); bpy.context.view_layer.update(); return [r3(tuple(o.matrix_world @ v.co)) for v in o.data.vertices[:3]] + [r3(tuple(o.matrix_world.to_euler('XYZ')))]
CASES = [(k, v) for k, v in list(globals().items()) if callable(v) and k in ('q_dim',)]
for n, fn in CASES: case(n, fn)
out('OPS_DONE')
