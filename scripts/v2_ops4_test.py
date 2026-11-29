# Lov chyb (29. 11.): málo pokryté operátory — armature (subdivide, symmetrize, extrude), pose (IK, copy/paste, bake action),
# curve edit (subdivide, spline type, switch direction, smooth), F-Curve (interpolace, cyklický modifikátor, noise),
# metaball → mesh, text → mesh. Hodnoty = desktop 5.3.0 (DESK=1 → scripts/v2_ops4_desk.txt).
import bpy, sys, math
def out(*a): print(*a); sys.stdout.flush()
def r3(v): return tuple(round(x, 3) + 0.0 for x in v)
sc = bpy.context.scene
def wipe():
    if bpy.context.object and bpy.context.object.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for c in (bpy.data.meshes, bpy.data.armatures, bpy.data.curves, bpy.data.actions, bpy.data.metaballs):
        for d in list(c): c.remove(d)
    sc.frame_set(1)
def case(name, fn):
    try: wipe(); out('OPS v2op4', name, fn())
    except Exception as e: out('OPS v2op4', name, 'ERR', type(e).__name__, str(e)[:70])
def mstat(o):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh(); vs = [v.co for v in me.vertices]; n = len(vs)
    r = [n, len(me.polygons), r3(tuple(sum(v[i] for v in vs) / n for i in range(3))) if n else None]; e.to_mesh_clear(); return r

