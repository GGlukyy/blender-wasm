#VCLIB
# Grease Pencil, Image / UV / Node / Sequencer editors (viewcmp_win.sh edfeat, VC_LIM=1), web = desktop.
def gp(fx=None, mod=None, shade='RENDERED', prep=None):
    def f():
        s = clean(shade, q=(.707, .707, 0, 0), dist=5); O.object.grease_pencil_add(type='MONKEY'); o = bpy.context.object
        if prep: prep(o)
        if mod: m = o.modifiers.new('m', mod[0]); [setattr(m, k, v) for k, v in mod[1].items()]
        if fx: x = o.shader_effects.new('x', fx[0]); [setattr(x, k, v) for k, v in fx[1].items()]
    return f
def gpmat(mode=None, grad=None):
    def f(o):
        for i, m in enumerate(o.data.materials):
            g = m.grease_pencil
            if grad: g.fill_style = 'GRADIENT'; g.gradient_type = grad; g.fill_color = (.9, .2, .1, 1); g.mix_color = (.1, .2, .9, 1)
            if mode: g.mode = mode
    return f
def gpmask(o):
    l = o.data.layers
    if len(l) > 1: l[1].use_masks = True; l[1].mask_layers.add(l[0]); l[1].opacity = .6; l[1].blend_mode = 'MULTIPLY'
