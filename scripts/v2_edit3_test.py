# Lov chyb (29. 11.): edit-mode operátory mimo journey — screw, beautify, decimate, unsubdivide, offset edge loops,
# wireframe, intersect (knife), intersect boolean, edge rotate, extrude repeat, sort elements, vert connect,
# triangulate (beauty), dissolve degenerate, smooth laplacian, blend from shape. Počty + střed/max = desktop 5.3.0.
import bpy, bmesh, sys
def out(*a): print(*a); sys.stdout.flush()
def r3(v): return tuple(round(x, 3) + 0.0 for x in v)
sc = bpy.context.scene
def wipe():
    if bpy.context.object and bpy.context.object.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for d in list(bpy.data.meshes): bpy.data.meshes.remove(d)
def stat(o):
    if o.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
    me = o.data; vs = [v.co for v in me.vertices]; n = len(vs)
    return [n, len(me.edges), len(me.polygons), r3(tuple(sum(v[i] for v in vs) / n for i in range(3))), r3(tuple(max(v[i] for v in vs) for i in range(3)))]
def edit(o, mode='VERT', sel=True):
    bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type=mode)
    bpy.ops.mesh.select_all(action='SELECT' if sel else 'DESELECT')
def case(name, fn):
    try: wipe(); out('OPS v2ed3', name, fn())
    except Exception as e: out('OPS v2ed3', name, 'ERR', type(e).__name__, str(e)[:70])

def screw():
    bpy.ops.mesh.primitive_circle_add(vertices=8, radius=0.3, location=(1, 0, 0)); o = bpy.context.object
    o.data.vertices.foreach_set('select', [i == 0 for i in range(8)]); edit(o, sel=False); bpy.ops.object.mode_set(mode='OBJECT')
    o.data.vertices[0].select = True; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.delete(type='VERT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.screw(steps=12, turns=2, center=(0, 0, 0), axis=(0, 0, 1)); return stat(o)
def beautify():
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6); o = bpy.context.object
    edit(o); bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.mesh.beautify_fill(); return stat(o)
def decimate():
    bpy.ops.mesh.primitive_monkey_add(); o = bpy.context.object
    edit(o); bpy.ops.mesh.decimate(ratio=0.3); return stat(o)
def unsubdivide():
    bpy.ops.mesh.primitive_cube_add(); o = bpy.context.object
    edit(o); bpy.ops.mesh.subdivide(number_cuts=3); bpy.ops.mesh.unsubdivide(iterations=2); return stat(o)
def offset_loops():
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=4, y_subdivisions=4); o = bpy.context.object
    edit(o, 'EDGE', False); bpy.ops.object.mode_set(mode='OBJECT')
    for e in o.data.edges:
        a, b = (o.data.vertices[i].co for i in e.vertices)
        e.select = abs(a.x) < 1e-4 and abs(b.x) < 1e-4
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.offset_edge_loops(); return stat(o)
def wireframe():
    bpy.ops.mesh.primitive_cube_add(); o = bpy.context.object
    edit(o, 'FACE'); bpy.ops.mesh.wireframe(thickness=0.1); return stat(o)
def intersect():
    bpy.ops.mesh.primitive_cube_add(); o = bpy.context.object
    edit(o); bpy.ops.mesh.primitive_cube_add(size=1, location=(0.7, 0.7, 0.7)); bpy.ops.mesh.intersect(mode='SELECT_UNSELECT'); return stat(o)
def intersect_bool():
    bpy.ops.mesh.primitive_cube_add(); o = bpy.context.object
    edit(o, sel=False); bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.8, location=(0.8, 0, 0))
    bpy.ops.mesh.intersect_boolean(operation='DIFFERENCE', solver='EXACT'); return stat(o)
def edge_rotate():
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=3, y_subdivisions=3); o = bpy.context.object
    edit(o, 'EDGE', False); bpy.ops.object.mode_set(mode='OBJECT')
    for e in o.data.edges:
        a, b = (o.data.vertices[i].co for i in e.vertices)
        e.select = abs(a.y - b.y) < 1e-4 and abs(a.y) < 0.5 and max(a.x, b.x) < 0.5
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.edge_rotate(use_ccw=False); return stat(o)
def extrude_repeat():
    bpy.ops.mesh.primitive_plane_add(); o = bpy.context.object
    edit(o, 'FACE'); bpy.ops.mesh.extrude_repeat(steps=5, offset=(0, 0, 0.4), scale_offset=0.9); return stat(o)
def sort_elements():
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2); o = bpy.context.object
    sc.cursor.location = (0.3, 0.2, 0.9); edit(o); bpy.ops.mesh.sort_elements(type='CURSOR_DISTANCE', elements={'VERT'}); bpy.ops.object.mode_set(mode='OBJECT')
    sc.cursor.location = (0, 0, 0); return stat(o) + [r3(o.data.vertices[0].co), r3(o.data.vertices[-1].co)]
def vert_connect():
    bpy.ops.mesh.primitive_cube_add(); o = bpy.context.object
    edit(o, 'VERT', False); bpy.ops.object.mode_set(mode='OBJECT')
    for v in o.data.vertices: v.select = tuple(v.co) in ((1, 1, 1), (-1, -1, 1))
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.vert_connect(); return stat(o)
def triangulate():
    bpy.ops.mesh.primitive_cylinder_add(vertices=10); o = bpy.context.object
    edit(o, 'FACE'); bpy.ops.mesh.quads_convert_to_tris(quad_method='BEAUTY', ngon_method='BEAUTY'); return stat(o)
def dissolve_degen():
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=6, y_subdivisions=6); o = bpy.context.object
    for v in o.data.vertices:
        if v.co.x > 0.5: v.co.x = 1.0
    edit(o); bpy.ops.mesh.dissolve_degenerate(threshold=0.01); return stat(o)
def smooth_lap():
    bpy.ops.mesh.primitive_monkey_add(); o = bpy.context.object
    edit(o); bpy.ops.mesh.vertices_smooth_laplacian(repeat=3, lambda_factor=1.0); return stat(o)
def blend_shape():
    bpy.ops.mesh.primitive_cube_add(); o = bpy.context.object
    o.shape_key_add(name='Basis'); k = o.shape_key_add(name='K')
    for p in k.data: p.co *= 2.0
    o.active_shape_key_index = 0
    edit(o); bpy.ops.mesh.blend_from_shape(shape='K', blend=0.5, add=False); bpy.ops.object.mode_set(mode='OBJECT')
    return stat(o)

for n, f in (('screw', screw), ('beautify', beautify), ('decimate', decimate), ('unsubdivide', unsubdivide),
             ('offset_loops', offset_loops), ('wireframe', wireframe), ('intersect', intersect), ('intersect_bool', intersect_bool),
             ('edge_rotate', edge_rotate), ('extrude_repeat', extrude_repeat), ('sort_elements', sort_elements),
             ('vert_connect', vert_connect), ('triangulate', triangulate), ('dissolve_degen', dissolve_degen),
             ('smooth_lap', smooth_lap), ('blend_shape', blend_shape)):
    case(n, f)
out('OPS_DONE')
