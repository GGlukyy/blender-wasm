#VCLIB
# One stroke with every bundled brush (sculpt, vertex / weight / texture paint, Grease Pencil, hair), web = desktop: picture + "OPS num" line (OPS_BARGS=--enable-event-simulate viewcmp_win.sh brushfeat, VC_LIM=.5).
import numpy as np
P = {'sculpt': 'mesh_sculpt', 'vertex': 'mesh_vertex', 'weight': 'mesh_weight', 'texture': 'mesh_texture', 'gps': 'gp_sculpt', 'gpv': 'gp_vertex', 'gpw': 'gp_weight', 'gpd': 'gp_draw', 'curves': 'curve_sculpt'}
def act(kind, name): at(lambda: O.brush.asset_activate(asset_library_type='ESSENTIALS', asset_library_identifier='', relative_asset_identifier='brushes/essentials_brushes-%s.blend/Brush/%s' % (P[kind], name)))
def stroke(size=None, n=24, amp=.22):
    # Real input events (--enable-event-simulate), one per timer step.
    r = ctx()['region']; w, h = r.width, r.height; win = bpy.context.window_manager.windows[0]
    L = [(int(r.x + w * (.5 + amp * (2 * i / (n - 1) - 1) * .9)), int(r.y + h * (.5 + .12 * math.sin(i / (n - 1) * 5)))) for i in range(n)]
    E = [('MOUSEMOVE', 'NOTHING', L[0])] * 2 + [('LEFTMOUSE', 'PRESS', L[0])] + [('MOUSEMOVE', 'NOTHING', p) for p in L[1:]] + [('LEFTMOUSE', 'RELEASE', L[-1]), ('MOUSEMOVE', 'NOTHING', (r.x + r.width - 30, r.y + 30))]
    def t():
        a, b, (x, y) = E.pop(0); win.event_simulate(type=a, value=b, x=x, y=y); return .02 if E else None
    bpy.app.timers.register(t)
OLD = {}
def num(name, a, b=None):
    a = np.asarray(a, 'f').ravel(); d = np.abs(a - np.asarray(b, 'f').ravel()) if b is not None and np.size(b) == a.size else np.abs(a); out('num', name, 'n', a.size, 'moved', int((d > 1e-4).sum()), 'sum %.4g max %.4g' % (d.sum(), d.max() if d.size else 0))
def get(c, k, d): x = np.empty(len(c) * d, 'f'); c.foreach_get(k, x); return x
def base(dist=6): s = clean('SOLID', overlays=True, sun=0, dist=dist, q=(.78, .48, .21, .33)); s.overlay.show_floor = s.overlay.show_axis_x = s.overlay.show_axis_y = False; return s
def ball(sub=6):
    o = add(M.primitive_ico_sphere_add, subdivisions=sub, radius=1.6); return o
def sculpt(name):
    def setup():
        base(); multires = 'Multires' in name; o = ball(3 if multires else 6); o.name = 'S'
        if multires: m = o.modifiers.new('m', 'MULTIRES'); [O.object.multires_subdivide(modifier='m') for i in range(3)]
        if name.startswith(('Paint', 'Blend', 'Blur', 'Smear', 'Airbrush', 'Sharpen')) and not multires: c = o.data.color_attributes.new('C', 'FLOAT_COLOR', 'POINT'); [setattr(d, 'color', (.5 + .5 * (i % 2), .5, .2, 1)) for i, d in enumerate(c.data)]; area().spaces[0].shading.color_type = 'VERTEX'
        O.object.mode_set(mode='SCULPT'); act('sculpt', name)
    def go():
        o = bpy.context.object; me = o.data; b = bpy.context.tool_settings.sculpt.brush
        if b.name != name: out('ERR', name, 'brush is', b.name)
        O.ed.undo_push(message='x'); OLD.update(co=get(me.vertices, 'co', 3), c=get(me.color_attributes[0].data, 'color', 4) if me.color_attributes else None); stroke(amp=.1 if 'Cloth' in name else .22)
    def fin():
        O.object.mode_set(mode='OBJECT'); o = bpy.context.object; me = o.data; c = OLD['c']
        if 'Multires' in name: e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; num(name, get(e.vertices, 'co', 3)); return
        num(name, get(me.vertices, 'co', 3), OLD['co']); K = me.attributes.get('.sculpt_mask'); F = me.attributes.get('.sculpt_face_set')
        if K: num(name + '.mask', get(K.data, 'value', 1))
        if F: num(name + '.faces', np.sort(np.unique([d.value for d in F.data], return_counts=True)[1]))
        if c is not None: num(name + '.color', get(me.color_attributes[0].data, 'color', 4), c)
    if 'Multires' in name: return (setup, lambda: (act('sculpt', 'Draw'), stroke()), lambda: act('sculpt', name), go, fin)
    return (setup, go, fin)
