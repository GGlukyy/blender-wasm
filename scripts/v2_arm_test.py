# Lov chyb (4. 12.): armatura edit/pose vs desktop 5.3.0: subdivide, symmetrize, calculate_roll, switch_direction, pose copy/paste flipped,
# apply pose as rest. Podpis = počet kostí + součty head/tail/roll.
import bpy, sys, math
def out(*a): print(*a); sys.stdout.flush()
C = bpy.context
def go():
    res = {}
    try:
        for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
        bpy.ops.object.armature_add(location=(0, 0, 0)); ar = C.object
        bpy.ops.object.mode_set(mode='EDIT'); eb = ar.data.edit_bones; b = eb[0]; b.name = 'arm.L'; b.head = (0.5, 0, 1); b.tail = (1.5, 0.2, 1.3)
        def esig():
            return (len(eb), round(sum(x.head.x + 2 * x.head.y + 3 * x.head.z + x.tail.x - x.tail.z for x in eb), 3), round(sum(x.roll for x in eb), 3))
        bpy.ops.armature.select_all(action='SELECT'); bpy.ops.armature.subdivide(number_cuts=2); res['subdivide'] = esig()
        bpy.ops.armature.select_all(action='SELECT'); bpy.ops.armature.symmetrize(direction='NEGATIVE_X'); res['symmetrize'] = esig()
        bpy.ops.armature.select_all(action='SELECT'); bpy.ops.armature.calculate_roll(type='GLOBAL_POS_Z'); res['roll'] = esig()
        eb.active = eb[0]; bpy.ops.armature.select_all(action='DESELECT'); eb[0].select = eb[0].select_head = eb[0].select_tail = True
        bpy.ops.armature.switch_direction(); res['switch'] = esig()
        bpy.ops.object.mode_set(mode='POSE'); pb = [p for p in ar.pose.bones if p.name.endswith('.L')]
        for i, p in enumerate(pb): p.rotation_mode = 'XYZ'; p.rotation_euler = (0.1 * (i + 1), 0.2, 0.0); p.location = (0.05 * i, 0, 0)
        bpy.ops.pose.select_all(action='DESELECT')
        for p in pb: p.select = True
        bpy.ops.pose.copy(); bpy.ops.pose.select_all(action='DESELECT')
        for p in ar.pose.bones:
            if p.name.endswith('.R'): p.select = True
        bpy.ops.pose.paste(flipped=True)
        res['paste_flipped'] = round(sum(p.rotation_euler.x + 2 * p.rotation_euler.y + 3 * p.rotation_euler.z + p.location.x for p in ar.pose.bones if p.name.endswith('.R')), 3)
        bpy.ops.pose.select_all(action='SELECT'); bpy.ops.pose.armature_apply(selected=False); bpy.ops.object.mode_set(mode='EDIT')
        res['apply_rest'] = esig(); bpy.ops.object.mode_set(mode='OBJECT')
    except Exception as e: res['err'] = 'ERR ' + str(e)[-120:].replace('\n', ' ')
    for k in sorted(res): out('OPS v2arm', k, res[k])
    out('OPS_DONE')
if bpy.app.background: go()
else: bpy.app.timers.register(lambda: (go(), None)[1], first_interval=2.0)
