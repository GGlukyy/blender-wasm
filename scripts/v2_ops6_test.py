# Lov chyb (8. 12.): normals tools, dissolve, extrude indiv, rip, flatten, circularize, planar, pole select, UV stitch/weld/align = desktop 5.3.0.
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
    try: wipe(); sc.frame_set(1); out('OPS v2ops6', name, fn())
    except Exception as e: out('OPS v2ops6', name, 'ERR', type(e).__name__, str(e)[:60])

import bmesh
def sig(o):
    bpy.ops.object.mode_set(mode='OBJECT'); me = o.data
    return [len(me.vertices), len(me.edges), len(me.polygons), round(sum(v.co.x + 2 * v.co.y + 3 * v.co.z for v in me.vertices), 3) + 0.0,
            sum(1 for v in me.vertices if v.select), sum(1 for e in me.edges if e.select), sum(1 for p in me.polygons if p.select)]
def edit(o, mode='VERT', allsel=False):
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type=mode)
    bpy.ops.mesh.select_all(action='SELECT' if allsel else 'DESELECT'); return bmesh.from_edit_mesh(o.data)
def upd(o): bmesh.update_edit_mesh(o.data)
def cn_avg(o):
    cn = o.data.corner_normals; n = len(cn); return [round(sum(c.vector[i] for c in cn) / n, 4) + 0.0 for i in range(3)] + [round(sum(abs(c.vector[0]) for c in cn) / n, 4), o.data.has_custom_normals]
def sphere(): bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=5); return bpy.context.object
def cube(): bpy.ops.mesh.primitive_cube_add(); return bpy.context.object
def n_set_faces():
    o = sphere(); edit(o, 'FACE', True); bpy.ops.mesh.set_normals_from_faces(keep_sharp=False); bpy.ops.object.mode_set(mode='OBJECT'); return cn_avg(o)
def n_avg():
    o = cube(); edit(o, 'VERT', True); bpy.ops.mesh.average_normals(average_type='CORNER_ANGLE', weight=50, threshold=0.01); bpy.ops.object.mode_set(mode='OBJECT'); return cn_avg(o)
def n_smooth():
    o = cube(); edit(o, 'VERT', True); bpy.ops.mesh.smooth_normals(factor=0.5); bpy.ops.object.mode_set(mode='OBJECT'); return cn_avg(o)
def n_point():
    o = cube(); edit(o, 'VERT', True); bpy.ops.mesh.point_normals(target_location=(0, 0, 3), align=False); bpy.ops.object.mode_set(mode='OBJECT'); return cn_avg(o)
def n_split_merge():
    o = cube(); edit(o, 'VERT', True); bpy.ops.mesh.split_normals(); bpy.ops.mesh.merge_normals(); bpy.ops.object.mode_set(mode='OBJECT'); return cn_avg(o)
def n_sharp_angle():
    o = sphere(); bpy.ops.object.mode_set(mode='OBJECT'); edit(o, 'EDGE', True); bpy.ops.mesh.set_sharpness_by_angle(angle=0.6, extend=False); bpy.ops.object.mode_set(mode='OBJECT')
    return [sum(1 for e in o.data.edges if e.use_edge_sharp)]
def shade():
    o = cube(); edit(o, 'FACE', True); bpy.ops.mesh.faces_shade_smooth(); bpy.ops.object.mode_set(mode='OBJECT'); a = [p.use_smooth for p in o.data.polygons].count(True)
    edit(o, 'FACE', True); bpy.ops.mesh.faces_shade_flat(); bpy.ops.object.mode_set(mode='OBJECT'); return [a, [p.use_smooth for p in o.data.polygons].count(True)]
def dissolve_v():
    o = cube(); bpy.ops.object.modifier_add(type='SUBSURF'); bpy.ops.object.modifier_apply(modifier='Subdivision'); bm = edit(o)
    for v in bm.verts: v.select = (abs(v.co.x) < 0.01 and v.co.z > 0.5)
    bm.select_flush(True); upd(o); bpy.ops.mesh.dissolve_verts(use_face_split=False, use_boundary_tear=False); return sig(o)
