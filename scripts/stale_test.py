# Runs after evsim_test.py (stale_test.mjs glues them): after each interactive case the page is photographed, then everything is told to
# rebuild and redraw (geometry tags, image textures freed, all areas) and photographed again. A difference = the user looked at an old picture.
# The same after ESC + 2x undo. Shots: a = after the case, b = the same forced, c = after undo, d = the same forced.
S = {'p': 0}
def force():
    for c in (D.objects, D.meshes, D.curves, D.metaballs, D.lattices, D.armatures, D.grease_pencils, D.materials, D.node_groups, D.worlds, D.lights, D.cameras):
        for x in c: x.update_tag()
    for i in D.images:
        if i.type not in {'RENDER_RESULT', 'COMPOSITING'}: i.gl_free()
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas: a.tag_redraw()
SHADE = os.environ.get('EV_SHADE') or globals().get('EV_SHADE_', '')   # RENDERED / MATERIAL: the same cases in EEVEE, with a sun so that shadows show
def shade():
    if not SHADE: return
    for a in win().screen.areas:
        if a.type == 'VIEW_3D': a.spaces[0].shading.type = SHADE; a.spaces[0].shading.use_scene_lights = True; win().scene.eevee.taa_samples = 8
    if SHADE == 'RENDERED' and not any(o.type == 'LIGHT' for o in D.objects):
        l = D.lights.new('Sun', 'SUN'); l.energy = 3; o = D.objects.new('Sun', l); o.rotation_euler = (.6, .5, 0); o.location = (0, 0, 9); win().scene.collection.objects.link(o)
DESK = sys.platform != 'emscripten'   # desktop: evsim_test.py + this file, pictures <case>_<a-d>.png in ./out/stale_desk (stale_desk.sh)
def shot(n):
    if DESK:
        os.makedirs('out/stale_desk', exist_ok=True)
        with ov(): O.screen.screenshot(filepath=os.path.abspath('out/stale_desk/%s_%s.png' % (names[st['i']], n)))
        return
    try: os.remove('/tmp/ev_go')
    except OSError: pass
    out('EVSHOT', names[st['i']], n)
STEPS = [(lambda: None, 1.4 if SHADE else 0.6), (lambda: shot('a'), -1), (force, 1.8 if SHADE else 0.9), (lambda: shot('b'), -1),
         (lambda: st.update(q=K('ESC', 'ESC') + [None] * 3 + K('c.Z', 'c.Z') + [None] * 3), 0.03), (lambda: None, 1.4 if SHADE else 0.6), (lambda: shot('c'), -1), (force, 1.8 if SHADE else 0.9), (lambda: shot('d'), -1)]
def tick2():
    try:
        if S.get('w'):
            if not os.path.exists('/tmp/ev_go'): return 0.05
            S['w'] = 0
        if st['q']:
            f = st['q'].pop(0)
            if f: f()
            return 0.03 if st['q'] else 0.25
        if st['i'] >= 0 and S['p'] < len(STEPS):
            if S['p'] == 4 and act() and act().mode == 'SCULPT': S['p'] = 99; return 0.03   # undo in Sculpt Mode with simulated events: desktop stops there too
            f, w = STEPS[S['p']]; S['p'] += 1; f()
            if w < 0: S['w'] = not DESK; return 0.05
            return w
        if S['p'] == 99: S['p'] = 100; st['q'] = K('ESC', 'ESC') + [None] * 3; return 0.03
        S['p'] = 0; st['i'] += 1
        if st['i'] >= len(names):
            out('EV_DONE', len(names))
            if DESK: os._exit(0)
            return None
        n = names[st['i']]; out('EV_TRY', n); CASES[n][0](); shade(); st['q'] = [None] * 6 + list(CASES[n][1]) + [None] * 3; return 0.3
    except Exception as e: out('EV', names[st['i']] if st['i'] >= 0 else '-', 'ERR ' + traceback.format_exc().replace('\n', ' | ')[-300:]); st['q'] = []; S['p'] = 99; return 0.3
bpy.app.timers.register(tick2, first_interval=3.0, persistent=True)
