# Hunt (11. 12.): remaining edit-mode ops no test covered (vert connect path/concave, offset edge loops slide, region<->loop, split by edges, shape propagate/blend, edge collapse, merge types, select axis/ungrouped/shortest path/similar region, fill beauty, customdata, attribute_set) = desktop 5.3.0 (DESK: scripts/v2_ops10_desk.txt).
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
    try: wipe(); sc.frame_set(1); out('OPS v2ops10', name, fn())
    except Exception as e: out('OPS v2ops10', name, 'ERR', type(e).__name__, str(e)[:60])

import bmesh
def sig(o):
    bpy.ops.object.mode_set(mode='OBJECT'); me = o.data
    return [len(me.vertices), len(me.edges), len(me.polygons), round(sum(v.co.x + 2 * v.co.y + 3 * v.co.z for v in me.vertices), 3) + 0.0,
            sum(1 for v in me.vertices if v.select), sum(1 for e in me.edges if e.select), sum(1 for p in me.polygons if p.select)]
def edit(o, mode='EDGE'):
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type=mode); bpy.ops.mesh.select_all(action='DESELECT')
    return bmesh.from_edit_mesh(o.data)
ts = sc.tool_settings
def sel_verts(bm, pred):
    for v in bm.verts: v.select = pred(v)
    bm.select_flush_mode()
def reset():
    ts.use_mesh_automerge = False; ts.use_proportional_edit = False; ts.use_snap = False

def cube(**k): bpy.ops.mesh.primitive_cube_add(**k); return bpy.context.object
def vconnect_path():
    o = grid(4); bm = edit(o, 'VERT'); bm.verts.ensure_lookup_table()
    vs = sorted(bm.verts, key=lambda v: (round(v.co.y, 3), round(v.co.x, 3)))
    bm.select_history.clear()
    for v in (vs[0], vs[12], vs[24]): v.select = True; bm.select_history.add(v)
    bmesh.update_edit_mesh(o.data); bpy.ops.mesh.vert_connect_path(); return sig(o)
def vconnect_concave():
    bpy.ops.mesh.primitive_circle_add(vertices=12, fill_type='NGON'); o = bpy.context.object; bm = edit(o, 'VERT')
    for i, v in enumerate(bm.verts):
        if i % 2: v.co *= 0.4
    bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.vert_connect_concave(); return sig(o)
def offset_slide():
    o = grid(6); bm = edit(o, 'EDGE')
    for e in bm.edges: e.select = all(abs(v.co.x) < 1e-4 for v in e.verts)
    bm.select_flush_mode(); bmesh.update_edit_mesh(o.data)
    bpy.ops.mesh.offset_edge_loops_slide(MESH_OT_offset_edge_loops={'use_cap_endpoint': False}, TRANSFORM_OT_edge_slide={'value': -0.4}); return sig(o)
