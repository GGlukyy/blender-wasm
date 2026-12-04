# Lov chyb (4. 12.): Quick Fur (přibalené Essentials node assety) + hair curves → particle převod vs desktop 5.3.0.
import bpy, sys
def out(*a): print(*a); sys.stdout.flush()
C = bpy.context
def go():
    res = {}
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8); s = C.object
    try:
        bpy.ops.object.quick_fur(density='LOW', length=0.2)
        cu = [o for o in bpy.data.objects if o.type == 'CURVES'][0]
        res['fur_mods'] = sorted(m.node_group.name.split('.')[0] for m in cu.modifiers if m.type == 'NODES' and m.node_group)
        e = cu.evaluated_get(C.evaluated_depsgraph_get())
        g = e.evaluated_geometry() if hasattr(e, 'evaluated_geometry') else None
        n = len(e.data.points); res['fur_orig_points'] = len(cu.data.points)
        res['fur_eval'] = (len(g.curves.points), len(g.curves.curves)) if g and g.curves else ('nogeom', n)
        res['assets_ngroups'] = len([ng for ng in bpy.data.node_groups if ng.library or ng.asset_data is not None or True])
    except Exception as ex: res['fur'] = 'ERR ' + str(ex)[-150:].replace('\n', ' ')
    for k in sorted(res): out('OPS v2fur', k, res[k])
    out('OPS_DONE')
    if not bpy.app.background: pass
if bpy.app.background: go()
else: bpy.app.timers.register(lambda: (go(), None)[1], first_interval=2.0)
