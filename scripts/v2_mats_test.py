# Lov chyb (4. 12.): materiálové sloty vs desktop 5.3.0: slot add + assign v edit módu, select by material, copy to selected,
# remove unused slots, orphans purge (data.orphans_purge), material index po separate by material.
import bpy, sys
def out(*a): print(*a); sys.stdout.flush()
C = bpy.context
def go():
    res = {}
    try:
        for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
        for m in list(bpy.data.materials): bpy.data.materials.remove(m)
        bpy.ops.mesh.primitive_cube_add(); a = C.object
        mats = [bpy.data.materials.new('K%d' % i) for i in range(3)]
        for m in mats: a.data.materials.append(m)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
        for p in a.data.polygons: p.select = p.normal.z > 0.5
        bpy.ops.object.mode_set(mode='EDIT'); a.active_material_index = 1; bpy.ops.object.material_slot_assign()
        bpy.ops.mesh.select_all(action='DESELECT'); a.active_material_index = 1; bpy.ops.object.material_slot_select()
        bpy.ops.object.mode_set(mode='OBJECT')
        res['assign'] = sorted(p.material_index for p in a.data.polygons); res['select'] = sum(p.select for p in a.data.polygons)
        bpy.ops.object.material_slot_remove_unused(); res['unused_removed'] = [s.material.name for s in a.material_slots]
        bpy.ops.mesh.primitive_monkey_add(location=(3, 0, 0)); b = C.object
        bpy.ops.object.select_all(action='DESELECT'); b.select_set(True); a.select_set(True); C.view_layer.objects.active = a
        bpy.ops.object.material_slot_copy(); res['copy'] = [s.material.name for s in b.material_slots]
        bpy.ops.object.select_all(action='DESELECT'); a.select_set(True); C.view_layer.objects.active = a
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.separate(type='MATERIAL'); bpy.ops.object.mode_set(mode='OBJECT')
        res['separate'] = sorted((len(o.data.polygons), o.active_material.name) for o in bpy.data.objects if o.type == 'MESH' and o != b)
        bpy.data.materials.new('Orphan'); n0 = len(bpy.data.materials)
        bpy.ops.outliner.orphans_purge(do_recursive=True); res['purge'] = (n0, len(bpy.data.materials))
    except Exception as e: res['err'] = 'ERR ' + str(e)[-120:].replace('\n', ' ')
    for k in sorted(res): out('OPS v2mats', k, res[k])
    out('OPS_DONE')
if bpy.app.background: go()
else: bpy.app.timers.register(lambda: (go(), None)[1], first_interval=2.0)
