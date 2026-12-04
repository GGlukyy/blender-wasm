# Lov chyb (4. 12.): běžné modelovací operátory vs desktop 5.3.0: bisect, symmetrize, merge by distance, recalculate normals,
# origin set (3 typy), apply transform, parent keep transform, make links data, duplicates make real.
import bpy, sys, bmesh
def out(*a): print(*a); sys.stdout.flush()
C = bpy.context
def clean():
    if C.object and C.object.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
def msig(o):
    m = o.data; s = [0.0] * 3
    for v in m.vertices:
        for i in range(3): s[i] += v.co[i]
    return (len(m.vertices), len(m.polygons)) + tuple(round(x, 3) for x in s)
def osig(o): return tuple(round(x, 3) for x in tuple(o.location) + tuple(o.rotation_euler) + tuple(o.scale))
def edit(fn):
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); fn(); bpy.ops.object.mode_set(mode='OBJECT')
def t_bisect():
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8); o = C.object
    edit(lambda: bpy.ops.mesh.bisect(plane_co=(0, 0, 0.2), plane_no=(0.3, 0, 1), clear_inner=True, use_fill=True)); return msig(o)
def t_symm():
    bpy.ops.mesh.primitive_monkey_add(location=(0.3, 0, 0)); o = C.object; o.location = (0, 0, 0)
    for v in o.data.vertices: v.co.x += 0.3
    edit(lambda: bpy.ops.mesh.symmetrize(direction='POSITIVE_X')); return msig(o)
def t_merge():
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=10, y_subdivisions=10); o = C.object
    edit(lambda: (bpy.ops.mesh.duplicate(), bpy.ops.mesh.select_all(action='SELECT'), bpy.ops.mesh.remove_doubles(threshold=0.001))); return msig(o)
def t_normals():
    bpy.ops.mesh.primitive_cube_add(); o = C.object
    edit(lambda: (bpy.ops.mesh.flip_normals(), bpy.ops.mesh.normals_make_consistent(inside=False)))
    return tuple(round(sum(p.normal[i] * p.center[i] for p in o.data.polygons), 3) for i in range(3))
def t_origin(kind):
    def f():
        bpy.ops.mesh.primitive_monkey_add(location=(1, 2, 3), rotation=(0.3, 0.2, 0.1)); o = C.object
        for v in o.data.vertices: v.co.x += 0.5 * v.co.z * v.co.z
        bpy.ops.object.origin_set(type=kind); return osig(o) + msig(o)
    return f
def t_apply():
    bpy.ops.mesh.primitive_cube_add(location=(1, 0, 0), rotation=(0.4, 0, 0.7), scale=(1, 2, 3)); o = C.object
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True); return osig(o) + msig(o)
def t_parent():
    bpy.ops.mesh.primitive_cube_add(location=(2, 0, 0), rotation=(0, 0, 0.5), scale=(2, 1, 1)); p = C.object
    bpy.ops.mesh.primitive_cube_add(location=(0, 3, 1), scale=(0.5, 0.5, 0.5)); c = C.object
    bpy.ops.object.select_all(action='DESELECT'); c.select_set(True); p.select_set(True); C.view_layer.objects.active = p
    bpy.ops.object.parent_set(type='OBJECT', keep_transform=True); C.view_layer.update()
    return tuple(round(x, 3) for x in c.matrix_world.translation) + osig(c)
def t_links():
    bpy.ops.mesh.primitive_monkey_add(); a = C.object; bpy.ops.mesh.primitive_cube_add(location=(3, 0, 0)); b = C.object
    bpy.ops.object.select_all(action='DESELECT'); b.select_set(True); a.select_set(True); C.view_layer.objects.active = a
    bpy.ops.object.make_links_data(type='OBDATA'); return (b.data == a.data, len(b.data.vertices))
def t_dupli():
    bpy.ops.mesh.primitive_plane_add(size=2); p = C.object; bpy.ops.mesh.primitive_cube_add(size=0.2); c = C.object; c.parent = p
    p.instance_type = 'VERTS'; bpy.ops.object.select_all(action='DESELECT'); p.select_set(True); C.view_layer.objects.active = p
    bpy.ops.object.duplicates_make_real(); C.view_layer.update()
    obs = [o for o in bpy.data.objects if o.type == 'MESH']
    return (len(obs), round(sum(o.matrix_world.translation.x + 2 * o.matrix_world.translation.y for o in obs), 3))
V = [('bisect', t_bisect), ('symmetrize', t_symm), ('merge', t_merge), ('normals', t_normals), ('origin_geom', t_origin('ORIGIN_GEOMETRY')),
     ('origin_mass', t_origin('ORIGIN_CENTER_OF_MASS')), ('origin_volume', t_origin('ORIGIN_CENTER_OF_VOLUME')), ('apply', t_apply),
     ('parent', t_parent), ('links', t_links), ('dupli_real', t_dupli)]
def go():
    res = {}
    for tag, fn in V:
        clean()
        try: res[tag] = fn()
        except Exception as e: res[tag] = 'ERR ' + str(e)[-120:].replace('\n', ' ')
    clean()
    for tag, _ in V: out('OPS v2model', tag, res[tag])
    out('OPS_DONE')
if bpy.app.background: go()
else: bpy.app.timers.register(lambda: (go(), None)[1], first_interval=2.0)