def img(kind):
    def f():
        clean('SOLID'); a = area(); a.type = 'IMAGE_EDITOR'; s = a.spaces[0]; s.mode = 'VIEW'; s.display_channels = 'COLOR_ALPHA'; bpy.context.scene.view_settings.view_transform = 'Standard'
        for i in list(bpy.data.images): bpy.data.images.remove(i)
        if kind == 'grid': i = bpy.data.images.new('g', 500, 300, alpha=True); i.generated_type = 'COLOR_GRID'
        else:
            i = bpy.data.images.new('g', 256, 256, alpha=True, float_buffer=True); i.pixels.foreach_set([v for y in range(256) for x in range(256) for v in (x / 128, y / 128, .2, 1 if (x // 32 + y // 32) % 2 else x / 256)])
        s.image = i
        if kind == 'float_r': s.display_channels = 'RED'
        if kind == 'float_a': s.display_channels = 'ALPHA'
        if kind == 'float_z': s.display_channels = 'COLOR'
        if kind == 'tile': s.use_image_pin = True; s.uv_editor.tile_grid_shape = (2, 2) if hasattr(s.uv_editor, 'tile_grid_shape') else None
    return f, lambda: at(O.image.view_zoom_ratio, ratio=1)
def uv():
    clean('SOLID'); add(M.primitive_monkey_add, size=2); O.object.mode_set(mode='EDIT'); M.select_all(action='SELECT'); a = area(); a.type = 'IMAGE_EDITOR'; s = a.spaces[0]; s.mode = 'UV'; s.image = None; s.uv_editor.show_stretch = True
def nodes_mat():
    clean('SOLID'); m = mat('n'); t, n, l, p = nodes(m); p.location = (0, 0); x = n('ShaderNodeTexNoise'); x.location = (-500, 100); r = n('ShaderNodeValToRGB'); r.location = (-300, 200); l(x.outputs[0], r.inputs[0]); l(r.outputs[0], p.inputs['Base Color']); c = n('ShaderNodeRGBCurve'); c.location = (-500, -250); fr = n('NodeFrame'); fr.label = 'Frame'; x.parent = fr; add(M.primitive_cube_add, m); a = area(); a.type = 'NODE_EDITOR'; a.ui_type = 'ShaderNodeTree'
def nodes_geo():
    clean('SOLID'); o = add(M.primitive_cube_add); g = bpy.data.node_groups.new('g', 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); n = g.nodes.new; i = n('NodeGroupInput'); u = n('NodeGroupOutput'); u.location = (700, 0); d = n('GeometryNodeDistributePointsOnFaces'); d.location = (200, 0); p = n('GeometryNodeInstanceOnPoints'); p.location = (430, 0); z = n('GeometryNodeRepeatInput') if hasattr(bpy.types, 'GeometryNodeRepeatInput') else None; g.links.new(i.outputs[0], d.inputs[0]); g.links.new(d.outputs[0], p.inputs[0]); g.links.new(p.outputs[0], u.inputs[0]); o.modifiers.new('g', 'NODES').node_group = g; a = area(); a.type = 'NODE_EDITOR'; a.ui_type = 'GeometryNodeTree'; a.spaces[0].node_tree = g
def vse(kind):
    def f():
        clean('SOLID'); sc = bpy.context.scene; se = sc.sequence_editor_create()
        for s in list(se.strips): se.strips.remove(s)
        a = se.strips.new_effect('a', 'COLOR', 1, 1, length=80); a.color = (.8, .2, .1); b = se.strips.new_effect('b', 'COLOR', 2, 20, length=80); b.color = (.1, .4, .9); b.transform.scale_x = .5; b.transform.rotation = .4; b.blend_type = 'ALPHA_OVER'; t = se.strips.new_effect('t', 'TEXT', 3, 1, length=60); t.text = 'Blender 5'; t.font_size = 120
        x = area(); x.type = 'SEQUENCE_EDITOR'; v = x.spaces[0]; v.view_type = kind; sc.frame_set(30)
    return f
def editor(t, prep=None):
    def f():
        clean('SOLID'); o = add(M.primitive_cube_add)
        for i, fr in enumerate((1, 20, 50)): o.location = (i, i * i, 0); o.keyframe_insert('location', frame=fr); o.rotation_euler = (i, 0, 0); o.keyframe_insert('rotation_euler', frame=fr)
        a = area(); a.type = 'VIEW_3D'; a.ui_type = t; bpy.context.scene.frame_set(12)
    return (f, lambda: at(prep)) if prep else f
S = [('warm', gp())] + [('gp_render', gp()), ('gp_solid', gp(shade='SOLID')), ('gp_dots', gp(prep=gpmat('DOTS'))), ('gp_box', gp(prep=gpmat('BOX'))), ('gp_lin', gp(prep=gpmat(None, 'LINEAR'))), ('gp_rad', gp(prep=gpmat(None, 'RADIAL'))), ('gp_mask', gp(prep=gpmask)), ('gp_blur', gp(('FX_BLUR', dict(size=(20, 20))))), ('gp_glow', gp(('FX_GLOW', dict(glow_color=(.2, .6, 1), size=(30, 30), threshold=.05)))), ('gp_rim', gp(('FX_RIM', dict(offset=(20, -20), blur=(5, 5))))), ('gp_shadow', gp(('FX_SHADOW', dict(offset=(30, -20), blur=(8, 8), shadow_color=(0, 0, 0, .7))))), ('gp_pixel', gp(('FX_PIXEL', dict(size=(8, 8))))), ('gp_swirl', gp(('FX_SWIRL', dict(radius=120, angle=2)))), ('gp_wave', gp(('FX_WAVE', dict(amplitude=20, period=30)))), ('gp_color', gp(('FX_COLORIZE', dict(mode='SEPIA')))), ('gp_flip', gp(('FX_FLIP', dict(use_flip_x=True)))),
    ('gp_noise', gp(mod=('GREASE_PENCIL_NOISE', dict(factor=1.0)))), ('gp_thick', gp(mod=('GREASE_PENCIL_THICKNESS', dict(thickness_factor=2.5)))), ('gp_dash', gp(mod=('GREASE_PENCIL_DASH', {}))), ('gp_outline', gp(mod=('GREASE_PENCIL_OUTLINE', {}))),
    ('img_grid', img('grid')), ('img_float', img('float')), ('img_float_r', img('float_r')), ('img_float_a', img('float_a')), ('img_color', img('float_z')), ('uv_stretch', (uv, lambda: at(O.image.view_all, fit_view=True))), ('node_mat', (nodes_mat, lambda: at(O.node.view_all))), ('node_geo', (nodes_geo, lambda: at(O.node.view_all))), ('vse_preview', vse('PREVIEW')), ('vse_strips', vse('SEQUENCER')), ('ed_graph', editor('FCURVES', O.graph.view_all)), ('ed_dope', editor('DOPESHEET', O.action.view_all)), ('ed_nla', editor('NLA_EDITOR')), ('ed_text', editor('TEXT_EDITOR')), ('ed_props', editor('PROPERTIES')), ('ed_outliner', editor('OUTLINER')), ('ed_spread', editor('SPREADSHEET')), ('ed_prefs', editor('PREFERENCES'))]
run(S, web=6.0)
