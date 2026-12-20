# H87: pose-mode bone rotate cost on a 63k-tri skinned mesh (Lukáš: navigation smooth, only bone G/R slow).
# Same script on desktop (blender -b --python, DESK=1: eval only) and web (ops_test.mjs; eval + redraw).
# Per step: rotate one bone a little -> view_layer.update() (depsgraph: armature deform + normals) [-> 1 redraw on web].
# Prints: OPS h87 setup tris=… bones=… | OPS h87 eval_ms med=… p90=… | OPS h87 frame_ms med=… (web) | OPS_DONE
import bpy, sys, time, os, math, statistics
from mathutils import Quaternion
def out(*a): print(*a); sys.stdout.flush()
DESK = os.environ.get('DESK') == '1' or bpy.app.background
G = globals()   # web: OPS_PRE sets H87N / H87SUB / H87DRAG as globals (browser has no node env)
N = int(G.get('H87N', os.environ.get('H87N', '40')))
SUB = str(G.get('H87SUB', os.environ.get('H87SUB', '0'))) == '1'
DRAG = str(G.get('H87DRAG', '0')) == '1'
if str(G.get('H87GPU', '0')) == '1': bpy.context.preferences.system.use_gpu_subdivision = True   # A/B: web forces it off at startup
def setup():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    bpy.ops.mesh.primitive_monkey_add(); m = bpy.context.view_layer.objects.active; m.name = 'Body'
    mod = m.modifiers.new('s', 'SUBSURF'); mod.levels = 3
    with bpy.context.temp_override(active_object=m, object=m): bpy.ops.object.modifier_apply(modifier='s')
    bpy.ops.object.armature_add(location=(0, 0, -1.0)); a = bpy.context.view_layer.objects.active; a.name = 'Rig'
    bpy.ops.object.mode_set(mode='EDIT')
    eb = a.data.edit_bones; root = eb[0]; root.name = 'B0'; root.head = (0, 0, -1.0); root.tail = (0, 0, -0.8)
    prev = root
    for i in range(1, 30):   # spine of 10 + two arms of 10
        b = eb.new('B%d' % i)
        if i < 10: b.head = prev.tail; b.tail = (0, 0, prev.tail[2] + 0.2); b.parent = prev; b.use_connect = True; prev = b
        else:
            side = 1 if i < 20 else -1; k = (i - 10) % 10
            b.head = (side * 0.1 * (k + 1), 0, 0.2); b.tail = (side * 0.1 * (k + 2), 0, 0.2)
            b.parent = eb['B5'] if k == 0 else eb['B%d' % (i - 1)]
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT'); m.select_set(True); a.select_set(True); bpy.context.view_layer.objects.active = a
    t = time.perf_counter(); bpy.ops.object.parent_set(type='ARMATURE_AUTO'); tw = (time.perf_counter() - t) * 1000
    if SUB:   # character-like: Subdivision Surface (viewport 1) after the Armature
        sm = m.modifiers.new('sub', 'SUBSURF'); sm.levels = 1
    if str(G.get('H87SIMP', '0')) == '1':   # workaround check: Scene > Simplify > Max Subdivision 0 (viewport)
        bpy.context.scene.render.use_simplify = True; bpy.context.scene.render.simplify_subdivision = 0
    bpy.ops.object.mode_set(mode='POSE')
    tris = sum(len(p.vertices) - 2 for p in m.data.polygons)
    if not DESK:
        import gpu; c = gpu.capabilities
        out('OPS h87 caps ' + ' '.join('%s=%s' % (k, getattr(c, k)()) for k in dir(c) if k.endswith('_get') and ('compute' in k or 'storage' in k or 'ssbo' in k)))
    out('OPS h87 setup tris=%d verts=%d bones=%d autoweight_ms=%.0f sub=%d gpu_subdiv_pref=%d' % (tris, len(m.data.vertices), len(a.data.bones), tw, len(m.modifiers) > 1, bpy.context.preferences.system.use_gpu_subdivision))
    return a
def ctx():
    w = bpy.context.window_manager.windows[0]; ar = max(w.screen.areas, key=lambda x: x.width * x.height)
    return bpy.context.temp_override(window=w, area=ar, region=[r for r in ar.regions if r.type == 'WINDOW'][0])
def run(a):
    pb = a.pose.bones['B5']; pb.rotation_mode = 'QUATERNION'
    ev, fr = [], []
    for i in range(N):
        t = time.perf_counter()
        pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(1.5 * (i % 20)))
        bpy.context.view_layer.update()
        t1 = time.perf_counter(); ev.append((t1 - t) * 1000)
        if not DESK:
            with ctx(): bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP', iterations=1)
            fr.append((time.perf_counter() - t) * 1000)
    q = lambda v, p: sorted(v)[int(p * (len(v) - 1))]
    out('OPS h87 eval_ms med=%.1f p90=%.1f' % (statistics.median(ev), q(ev, 0.9)))
    if fr: out('OPS h87 frame_ms med=%.1f p90=%.1f' % (statistics.median(fr), q(fr, 0.9)))
# DRAG (web only): node presses R on bone B5 / MMB orbit / G on the mesh in Object Mode with real mouse moves.
# POST_PIXEL handler stamps every 3D-view redraw, bucketed by the running modal -> real interactive frame interval.
ST = {}
def stamp():
    w = bpy.context.window
    mo = [o.bl_idname for o in w.modal_operators] if w else []
    k = next((x for x in mo if x.startswith(('TRANSFORM_OT', 'VIEW3D_OT'))), None)
    if k: ST.setdefault(k + ':' + bpy.context.mode, []).append(time.perf_counter())
def report():
    for k, ts in ST.items():
        d = [(b - a) * 1000 for a, b in zip(ts, ts[1:]) if b - a < 1.0]
        if len(d) < 5: continue
        med = statistics.median(d); p90 = sorted(d)[int(0.9 * (len(d) - 1))]
        out('OPS h87 drag %s frames=%d med_ms=%.1f p90_ms=%.1f fps=%.0f' % (k, len(ts), med, p90, 1000 / med))
def drag_setup(a):
    a.data.bones.active = a.data.bones['B5']; a.pose.bones['B5'].select = True
    bpy.types.SpaceView3D.draw_handler_add(stamp, (), 'WINDOW', 'POST_PIXEL')
    out('OPS h87 ready')
    def obj_mode():   # node: after the pose drags it waits for 'OPS h87 objmode' then G-drags the mesh
        if not os.path.exists('/tmp/h87_obj'): return 0.5
        bpy.ops.object.mode_set(mode='OBJECT'); bpy.ops.object.select_all(action='DESELECT')
        m = bpy.data.objects['Body']; m.select_set(True); bpy.context.view_layer.objects.active = m
        out('OPS h87 objmode'); return None
    def fin():
        if not os.path.exists('/tmp/h87_done'): return 0.5
        report(); out('OPS_DONE'); return None
    bpy.app.timers.register(obj_mode, first_interval=0.5); bpy.app.timers.register(fin, first_interval=0.5)
if DESK:
    a = setup(); run(a); out('OPS_DONE')
elif DRAG:
    def t0():
        a = setup(); drag_setup(a); return None
    bpy.app.timers.register(t0, first_interval=3.0)
else:
    st = {'a': None, 'i': 0}
    def tick():
        st['i'] += 1
        if st['i'] == 1:
            st['a'] = setup(); return 4.0
        run(st['a']); out('OPS_DONE'); return None
    bpy.app.timers.register(tick, first_interval=3.0)
