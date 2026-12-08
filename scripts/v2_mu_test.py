# Lov chyb (8. 12.): mathutils kernels (noise, kdtree, bvhtree, geometry, Matrix/Quaternion/Euler/Color, interpolate) = desktop 5.3.0.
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
    try: wipe(); sc.frame_set(1); out('OPS v2mu', name, fn())
    except Exception as e: out('OPS v2mu', name, 'ERR', type(e).__name__, str(e)[:60])

import mathutils, random
from mathutils import Vector, Matrix, Quaternion, Euler, Color, noise, kdtree, bvhtree, geometry
def f(x, n=4): return round(x, n) + 0.0
def m_noise():
    p = Vector((0.37, 1.21, 2.9)); return [f(noise.noise(p)), f(noise.turbulence(p, 4, False)), f(noise.fractal(p, 1.0, 2.0, 4)), f(noise.multi_fractal(p, 1.0, 2.0, 4)), f(noise.hetero_terrain(p, 1.0, 2.0, 4, 0.5)), f(noise.ridged_multi_fractal(p, 1.0, 2.0, 4, 0.5, 2.0)), f(noise.hybrid_multi_fractal(p, 1.0, 2.0, 4, 0.5, 2.0)), r3(tuple(noise.cell_vector(p))), f(noise.cell(p)), f(noise.voronoi(p)[0][0])]
def m_kd():
    random.seed(5); k = kdtree.KDTree(200)
    for i in range(200): k.insert((random.random(), random.random(), random.random()), i)
    k.balance(); return [k.find((0.5, 0.5, 0.5))[1], [i for _, i, _ in k.find_n((0.2, 0.3, 0.4), 4)], len(k.find_range((0.5, 0.5, 0.5), 0.2))]
def m_bvh():
    bm = bmesh_sphere(); t = bvhtree.BVHTree.FromBMesh(bm); a = t.ray_cast((0, 0, 5), (0.05, 0.02, -1)); b = t.find_nearest((1.5, 0.3, 0.2)); c = t.overlap(t)
    return [r3(tuple(a[0])) if a[0] else None, r3(tuple(b[0])), len(c)]
def bmesh_sphere():
    import bmesh; bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=1); return bm
def m_geo():
    a = geometry.intersect_ray_tri((0, 0, 0), (1, 0, 0), (0.5, 0, 0), (0.5, 1, 0), (0.5, 0, 1))
    b = geometry.intersect_line_plane((0, 0, 0), (1, 1, 1), (0, 0, 2), (0, 0, 1)); c = geometry.intersect_sphere_sphere_2d((0, 0), 1, (1, 0), 1)
    d = geometry.area_tri((0, 0, 0), (2, 0, 0), (0, 2, 0)); e = geometry.convex_hull_2d([(0, 0), (1, 0), (0.5, 0.5), (1, 1), (0, 1)]); g = geometry.tessellate_polygon([[(0, 0, 0), (2, 0, 0), (2, 2, 0), (1, 1, 0), (0, 2, 0)]])
    h = geometry.delaunay_2d_cdt([(0, 0), (1, 0), (0.5, 1), (0.5, 0.3), (2, 1)], [], [], 0, 0.001); i = geometry.barycentric_transform((0.3, 0.3, 0), (0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), (2, 0, 1), (0, 3, 1))
    j = geometry.interpolate_bezier((0, 0, 0), (1, 0, 0), (2, 1, 0), (3, 1, 0), 6); k = geometry.points_in_planes([(1, 0, 0, 1), (-1, 0, 0, 1), (0, 1, 0, 1), (0, -1, 0, 1), (0, 0, 1, 1), (0, 0, -1, 1)])
    return [r3(tuple(a)) if a else None, r3(tuple(b)) if b else None, [r3(tuple(x)) for x in c] if c else None, f(d), e, len(g), len(h[0]), len(h[2]), r3(tuple(i)), r3(tuple(j[3])), len(k[0])]
def m_mat():
    M = Matrix(((1, 2, 0.5, 4), (0, 1, 3, 5), (2, 0, 1, 6), (0, 0, 0, 1))); l, r, s = M.decompose(); q = Quaternion((1, 2, 3), 0.8)
    return [r3(tuple(M.inverted()[0])), r3(tuple(M.inverted()[2])), f(M.determinant()), r3(tuple(r)), r3(tuple(s)), r3(tuple(q.to_euler())), r3(tuple(Euler((0.3, 1.2, -0.7)).to_quaternion())), r3(tuple(q.slerp(Quaternion((0, 1, 0), 1.1), 0.3))),
            r3(tuple(Matrix.Rotation(0.7, 3, (1, 2, 3)).to_euler('ZYX'))), r3(tuple(M.to_3x3().to_quaternion())), r3(tuple(Matrix.OrthoProjection('XY', 4)[0])), r3(tuple(Matrix.Shear('XZ', 4, (0.3, 0.5))[0])), r3(tuple(M.lerp(Matrix.Identity(4), 0.3)[1]))]
def m_vec():
    a = Vector((1, 2, 3)); b = Vector((-0.5, 0.7, 2)); return [f(a.angle(b)), r3(tuple(a.cross(b))), f(a.dot(b)), r3(tuple(a.project(b))), r3(tuple(a.reflect(b.normalized()))), r3(tuple(a.slerp(b, 0.3))), r3(tuple(a.rotation_difference(b))), r3(tuple(a.orthogonal())), r3(tuple(a.lerp(b, 0.25)))]
def m_color():
    c = Color((0.2, 0.5, 0.8)); return [r3(tuple(c.hsv)), r3(tuple(c.from_scene_linear_to_srgb())), r3(tuple(c.from_srgb_to_scene_linear())), r3(tuple(c.from_scene_linear_to_aces()) ) if hasattr(c, 'from_scene_linear_to_aces') else None]
def m_interp():
    from mathutils import interpolate
    pts = [Vector(p) for p in ((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0))]; return [f(x) for x in interpolate.poly_3d_calc(pts, Vector((0.3, 0.6, 0)))]
def m_eval_curve():
    bpy.ops.curve.primitive_bezier_curve_add(); c = bpy.context.object; return [r3(tuple(c.matrix_world.translation)), len(c.data.splines[0].calc_length.__doc__ or '')] if False else [f(c.data.splines[0].calc_length(resolution=16))] if hasattr(c.data.splines[0], 'calc_length') else 0
def m_mathfn():
    import math; return [f(math.sin(1.1)), f(math.exp(2.3)), f(math.pow(2.5, 1.7)), f(math.atan2(0.3, -0.7)), f(math.erf(0.4)), f(math.gamma(3.3)), f(math.log1p(1e-5), 9), f(math.fmod(7.3, 2.1)), f(math.hypot(3, 4.2)), f(math.cbrt(7.5)) if hasattr(math, 'cbrt') else 0, f(math.sinh(0.8)), f(math.acosh(1.9))]
CASES = [(k, v) for k, v in list(globals().items()) if callable(v) and k.startswith('m_')]
for n, fn in CASES: case(n, fn)
out('OPS_DONE')