def loop_region():
    o = grid(6); bm = edit(o, 'FACE')
    for f in bm.faces: f.select = abs(f.calc_center_median().x) < 0.45 and abs(f.calc_center_median().y) < 0.45
    bm.select_flush_mode(); bmesh.update_edit_mesh(o.data)
    bpy.ops.mesh.region_to_loop(); a = sig(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.loop_to_region(); return [a, sig(o)]
def split_by_edges():
    o = grid(3); bm = edit(o, 'EDGE')
    v = bm.verts.new((0.0, 0.0, 0.0)); bm.verts.ensure_lookup_table()
    a = min(bm.verts[:-1], key=lambda x: (x.co - v.co).length + (0 if abs(x.co.y) < 1e-4 else 9)); e = bm.edges.new((v, a))
    for x in bm.edges: x.select = False
    e.select = True; bmesh.update_edit_mesh(o.data); bpy.ops.mesh.face_split_by_edges(); return sig(o)
def shape_prop():
    o = cube(); o.shape_key_add(name='Basis'); k = o.shape_key_add(name='K1'); k2 = o.shape_key_add(name='K2'); o.active_shape_key_index = 1
    bm = edit(o, 'VERT'); sel_verts(bm, lambda v: v.co.z > 0); bmesh.update_edit_mesh(o.data)
    bpy.ops.transform.translate(value=(0, 0, 0.5)); bpy.ops.mesh.shape_propagate_to_all(); bpy.ops.object.mode_set(mode='OBJECT')
    return [round(sum(p.co.z for p in kb.data), 3) + 0.0 for kb in o.data.shape_keys.key_blocks]
def blend_shape():
    o = cube(); o.shape_key_add(name='Basis'); k = o.shape_key_add(name='K1')
    for p in k.data: p.co.x *= 2
    o.active_shape_key_index = 0; bm = edit(o, 'VERT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.blend_from_shape(shape='K1', blend=0.3, add=True); bpy.ops.object.mode_set(mode='OBJECT')
    return [round(sum(p.co.x for p in kb.data), 3) + 0.0 for kb in o.data.shape_keys.key_blocks] + [round(sum(abs(p.co.x) for p in o.data.shape_keys.key_blocks[0].data), 3) + 0.0]
def collapse():
    o = grid(5); bm = edit(o, 'EDGE')
    for e in bm.edges: e.select = all(abs(v.co.y) < 1e-4 for v in e.verts) and all(v.co.x > -0.1 for v in e.verts)
    bm.select_flush_mode(); bmesh.update_edit_mesh(o.data); bpy.ops.mesh.edge_collapse(); return sig(o)
def merges():
    r = []
    for t in ('CENTER', 'CURSOR', 'COLLAPSE', 'FIRST', 'LAST'):
        wipe(); sc.cursor.location = (0.3, -0.2, 0.1); o = grid(4); bm = edit(o, 'VERT'); bm.select_history.clear()
        for v in bm.verts:
            if v.co.x > 0.1 and v.co.y > -0.1: v.select = True; bm.select_history.add(v)
        bm.select_flush_mode(); bmesh.update_edit_mesh(o.data); bpy.ops.mesh.merge(type=t); r.append(sig(o))
    sc.cursor.location = (0, 0, 0); return r
def sel_axis():
    r = []
    for s in ('POS', 'NEG', 'ALIGN'):
        wipe(); bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6); o = bpy.context.object; bm = edit(o, 'VERT'); bm.select_history.clear()
        v = max(bm.verts, key=lambda v: v.co.x + 0.01 * v.co.z); v.select = True; bm.select_history.add(v); bmesh.update_edit_mesh(o.data)
        bpy.ops.mesh.select_axis(orientation='LOCAL', sign=s, axis='Z', threshold=0.05); r.append(sig(o)[4:])
    return r
def sel_ungrouped():
    o = grid(4); vg = o.vertex_groups.new(name='G'); vg.add([i for i in range(len(o.data.vertices)) if i % 3 == 0], 1.0, 'REPLACE')
    edit(o, 'VERT'); bpy.ops.mesh.select_ungrouped(); return sig(o)
def fill_beauty():
    bpy.ops.mesh.primitive_circle_add(vertices=10); o = bpy.context.object; edit(o, 'EDGE'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.fill(use_beauty=True); a = sig(o); wipe(); bpy.ops.mesh.primitive_circle_add(vertices=10); o = bpy.context.object; edit(o, 'EDGE'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.fill(use_beauty=False); return [a, sig(o)]
def customdata():
    o = cube(); edit(o, 'VERT'); bpy.ops.mesh.customdata_custom_splitnormals_add(); bpy.ops.object.mode_set(mode='OBJECT')
    a = o.data.has_custom_normals; edit(o, 'VERT'); bpy.ops.mesh.customdata_custom_splitnormals_clear(); bpy.ops.mesh.customdata_skin_add(); bpy.ops.object.mode_set(mode='OBJECT')
    return [a, o.data.has_custom_normals, 'skin_vert' in o.data.attributes or len(o.data.skin_vertices)]
def short_path():
    o = grid(6); bm = edit(o, 'VERT'); bm.verts.ensure_lookup_table(); bm.select_history.clear()
    vs = sorted(bm.verts, key=lambda v: (round(v.co.y, 3), round(v.co.x, 3))); a, b = vs[0], vs[-1]
    a.select = True; b.select = True; bm.select_history.add(a); bm.select_history.add(b); bmesh.update_edit_mesh(o.data)
    bpy.ops.mesh.shortest_path_select(); x = sig(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT')
    bm = bmesh.from_edit_mesh(o.data); bm.verts.ensure_lookup_table(); bm.select_history.clear(); vs = sorted(bm.verts, key=lambda v: (round(v.co.y, 3), round(v.co.x, 3)))
    a, b = vs[0], vs[-1]; a.select = True; b.select = True; bm.select_history.add(a); bm.select_history.add(b); bmesh.update_edit_mesh(o.data)
    bpy.ops.mesh.shortest_path_select(use_fill=True); return [x, sig(o)]
def sim_region():
    o = grid(6); bm = edit(o, 'FACE')
    for f in bm.faces:
        c = f.calc_center_median(); f.select = abs(c.x + 0.5) < 0.3 and abs(c.y) < 0.6
    bm.select_flush_mode(); bmesh.update_edit_mesh(o.data); bpy.ops.mesh.select_similar_region(); return sig(o)
def ering():
    o = grid(6); bm = edit(o, 'EDGE'); bm.edges.ensure_lookup_table()
    e = min((e for e in bm.edges if all(abs(v.co.y) < 1e-4 for v in e.verts)), key=lambda e: abs(sum(v.co.x for v in e.verts)))
    e.select = True; bm.select_history.add(e); bmesh.update_edit_mesh(o.data)
    bpy.ops.mesh.loop_multi_select(ring=True); a = sig(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.loop_multi_select(ring=False); return [a, sig(o)]
def attr_set():
    o = cube(); o.data.attributes.new('fv', 'FLOAT', 'POINT'); o.data.attributes.new('col', 'FLOAT_COLOR', 'CORNER'); o.data.attributes.active = o.data.attributes['fv']
    bm = edit(o, 'VERT'); sel_verts(bm, lambda v: v.co.x > 0); bmesh.update_edit_mesh(o.data)
    bpy.ops.mesh.attribute_set(value_float=2.5); o.data.attributes.active = o.data.attributes['col']; bpy.ops.mesh.attribute_set(value_color=(0.2, 0.4, 0.6, 1.0))
    bpy.ops.object.mode_set(mode='OBJECT'); a = o.data.attributes
    return [round(sum(d.value for d in a['fv'].data), 3) + 0.0, r3(tuple(sum(d.color[i] for d in a['col'].data) for i in range(3)))]
for n, f in (('vconnect_path', vconnect_path), ('vconnect_concave', vconnect_concave), ('offset_slide', offset_slide), ('loop_region', loop_region), ('split_by_edges', split_by_edges),
             ('shape_prop', shape_prop), ('blend_shape', blend_shape), ('collapse', collapse), ('merges', merges), ('sel_axis', sel_axis), ('sel_ungrouped', sel_ungrouped),
             ('fill_beauty', fill_beauty), ('customdata', customdata), ('short_path', short_path), ('sim_region', sim_region), ('attr_set', attr_set)):
    case(n, f)
out('OPS_DONE')