def arm_edit():
    bpy.ops.object.armature_add(); a = bpy.context.object
    bpy.ops.object.mode_set(mode='EDIT'); eb = a.data.edit_bones[0]; eb.name = 'Arm.L'; eb.head = (0.2, 0, 1); eb.tail = (1, 0, 1)
    bpy.ops.armature.select_all(action='SELECT'); bpy.ops.armature.subdivide(number_cuts=2)
    bpy.ops.armature.select_all(action='SELECT'); bpy.ops.armature.symmetrize()
    bpy.ops.armature.select_all(action='DESELECT'); sorted((b for b in a.data.edit_bones if b.name.endswith('.L') or '.L.' in b.name), key=lambda b: b.tail.x)[-1].select_tail = True
    bpy.ops.armature.extrude(forked=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    return sorted(b.name for b in a.data.bones), [r3(b.tail_local) for b in sorted(a.data.bones, key=lambda b: b.name)][:3]
def pose_ik():
    bpy.ops.object.armature_add(); a = bpy.context.object
    bpy.ops.object.mode_set(mode='EDIT'); b0 = a.data.edit_bones[0]; b0.tail = (0, 0.1, 1)
    b1 = a.data.edit_bones.new('B1'); b1.head = (0, 0.1, 1); b1.tail = (0, 0, 2); b1.parent = b0; b1.use_connect = True
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.empty_add(location=(1, 0, 1)); t = bpy.context.object
    c = a.pose.bones['B1'].constraints.new('IK'); c.target = t; c.chain_count = 2
    bpy.context.view_layer.update()
    pb = a.pose.bones['B1']; r = [r3(a.matrix_world @ pb.tail), r3(a.matrix_world @ a.pose.bones['Bone'].tail)]
    t.location = (0.5, 0.5, 1.5); t.keyframe_insert('location', frame=1); t.location = (1, -0.5, 0.5); t.keyframe_insert('location', frame=10)
    bpy.context.view_layer.objects.active = a; a.select_set(True); bpy.ops.object.mode_set(mode='POSE'); bpy.ops.pose.select_all(action='SELECT')
    bpy.ops.nla.bake(frame_start=1, frame_end=10, only_selected=True, visual_keying=True, clear_constraints=True, bake_types={'POSE'})
    bpy.ops.object.mode_set(mode='OBJECT'); sc.frame_set(5)
    act = a.animation_data.action
    r += [len(a.pose.bones['B1'].constraints), len(act.fcurves) if hasattr(act, 'fcurves') else sum(len(cb.fcurves) for l in act.layers for s in l.strips for cb in s.channelbags),
          r3(a.matrix_world @ a.pose.bones['B1'].tail)]
    return r
def sel(a, name, v=True):
    pb = a.pose.bones[name]
    if hasattr(pb, 'select'): pb.select = v
    else: a.data.bones[name].select = v
def pose_copy():
    bpy.ops.object.armature_add(); a = bpy.context.object
    bpy.ops.object.mode_set(mode='EDIT'); b = a.data.edit_bones[0]; b.name = 'Hand.L'; b.head = (0.5, 0, 0); b.tail = (1, 0, 0)
    bpy.ops.armature.select_all(action='SELECT'); bpy.ops.armature.symmetrize(); bpy.ops.object.mode_set(mode='POSE')
    pl = a.pose.bones['Hand.L']; pl.rotation_mode = 'XYZ'; pl.rotation_euler = (0.3, 0.2, 0.5); pl.location = (0.1, 0.2, 0)
    bpy.ops.pose.select_all(action='DESELECT'); sel(a, 'Hand.L'); a.data.bones.active = a.data.bones['Hand.L']
    bpy.ops.pose.copy(); bpy.ops.pose.select_all(action='DESELECT'); sel(a, 'Hand.R'); a.data.bones.active = a.data.bones['Hand.R']
    bpy.ops.pose.paste(flipped=True)
    pr = a.pose.bones['Hand.R']; pr.rotation_mode = 'XYZ'
    return [r3(pr.location), r3(pr.rotation_euler)]
def curve_ops():
    bpy.ops.curve.primitive_bezier_curve_add(); c = bpy.context.object
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.curve.select_all(action='SELECT'); bpy.ops.curve.subdivide(number_cuts=3)
    bpy.ops.curve.switch_direction(); bpy.ops.curve.smooth()
    sp = c.data.splines[0]; r = [len(sp.bezier_points), r3(sp.bezier_points[0].co), r3(sp.bezier_points[2].co)]
    bpy.ops.curve.spline_type_set(type='NURBS'); bpy.ops.object.mode_set(mode='OBJECT')
    sp = c.data.splines[0]; return r + [sp.type, len(sp.points)] + mstat_curve(c)
def mstat_curve(c):
    c.data.bevel_depth = 0.05; c.data.resolution_u = 6; return mstat(c)
def fcurves():
    bpy.ops.mesh.primitive_cube_add(); o = bpy.context.object
    for f, x in ((1, 0), (11, 2), (21, -1)): o.location.x = x; o.keyframe_insert('location', index=0, frame=f)
    ad = o.animation_data; act = ad.action
    fc = act.fcurves[0] if hasattr(act, 'fcurves') else ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves[0]
    vals = []
    for interp in ('BEZIER', 'LINEAR', 'CONSTANT', 'ELASTIC', 'BOUNCE'):
        for k in fc.keyframe_points: k.interpolation = interp
        fc.update(); vals.append(round(fc.evaluate(6), 3) + 0.0)
    for k in fc.keyframe_points: k.interpolation = 'BEZIER'
    m = fc.modifiers.new('CYCLES'); vals.append(round(fc.evaluate(30), 3) + 0.0)
    n = fc.modifiers.new('NOISE'); n.phase = 3; n.strength = 0.5; n.scale = 2; vals.append(round(fc.evaluate(7.5), 3) + 0.0)
    return vals
def meta():
    bpy.ops.object.metaball_add(type='BALL'); m = bpy.context.object; m.data.resolution = 0.2
    e = m.data.elements.new(); e.co = (1.2, 0, 0); e.radius = 1.5
    bpy.context.view_layer.update(); return mstat(m)
def text():
    bpy.ops.object.text_add(); t = bpy.context.object; t.data.body = 'Ahoj 3D'; t.data.extrude = 0.1; t.data.resolution_u = 4
    bpy.ops.object.convert(target='MESH'); return mstat(bpy.context.object)

for n, f in (('arm_edit', arm_edit), ('pose_ik', pose_ik), ('pose_copy', pose_copy), ('curve_ops', curve_ops),
             ('fcurves', fcurves), ('meta', meta), ('text', text)):
    case(n, f)
out('OPS_DONE')
