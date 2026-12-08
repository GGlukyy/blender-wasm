# Modeling overlays + Solid shading options web vs desktop 5.3.0 (8. 12.): monkey in Edit/Object Mode, one overlay/option per step,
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
def ov(): return sp().overlay
def sh(): return sp().shading
def base_edit(sel='ALL', mode=(True, False, False)):
    def f():
        clear(); bpy.ops.mesh.primitive_monkey_add(); bpy.ops.object.mode_set(mode='EDIT')
        bpy.context.tool_settings.mesh_select_mode = mode
        bpy.ops.mesh.select_all(action='DESELECT')
        if sel == 'ALL': bpy.ops.mesh.select_all(action='SELECT')
        elif sel == 'HALF':
            bpy.ops.object.mode_set(mode='OBJECT')
            for v in bpy.context.object.data.vertices: v.select = v.co.x > 0
            bpy.ops.object.mode_set(mode='EDIT')
        frame()
    return f
def reset_view():
    o = ov(); s = sh()
    o.show_face_orientation = False; o.show_statvis = False; o.show_retopology = False; o.show_edge_seams = True
    o.show_edge_crease = True; o.show_edge_sharp = True; o.show_edge_bevel_weight = True
    o.show_vertex_normals = False; o.show_split_normals = False; o.show_face_normals = False; o.show_wireframes = False
    s.show_xray = False; s.type = 'SOLID'; s.light = 'STUDIO'; s.color_type = 'MATERIAL'; s.show_cavity = False
    s.show_object_outline = True; s.show_shadows = False; s.show_specular_highlight = True; s.show_backface_culling = False
def R(fn):
    def f(): reset_view(); fn()
    return f
S('edit_vert_half', R(base_edit('HALF')))
S('edit_face_half', R(base_edit('HALF', (False, False, True))))
S('edit_edge_all', R(base_edit('ALL', (False, True, False))))
def marks():
    base_edit('HALF', (False, True, False))()
    bpy.ops.mesh.mark_seam(); bpy.ops.mesh.mark_sharp(); bpy.ops.transform.edge_crease(value=1.0)
    bpy.ops.mesh.select_all(action='DESELECT')
S('edit_marks', R(marks))
S('face_orient_edit', R(lambda: (base_edit('NONE')(), setattr(ov(), 'show_face_orientation', True))))
def statvis(kind):
    def f():
        base_edit('NONE')(); ov().show_statvis = True; bpy.context.scene.tool_settings.statvis.type = kind
    return f
for k in ('OVERHANG', 'THICKNESS', 'DISTORT', 'SHARP'):
    S('statvis_' + k.lower(), R(statvis(k)))
S('retopology', R(lambda: (base_edit('NONE')(), setattr(ov(), 'show_retopology', True))))
S('normals', R(lambda: (base_edit('ALL')(), setattr(ov(), 'show_face_normals', True), setattr(ov(), 'show_vertex_normals', True), setattr(ov(), 'normals_length', 0.2))))
S('xray_edit', R(lambda: (base_edit('HALF')(), setattr(sh(), 'show_xray', True))))
def mods(kind):
    def f():
        clear(); bpy.ops.mesh.primitive_cube_add(); o = bpy.context.object
        if kind == 'subsurf_cage':
            m = o.modifiers.new('S', 'SUBSURF'); m.levels = 2; m.show_on_cage = True; m.show_in_editmode = True
        elif kind == 'mirror':
            o.location.x = 1.5; bpy.ops.object.transform_apply(location=True); m = o.modifiers.new('M', 'MIRROR'); m.use_clip = True
        elif kind == 'bevel_harden':
            m = o.modifiers.new('B', 'BEVEL'); m.width = 0.2; m.segments = 3; m.harden_normals = True
            o.modifiers.new('W', 'WEIGHTED_NORMAL'); bpy.ops.object.shade_smooth()
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); frame()
    return f
S('mod_subsurf_cage', R(mods('subsurf_cage')))
S('mod_mirror', R(mods('mirror')))
S('mod_bevel_harden', R(mods('bevel_harden')))
def obj(fn=None):
    def f():
        clear(); bpy.ops.mesh.primitive_monkey_add(); bpy.ops.object.shade_smooth()
        bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, -1)); bpy.context.view_layer.objects.active = bpy.data.objects['Suzanne']
        bpy.data.objects['Suzanne'].select_set(True); frame()
        if fn: fn()
    return f
S('obj_outline', R(obj()))
S('obj_cavity', R(obj(lambda: (setattr(sh(), 'show_cavity', True), setattr(sh(), 'cavity_type', 'BOTH')))))
S('obj_shadow', R(obj(lambda: setattr(sh(), 'show_shadows', True))))
S('obj_matcap', R(obj(lambda: setattr(sh(), 'light', 'MATCAP'))))
S('obj_flat', R(obj(lambda: setattr(sh(), 'light', 'FLAT'))))
S('obj_random', R(obj(lambda: setattr(sh(), 'color_type', 'RANDOM'))))
S('obj_xray', R(obj(lambda: setattr(sh(), 'show_xray', True))))
S('obj_wireframe_ovl', R(obj(lambda: setattr(ov(), 'show_wireframes', True))))
S('obj_face_orient', R(obj(lambda: setattr(ov(), 'show_face_orientation', True))))
S('obj_backface', R(obj(lambda: setattr(sh(), 'show_backface_culling', True))))
S('wireframe_shading', R(obj(lambda: setattr(sh(), 'type', 'WIREFRAME'))))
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
