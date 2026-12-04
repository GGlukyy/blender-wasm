# Lov chyb (4. 12.): další bmesh.ops (addony) vs desktop 5.3.0: bisect_plane, dissolve_limit, beautify_fill, symmetrize, inset_individual,
# bridge_loops, grid_fill, holes_fill, smooth_vert, unsubdivide, split_edges, connect_verts_concave, offset_edgeloops, rotate_uvs-free.
import bmesh, sys, math
from mathutils import Vector
def out(*a): print(*a); sys.stdout.flush()
def sig(bm):
    bm.normal_update(); s = sum((v.co.x + 2 * v.co.y + 3 * v.co.z) for v in bm.verts)
    return (len(bm.verts), len(bm.edges), len(bm.faces), round(s, 3) + 0.0)
def sphere():
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=1.0); return bm
def grid():
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=6, y_segments=6, size=1.0); return bm
def t(name, mk, fn, res):
    bm = mk()
    try: fn(bm); res[name] = sig(bm)
    except Exception as e: res[name] = 'ERR ' + str(e)[-100:].replace('\n', ' ')
    bm.free()
def go():
    res = {}
    t('bisect', sphere, lambda bm: bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0.3), plane_no=(0.2, 0, 1), clear_outer=True), res)
    t('dissolve_limit', sphere, lambda bm: bmesh.ops.dissolve_limit(bm, angle_limit=0.3, verts=bm.verts[:], edges=bm.edges[:]), res)
    t('beautify', grid, lambda bm: (bmesh.ops.triangulate(bm, faces=bm.faces[:]), bmesh.ops.beautify_fill(bm, faces=bm.faces[:], edges=bm.edges[:])), res)
    t('symmetrize', sphere, lambda bm: (bmesh.ops.translate(bm, verts=bm.verts[:], vec=(0.3, 0, 0)), bmesh.ops.symmetrize(bm, input=bm.verts[:] + bm.edges[:] + bm.faces[:], direction='X')), res)
    t('inset_individual', grid, lambda bm: bmesh.ops.inset_individual(bm, faces=bm.faces[:], thickness=0.03, depth=0.02), res)
    def holes(bm):
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z > 0.8], context='FACES')
        bmesh.ops.holes_fill(bm, edges=bm.edges[:], sides=0)
    t('holes_fill', sphere, holes, res)
    t('smooth_vert', sphere, lambda bm: bmesh.ops.smooth_vert(bm, verts=bm.verts[:], factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True), res)
    def unsub(bm):
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True); bmesh.ops.unsubdivide(bm, verts=bm.verts[:], iterations=2)
    t('unsubdivide', grid, unsub, res)
    t('split_edges', grid, lambda bm: bmesh.ops.split_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.x) < 0.01 and abs(e.verts[1].co.x) < 0.01]), res)
    def gridfill(bm):
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.calc_center_median().x) < 0.4 and abs(f.calc_center_median().y) < 0.4], context='FACES')
        bnd = [e for e in bm.edges if e.is_boundary and max(abs(v.co.x) for v in e.verts) < 0.9 and max(abs(v.co.y) for v in e.verts) < 0.9]
        bmesh.ops.grid_fill(bm, edges=bnd)
    t('grid_fill', grid, gridfill, res)
    def bridge(bm):
        r = bmesh.ops.create_circle(bm, cap_ends=False, segments=12, radius=1.0)
        r2 = bmesh.ops.create_circle(bm, cap_ends=False, segments=12, radius=0.6); bmesh.ops.translate(bm, verts=r2['verts'], vec=(0, 0, 1))
        bmesh.ops.bridge_loops(bm, edges=bm.edges[:])
    t('bridge', lambda: bmesh.new(), bridge, res)
    t('offset_loops', grid, lambda bm: bmesh.ops.offset_edgeloops(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.y - e.verts[1].co.y) < 1e-6 and abs(e.verts[0].co.y) < 0.01], use_cap_endpoint=False), res)
    for k in sorted(res): out('OPS v2bm2', k, res[k])
    out('OPS_DONE')
import bpy
if bpy.app.background: go()
else: bpy.app.timers.register(lambda: (go(), None)[1], first_interval=2.0)
