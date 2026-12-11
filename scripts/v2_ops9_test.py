# Hunt (11. 12.): interactive modeling transforms (auto-merge, mesh X-mirror, vert slide, proportional falloffs, to sphere, shear, push/pull, shrink/fatten, bend-free tools, snap to vertex, origin_set) = desktop 5.3.0 (-b, DESK: scripts/v2_ops9_desk.txt).
# Počty + střed/max = desktop 5.3.0 (DESK=1 → scripts/v2_mod3_desk.txt).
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
    try: wipe(); sc.frame_set(1); out('OPS v2ops9', name, fn())
    except Exception as e: out('OPS v2ops9', name, 'ERR', type(e).__name__, str(e)[:60])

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
def automerge():
    o = grid(4); bm = edit(o, 'VERT'); ts.use_mesh_automerge = True; ts.double_threshold = 0.01
    sel_verts(bm, lambda v: abs(v.co.x - 1) < 1e-4 and abs(v.co.y - 1) < 1e-4); bmesh.update_edit_mesh(o.data)
    bpy.ops.transform.translate(value=(-0.5, 0, 0)); r = sig(o); reset(); return r
def automerge_split():
    o = grid(4); bm = edit(o, 'VERT'); ts.use_mesh_automerge = True; ts.use_mesh_automerge_and_split = True
    sel_verts(bm, lambda v: abs(v.co.x - 1) < 1e-4 and abs(v.co.y) < 0.6); bmesh.update_edit_mesh(o.data)
    bpy.ops.transform.translate(value=(-0.5, 0.25, 0)); r = sig(o); ts.use_mesh_automerge_and_split = False; reset(); return r
def mirrorx():
    bpy.ops.mesh.primitive_monkey_add(); o = bpy.context.object; o.data.use_mirror_x = True; bm = edit(o, 'VERT')
    sel_verts(bm, lambda v: v.co.x > 0.5); bmesh.update_edit_mesh(o.data)
    bpy.ops.transform.translate(value=(0.2, 0.1, 0.3)); bpy.ops.transform.resize(value=(1.3, 1.0, 0.8)); return sig(o)
def mirrorx_topo():
    bpy.ops.mesh.primitive_monkey_add(); o = bpy.context.object; o.data.use_mirror_x = True; o.data.use_mirror_topology = True; bm = edit(o, 'VERT')
    sel_verts(bm, lambda v: v.co.x > 0.6); bmesh.update_edit_mesh(o.data)
    bpy.ops.transform.rotate(value=0.4, orient_axis='Z'); return sig(o)
def vslide():
    o = grid(4); bm = edit(o, "VERT"); sel_verts(bm, lambda v: abs(v.co.x) < 1e-4 and abs(v.co.y) < 1e-4); bmesh.update_edit_mesh(o.data)
    bpy.ops.transform.vert_slide(value=0.4); return sig(o)
def eslide_even():
    o = grid(4); bm = edit(o, "EDGE")
    for e in bm.edges: e.select = all(abs(v.co.x) < 1e-4 for v in e.verts)
    bm.select_flush_mode(); bmesh.update_edit_mesh(o.data)
    bpy.ops.transform.edge_slide(value=0.6, use_even=True, flipped=True); return sig(o)
def prop(falloff, conn=False):
    def f():
        o = grid(8); bm = edit(o, 'VERT'); sel_verts(bm, lambda v: v.co.length < 0.2); bmesh.update_edit_mesh(o.data)
        bpy.ops.transform.translate(value=(0, 0, 1), use_proportional_edit=True, proportional_edit_falloff=falloff, proportional_size=1.3, use_proportional_connected=conn)
        r = sig(o); reset(); return r
    return f
def tosphere():
    bpy.ops.mesh.primitive_cube_add(); o = bpy.context.object; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.subdivide(number_cuts=3); bpy.ops.transform.tosphere(value=0.8); return sig(o)
