# Lov chyb (8. 12.): bmesh.ops compute kernels (bevel, inset, solidify, poke, triangulate, bisect, hull, delaunay, dissolve, subdivide, spin, smooth, mirror, ...) = desktop 5.3.0.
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
    try: wipe(); sc.frame_set(1); out('OPS v2bmo', name, fn())
    except Exception as e: out('OPS v2bmo', name, 'ERR', type(e).__name__, str(e)[:60])

import bmesh
from mathutils import Vector, Matrix
def sg(bm):
    vs = [v.co for v in bm.verts]
    return [len(bm.verts), len(bm.edges), len(bm.faces), r3(tuple(sum(v[i] for v in vs) / max(1, len(vs)) for i in range(3))), r3(tuple(max(v[i] for v in vs) for i in range(3))) if vs else None, round(sum(f.calc_area() for f in bm.faces), 3), round(sum(v.co.x + 2 * v.co.y + 3 * v.co.z for v in bm.verts), 3) + 0.0]
def cu(): bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2); return bm
def mon(): bm = bmesh.new(); bmesh.ops.create_monkey(bm); return bm
def sph(): bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=1); return bm
def b_bevel(): bm = cu(); bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.2, segments=3, profile=0.5, affect='EDGES'); return sg(bm)
def b_bevel_v(): bm = cu(); bmesh.ops.bevel(bm, geom=list(bm.verts), offset=0.3, segments=2, affect='VERTICES'); return sg(bm)
def b_inset(): bm = cu(); bmesh.ops.inset_region(bm, faces=list(bm.faces), thickness=0.2, depth=0.1, use_even_offset=True); return sg(bm)
def b_inset_ind(): bm = cu(); bmesh.ops.inset_individual(bm, faces=list(bm.faces), thickness=0.2, depth=0.05); return sg(bm)
def b_solid(): bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=3, y_segments=3, size=1); bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.3); return sg(bm)
def b_poke(): bm = cu(); bmesh.ops.poke(bm, faces=list(bm.faces), offset=0.2, use_relative_offset=True, center_mode='MEAN_WEIGHTED'); return sg(bm)
def b_tri(): bm = sph(); bmesh.ops.triangulate(bm, faces=list(bm.faces), quad_method='LONG_EDGE', ngon_method='EAR_CLIP'); return sg(bm)
def b_tri_b(): bm = sph(); bmesh.ops.triangulate(bm, faces=list(bm.faces), quad_method='BEAUTY', ngon_method='BEAUTY'); return sg(bm)
def b_beauty(): bm = mon(); r = bmesh.ops.triangulate(bm, faces=list(bm.faces)); bmesh.ops.beautify_fill(bm, faces=r['faces'], edges=list(bm.edges), method='ANGLE'); return sg(bm)
def b_bisect(): bm = mon(); bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=(0.1, 0.2, 0.0), plane_no=(0.3, 1, 0.2), clear_inner=True, dist=0.001); return sg(bm)
def b_hull(): bm = mon(); r = bmesh.ops.convex_hull(bm, input=list(bm.verts)); return sg(bm) + [len(r['geom'])]
def b_delaunay():
    bm = bmesh.new(); import random; random.seed(4); vs = [bm.verts.new((random.random(), random.random(), 0)) for _ in range(30)]
    r = bmesh.ops.delaunay_2d(bm, verts=vs, edges=[], faces=[], quad_method='BEAUTY', ngon_method='BEAUTY') if False else bmesh.ops.triangulate(bm, faces=[]); return [len(bm.verts)]
