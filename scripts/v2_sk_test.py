# Lov chyb (4. 12.): shape key operátory vs desktop 5.3.0: add + new from mix, mirror, join_shapes, shape_key_move, apply mix (remove all, apply_mix).
import bpy, sys
def out(*a): print(*a); sys.stdout.flush()
C = bpy.context
def ksig(o):
    return tuple((k.name, round(sum(p.co.x + 2 * p.co.y + 3 * p.co.z for p in k.data), 3)) for k in o.data.shape_keys.key_blocks) if o.data.shape_keys else ()
def go():
    res = {}
    try:
        for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
        bpy.ops.mesh.primitive_monkey_add(); o = C.object
        bpy.ops.object.shape_key_add(from_mix=False); k1 = o.shape_key_add(name='K1', from_mix=False)
        for p in k1.data: p.co.x += 0.2 * max(0, p.co.x)
        k1.value = 0.7; o.active_shape_key_index = 1
        bpy.ops.object.shape_key_add(from_mix=True); res['from_mix'] = ksig(o)
        o.active_shape_key_index = 1; bpy.ops.object.shape_key_mirror(use_topology=False); res['mirror'] = ksig(o)
        bpy.ops.object.shape_key_move(type='TOP'); res['move'] = [k.name for k in o.data.shape_keys.key_blocks]
        bpy.ops.mesh.primitive_monkey_add(location=(3, 0, 0)); t = C.object
        for v in t.data.vertices: v.co.z += 0.3 * v.co.x
        bpy.ops.object.select_all(action='DESELECT'); t.select_set(True); o.select_set(True); C.view_layer.objects.active = o
        bpy.ops.object.join_shapes(); res['join'] = ksig(o)
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
        for k in o.data.shape_keys.key_blocks: k.value = 0.5
        bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
        res['apply_mix'] = round(sum(v.co.x + 2 * v.co.y + 3 * v.co.z for v in o.data.vertices), 3)
    except Exception as e: res['err'] = 'ERR ' + str(e)[-120:].replace('\n', ' ')
    for k in sorted(res): out('OPS v2sk', k, res[k])
    out('OPS_DONE')
if bpy.app.background: go()
else: bpy.app.timers.register(lambda: (go(), None)[1], first_interval=2.0)
