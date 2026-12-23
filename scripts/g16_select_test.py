# G16 #1 + #4: selecting by box / circle / lasso / click in Edit Mode (several objects, modifiers on the cage, hidden parts) and the paint masks
# in Weight / Vertex / Texture Paint = desktop. Solid shading, no X-Ray: the select buffer decides what is visible. "OPS g16 <case> n=… ids".
import bpy, bmesh, sys, math, random
from mathutils import Quaternion
def out(*a): print(*a); sys.stdout.flush()
DESK = sys.platform != 'emscripten'; O = bpy.ops; D = bpy.data
if DESK: bpy.context.preferences.view.show_splash = False
def ctx():
    w = bpy.context.window_manager.windows[0]; a = max((a for a in w.screen.areas if a.type == 'VIEW_3D'), key=lambda a: a.width * a.height); return dict(window=w, area=a, region=next(r for r in a.regions if r.type == 'WINDOW'))
def clean(persp='PERSP', q=(.78, .48, .21, .33), dist=7):
    if bpy.context.object and bpy.context.object.mode != 'OBJECT': O.object.mode_set(mode='OBJECT')
    for o in list(D.objects): D.objects.remove(o)
    s = ctx()['area'].spaces[0]; s.shading.type = 'SOLID'; s.shading.show_xray = False; s.show_gizmo = False; r = s.region_3d; r.view_perspective = persp; r.view_rotation = Quaternion(q).normalized(); r.view_location = (0, 0, 0); r.view_distance = dist
def edit(*obs):
    O.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]; O.object.mode_set(mode='EDIT')
def multi():
    clean(); O.mesh.primitive_cube_add(size=1.6, location=(1.2, -1.2, .6)); a = bpy.context.object; O.mesh.primitive_torus_add(major_segments=24, minor_segments=8, rotation=(.5, .3, 0)); b = bpy.context.object; O.mesh.primitive_grid_add(x_subdivisions=6, y_subdivisions=6, size=5, location=(0, 0, -1)); return edit(a, b, bpy.context.object)
def cage():
    clean(dist=5); O.mesh.primitive_monkey_add(); o = bpy.context.object; m = o.modifiers.new('s', 'SUBSURF'); m.levels = 1; m.show_in_editmode = m.show_on_cage = True; edit(o)
def mirror():
    clean(dist=5); O.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, location=(1, 0, 0)); O.object.transform_apply(); o = bpy.context.object; m = o.modifiers.new('m', 'MIRROR'); m.show_in_editmode = m.show_on_cage = True; d = o.modifiers.new('d', 'SIMPLE_DEFORM'); d.deform_method = 'TWIST'; d.angle = 1; d.show_in_editmode = d.show_on_cage = True; edit(o)
def pillar():
    clean('ORTHO', (1, 0, 0, 0), 6); O.mesh.primitive_plane_add(size=4); a = bpy.context.object; O.mesh.primitive_cube_add(size=.5, location=(0, 0, 1)); edit(a, bpy.context.object)
def near():
    clean(dist=1.2); O.mesh.primitive_grid_add(x_subdivisions=8, y_subdivisions=8, size=8, location=(0, 0, -.6)); a = bpy.context.object; O.mesh.primitive_ico_sphere_add(subdivisions=3, radius=.5); edit(a, bpy.context.object)
def hidden():
    clean(); O.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1.8); o = bpy.context.object; edit(o); b = bmesh.from_edit_mesh(o.data)
    for f in b.faces: f.select_set(f.calc_center_median().y < -.5)
    bmesh.update_edit_mesh(o.data); O.mesh.hide()
def paint(mode, vert):
    def f():
        clean(dist=5); O.mesh.primitive_monkey_add(); o = bpy.context.object; o.modifiers.new('s', 'SUBSURF').levels = 1; o.vertex_groups.new(name='G'); o.data.color_attributes.new('c', 'FLOAT_COLOR', 'CORNER')
        for p in o.data.polygons: p.hide = p.index % 17 == 0
        O.object.mode_set(mode=mode); o.data.use_paint_mask = not vert; o.data.use_paint_mask_vertex = vert
    return f