def paint(kind, name):
    def setup():
        s = base(); o = ball(5); me = o.data
        if kind == 'vertex': c = me.color_attributes.new('C', 'FLOAT_COLOR', 'POINT'); [setattr(d, 'color', (.5 + .5 * (i % 2), .5, .2, 1)) for i, d in enumerate(c.data)]; O.object.mode_set(mode='VERTEX_PAINT')
        if kind == 'weight': g = o.vertex_groups.new(name='A'); [g.add([v.index], .5 * (v.index % 2), 'REPLACE') for v in me.vertices]; O.object.mode_set(mode='WEIGHT_PAINT')
        if kind == 'texture':
            m = mat('t'); t, n, l, p = nodes(m); i = n('ShaderNodeTexImage'); i.image = bpy.data.images.new('g', 512, 512, alpha=True); i.image.generated_type = 'COLOR_GRID'; l(i.outputs[0], p.inputs['Base Color']); t.nodes.active = i; me.materials.append(m); O.object.mode_set(mode='TEXTURE_PAINT'); s.shading.color_type = 'TEXTURE'
            ip = bpy.context.scene.tool_settings.image_paint
            if name == 'Mask': ip.stencil_image = bpy.data.images.new('st', 256, 256)
            if name == 'Clone': i2 = bpy.context.scene.cursor; i2.location = (1, 0, 1)
        act(kind, name)
    def go():
        o = bpy.context.object; me = o.data; W = lambda: [v.groups[0].weight if v.groups else 0 for v in me.vertices]; I = lambda: np.array(next(i for i in bpy.data.images if i.name.startswith('st' if name == 'Mask' else 'g')).pixels[:], 'f')
        f = {'vertex': lambda: get(me.color_attributes[0].data, 'color', 4), 'weight': W, 'texture': I}[kind]; OLD['f'], OLD['a'] = f, np.array(f()); stroke()
    return (setup, go, lambda: num(kind + '.' + name, OLD['f'](), OLD['a']))
def gp(kind, name):
    def setup():
        base(5); O.object.grease_pencil_add(type='MONKEY'); o = bpy.context.object; o.rotation_euler = (-.5, .3, .7); O.object.mode_set(mode={'gps': 'SCULPT_GREASE_PENCIL', 'gpv': 'VERTEX_GREASE_PENCIL', 'gpw': 'WEIGHT_GREASE_PENCIL', 'gpd': 'PAINT_GREASE_PENCIL'}[kind])
        if kind == 'gpw': o.vertex_groups.new(name='A'); [d.assign([i for i in range(20)], 1.0) if hasattr(d, 'assign') else None for d in ()]
        act(kind, name)
    def go():
        o = bpy.context.object; D = lambda: o.data.layers.active.frames[0].drawing if o.data.layers.active else o.data.layers[0].frames[0].drawing
        f = lambda: np.concatenate([get(l.frames[0].drawing.attributes['position'].data, 'vector', 3) for l in o.data.layers if l.frames]); OLD['f'], OLD['a'] = f, f(); stroke()
    def fin():
        o = bpy.context.object; num(kind + '.' + name, OLD['f'](), OLD['a'])
        for k, c, d in (('radius', 'value', 1), ('opacity', 'value', 1), ('vertex_color', 'color', 4)):
            X = [l.frames[0].drawing.attributes.get(k) for l in o.data.layers if l.frames]
            if any(X): num(kind + '.' + name + '.' + k, np.concatenate([get(x.data, c, d) for x in X if x]))
    return (setup, go, fin)
