# Lov chyb (4. 12.): kolekce vs desktop 5.3.0: přesun/link do kolekce (API), collection_instance_add + make real,
# exclude/hide v view layer (počet viditelných v depsgraph), collection.objects_remove_all, render visibility.
import bpy, sys
def out(*a): print(*a); sys.stdout.flush()
C = bpy.context
def go():
    res = {}
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections): bpy.data.collections.remove(c)
    try:
        for i in range(4): bpy.ops.mesh.primitive_cube_add(location=(i * 2, 0, 0), size=0.5)
        bpy.ops.object.select_all(action='DESELECT'); objs = list(bpy.data.objects)
        for o in objs[:2]: o.select_set(True)
        C.view_layer.objects.active = objs[0]
        A = bpy.data.collections.new('K1A'); C.scene.collection.children.link(A)
        for o in objs[:2]: A.objects.link(o); C.scene.collection.objects.unlink(o); res['move'] = (len(A.objects), len(C.scene.collection.objects))
        bpy.ops.object.select_all(action='DESELECT'); objs[2].select_set(True); C.view_layer.objects.active = objs[2]
        B = bpy.data.collections.new('K1B'); C.scene.collection.children.link(B); B.objects.link(objs[2])
        res['link'] = (len(bpy.data.collections['K1B'].objects), len(objs[2].users_collection))
        bpy.ops.object.collection_instance_add(collection='K1A', location=(0, 5, 0)); inst = C.object
        res['instance'] = (inst.instance_type, inst.instance_collection.name)
        dg = C.evaluated_depsgraph_get(); res['dg_instances'] = sum(1 for i in dg.object_instances if i.is_instance)
        C.view_layer.layer_collection.children['K1A'].exclude = True; C.view_layer.update()
        res['exclude_visible'] = len([o for o in C.view_layer.objects if o.visible_get()])
        C.view_layer.layer_collection.children['K1A'].exclude = False
        bpy.ops.object.select_all(action='DESELECT'); inst.select_set(True); C.view_layer.objects.active = inst
        bpy.ops.object.duplicates_make_real(); res['make_real'] = len([o for o in bpy.data.objects if o.type == 'MESH'])
        A.hide_render = True; res['hide_render'] = sorted(c.name for c in bpy.data.collections if c.hide_render)
    except Exception as e: res['err'] = 'ERR ' + str(e)[-120:].replace('\n', ' ')
    for k in sorted(res): out('OPS v2coll', k, res[k])
    out('OPS_DONE')
if bpy.app.background: go()
else: bpy.app.timers.register(lambda: (go(), None)[1], first_interval=2.0)