SCENES = [('multi', multi, 'VEF'), ('cage', cage, 'VEF'), ('mirror', mirror, 'VEF'), ('pillar', pillar, 'VEF'), ('near', near, 'VEF'), ('hidden', hidden, 'VEF'), ('weight_f', paint('WEIGHT_PAINT', False), 'P'), ('weight_v', paint('WEIGHT_PAINT', True), 'Q'), ('vertex_f', paint('VERTEX_PAINT', False), 'P'), ('texture_f', paint('TEXTURE_PAINT', False), 'P')]
def sel(k):
    r = []
    for i, o in enumerate(sorted(bpy.context.objects_in_mode_unique_data, key=lambda o: o.name) if k in 'VEF' else [bpy.context.object]):
        # by position: the order of edges / faces of a UV sphere is not the same on every platform
        if k in 'VEF': b = bmesh.from_edit_mesh(o.data); L = [e.co if k == 'V' else (e.verts[0].co + e.verts[1].co) / 2 if k == 'E' else e.calc_center_median() for e in {'V': b.verts, 'E': b.edges, 'F': b.faces}[k] if e.select]
        else: L = [e.center if k == 'P' else e.co for e in (o.data.polygons if k == 'P' else o.data.vertices) if e.select]
        r += ['%d:%s' % (i, '/'.join('%d' % round(v * 500) for v in x)) for x in L]
    return r
def deselect(k): O.mesh.select_all(action='DESELECT') if k in 'VEF' else (O.paint.face_select_all if k == 'P' else O.paint.vert_select_all)(action='DESELECT')
def ops(name, k):
    c = ctx(); W, H = c['region'].width, c['region'].height; rnd = random.Random(name + k)
    with bpy.context.temp_override(**c):
        if k in 'VEF': O.mesh.select_mode(type={'V': 'VERT', 'E': 'EDGE', 'F': 'FACE'}[k])
        for i in range(22):
            deselect(k); x, y = rnd.randint(int(W * .2), int(W * .8)), rnd.randint(int(H * .12), int(H * .88)); w, h = rnd.randint(8, 260), rnd.randint(8, 260); t = 'box circle lasso click'.split()[i % 4]
            if i < 2: x, y, w, h, t = W // 2, H // 2, W // 2 - 10, H // 2 - 10, 'box'
            if t == 'box': O.view3d.select_box(xmin=x - w, xmax=x + w, ymin=y - h, ymax=y + h, mode='SET', wait_for_input=False)
            elif t == 'circle': O.view3d.select_circle(x=x, y=y, radius=w // 3 + 4, mode='SET', wait_for_input=False)
            elif t == 'lasso': O.view3d.select_lasso(path=[dict(name='', loc=(x + w * math.cos(a) * (1 - .4 * (j % 2)), y + h * math.sin(a) * (1 - .4 * (j % 2))), time=0) for j, a in enumerate(n * math.tau / 10 for n in range(10))], mode='SET')
            else: O.view3d.select(location=(x, y), deselect_all=True)
            s = sel(k); out('OPS g16 %s.%s.%d.%s n=%d ids=%s' % (name, k, i, t, len(s), ','.join(s)))
Q = []
for n, f, ks in SCENES:
    Q.append((f, 1.5)); Q += [((lambda n=n, k=k: ops(n, k)), .3) for k in ks]
def tick():
    f, w = Q.pop(0)
    try:
        with bpy.context.temp_override(**ctx()): f()
        ctx()['area'].tag_redraw()
    except Exception as e: out('OPS ERR', repr(e)[:300])
    if Q: return w
    out('OPS_DONE')
    if DESK: O.wm.quit_blender()
bpy.app.timers.register(tick, first_interval=5.0)
