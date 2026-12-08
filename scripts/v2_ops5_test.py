# Lov chyb (8. 12.): edit-mode ops mimo ostatní testy (subdivide_edgering, vert_connect_nonplanar, loop_multi_select, rotate_normal, mark_freestyle, drivers) = desktop 5.3.0.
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
    try: wipe(); sc.frame_set(1); out('OPS v2ops5', name, fn())
    except Exception as e: out('OPS v2ops5', name, 'ERR', type(e).__name__, str(e)[:60])

import bmesh
def sig(o):
    bpy.ops.object.mode_set(mode='OBJECT'); me = o.data
    return [len(me.vertices), len(me.edges), len(me.polygons), round(sum(v.co.x + 2 * v.co.y + 3 * v.co.z for v in me.vertices), 3) + 0.0,
            sum(1 for v in me.vertices if v.select), sum(1 for e in me.edges if e.select), sum(1 for p in me.polygons if p.select)]
def edit(o, mode='EDGE'):
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type=mode); bpy.ops.mesh.select_all(action='DESELECT')
    return bmesh.from_edit_mesh(o.data)
def edgering():
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, end_fill_type='NOTHING'); o = bpy.context.object; bm = edit(o)
    for e in bm.edges:
        if abs(e.verts[0].co.z) > 0.9 and abs(e.verts[1].co.z) > 0.9: e.select = True
    bmesh.update_edit_mesh(o.data); bpy.ops.mesh.bridge_edge_loops(number_cuts=0)
    bpy.ops.mesh.select_all(action='DESELECT'); bm = bmesh.from_edit_mesh(o.data); bm.edges.ensure_lookup_table()
    for e in bm.edges:
        if abs(e.verts[0].co.z) > 0.9 and abs(e.verts[1].co.z) > 0.9: e.select = True
    bmesh.update_edit_mesh(o.data); bpy.ops.mesh.select_more()
    a = len([e for e in bmesh.from_edit_mesh(o.data).edges if e.select])
    return [a] + sig(o)
def edgering2():
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=4, y_subdivisions=4, size=2); o = bpy.context.object; bm = edit(o)
    for e in bm.edges:
        if abs(e.verts[0].co.y + 1) < 0.01 or abs(e.verts[0].co.y - 1) < 0.01:
            if abs(e.verts[1].co.y - e.verts[0].co.y) < 0.01: e.select = True
    bmesh.update_edit_mesh(o.data); bpy.ops.mesh.subdivide_edgering(number_cuts=2, interpolation='SURFACE', smoothness=1.0, profile_shape='SMOOTH')
    return sig(o)
def nonplanar():
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=3, y_subdivisions=3, size=2); o = bpy.context.object
    for v in o.data.vertices: v.co.z = 0.3 * math.sin(v.co.x * 3) * v.co.y
    bm = edit(o, 'FACE')
    for f in bm.faces: f.select = True
    bmesh.update_edit_mesh(o.data); bpy.ops.mesh.vert_connect_nonplanar(angle_limit=0.2); return sig(o)
def rotnormal():
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=4); o = bpy.context.object; bm = edit(o, 'VERT')
    for v in bm.verts: v.select = v.co.z > 0
    bmesh.update_edit_mesh(o.data); bpy.ops.transform.rotate_normal(value=0.7, orient_axis='Y'); bpy.ops.object.mode_set(mode='OBJECT')
    cn = o.data.corner_normals; n = len(cn)
    return [round(sum(c.vector[i] for c in cn) / n, 4) + 0.0 for i in range(3)] + [o.data.has_custom_normals]
def freestyle():
    bpy.ops.mesh.primitive_cube_add(); o = bpy.context.object; bm = edit(o)
    for e in list(bm.edges)[:5]: e.select = True
    bmesh.update_edit_mesh(o.data); bpy.ops.mesh.mark_freestyle_edge(clear=False); bpy.ops.object.mode_set(mode='OBJECT')
    return [sum(1 for e in bmesh.new().edges) if False else sum(1 for a in o.data.attributes if a.name=='freestyle_edge')] + [(sum(1 for d in o.data.attributes['freestyle_edge'].data if d.value) if 'freestyle_edge' in o.data.attributes else -1)]
def drivers():
    bpy.ops.mesh.primitive_cube_add(); o = bpy.context.object; bpy.ops.object.empty_add(location=(2, 0, 0)); t = bpy.context.object; t.rotation_euler.z = 0.5
    fc = o.driver_add('location', 0).driver; fc.type = 'SCRIPTED'; v = fc.variables.new(); v.name = 'x'; v.targets[0].id = t; v.targets[0].data_path = 'location.x'
    fc.expression = 'x * 2 + sin(1.0) + max(x, 3)'
    f2 = o.driver_add('scale', 1).driver; f2.type = 'AVERAGE'; v2 = f2.variables.new(); v2.name = 'r'; v2.type = 'TRANSFORMS'; v2.targets[0].id = t; v2.targets[0].transform_type = 'ROT_Z'
    f3 = o.driver_add('location', 2).driver; f3.type = 'SUM'; v3 = f3.variables.new(); v3.type = 'SINGLE_PROP'; v3.targets[0].id = t; v3.targets[0].data_path = 'rotation_euler[2]'
    t.location.x = 3; bpy.context.view_layer.update(); bpy.context.scene.frame_set(2); return [r3(tuple(o.location)), r3(tuple(o.scale))]
for n, f in (('edgering', edgering), ('edgering2', edgering2), ('nonplanar', nonplanar), ('rotnormal', rotnormal), ('freestyle', freestyle), ('drivers', drivers)):
    case(n, f)
out('OPS_DONE')
