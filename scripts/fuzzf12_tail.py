# Second half of fuzzcmp_win.sh with TAIL=fuzzf12_tail.py: random scenes rendered with F12 (EEVEE or Workbench, random film / camera / passes / compositor nodes), shown in the Image Editor.
def cam(R):
    c = S().camera.data; k = R.choice(('type', 'lens', 'shift', 'clip')); a, b = R.random(), R.random()
    if k == 'type': c.type = R.choice(('ORTHO', 'ORTHO', 'PANO')); c.ortho_scale = 6 + 8 * a
    elif k == 'lens': c.lens = 20 + 60 * a
    elif k == 'shift': c.shift_x, c.shift_y = .3 * a - .15, .3 * b - .15
    else: c.clip_start = 8 + 2 * a
    return 'camera %s %.2f %.2f' % (k, a, b) + (' dof ' + str(setattr(c.dof, 'use_dof', True)) + rset(R, c.dof, n=2) if R.random() < .4 else '')
def film(R):
    r = S().render; k = R.choice(('transparent', 'border', 'crop', 'aspect', 'percent', 'mblur', 'overscan', 'filter')); t = R.random()
    if k == 'transparent': r.film_transparent = True
    elif k in ('border', 'crop'): r.use_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = .15, .7, .25, .9; r.use_crop_to_border = k == 'crop'
    elif k == 'aspect': r.pixel_aspect_x = 1.5
    elif k == 'percent': r.resolution_percentage = 63
    elif k == 'mblur':
        r.use_motion_blur = True; o = R.choice([o for o in bpy.data.objects if o.type not in ('CAMERA', 'EMPTY')]); o.keyframe_insert('location', frame=0); o.location.x += 1; o.rotation_euler.z += .5; o.keyframe_insert('location', frame=3); o.keyframe_insert('rotation_euler', frame=3)
    elif k == 'overscan': S().eevee.use_overscan = True; S().eevee.overscan_size = 10
    elif k == 'filter': r.filter_size = .2 + 5 * t
    return 'film ' + k
PASSES = {'z': 'Depth', 'mist': 'Mist', 'normal': 'Normal', 'position': 'Position', 'vector': 'Vector', 'diffuse_direct': 'Diffuse Direct', 'diffuse_color': 'Diffuse Color', 'glossy_direct': 'Glossy Direct', 'glossy_color': 'Glossy Color', 'emit': 'Emission', 'environment': 'Environment', 'shadow': 'Shadow', 'ambient_occlusion': 'Ambient Occlusion'}
def comp(R):
    sc = S(); G = sc.compositing_node_group
    if not G:
        G = bpy.data.node_groups.new('C', 'CompositorNodeTree'); G.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); sc.compositing_node_group = G; a = G.nodes.new('CompositorNodeRLayers'); o = G.nodes.new('NodeGroupOutput'); G.links.new(a.outputs['Image'], o.inputs[0]); t = 'new'
        if R.random() < .4:
            f = R.choice(list(PASSES)); s = next((x for x in ('use_pass_' + f, 'use_pass_' + f + '_pass') if hasattr(bpy.context.view_layer, x)), None)
            if s: setattr(bpy.context.view_layer, s, True); out('note pass', f); x = next((x for x in a.outputs if x.enabled and x.name in (PASSES[f], f)), None); x and G.links.new(x, o.inputs[0]); t += ' pass ' + f
    else: t = ''
    o = next(n for n in G.nodes if n.type == 'GROUP_OUTPUT'); x = next((q for q in G.nodes if q.type == 'SPLIT'), None); end = [q for q in x.inputs if q.type == 'RGBA'][1] if x else o.inputs[0]; src = end.links[0].from_socket; k = R.choice(COMP); n = G.nodes.new(k); t += ' ' + k[14:] + ' ' + rset(R, n, n=2, skip=('mute', 'hide', 'bl_icon', 'bl_width_default', 'bl_width_min', 'bl_width_max', 'bl_height_default', 'bl_height_min', 'bl_height_max', 'use_custom_color', 'width', 'height', 'width_hidden', 'select', 'show_options', 'show_preview', 'show_texture', 'location_absolute', 'location', 'color', 'warning_propagation'))
    for i in n.inputs:
        if i.type in ('VALUE', 'INT') and R.random() < .3:
            p = i.bl_rna.properties['default_value']; lo, hi = max(p.soft_min, -5), min(p.soft_max, 10); d = i.default_value; v = R.uniform(0, 400) if i.name in ('X', 'Y', 'Width', 'Height') else R.choice((1, d, min(5, hi))) if i.name == 'Size' else max(lo, min(hi, d + R.uniform(-.4, .4) * max(1, abs(d)))); i.default_value = int(v) if i.type == 'INT' else v; t += ' %s=%.2f' % (i.name, v)
        elif i.type == 'MENU' and R.random() < .5:
            try: i.default_value = '?'
            except TypeError as e: import re; m = re.findall(r"'([^']+)'", str(e).split('not found in')[-1]); v = R.choice(m); i.default_value = v; t += ' %s=%s' % (i.name, v)
    c = next((i for i in n.inputs if i.type == 'RGBA'), n.inputs[0]); G.links.new(src, c); G.links.new(next((x for x in n.outputs if x.type == 'RGBA'), n.outputs[0]), end)
    if 'SPLIT' not in [x.type for x in G.nodes]: # the plain render stays in one half: a black result still shows something
        x = G.nodes.new('CompositorNodeSplit'); G.links.new(next(q for q in G.nodes if q.type == 'R_LAYERS').outputs['Image'], x.inputs['Image']); G.links.new(o.inputs[0].links[0].from_socket, [q for q in x.inputs if q.type == 'RGBA'][1]); G.links.new(x.outputs[0], o.inputs[0])
    return 'comp ' + t
