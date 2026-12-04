# Lov chyb (4. 12.): Graph Editor operátory vs desktop 5.3.0 GUI: clean, smooth, decimate, euler_filter, bake_keys, interpolation,
# easing, handle_type, F-curve modifiery (noise, cycles, stepped). Podpis = hodnoty křivky na snímcích 1..40 (součet) + počet klíčů.
import bpy, sys, os, math
DESK = os.environ.get('DESK') == '1'
OUTF = 'C:/Users/lukil/p2win/out/v2graph_desk.txt'
if DESK and os.path.exists(OUTF): os.remove(OUTF)
def out(*a):
    print(*a); sys.stdout.flush()
    if DESK: open(OUTF, 'a').write(' '.join(str(x) for x in a) + '\n')
C = bpy.context
def setup():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for a in list(bpy.data.actions): bpy.data.actions.remove(a)
    bpy.ops.mesh.primitive_cube_add(); ob = C.object
    for f in range(1, 41, 3):
        ob.location = (math.sin(f * 0.4) * 2 + (0.3 if f % 2 else -0.3), f * 0.1, 0); ob.rotation_euler = (0, 0, f * 0.9)
        ob.keyframe_insert('location', frame=f); ob.keyframe_insert('rotation_euler', frame=f)
    return ob
def fcs(ob): return ob.animation_data.action.fcurves if hasattr(ob.animation_data.action, 'fcurves') else [fc for l in ob.animation_data.action.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]
def sig(ob, idx=0, path='location'):
    fc = [f for f in fcs(ob) if f.data_path == path and f.array_index == idx][0]
    return (len(fc.keyframe_points), round(sum(fc.evaluate(f) for f in range(1, 41)), 3))
def graph(fn):
    w = C.window_manager.windows[0]; a = max(w.screen.areas, key=lambda a: a.width * a.height); old = a.type
    a.type = 'GRAPH_EDITOR'; r = [r for r in a.regions if r.type == 'WINDOW'][0]
    try:
        with C.temp_override(window=w, area=a, region=r):
            bpy.ops.graph.select_all(action='SELECT'); fn()
    finally: a.type = old
res = {}
def t(name, fn, path='location', idx=0):
    ob = setup()
    try: graph(fn); res[name] = sig(ob, idx, path)
    except Exception as e: res[name] = 'ERR ' + str(e)[-120:].replace('\n', ' ')
def fmod(kind):
    def f():
        ob = setup(); fc = [x for x in fcs(ob) if x.data_path == 'location' and x.array_index == 0][0]; m = fc.modifiers.new(kind)
        if kind == 'NOISE': m.phase = 3; m.strength = 2
        if kind == 'STEPPED': m.frame_step = 4
        return sig(ob)
    return f
def go():
    ob = setup(); res['base'] = sig(ob)
    t('clean', lambda: bpy.ops.graph.clean(threshold=0.3))
    t('smooth', lambda: bpy.ops.graph.smooth())
    t('decimate', lambda: bpy.ops.graph.decimate(mode='RATIO', factor=0.5))
    t('euler', lambda: bpy.ops.graph.euler_filter(), 'rotation_euler', 2)
    t('bake', lambda: bpy.ops.graph.bake_keys())
    t('interp_const', lambda: bpy.ops.graph.interpolation_type(type='CONSTANT'))
    t('interp_bounce', lambda: (bpy.ops.graph.interpolation_type(type='BOUNCE'), bpy.ops.graph.easing_type(type='EASE_OUT')))
    t('handle_vector', lambda: bpy.ops.graph.handle_type(type='VECTOR'))
    t('ease', lambda: bpy.ops.graph.ease(factor=0.5))
    for k in ('NOISE', 'CYCLES', 'STEPPED'):
        try: res['mod_' + k.lower()] = fmod(k)()
        except Exception as e: res['mod_' + k.lower()] = 'ERR ' + str(e)[-100:]
    for k in sorted(res): out('OPS v2graph', k, res[k])
    out('OPS_DONE')
    if DESK: bpy.app.timers.register(lambda: bpy.ops.wm.quit_blender() and None, first_interval=1.0)
bpy.app.timers.register(lambda: (go(), None)[1], first_interval=4.0)