def dissolve_f():
    o = cube(); bpy.ops.object.modifier_add(type='SUBSURF'); bpy.ops.object.modifier_apply(modifier='Subdivision'); bm = edit(o, 'FACE')
    for f in bm.faces: f.select = f.calc_center_median().z > 0.6
    upd(o); bpy.ops.mesh.dissolve_faces(use_verts=False); return sig(o)
def dissolve_mode():
    o = cube(); bm = edit(o, 'EDGE'); bm.edges.ensure_lookup_table(); bm.edges[0].select = True; upd(o); bpy.ops.mesh.dissolve_mode(use_verts=True); return sig(o)
def delete_loose():
    o = cube(); bm = edit(o); bm.verts.new((5, 5, 5)); bm.verts.new((6, 5, 5)); bm.edges.new(list(bm.verts)[-2:]); upd(o); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.delete_loose(use_verts=True, use_edges=True, use_faces=False); return sig(o)
def ext_faces_indiv():
    o = cube(); edit(o, 'FACE', True); bpy.ops.mesh.extrude_faces_indiv(); bpy.ops.transform.shrink_fatten(value=0.3); return sig(o)
def ext_region_move():
    o = cube(); bm = edit(o, 'FACE'); bm.faces.ensure_lookup_table()
    for f in bm.faces: f.select = f.calc_center_median().z > 0.5
    upd(o); bpy.ops.mesh.extrude_region_move(TRANSFORM_OT_translate={'value': (0, 0, 0.7)}); bpy.ops.transform.resize(value=(0.5, 0.5, 0.5)); return sig(o)
def ext_manifold():
    o = cube(); bm = edit(o, 'FACE')
    for f in bm.faces: f.select = f.calc_center_median().x > 0.5
    upd(o); bpy.ops.mesh.extrude_manifold(); bpy.ops.transform.translate(value=(0.4, 0, 0)); return sig(o)
def ext_edges_verts():
    o = cube(); bm = edit(o, 'EDGE'); bm.edges.ensure_lookup_table(); bm.edges[0].select = True; upd(o); bpy.ops.mesh.extrude_edges_indiv(); a = sig(o)
    o2 = cube(); bm = edit(o2, 'VERT'); bm.verts.ensure_lookup_table(); bm.verts[0].select = True; upd(o2); bpy.ops.mesh.extrude_verts_indiv(); return a + sig(o2)
def rip():
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=3, y_subdivisions=3, size=2); o = bpy.context.object; bm = edit(o)
    for v in bm.verts: v.select = (abs(v.co.x) < 0.1 and abs(v.co.y) < 0.4)
    upd(o); bpy.ops.mesh.rip(use_fill=False); return sig(o)
def flatten():
    o = sphere(); bm = edit(o)
    for v in bm.verts: v.select = v.co.z > 0.1
    upd(o); bpy.ops.transform.vertex_random(offset=0.2, seed=3); bpy.ops.mesh.looptools_flatten if False else None
    bpy.ops.mesh.flatten(factor=1.0); return sig(o)
def circularize():
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=2, y_subdivisions=2, size=2); o = bpy.context.object; bm = edit(o, 'EDGE')
    for e in bm.edges: e.select = e.is_boundary
    upd(o); bpy.ops.mesh.circularize(factor=1.0) if hasattr(bpy.ops.mesh, 'circularize') else None; return sig(o)
def planar():
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=3, y_subdivisions=3, size=2); o = bpy.context.object
    for v in o.data.vertices: v.co.z = 0.3 * v.co.x * v.co.y
    edit(o, 'FACE', True); bpy.ops.mesh.face_make_planar(factor=1.0, repeat=2); return sig(o)
