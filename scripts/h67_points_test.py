# H67/H68: projde všechny módy, které kreslí body (lattice/curve/surface/curves/GP/particle/mball/armature/weight vsel/UV),
# v každém vybere vše a vypíše OPS řádek; s CAPENV WGPU_LOG_POINTS se pak v logu hledá "NOT expanded" / expand=0.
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
S('lattice', add_edit(lambda: bpy.ops.object.add(type='LATTICE'), sel=lambda: bpy.ops.lattice.select_all(action='SELECT')))
S('bezier', add_edit(lambda: bpy.ops.curve.primitive_bezier_curve_add(), sel=lambda: bpy.ops.curve.select_all(action='SELECT')))
S('nurbs', add_edit(lambda: bpy.ops.curve.primitive_nurbs_path_add()))
S('surface', add_edit(lambda: bpy.ops.surface.primitive_nurbs_surface_sphere_add()))
S('mball', add_edit(lambda: bpy.ops.object.metaball_add()))
S('armature', add_edit(lambda: bpy.ops.object.armature_add(), sel=lambda: bpy.ops.armature.select_all(action='SELECT')))
def spot_add():
    # H68: kužel spot světla = GPU_PRIM_TRI_FAN (light_spot_volume), stejně jako klouby armatury (bone_sphere)
    bpy.ops.object.light_add(type='SPOT', rotation=(0.6, 0.3, 0)); bpy.context.object.data.show_cone = True
S('spot_cone', add_edit(spot_add, mode='OBJECT'))
def wire_add():
    # RAM 6. 12.: overlay wireframe depth copy is skipped when nothing draws -> wire objects must still draw (= desktop)
    bpy.ops.mesh.primitive_cube_add(location=(-1.5, 0, 0)); bpy.ops.mesh.primitive_uv_sphere_add(location=(1.5, 0, 0))
    bpy.context.object.display_type = 'WIRE'
S('wire_obj', add_edit(wire_add, mode='OBJECT'))
def wire_ovl():
    clear(); bpy.ops.mesh.primitive_monkey_add()
    v3d_area().spaces.active.overlay.show_wireframes = True
    frame()
S('wire_overlay', wire_ovl)
S('wire_overlay_off', lambda: setattr(v3d_area().spaces.active.overlay, 'show_wireframes', False))
def curves_add():
    bpy.ops.mesh.primitive_uv_sphere_add(); s = bpy.context.object
    bpy.ops.object.curves_empty_hair_add() if hasattr(bpy.ops.object, 'curves_empty_hair_add') else None
    c = bpy.context.object
    if c.type == 'CURVES':
        with bpy.context.temp_override(**ctx()):
            pass
S('curves_random', add_edit(lambda: bpy.ops.object.curves_random_add() if hasattr(bpy.ops.object, 'curves_random_add') else bpy.ops.object.add(type='CURVES'),
    sel=lambda: bpy.ops.curves.select_all(action='SELECT')))
S('gpencil', add_edit(lambda: bpy.ops.object.grease_pencil_add(type='STROKE'), sel=lambda: bpy.ops.grease_pencil.select_all(action='SELECT')))
def ps_add():
    bpy.ops.mesh.primitive_plane_add(); o = bpy.context.object
    m = o.modifiers.new('P', 'PARTICLE_SYSTEM'); m.particle_system.settings.type = 'HAIR'; m.particle_system.settings.count = 20
S('particle', add_edit(ps_add, mode='PARTICLE_EDIT', sel=lambda: setattr(bpy.context.scene.tool_settings.particle_edit, 'select_mode', 'POINT')))
def wp_add():
    bpy.ops.mesh.primitive_cube_add()
def wp_sel():
    bpy.context.object.data.use_paint_mask_vertex = True
S('weight_vsel', add_edit(wp_add, mode='WEIGHT_PAINT', sel=wp_sel))
S('vpaint_vsel', add_edit(wp_add, mode='VERTEX_PAINT', sel=wp_sel))
S('mesh_edit', add_edit(lambda: bpy.ops.mesh.primitive_cube_add(), sel=lambda: bpy.ops.mesh.select_all(action='SELECT')))
def uv():
    clear(); bpy.ops.mesh.primitive_cube_add(); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    a = v3d_area(); a.type = 'IMAGE_EDITOR'; a.spaces.active.mode = 'UV'
S('uv', uv)
S('uv_back', lambda: setattr(next(a for a in bpy.context.window_manager.windows[0].screen.areas if a.type == 'IMAGE_EDITOR'), 'type', 'VIEW_3D'))
def pc_add():
    # náhodné body -> deterministická mřížka (web i desktop stejně), poloměr 0.05
    bpy.ops.object.pointcloud_random_add(); pc = bpy.context.object.data
    n = len(pc.attributes['position'].data); co = []
    for i in range(n):
        co += [(i % 10) * 0.4 - 1.8, ((i // 10) % 10) * 0.4 - 1.8, (i // 100) * 0.4]
    pc.attributes['position'].data.foreach_set('vector', co)
    if 'radius' in pc.attributes:
        pc.attributes['radius'].data.foreach_set('value', [0.05] * n)
    pc.update_tag() if hasattr(pc, 'update_tag') else None
S('pointcloud', add_edit(pc_add, sel=lambda: bpy.ops.pointcloud.select_all(action='SELECT')))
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
    return 2.5
bpy.app.timers.register(tick, first_interval=1.5)
