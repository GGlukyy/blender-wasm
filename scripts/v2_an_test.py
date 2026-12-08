# Lov chyb (8. 12.): fcurve interpolation/easing/extrapolation/modifiers, NLA, handles evaluated at fractional frames (noise, kdtree, bvhtree, geometry, Matrix/Quaternion/Euler/Color, interpolate) = desktop 5.3.0.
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
    try: wipe(); sc.frame_set(1); out('OPS v2an', name, fn())
    except Exception as e: out('OPS v2an', name, 'ERR', type(e).__name__, str(e)[:60])

def getf(o):
    act = o.animation_data.action; cb = act.layers[0].strips[0].channelbags[0]; return [x for x in cb.fcurves if x.data_path == 'location' and x.array_index == 0][0]
def fc():
    wipe(); bpy.ops.mesh.primitive_cube_add(); o = bpy.context.object; return o, None
def samples(o, f, frames=(0, 1, 2.5, 4, 5.3, 7, 10, 13, 20)):
    return [round(f.evaluate(x), 4) + 0.0 for x in frames]
def mkf(interp='BEZIER', easing='AUTO', handle=None, vals=(0, 2, 1, 4, 3)):
    o, _ = fc()
    for i, v in enumerate(vals): o.location.x = v; o.keyframe_insert('location', index=0, frame=1 + i * 2)
    f = getf(o)
    for k in f.keyframe_points:
        k.interpolation = interp; k.easing = easing
        if handle: k.handle_left_type = handle; k.handle_right_type = handle
    f.update(); return o, f
def a_interp():
    r = []
    for it in ('CONSTANT', 'LINEAR', 'BEZIER', 'SINE', 'QUAD', 'CUBIC', 'QUART', 'QUINT', 'EXPO', 'CIRC', 'BACK', 'BOUNCE', 'ELASTIC'):
        for ez in ('EASE_IN', 'EASE_OUT', 'EASE_IN_OUT') if it not in ('CONSTANT', 'LINEAR', 'BEZIER') else ('AUTO',):
            o, f = mkf(it, ez); r.append([it, ez, samples(o, f)])
    return r
def a_handles():
    return [[h, samples(*mkf('BEZIER', 'AUTO', h))] for h in ('AUTO', 'AUTO_CLAMPED', 'VECTOR', 'ALIGNED', 'FREE')]
def a_extrap():
    r = []
    for ex in ('CONSTANT', 'LINEAR'):
        o, f = mkf(); f.extrapolation = ex; r.append([ex, samples(o, f, (-5, -1, 0, 8, 9, 15, 30))])
    return r
def a_mods():
    r = []
    for t in ('NOISE', 'CYCLES', 'GENERATOR', 'FNGENERATOR', 'STEPPED', 'LIMITS', 'ENVELOPE'):
        o, f = mkf('LINEAR')
        try:
            m = f.modifiers.new(t)
            if t == 'NOISE': m.scale = 3.0; m.strength = 0.7; m.phase = 1.3; m.depth = 2
            elif t == 'GENERATOR': m.poly_order = 2; m.coefficients = (1.0, 0.5, 0.1)
            elif t == 'FNGENERATOR': m.function_type = 'SIN'; m.amplitude = 2.0; m.phase_multiplier = 0.7; m.value_offset = 0.5
            elif t == 'STEPPED': m.frame_step = 3.0
            elif t == 'LIMITS': m.use_min_y = True; m.min_y = 0.5; m.use_max_y = True; m.max_y = 3.0
            r.append([t, samples(o, f, (0, 1.5, 3, 5.5, 9, 12, 25))])
        except Exception as e: r.append([t, 'ERR', str(e)[:40]])
    return r
def a_nla():
    o, f = mkf('LINEAR'); act = o.animation_data.action; slot = act.slots[0]; o.animation_data.action = None; o.animation_data.action_slot = None if False else o.animation_data.action_slot; tr = o.animation_data.nla_tracks.new(); s1 = tr.strips.new('s1', 1, act); s1.action_slot = slot; s1.blend_type = 'ADD'; s1.influence = 0.6; s1.use_animated_influence = False
    tr2 = o.animation_data.nla_tracks.new(); s2 = tr2.strips.new('s2', 5, act); s2.action_slot = slot; s2.scale = 2.0; s2.repeat = 2.0; s2.blend_type = 'COMBINE'
    r = []
    for fr in (1, 3, 5, 8, 12, 20):
        sc.frame_set(fr); bpy.context.view_layer.update(); r.append(round(o.location.x, 4) + 0.0)
    return r
def a_transform():
    o, f = mkf('BEZIER'); r = []
    bpy.context.scene.frame_set(1)
    o.keyframe_insert('rotation_euler', frame=1); o.rotation_euler = (1, 2, 0.5); o.keyframe_insert('rotation_euler', frame=11); r2 = []
    for fr in (1, 3, 6, 11): sc.frame_set(fr); r2.append(r3(tuple(o.rotation_euler)))
    return r2
def a_quat():
    wipe(); bpy.ops.mesh.primitive_cube_add(); o = bpy.context.object; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (1, 0, 0, 0); o.keyframe_insert('rotation_quaternion', frame=1); o.rotation_quaternion = (0, 0.6, 0.8, 0); o.keyframe_insert('rotation_quaternion', frame=9)
    r = []
    for fr in (1, 3, 5, 9): sc.frame_set(fr); r.append(r3(tuple(o.rotation_quaternion)))
    return r
CASES = [(k, v) for k, v in list(globals().items()) if callable(v) and k.startswith('a_')]
for n, fn in CASES: case(n, fn)
out('OPS_DONE')
