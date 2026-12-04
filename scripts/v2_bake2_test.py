# Lov chyb (4. 12.): Cycles bake pro herní assety vs desktop 5.3.0: normal map Selected to Active (hi → low, cage), tangent normal,
# AO, emit, roughness. Průměr RGB obrázku 64×64 ve 3 oknech UV. DESK=1 = desktop. Lean (bez Cycles) → ZNÁMÉ OMEZENÍ.
import bpy, sys, os
def out(*a): print(*a); sys.stdout.flush()
DESK = os.environ.get('DESK') == '1'
sc = bpy.context.scene
if not bpy.app.build_options.cycles:
    out('OPS v2bake2 SKIP no cycles'); out('OPS_DONE')
else:
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 4; sc.render.bake.margin = 2
    bpy.ops.mesh.primitive_cube_add(size=2); low = bpy.context.object; low.name = 'Low'
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(island_margin=0.02); bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.mesh.primitive_cube_add(size=2); hi = bpy.context.object; hi.name = 'Hi'
    m = hi.modifiers.new('S', 'SUBSURF'); m.levels = 3; m.render_levels = 3
    tex = bpy.data.textures.new('N', 'CLOUDS'); tex.noise_scale = 0.4
    d = hi.modifiers.new('D', 'DISPLACE'); d.texture = tex; d.strength = 0.15
    img = bpy.data.images.new('B', 64, 64, float_buffer=True)
    mat = bpy.data.materials.new('M'); mat.use_nodes = True; low.data.materials.append(mat)
    nt = mat.node_tree; n = nt.nodes.new('ShaderNodeTexImage'); n.image = img; nt.nodes.active = n
    P = nt.nodes['Principled BSDF']; P.inputs['Roughness'].default_value = 0.35
    mh = bpy.data.materials.new('MH'); mh.use_nodes = True; hi.data.materials.append(mh)
    mh.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (0.2, 0.6, 0.9, 1)
    mh.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 1.0
    WIN = {'a': (4, 4, 20, 20), 'b': (24, 24, 40, 40), 'c': (44, 8, 60, 24)}
    def stat():
        px = img.pixels[:]; r = {}
        for k, (x0, y0, x1, y1) in WIN.items():
            acc = [0.0] * 3; nn = 0
            for y in range(y0, y1):
                for x in range(x0, x1):
                    i = (y * 64 + x) * 4; nn += 1
                    for c in range(3): acc[c] += px[i + c]
            r[k] = tuple(round(a / nn, 3) for a in acc)
        return r
    def sel(s2a):
        bpy.ops.object.select_all(action='DESELECT'); low.select_set(True); bpy.context.view_layer.objects.active = low
        hi.hide_render = not s2a; hi.hide_set(not s2a)
        if s2a: hi.select_set(True)
    V = [('normal_s2a', 'NORMAL', True), ('emit_s2a', 'EMIT', True), ('normal_tan', 'NORMAL', False), ('ao', 'AO', False), ('rough', 'ROUGHNESS', False)]
    res = {}
    def one(tag, typ, s2a):
        img.pixels = [0.0, 0.0, 0.0, 1.0] * (64 * 64); sel(s2a)
        bpy.ops.object.bake(type=typ, use_selected_to_active=s2a, cage_extrusion=0.1, margin=2)
        res[tag] = stat()
    def report():
        for tag, *_ in V: out('OPS v2bake2', tag, res.get(tag))
        out('OPS_DONE')
    if DESK:
        for v in V: one(*v)
        report()
    else:
        st = {'i': 0}
        def tick():
            if st['i'] >= len(V): report(); return None
            try: one(*V[st['i']])
            except Exception as e: res[V[st['i']][0]] = 'ERR ' + str(e)[:80]
            st['i'] += 1; return 1.0
        bpy.app.timers.register(tick, first_interval=2.0)