def shear():
    bpy.ops.mesh.primitive_cube_add(); o = bpy.context.object; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.transform.shear(value=0.5, orient_axis='Z', orient_axis_ortho='X'); return sig(o)
def pushpull():
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2); o = bpy.context.object; bm = edit(o, 'VERT'); sel_verts(bm, lambda v: v.co.z > 0.3); bmesh.update_edit_mesh(o.data)
    bpy.ops.transform.push_pull(value=0.3); return sig(o)
def shrinkfat():
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6); o = bpy.context.object; bm = edit(o, 'FACE')
    for f in bm.faces: f.select = f.calc_center_median().x > 0
    bm.select_flush_mode(); bmesh.update_edit_mesh(o.data)
    bpy.ops.transform.shrink_fatten(value=0.25, use_even_offset=True); return sig(o)
def snapvert():
    bpy.ops.mesh.primitive_cube_add(); c = bpy.context.object; bpy.ops.mesh.primitive_ico_sphere_add(location=(3.1, 0.7, 0.2), radius=0.3); s = bpy.context.object
    ts.use_snap = True; ts.snap_elements = {'VERTEX'}; ts.snap_target = 'CLOSEST'
    bpy.ops.transform.translate(value=(-1.9, 0.3, 0.7), snap=True, snap_elements={'VERTEX'}, snap_target='CLOSEST', snap_point=(1, 1, 1))
    r = r3(s.location); reset(); return r
def origin():
    bpy.ops.mesh.primitive_monkey_add(location=(1, 2, 3)); o = bpy.context.object; o.rotation_euler = (0.3, 0.2, 0.1); bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    a = []
    for t in ('ORIGIN_GEOMETRY', 'ORIGIN_CENTER_OF_MASS', 'ORIGIN_CENTER_OF_VOLUME', 'GEOMETRY_ORIGIN'):
        bpy.ops.object.origin_set(type=t, center='MEDIAN'); a.append(r3(o.location))
    bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS'); a.append(r3(o.location)); return a
def skinresize():
    o = grid(3); bpy.ops.object.modifier_add(type='SKIN'); bm = edit(o, 'VERT'); sel_verts(bm, lambda v: v.co.x > 0); bmesh.update_edit_mesh(o.data)
    bpy.ops.transform.skin_resize(value=(1.5, 0.7, 1)); bpy.ops.object.mode_set(mode='OBJECT')
    return [round(sum(d.radius[0] + 2 * d.radius[1] for d in o.data.skin_vertices[0].data), 3) + 0.0] + stat(o)[:2]
def bevel_wt():
    bpy.ops.mesh.primitive_cube_add(); o = bpy.context.object; bm = edit(o, 'EDGE')
    for e in list(bm.edges)[:4]: e.select = True
    bmesh.update_edit_mesh(o.data); bpy.ops.transform.edge_bevelweight(value=0.7); bpy.ops.transform.edge_crease(value=0.4); bpy.ops.object.mode_set(mode='OBJECT')
    a = o.data.attributes; return [round(sum(d.value for d in a['bevel_weight_edge'].data), 3) + 0.0, round(sum(d.value for d in a['crease_edge'].data), 3) + 0.0]
for n, f in (('automerge', automerge), ('automerge_split', automerge_split), ('mirrorx', mirrorx), ('mirrorx_topo', mirrorx_topo), ('vslide', vslide), ('eslide_even', eslide_even),
             ('prop_smooth', prop('SMOOTH')), ('prop_sphere', prop('SPHERE')), ('prop_root', prop('ROOT')), ('prop_sharp', prop('SHARP')), ('prop_linear', prop('LINEAR')),
             ('prop_const', prop('CONSTANT')), ('prop_isq', prop('INVERSE_SQUARE')), ('prop_conn', prop('SMOOTH', True)),
             ('tosphere', tosphere), ('pushpull', pushpull), ('shrinkfat', shrinkfat), ('snapvert', snapvert), ('origin', origin), ('skinresize', skinresize), ('bevel_wt', bevel_wt)):
    case(n, f)
out('OPS_DONE')