COMP = ['CompositorNode' + x for x in ('Blur', 'BilateralBlur', 'DBlur', 'Despeckle', 'DilateErode', 'Filter', 'Glare', 'Inpaint', 'Kuwahara', 'Lensdist', 'Pixelate', 'Sunbeams', 'Vecblur', 'Bokehblur', 'Antialiasing', 'Brightcontrast', 'ColorBalance', 'ColorCorrection', 'Exposure', 'HueSat', 'HueCorrect', 'Invert', 'Posterize', 'Tonemap', 'Convolve', 'CurveRGB',
    'Transform', 'Translate', 'Rotate', 'Scale', 'Flip', 'Crop', 'CornerPin', 'Normalize', 'SetAlpha', 'Premulkey', 'ChromaMatte', 'ColorSpill', 'Levels', 'IDMask', 'RGBToBW') if hasattr(bpy.types, 'CompositorNode' + x)]
def workbench(R): return 'workbench ' + rset(R, S().display.shading, n=3, skip=('type',)) + ' ' + rset(R, S().display, n=1, only=('render_aa', 'shadow_shift', 'matcap_ssao_distance'))
ACTF = [obj, light, eevee, eevee, scene, material, move, cam, cam, film, film, comp, comp, comp]
def reset12():
    r = S().render; S().compositing_node_group = None; defaults(r, RENDER + ('use_border', 'use_crop_to_border', 'pixel_aspect_x', 'resolution_percentage', 'engine')); defaults(S().display); defaults(S().display.shading); defaults(bpy.context.view_layer); [bpy.data.actions.remove(x) for x in list(bpy.data.actions)]
    r.resolution_x, r.resolution_y = 640, 400; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; r.compositor_device = 'GPU'; S().eevee.taa_render_samples = 16
def f12_of(k):
    R = random.Random(SEED * 1000 + k); T = []
    def do(f):
        def g():
            try:
                with ov(): t = f()
            except Exception as e: t = 'EXC ' + repr(e)[:160].replace('\n', ' ')
            out('at s%03d.%d %s' % (k, len(T), t)); T.append(t)
        return g
    def setup():
        fresh(); reset12(); t = new_scene(R); c = S().camera; c.location = (R.uniform(-4, 4), -9, R.uniform(1, 5)); c.rotation_euler = (Vector((0, 0, 0)) - c.location).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = 40
        if R.random() < .2: S().render.engine = 'BLENDER_WORKBENCH'; t += ' ' + workbench(R)
        for _ in range(NST):
            f = R.choice(ACTF)
            try: t += ' | ' + f(R)
            except Exception as e: t += ' | EXC ' + repr(e)[:100].replace('\n', ' ')
        r = S().render; r.use_multiview = False; r.resolution_x = 640; S().view_settings.exposure = max(-1.5, min(1.5, S().view_settings.exposure)); S().eevee.taa_render_samples = 16; return t
    def render(): S().render.filepath = os.path.join(TMP, 's%03d.png' % k); O.render.render(write_still=True); return 'rendered'
    def show(): a = area(); a.type = 'IMAGE_EDITOR'; a.spaces[0].image = bpy.data.images.load(S().render.filepath); a.spaces[0].display_channels = 'COLOR'; return 'shown'
    return (do(setup), do(render), do(show))
run([('warm', clean)] + [('s%03d' % k, f12_of(k)) for k in range(1, NSC + 1)], desk=2.5, web=2.5)
