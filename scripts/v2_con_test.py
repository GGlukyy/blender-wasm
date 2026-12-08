# Lov chyb (8. 12.): Object constraints (Copy*, Limit*, Maintain Volume, Transform, Clamp To, Damped/Locked/Track To, Stretch To, Floor, Follow Path, Pivot, Shrinkwrap, Child Of, Spline IK) = desktop 5.3.0.
# Počty + střed/max = desktop 5.3.0 (DESK=1 → scripts/v2_mod3_desk.txt).
import bpy, sys, math
def out(*a): print(*a); sys.stdout.flush()
def r3(v): return tuple(round(x, 3) + 0.0 for x in v)
def wipe():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for d in list(bpy.data.meshes): bpy.data.meshes.remove(d)
sc = bpy.context.scene
def stat(o, uv=False, nor=False):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh()
    vs = [v.co for v in me.vertices]; n = len(vs)
    r = [n, len(me.polygons)]
    if n:
        r += [r3(tuple(sum(v[i] for v in vs) / n for i in range(3))), r3(tuple(max(v[i] for v in vs) for i in range(3)))]
    if uv and me.uv_layers.active:
        u = [l.uv for l in me.uv_layers.active.data]; r.append(r3((sum(x[0] for x in u) / len(u), sum(x[1] for x in u) / len(u))))
    if nor:
        cn = me.corner_normals; r.append(r3(tuple(sum(c.vector[i] for c in cn) / len(cn) for i in range(3))))
    e.to_mesh_clear(); return r
def grid(n=10, **k):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=n, y_subdivisions=n, size=2, **k); return bpy.context.object
def case(name, fn):
    try: wipe(); sc.frame_set(1); out('OPS v2con', name, fn())
    except Exception as e: out('OPS v2con', name, 'ERR', type(e).__name__, str(e)[:60])

def mw(o):
    bpy.context.view_layer.update()
    return [r3(tuple(r)) for r in o.matrix_world]
def mk(loc=(1, 2, 3), rot=(0.3, 0.5, 0.7), scl=(1.5, 2, 0.5), **k):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot, **k); o = bpy.context.object; o.scale = scl; return o
def tgt():
    bpy.ops.object.empty_add(location=(4, -2, 1), rotation=(0.1, 0.2, 0.9)); t = bpy.context.object; t.scale = (2, 1, 3); return t
def con(ctype, **attrs):
    def f():
        t = tgt(); o = mk(); c = o.constraints.new(ctype)
        if hasattr(c, 'target'): c.target = t
        for k, v in attrs.items(): setattr(c, k, v)
        return mw(o)
    return f
def trk(ctype, **a):
    def f():
        t = tgt(); o = mk(rot=(0, 0, 0), scl=(1, 1, 1)); c = o.constraints.new(ctype); c.target = t
        for k, v in a.items(): setattr(c, k, v)
        return mw(o)
    return f
def maintain():
    o = mk(); c = o.constraints.new('MAINTAIN_VOLUME'); c.free_axis = 'SAMEVOL_Y'; c.volume = 2.0; return mw(o)
def limits():
    o = mk(loc=(5, -5, 9), rot=(1, 2, 3), scl=(5, 0.1, 3))
    c = o.constraints.new('LIMIT_LOCATION'); c.use_min_x = c.use_max_x = c.use_min_y = c.use_max_y = c.use_max_z = True; c.min_x = 0; c.max_x = 2; c.min_y = -1; c.max_y = 1; c.max_z = 4
    r = o.constraints.new('LIMIT_ROTATION'); r.use_limit_x = r.use_limit_y = True; r.min_x = -0.5; r.max_x = 0.5; r.min_y = 0; r.max_y = 0.2
    s = o.constraints.new('LIMIT_SCALE'); s.use_min_x = s.use_max_x = s.use_min_y = True; s.min_x = 1; s.max_x = 2; s.min_y = 1; return mw(o)
def clampto():
    bpy.ops.curve.primitive_bezier_curve_add(location=(0, 0, 0)); cu = bpy.context.object
    o = mk(loc=(3, 1, 0.5)); c = o.constraints.new('CLAMP_TO'); c.target = cu; c.main_axis = 'CLAMPTO_X'; return mw(o)
