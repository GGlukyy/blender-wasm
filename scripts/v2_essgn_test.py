# Lov chyb (4. 12.): přibalené Essentials GN assety (Smooth by Angle, Shade Auto Smooth) vs desktop 5.3.0.
import bpy, sys
def out(*a): print(*a); sys.stdout.flush()
C = bpy.context
def go():
    res = {}
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12); o = C.object
    try:
        bpy.ops.object.shade_auto_smooth(angle=0.6)
        res['auto_smooth_mods'] = [(m.type, m.node_group.name.split('.')[0] if m.node_group else None) for m in o.modifiers]
        e = o.evaluated_get(C.evaluated_depsgraph_get()); m = e.to_mesh()
        a = m.attributes.get('sharp_edge'); res['sharp_edges'] = sum(1 for d in a.data if d.value) if a else 'none'
        res['smooth_faces'] = sum(1 for p in m.polygons if p.use_smooth); e.to_mesh_clear()
    except Exception as ex: res['auto_smooth'] = 'ERR ' + str(ex)[-120:].replace('\n', ' ')
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=0.6); res['by_angle_sharp'] = sum(1 for d in o.data.attributes['sharp_edge'].data if d.value) if 'sharp_edge' in o.data.attributes else 'none'
    except Exception as ex: res['by_angle'] = 'ERR ' + str(ex)[-120:].replace('\n', ' ')
    for k in sorted(res): out('OPS v2essgn', k, res[k])
    out('OPS_DONE')
if bpy.app.background: go()
else: bpy.app.timers.register(lambda: (go(), None)[1], first_interval=2.0)