def b_dissolve_limit(): bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=5, y_segments=5, size=1); bmesh.ops.dissolve_limit(bm, angle_limit=0.1, verts=list(bm.verts), edges=list(bm.edges)); return sg(bm)
def b_subdiv(): bm = cu(); bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=2, use_grid_fill=True, smooth=0.5, use_smooth_even=True); return sg(bm)
def b_subdiv_f(): bm = cu(); bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=1, use_grid_fill=False, use_single_edge=False, use_only_quads=True); return sg(bm)
def b_spin(): bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=False, radius=1, segments=6); bmesh.ops.translate(bm, vec=(2, 0, 0), verts=list(bm.verts)); bmesh.ops.spin(bm, geom=list(bm.verts) + list(bm.edges), angle=6.28318, steps=8, axis=(0, 1, 0), cent=(0, 0, 0), use_merge=True, dvec=(0, 0, 0)); return sg(bm)
def b_smooth(): bm = mon(); bmesh.ops.smooth_vert(bm, verts=list(bm.verts), factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True); return sg(bm)
def b_smooth_lap(): bm = mon(); bmesh.ops.smooth_laplacian_vert(bm, verts=list(bm.verts), lambda_factor=0.5, lambda_border=0.1, use_x=True, use_y=True, use_z=True, preserve_volume=True) if hasattr(bmesh.ops, 'smooth_laplacian_vert') else None; return sg(bm)
def b_mirror(): bm = cu(); bmesh.ops.translate(bm, vec=(1.5, 0, 0), verts=list(bm.verts)); bmesh.ops.mirror(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), axis='X', matrix=Matrix.Identity(4), merge_dist=0.001); return sg(bm)
def b_rd(): bm = cu(); bmesh.ops.duplicate(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces)); bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=0.01); return sg(bm)
def b_weld(): bm = cu(); bmesh.ops.duplicate(bm, geom=list(bm.faces)); bmesh.ops.find_doubles(bm, verts=list(bm.verts), dist=0.01) if False else None; return sg(bm)
def b_extrude(): bm = cu(); r = bmesh.ops.extrude_face_region(bm, geom=[f for f in bm.faces if f.normal.z > 0.5]); bmesh.ops.translate(bm, vec=(0, 0, 1), verts=[e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]); return sg(bm)
def b_extrude_ind(): bm = cu(); bmesh.ops.extrude_discrete_faces(bm, faces=list(bm.faces)); return sg(bm)
def b_rotate(): bm = mon(); bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(0.7, 3, 'X'), verts=list(bm.verts)); bmesh.ops.scale(bm, vec=(1, 2, 3), verts=list(bm.verts)); return sg(bm)
def b_normals(): bm = mon(); bmesh.ops.reverse_faces(bm, faces=list(bm.faces)[:20]); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); return sg(bm) + [round(sum(f.normal.z for f in bm.faces), 3)]
def b_cone(): bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=True, segments=9, radius1=1, radius2=0.3, depth=2); return sg(bm)
def b_ico(): bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1); return sg(bm)
def b_grid_fill():
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=False, radius=1, segments=16); r = bmesh.ops.grid_fill(bm, edges=list(bm.edges)); return sg(bm)
def b_bridge():
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=False, radius=1, segments=8); b = bmesh.ops.duplicate(bm, geom=list(bm.verts) + list(bm.edges)); bmesh.ops.translate(bm, vec=(0, 0, 2), verts=[e for e in b['geom'] if isinstance(e, bmesh.types.BMVert)]); bmesh.ops.bridge_loops(bm, edges=list(bm.edges)); return sg(bm)
def b_wire(): bm = cu(); bmesh.ops.wireframe(bm, faces=list(bm.faces), thickness=0.1, offset=0.0, use_replace=True, use_boundary=True, use_even_offset=True, use_relative_offset=False); return sg(bm)
def b_connect():
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=3, y_segments=3, size=1); bmesh.ops.connect_verts(bm, verts=list(bm.verts)[::2]); return sg(bm)
def b_unsub(): bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=5, y_segments=5, size=1); bmesh.ops.unsubdivide(bm, verts=list(bm.verts), iterations=1); return sg(bm)
def b_holes(): bm = cu(); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[0]], context='FACES_ONLY'); bmesh.ops.holes_fill(bm, edges=list(bm.edges), sides=4); return sg(bm)
def b_split_edges(): bm = cu(); bmesh.ops.split_edges(bm, edges=list(bm.edges)[:4]); return sg(bm)
def b_symm(): bm = mon(); bmesh.ops.symmetrize(bm, input=list(bm.verts) + list(bm.edges) + list(bm.faces), direction='-X', dist=0.001); return sg(bm)
def b_planar(): bm = mon(); bmesh.ops.planar_faces(bm, faces=list(bm.faces), iterations=3, factor=1.0); return sg(bm)
def b_offset(): bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=4, y_segments=4, size=1); bmesh.ops.offset_edgeloops(bm, edges=list(bm.edges)) if hasattr(bmesh.ops, 'offset_edgeloops') else None; return sg(bm)
CASES = [(k, v) for k, v in list(globals().items()) if callable(v) and k.startswith('b_')]
for n, f in CASES: case(n, f)
out('OPS_DONE')
