# Paint / sculpt / UV display web vs desktop 5.3.0 (8. 12.): monkey in Edit/Object Mode, one overlay/option per step,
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
def hide_brush():
    ts = bpy.context.scene.tool_settings
    for p in (ts.weight_paint, ts.vertex_paint, ts.sculpt, ts.image_paint):
        if p and hasattr(p, 'show_brush'): p.show_brush = False
def monkey(sub=1):
    hide_brush()
    clear(); bpy.ops.mesh.primitive_monkey_add(); o = bpy.context.object
    if sub:
        m = o.modifiers.new('S', 'SUBSURF'); m.levels = sub; bpy.ops.object.modifier_apply(modifier='S')
    return o
def weights():
    o = monkey(); g = o.vertex_groups.new(name='G')
    for v in o.data.vertices: g.add([v.index], max(0.0, min(1.0, (v.co.x + 1.2) / 2.4)), 'REPLACE')
    bpy.ops.object.mode_set(mode='WEIGHT_PAINT'); nobrush(); frame()
def vcols():
    o = monkey(); a = o.data.color_attributes.new('C', 'BYTE_COLOR', 'CORNER')
    for i, l in enumerate(o.data.loops):
        co = o.data.vertices[l.vertex_index].co; a.data[i].color = ((co.x + 1.4) / 2.8, (co.z + 1) / 2, 0.3, 1)
    bpy.ops.object.mode_set(mode='VERTEX_PAINT'); nobrush(); frame()
def sculpt_mask():
    o = monkey(2); bpy.ops.object.mode_set(mode='SCULPT')
    a = o.data.attributes.get('.sculpt_mask') or o.data.attributes.new('.sculpt_mask', 'FLOAT', 'POINT')
    bpy.ops.object.mode_set(mode='OBJECT'); o = bpy.context.object
    a = o.data.attributes.get('.sculpt_mask') or o.data.attributes.new('.sculpt_mask', 'FLOAT', 'POINT')
    for i, v in enumerate(o.data.vertices): a.data[i].value = 1.0 if v.co.x > 0.2 else 0.0
    bpy.ops.object.mode_set(mode='SCULPT'); nobrush(); frame()
def face_sets():
    o = monkey(2); bpy.ops.object.mode_set(mode='OBJECT')
    a = o.data.attributes.new('.sculpt_face_set', 'INT', 'FACE')
    for i, p in enumerate(o.data.polygons): a.data[i].value = 1 + int((p.center.x + 1.5) * 2) + 3 * int(p.center.z > 0)
    bpy.ops.object.mode_set(mode='SCULPT'); nobrush(); sp().overlay.show_sculpt_face_sets = True; frame()
def tex_paint():
    o = monkey(); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.object.mode_set(mode='OBJECT')  # built-in monkey UVs (Smart UV differs Win/Linux = upstream H65)
    img = bpy.data.images.new('T', 256, 256); img.generated_type = 'COLOR_GRID'
    m = bpy.data.materials.new('TM'); m.use_nodes = True; t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = img
    m.node_tree.links.new(t.outputs['Color'], m.node_tree.nodes['Principled BSDF'].inputs['Base Color']); m.node_tree.nodes.active = t
    o.data.materials.append(m)
    bpy.ops.object.mode_set(mode='TEXTURE_PAINT'); nobrush(); frame()
def uv_editor(stretch=None):
    def f():
        o = monkey(0); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')  # built-in monkey UVs
        a = v3d_area(); a.type = 'IMAGE_EDITOR'; s = a.spaces.active; s.mode = 'UV'
        if stretch: s.uv_editor.show_stretch = True; s.uv_editor.display_stretch_type = stretch
        with bpy.context.temp_override(window=bpy.context.window_manager.windows[0], area=a, region=next(r for r in a.regions if r.type == 'WINDOW')):
            bpy.ops.image.view_all(fit_view=True)
    return f
def back3d():
    a = next(a for a in bpy.context.window_manager.windows[0].screen.areas if a.type == 'IMAGE_EDITOR'); a.type = 'VIEW_3D'
S('weight_paint', weights)
S('vertex_paint', vcols)
S('sculpt_mask', sculpt_mask)
# face sets: colours come from a time-based seed (mesh.cc, desktop too) -> not comparable
S('texture_paint', tex_paint)
S('uv_edit', uv_editor())
S('uv_back1', back3d)
S('uv_stretch_angle', uv_editor('ANGLE'))
S('uv_back2', back3d)
S('uv_stretch_area', uv_editor('AREA'))
S('uv_back3', back3d)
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