def curves(name):
    def setup():
        base(); s = add(M.primitive_uv_sphere_add, radius=1); c = bpy.data.hair_curves.new('h'); N = 400; c.add_curves([8] * N); G = math.pi * (3 - math.sqrt(5)); R = []
        for i in range(N): z = 1 - 2 * (i + .5) / N; r = math.sqrt(1 - z * z); R += [((r * math.cos(G * i)) * k, (r * math.sin(G * i)) * k, z * k) for k in [1 + .1 * j for j in range(8)]]
        c.position_data.foreach_set('vector', np.array(R, 'f').ravel()); c.surface = s; c.surface_uv_map = s.data.uv_layers[0].name; o = bpy.data.objects.new('h', c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True); s.select_set(False); O.object.mode_set(mode='SCULPT_CURVES'); O.curves.snap_curves_to_surface(attach_mode='NEAREST'); act('curves', name)
    def go():
        c = bpy.context.object.data; f = lambda: get(c.position_data, 'vector', 3); OLD['f'], OLD['a'] = f, f(); stroke()
    return (setup, go, lambda: num('curves.' + name, OLD['f'](), OLD['a']))
SC = ['Airbrush', 'Bend Boundary Cloth', 'Bend/Twist Cloth', 'Blend Hard', 'Blend Soft', 'Blend Square', 'Blob', 'Blur', 'Boundary', 'Clay', 'Clay Strips', 'Clay Thumb', 'Crease Polish', 'Crease Sharp', 'Density', 'Drag Cloth', 'Draw', 'Draw Sharp', 'Elastic Grab', 'Elastic Snake Hook', 'Erase Multires Displacement', 'Expand/Contract Cloth', 'Face Set Paint', 'Fill/Deepen', 'Flatten/Contrast', 'Grab', 'Grab 2D', 'Grab Cloth', 'Grab Planar Cloth ', 'Grab Random Cloth', 'Grab Silhouette', 'Inflate Cloth', 'Inflate/Deflate', 'Layer', 'Mask', 'Nudge', 'Paint Blend', 'Paint Hard', 'Paint Hard Pressure', 'Paint Soft', 'Paint Soft Pressure', 'Paint Square', 'Pinch Folds Cloth', 'Pinch Point Cloth', 'Pinch/Magnify', 'Plateau', 'Pose', 'Pull', 'Push Cloth', 'Relax Pinch', 'Relax Slide', 'Scene Project', 'Scrape Multiplane', 'Scrape/Fill', 'Sharpen', 'Smear', 'Smear Multires Displacement', 'Smooth', 'Snake Hook', 'Stretch/Move Cloth', 'Thumb', 'Trim', 'Twist', 'Twist Boundary Cloth']
PA = {'vertex': ['Airbrush', 'Average', 'Blur', 'Paint Hard', 'Paint Hard Pressure', 'Paint Soft', 'Paint Soft Pressure', 'Smear'], 'weight': ['Add Weight', 'Average', 'Blur', 'Set Weight', 'Smear'], 'texture': ['Airbrush', 'Blur', 'Clone', 'Erase Hard', 'Erase Pixel Art', 'Erase Soft', 'Fill', 'Mask', 'Paint Hard', 'Paint Hard Pressure', 'Paint Pixel Art', 'Paint Soft', 'Paint Soft Pressure', 'Smear']}
GP = {'gps': ['Clone', 'Grab', 'Pinch', 'Pull', 'Randomize', 'Smooth', 'Strength', 'Thickness', 'Twist'], 'gpv': ['Average', 'Blur', 'Paint', 'Replace', 'Smear'], 'gpw': ['Average', 'Blur', 'Paint', 'Smear'], 'gpd': ['Airbrush', 'Eraser Hard', 'Eraser Soft', 'Eraser Stroke', 'Ink Pen', 'Ink Pen Rough', 'Marker Bold', 'Marker Chisel', 'Pen', 'Pencil', 'Pencil Soft', 'Tint']}
CU = ['Add', 'Comb', 'Delete', 'Density', 'Grow/Shrink', 'Pinch', 'Puff', 'Pull Tips', 'Select', 'Slide', 'Smooth']
def key(k, n): return k + '_' + ''.join(c if c.isalnum() else '_' for c in n)
run([('warm', sculpt('Draw'))] + [(key('sc', n), sculpt(n)) for n in SC] + [(key(k, n), paint(k, n)) for k in PA for n in PA[k]] + [(key(k, n), gp(k, n)) for k in GP for n in GP[k]] + [(key('cu', n), curves(n)) for n in CU], desk=1.0, web=1.3)
