# Material Preview / Rendered viewport web vs desktop 5.3.0 (8. 12., PC only: iPad MP lite differs on purpose): monkey in Edit/Object Mode, one overlay/option per step,
# screenshot after each step (web: Playwright on 'OPS shot', desktop: bpy screenshot). Compared by ovl_desk_win.sh (imgdiff n40).
import bpy, sys, os
DESK = sys.platform != 'emscripten'  # desktop 5.3.0 (pravidlo 3b): screenshot přes bpy, web: Playwright na řádek 'OPS shot'
SHOTDIR = os.environ.get('H67_SHOTDIR', '')
def out(*a):
    print(*a); sys.stdout.flush()
def v3d_area():
    win = bpy.context.window_manager.windows[0]
    return next(a for a in win.screen.areas if a.type == 'VIEW_3D')
def ctx():
    win = bpy.context.window_manager.windows[0]; a = v3d_area()
    return dict(window=win, screen=win.screen, area=a, region=next(r for r in a.regions if r.type == 'WINDOW'))
def clear():
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
def frame():
    with bpy.context.temp_override(**ctx()):
        bpy.ops.view3d.view_all()
def nobrush():
    # Select Box místo štětce: sonst kreslí kurzor štětce tam, kde je zrovna myš (web vs desktop se liší)
    with bpy.context.temp_override(**ctx()):
        bpy.ops.wm.tool_set_by_id(name='builtin.select_box')
def add_edit(addfn, mode='EDIT', sel=None):
    def f():
        clear(); addfn(); bpy.ops.object.mode_set(mode=mode)
        if sel: sel()
        if mode in ('PARTICLE_EDIT', 'WEIGHT_PAINT', 'VERTEX_PAINT'): nobrush()
        frame()
    return f
STEPS = []
def S(name, fn): STEPS.append((name, fn))
def sp(): return v3d_area().spaces.active
def mat(name, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']
    for k, v in kw.items(): p.inputs[k].default_value = v
    return m
def scene(m=None, shading='MATERIAL', world=False):
    def f():
        clear(); bpy.ops.mesh.primitive_monkey_add(); o = bpy.context.object; bpy.ops.object.shade_smooth()
        if m: o.data.materials.append(m())
        bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, -1))
        bpy.ops.object.light_add(type='SUN', location=(2, -2, 4), rotation=(0.6, 0.3, 0.4))
        bpy.ops.object.select_all(action='DESELECT'); frame()
        s = sp().shading; s.type = shading; s.use_scene_world = world; s.use_scene_lights = world
        if shading == 'MATERIAL': s.use_scene_world = world; s.use_scene_lights = world
        else: s.use_scene_world_render = True; s.use_scene_lights_render = True
        sp().overlay.show_overlays = False
    return f
def noise_mat():
    m = mat('N'); nt = m.node_tree; n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 4
    nt.links.new(n.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color']); return m
S('warmup', scene())  # first MP compiles shaders; screenshot not compared
S('mp_default', scene())
S('mp_red', scene(lambda: mat('R', **{'Base Color': (0.8, 0.1, 0.05, 1), 'Roughness': 0.4})))
S('mp_metal', scene(lambda: mat('M', **{'Metallic': 1.0, 'Roughness': 0.2})))
S('mp_glass', scene(lambda: mat('G', **{'Transmission Weight': 1.0, 'Roughness': 0.05})))
S('mp_emission', scene(lambda: mat('E', **{'Emission Color': (1, 0.5, 0.1, 1), 'Emission Strength': 3.0})))
S('mp_noise', scene(noise_mat))
S('mp_scene_world', scene(lambda: mat('R2', **{'Base Color': (0.2, 0.5, 0.8, 1)}), world=True))
S('rendered', scene(lambda: mat('R3', **{'Base Color': (0.8, 0.6, 0.2, 1)}), shading='RENDERED'))
state = {'i': 0, 'shot': None}
def tick():
    if state['shot']:
        if DESK and SHOTDIR:
            win = bpy.context.window_manager.windows[0]
            with bpy.context.temp_override(window=win, area=win.screen.areas[0]):
                bpy.ops.screen.screenshot(filepath=os.path.join(SHOTDIR, state['shot'] + '.png'))
        out('OPS shot', state['shot']); state['shot'] = None
        return 2.0
    i = state['i']
    if i >= len(STEPS):
        out('OPS_DONE')
        if DESK:
            bpy.ops.wm.quit_blender()
        return None
    name, fn = STEPS[i]; state['i'] += 1
    try:
        fn(); out('OPS step', name); state['shot'] = name
    except Exception as e:
        out('OPS step ERR', name, type(e).__name__, str(e)[:120])
    return 10.0  # MP shader compile + TAA convergence (sim: glass once caught mid-compile at 6 s)
bpy.app.timers.register(tick, first_interval=1.5)