def space_relax():
    o = cube(); bpy.ops.object.modifier_add(type='SUBSURF'); bpy.ops.object.modifier_apply(modifier='Subdivision'); bm = edit(o, 'EDGE')
    for e in bm.edges: e.select = abs(e.verts[0].co.z) < 0.01 and abs(e.verts[1].co.z) < 0.01
    upd(o); bpy.ops.mesh.space_edge_loops_evenly() if hasattr(bpy.ops.mesh, 'space_edge_loops_evenly') else None
    bpy.ops.mesh.relax_edge_loops() if hasattr(bpy.ops.mesh, 'relax_edge_loops') else None; return sig(o)
def collapse_poles():
    o = sphere(); edit(o, 'VERT'); bpy.ops.mesh.select_by_pole_count(pole_count=8, type='EQUAL', extend=False) if False else None
    bpy.ops.mesh.select_by_pole_count(pole_count=3, type='GREATER', extend=False); a = sig(o); edit(o, 'EDGE'); return a
def interior():
    o = cube(); bm = edit(o, 'FACE', True); bpy.ops.mesh.subdivide(number_cuts=1); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.mesh.select_interior_faces(); return sig(o)
def loopcut():
    o = cube(); edit(o); bpy.ops.mesh.loopcut_slide(MESH_OT_loopcut={'number_cuts': 2, 'smoothness': 0.0, 'falloff': 'INVERSE_SQUARE', 'object_index': 0, 'edge_index': 1}, TRANSFORM_OT_edge_slide={'value': 0.0}); return sig(o)
def sym_snap():
    o = cube(); [setattr(v, 'co', (v.co.x + 0.1 * v.co.y, v.co.y, v.co.z)) for v in o.data.vertices]; edit(o, 'VERT', True); bpy.ops.mesh.symmetry_snap(direction='NEGATIVE_X', threshold=0.05, factor=0.5, use_center=True); return sig(o)
def mirror_sel():
    o = cube(); bm = edit(o)
    for v in bm.verts: v.select = v.co.x > 0
    upd(o); bpy.ops.mesh.select_mirror(axis={'X'}, extend=False); return sig(o)
def reorder():
    o = sphere(); edit(o, 'VERT', True); bpy.ops.mesh.reorder_vertices_spatial(); return sig(o)
def split_by_edges():
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=2, y_subdivisions=2, size=2); o = bpy.context.object; edit(o, 'FACE', True); bpy.ops.mesh.split(); return sig(o)
def uvbase():
    o = cube(); edit(o, 'FACE', True); bpy.ops.uv.unwrap(method='ANGLE_BASED', margin=0.02); bpy.ops.uv.select_all(action='SELECT'); return o
def uvend(o):
    bpy.ops.object.mode_set(mode='OBJECT'); u = [l.uv for l in o.data.uv_layers.active.data]
    return [r3((sum(x[0] for x in u) / len(u), sum(x[1] for x in u) / len(u))), r3((max(x[0] for x in u), max(x[1] for x in u)))]
def uv_rd():
    o = uvbase(); bpy.ops.uv.remove_doubles(threshold=0.01); return uvend(o)
def uv_pin():
    o = uvbase(); bpy.ops.uv.pin(); bpy.ops.uv.align(axis='ALIGN_X'); return uvend(o)
def uv_stitch():
    o = uvbase(); bpy.ops.uv.stitch(use_limit=True, limit=0.05, snap_islands=True); return uvend(o)
def uv_weld():
    o = uvbase(); bpy.ops.uv.weld(); return uvend(o)
def uv_split():
    o = uvbase(); bpy.ops.uv.select_split(); return uvend(o)
CASES = [(k, v) for k, v in list(globals().items()) if callable(v) and k in (
 'n_set_faces','n_avg','n_smooth','n_point','n_split_merge','n_sharp_angle','shade','dissolve_v','dissolve_f','dissolve_mode','delete_loose','ext_faces_indiv',
 'ext_region_move','ext_manifold','ext_edges_verts','flatten','circularize','planar','space_relax','collapse_poles','interior','sym_snap','mirror_sel','reorder','split_by_edges','uv_rd','uv_pin','uv_weld','uv_split')]
for n, f in CASES: case(n, f)
out('OPS_DONE')
