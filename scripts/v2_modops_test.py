# Lov chyb (4. 12.): operátory nad modifikátory vs desktop 5.3.0: modifier_apply (pořadí), apply as shape key, copy_to_selected,
# modifier_move_to_index, object.convert (mesh, keep original), modifier_set_active + apply all (object.convert).
import bpy, sys
def out(*a): print(*a); sys.stdout.flush()
C = bpy.context
def msig(o):
    s = [0.0] * 3
    for v in o.data.vertices:
        for i in range(3): s[i] += v.co[i]
    return (len(o.data.vertices),) + tuple(round(x, 3) + 0.0 for x in s)
def go():
    res = {}
    try:
        for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
        bpy.ops.mesh.primitive_cube_add(); o = C.object
        o.modifiers.new('B', 'BEVEL').width = 0.2; o.modifiers.new('S', 'SUBSURF').levels = 1; o.modifiers.new('T', 'SIMPLE_DEFORM').angle = 0.6
        bpy.ops.object.modifier_move_to_index(modifier='T', index=0); res['order'] = [m.name for m in o.modifiers]
        bpy.ops.object.modifier_apply(modifier='T'); res['apply_first'] = msig(o)
        bpy.ops.mesh.primitive_monkey_add(location=(3, 0, 0)); t = C.object
        bpy.ops.object.select_all(action='DESELECT'); t.select_set(True); o.select_set(True); C.view_layer.objects.active = o
        bpy.ops.object.modifier_copy_to_selected(modifier='B'); res['copy'] = [m.type for m in t.modifiers]
        bpy.ops.object.select_all(action='DESELECT'); t.select_set(True); C.view_layer.objects.active = t
        w = t.modifiers.new('W', 'WAVE'); w.height = 0.3
        bpy.ops.object.modifier_apply_as_shapekey(modifier='W', keep_modifier=False)
        res['as_shape'] = [k.name for k in t.data.shape_keys.key_blocks] if t.data.shape_keys else None
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); C.view_layer.objects.active = o
        bpy.ops.object.convert(target='MESH', keep_original=True); n = C.object
        res['convert'] = (n != o, len(n.modifiers), msig(n), len(o.modifiers))
    except Exception as e: res['err'] = 'ERR ' + str(e)[-120:].replace('\n', ' ')
    for k in sorted(res): out('OPS v2modops', k, res[k])
    out('OPS_DONE')
if bpy.app.background: go()
else: bpy.app.timers.register(lambda: (go(), None)[1], first_interval=2.0)