def followpath():
    bpy.ops.curve.primitive_nurbs_path_add(location=(0, 0, 0)); cu = bpy.context.object; cu.data.path_duration = 50
    o = mk(loc=(0, 0, 0), rot=(0, 0, 0), scl=(1, 1, 1)); c = o.constraints.new('FOLLOW_PATH'); c.target = cu; c.use_curve_follow = True; c.forward_axis = 'FORWARD_Y'
    c.use_fixed_location = True; c.offset_factor = 0.3; return mw(o)
def floorc():
    t = tgt(); o = mk(loc=(0, 0, -3)); c = o.constraints.new('FLOOR'); c.target = t; c.offset = 0.5; return mw(o)
def pivot():
    t = tgt(); o = mk(); c = o.constraints.new('PIVOT'); c.target = t; c.rotation_range = 'ALWAYS_ACTIVE'; o.rotation_euler = (0.5, 0.2, 0.1); return mw(o)
def shrinkw():
    bpy.ops.mesh.primitive_uv_sphere_add(radius=2, location=(0, 0, 0)); sp = bpy.context.object
    o = mk(loc=(5, 1, 1)); c = o.constraints.new('SHRINKWRAP'); c.target = sp; c.shrinkwrap_type = 'NEAREST_SURFACE'; c.distance = 0.3; return mw(o)
def childof():
    t = tgt(); o = mk(); c = o.constraints.new('CHILD_OF'); c.target = t; c.inverse_matrix = t.matrix_world.inverted(); t.location = (0, 3, 3); return mw(o)
def action():
    t = tgt(); t.location = (0.5, 0, 0)
    o = mk(loc=(0, 0, 0), rot=(0, 0, 0), scl=(1, 1, 1)); a = bpy.data.actions.new('A'); o.animation_data_create(); o.animation_data.action = a
    c = o.constraints.new('ACTION'); c.target = t; c.action = a; c.transform_channel = 'LOCATION_X'; c.target_space = 'LOCAL'; c.min = 0; c.max = 1; c.frame_start = 1; c.frame_end = 10
    fc = a.fcurves.new('location', index=1); fc.keyframe_points.insert(1, 0); fc.keyframe_points.insert(10, 5); return mw(o)
def splineik():
    bpy.ops.curve.primitive_bezier_curve_add(location=(0, 0, 0)); cu = bpy.context.object
    bpy.ops.object.armature_add(location=(0, 0, 0)); ar = bpy.context.object; bpy.ops.object.mode_set(mode='EDIT')
    eb = ar.data.edit_bones; b = eb[0]; b.head = (0, 0, 0); b.tail = (0, 0, 1)
    b2 = eb.new('b2'); b2.head = (0, 0, 1); b2.tail = (0, 0, 2); b2.parent = b; b2.use_connect = True
    bpy.ops.object.mode_set(mode='POSE'); pb = ar.pose.bones['b2']; c = pb.constraints.new('SPLINE_IK'); c.target = cu; c.chain_count = 2
    bpy.ops.object.mode_set(mode='OBJECT'); bpy.context.view_layer.update()
    return [r3(tuple(r)) for r in (ar.matrix_world @ pb.matrix)]

cases = [('copyloc', con('COPY_LOCATION', use_offset=True, invert_x=True)), ('copyrot', con('COPY_ROTATION', mix_mode='ADD', euler_order='YXZ')),
    ('copyscl', con('COPY_SCALE', use_make_uniform=True, power=1.5)), ('copytr', con('COPY_TRANSFORMS', mix_mode='BEFORE_FULL')),
    ('limdist', con('LIMIT_DISTANCE', distance=1.5, limit_mode='LIMITDIST_ONSURFACE')), ('transform', con('TRANSFORM', map_from='LOCATION', map_to='ROTATION', from_max_x=4, to_max_z_rot=1.5, map_to_z_from='X')),
    ('damped', trk('DAMPED_TRACK', track_axis='TRACK_Y')), ('locked', trk('LOCKED_TRACK', track_axis='TRACK_Y', lock_axis='LOCK_Z')),
    ('trackto', trk('TRACK_TO', track_axis='TRACK_NEGATIVE_Z', up_axis='UP_Y')), ('stretch', trk('STRETCH_TO', rest_length=2.0)),
    ('maintain', maintain), ('limits', limits), ('clampto', clampto), ('followpath', followpath), ('floor', floorc), ('pivot', pivot),
    ('shrinkwrap', shrinkw), ('childof', childof), ('splineik', splineik)]
for n, f in cases: case(n, f)
out('OPS_DONE')
