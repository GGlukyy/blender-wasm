# Interactive tools web vs desktop: the same real input events (Window.event_simulate, --enable-event-simulate) go into desktop Blender 5.3.1
# (hidden window, desk_gui.sh) and into the web build; afterwards the scene must be the same. Covers modal operators, clicks, drags, strokes,
# undo. Output lines "EV <case> <text>"; evsim_win.sh compares them (numbers with a tolerance).
import bpy, bmesh, sys, os, math, traceback
from mathutils import Vector, Quaternion
from bpy_extras.view3d_utils import location_3d_to_region_2d
D = bpy.data; O = bpy.ops
def out(*a): print(*a); sys.stdout.flush()
TMP = '/tmp/evsim' if sys.platform == 'emscripten' else os.path.join(os.getcwd(), 'evsim_tmp').replace('\\', '/')
os.makedirs(TMP, exist_ok=True)
def win(): return bpy.context.window_manager.windows[0]
def area(t='VIEW_3D'): return max((a for a in win().screen.areas if a.type == t), key=lambda a: a.width * a.height)
def reg(a): return next(r for r in a.regions if r.type == 'WINDOW')
def ov(t='VIEW_3D'): a = area(t); return bpy.context.temp_override(window=win(), screen=win().screen, area=a, region=reg(a))
def act(): return win().view_layer.objects.active
# ---- places: 3D point / region fraction → window pixels, computed when the event is sent
def P(*c): return lambda: (lambda r, p: (int(r.x + p.x), int(r.y + p.y)))(reg(area()), location_3d_to_region_2d(reg(area()), area().spaces[0].region_3d, Vector(c)))
def F(x, y, t='VIEW_3D'): return lambda: (int(reg(area(t)).x + reg(area(t)).width * x), int(reg(area(t)).y + reg(area(t)).height * y))
def V(t, x, y): return lambda: (lambda r, p: (int(r.x + p[0]), int(r.y + p[1])))(reg(area(t)), reg(area(t)).view2d.view_to_region(x, y, clip=False))
def off(p, dx, dy): return lambda: (p()[0] + dx, p()[1] + dy)
cur = [700, 400]
def ev(t, v, p=None, m='', u=None):
    if p is not None: cur[0], cur[1] = p()
    kw = dict(type=t, value=v, x=cur[0], y=cur[1], shift='s' in m, ctrl='c' in m, alt='a' in m)
    if u: kw['unicode'] = u
    win().event_simulate(**kw)
UNI = {'ZERO': '0', 'ONE': '1', 'TWO': '2', 'THREE': '3', 'FOUR': '4', 'FIVE': '5', 'SIX': '6', 'SEVEN': '7', 'EIGHT': '8', 'NINE': '9', 'PERIOD': '.', 'MINUS': '-', 'EQUAL': '=', 'NUMPAD_PLUS': '+', 'SPACE': ' '}
def K(*keys):
    r = []
    for k in keys:
        m, n = k.split('.') if '.' in k and k != '.' else ('', k)
        u = UNI.get(n) or (n.lower() if len(n) == 1 and not m else None)
        r += [lambda n=n, m=m, u=u: ev(n, 'PRESS', m=m, u=u), lambda n=n, m=m: ev(n, 'RELEASE', m=m)]
    return r
def M(*ps): return [lambda p=p: ev('MOUSEMOVE', 'NOTHING', p) for p in ps]
def C(p, m='', b='LEFTMOUSE'): return M(p) + [lambda: ev(b, 'PRESS', p, m), lambda: ev(b, 'RELEASE', p, m)]
def DR(ps, m='', b='LEFTMOUSE', n=6):
    r = M(ps[0]) + [lambda: ev(b, 'PRESS', ps[0], m)]
    for a, c in zip(ps, ps[1:]):
        for i in range(1, n + 1): r.append(lambda a=a, c=c, i=i: ev('MOUSEMOVE', 'NOTHING', lambda: tuple(int(x + (y - x) * i / n) for x, y in zip(a(), c())), m))
    return r + [lambda: ev(b, 'RELEASE', ps[-1], m)]
def W(up, n=1): return [lambda: ev('WHEELUPMOUSE' if up else 'WHEELDOWNMOUSE', 'PRESS')] * n
FAST = bool(os.environ.get('EV_FAST') or globals().get('EV_FAST_', ''))   # a user in a hurry: no rest between the events (finds answers that come from an older state)
WAIT = [None] * (0 if FAST else 4)
def PY(f): return [f]
# ---- scenes
def view(axis='FRONT', persp=False, dist=8):
    rv = area().spaces[0].region_3d; rv.view_perspective = 'PERSP' if persp else 'ORTHO'; rv.view_location = (0, 0, 0); rv.view_distance = dist
    rv.view_rotation = {'FRONT': Quaternion((1, 0, 0), math.pi / 2), 'TOP': Quaternion(), 'TQ': Quaternion((0.78, 0.48, 0.21, 0.33)).normalized()}[axis]
def base(axis='FRONT', kind='cube', mode=None, sel='SELECT', smode=(True, False, False), persp=False, dist=8, cuts=0):
    def f():
        O.wm.read_homefile(use_factory_startup=True); bpy.context.preferences.view.show_splash = False
        if FAST: bpy.context.preferences.view.smooth_view = 0
        for o in list(D.objects): D.objects.remove(o)
        with ov():
            view(axis, persp, dist); area().spaces[0].overlay.show_floor = False
            if kind == 'cube': O.mesh.primitive_cube_add()
            elif kind == 'grid': O.mesh.primitive_grid_add(x_subdivisions=8, y_subdivisions=8, size=4)
            elif kind == 'sphere': O.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=2)
            elif kind == 'two': O.mesh.primitive_cube_add(location=(-2, 0, 0)); O.mesh.primitive_cube_add(location=(2, 0, 0))
            elif kind == 'bez': O.curve.primitive_bezier_curve_add()
            elif kind == 'arm': O.object.armature_add()
            elif kind == 'gp': O.object.grease_pencil_add(type='EMPTY')
            elif kind == 'txt': O.object.text_add()
            if mode: O.object.mode_set(mode=mode)
            if mode == 'EDIT' and act().type == 'MESH':
                win().scene.tool_settings.mesh_select_mode = smode
                if cuts: O.mesh.select_all(action='SELECT'); O.mesh.subdivide(number_cuts=cuts)
                O.mesh.select_all(action=sel)
    return f
def big(ui, f=None):
    def g():
        a = area(); a.ui_type = ui
        if f: f(a)
    return g
def nodes():
    base()(); m = D.materials.new('M'); m.use_nodes = True; act().data.materials.append(m); t = m.node_tree; n = t.nodes.new('ShaderNodeTexNoise'); n.location = (-400, 0); big('ShaderNodeTree')()
def nview():
    with ov('NODE_EDITOR'): O.node.view_all()
def N(name, sx=.5, sy=.9): return lambda: (lambda n, r, s: (lambda p: (int(r.x + p[0]), int(r.y + p[1])))(r.view2d.view_to_region((n.location_absolute.x + n.width * sx) * s, (n.location_absolute.y - 12) * s, clip=False)))(D.materials['M'].node_tree.nodes[name], reg(area('NODE_EDITOR')), bpy.context.preferences.system.ui_scale)
def keys():
    base()(); o = act()
    for f, v in ((1, 0), (20, 2), (40, 1)): o.location.x = v; o.keyframe_insert('location', index=0, frame=f)
    big('FCURVES')()
def gview():
    with ov('GRAPH_EDITOR'): O.graph.view_all()
def reopen():
    base()()
    with ov(): O.object.modifier_add(type='SUBSURF'); O.wm.save_as_mainfile(filepath=TMP + '/r.blend')
    O.wm.open_mainfile(filepath=TMP + '/r.blend')
def uvs():
    base('TOP', 'grid', 'EDIT')(); win().scene.tool_settings.use_uv_select_sync = False; big('UV')()
def uview():
    with ov('IMAGE_EDITOR'): O.image.view_all(fit_view=True)
def dope(): keys(); area('GRAPH_EDITOR').ui_type = 'DOPESHEET'
def dview():
    with ov('DOPESHEET_EDITOR'): O.action.view_all()
def seqs():
    base()(); sc = win().scene; se = sc.sequence_editor_create(); win().workspace.sequencer_scene = sc
    for i in range(3): se.strips.new_effect('S%d' % i, 'COLOR', i + 1, 1 + i * 20, length=30).color = (1, 0, 0)
    for x in se.strips: x.select = False
    sc.frame_current = 12; big('SEQUENCE_EDITOR')()
def sview():
    with ov('SEQUENCE_EDITOR'): O.sequencer.view_all()
def outl(row):   # n-th object row of the outliner, from the top (Scene Collection, Collection, objects…)
    def f(): r = reg(area("OUTLINER")); h = 20 * bpy.context.preferences.system.ui_scale; return (int(r.x + r.width * .45), int(r.y + r.height - 4 - h * (row + .5)))   # asked when the event is sent: the areas of the case definition are gone after a file is read
    return f
def txt():
    base()(); t = D.texts.new('T'); big('TEXT_EDITOR', lambda a: setattr(a.spaces.active, 'text', t))()
VL = []
def viewline(): rv = area().spaces[0].region_3d; VL[:] = ['view %s rot=%s loc=%s dist=%.3f cursor=%s local=%s' % (rv.view_perspective, r3(rv.view_rotation), r3(rv.view_location), rv.view_distance, r3(win().scene.cursor.location), area().spaces[0].local_view is not None)]
def O_tool(n):
    with ov(): O.wm.tool_set_by_id(name=n)
c0 = P(0, 0, 0)
CASES = {
 # object mode
 'obj_g_x2': (base(), M(c0) + K('G', 'X', 'TWO', 'RET')), 'obj_g_mouse': (base(), M(c0) + K('G') + M(P(1, 0, 1), P(2, 0, 1)) + C(P(2, 0, 1))[1:]), 'obj_g_snap': (base(), M(c0) + K('G') + [lambda: ev('LEFT_CTRL', 'PRESS', m='c')] + [lambda: ev('MOUSEMOVE', 'NOTHING', P(1.3, 0, .8), 'c')] + [lambda: ev('LEFTMOUSE', 'PRESS', P(1.3, 0, .8), 'c'), lambda: ev('LEFTMOUSE', 'RELEASE', m='c'), lambda: ev('LEFT_CTRL', 'RELEASE')]),
 'obj_r_z45': (base('TOP'), M(P(2, 0, 0)) + K('R', 'FOUR', 'FIVE', 'RET')), 'obj_r_trackball': (base(), M(P(2, 0, 0)) + K('R', 'R') + M(P(2, 0, 1)) + K('RET')), 'obj_s_half': (base(), M(P(2, 0, 0)) + K('S', 'PERIOD', 'FIVE', 'RET')), 'obj_s_plane': (base(), M(P(2, 0, 0)) + K('S', 's.Z', 'TWO', 'RET')),
 'obj_dup': (base(), M(c0) + K('s.D', 'X', 'THREE', 'RET', 'a.D', 'Z', 'TWO', 'RET')), 'obj_cancel': (base(), M(c0) + K('G') + M(P(2, 0, 1)) + K('ESC')), 'obj_del': (base('FRONT', 'two'), M(c0) + K('X') + WAIT + K('D') + WAIT), 'obj_hide': (base('FRONT', 'two'), M(c0) + K('H', 'a.H')), 'obj_join': (base('FRONT', 'two'), M(c0) + K('A', 'c.J')),
 'obj_click': (base('FRONT', 'two'), C(P(-2, 0, 0)) + C(P(2, 0, 0), 's')), 'obj_box': (base('FRONT', 'two'), M(P(-4, 0, 2)) + K('B') + DR([P(-4, 0, 2), P(0, 0, -2)])), 'obj_parent': (base('FRONT', 'two'), M(c0) + K('A', 'c.P') + WAIT + K('RET') + WAIT), 'obj_undo': (base(), M(c0) + K('G', 'X', 'TWO', 'RET', 'R', 'Y', 'FOUR', 'FIVE', 'RET', 'S', 'TWO', 'RET', 'c.Z', 'c.Z', 'cs.Z')),
 'obj_repeat': (base(), M(c0) + K('s.D', 'X', 'ONE', 'RET', 's.R', 's.R')), 'obj_menu_add': (base('FRONT', 'none'), M(c0) + K('s.A') + WAIT + K('M') + WAIT + K('U') + WAIT), 'obj_tweak': (base(), DR([c0, P(1.5, 0, 1)]) + WAIT),
 # edit mesh
 'ed_extrude': (base('TQ', mode='EDIT', sel='DESELECT', smode=(False, False, True)), C(P(0, 0, 1)) + K('E', 'ONE', 'RET')), 'ed_extrude_mouse': (base('FRONT', mode='EDIT'), M(c0) + K('E') + M(P(0, 0, 1)) + K('Z') + M(P(0, 0, 2)) + C(P(0, 0, 2))[1:]), 'ed_inset': (base('TOP', 'grid', 'EDIT'), M(P(2.5, 0, 0)) + K('I') + M(P(2, 0, 0)) + C(P(2, 0, 0))[1:]), 'ed_inset_num': (base('TOP', 'grid', 'EDIT'), M(P(2.5, 0, 0)) + K('I', 'PERIOD', 'TWO', 'RET')),
 'ed_bevel': (base('TQ', mode='EDIT'), M(c0) + K('c.B') + M(P(.2, 0, .2)) + W(1, 2) + M(P(.4, 0, .3)) + C(P(.4, 0, .3))[1:]), 'ed_bevel_num': (base('TQ', mode='EDIT'), M(c0) + K('c.B', 'PERIOD', 'TWO', 'RET')), 'ed_vbevel': (base('TQ', mode='EDIT'), M(c0) + K('cs.B', 'PERIOD', 'TWO', 'RET')),
 'ed_loopcut': (base('FRONT', mode='EDIT'), M(P(0, -1, 1)) + K('c.R') + M(P(.1, -1, .98), P(0, -1, .97)) + W(1, 2) + C(P(0, -1, .97))[1:] + M(P(.3, -1, .97)) + C(P(.3, -1, .97))[1:]), 'ed_loopcut_center': (base('FRONT', mode='EDIT'), M(P(-1, -1, 0)) + K('c.R') + M(P(-.98, -1, .1), P(-.97, -1, 0)) + C(P(-.97, -1, 0))[1:] + K('ESC')),
 'ed_knife': (base('FRONT', mode='EDIT'), M(P(-1.5, 0, .3)) + K('K') + WAIT + C(P(-1.5, 0, .3)) + C(P(1.5, 0, -.4)) + K('RET') + WAIT), 'ed_knife_through': (base('FRONT', mode='EDIT'), M(P(-1.5, 0, .3)) + K('K', 'X') + WAIT + C(P(-1.5, 0, .3)) + C(P(1.5, 0, .3)) + K('RET') + WAIT), 'ed_gg': (base('TOP', 'grid', 'EDIT', 'DESELECT', (False, True, False)), C(P(0, .25, 0), 'a') + K('G', 'G', 'PERIOD', 'FIVE', 'RET')),
 'ed_loopsel': (base('TOP', 'grid', 'EDIT', 'DESELECT', (False, True, False)), C(P(0, .25, 0), 'a')), 'ed_ringsel': (base('TOP', 'grid', 'EDIT', 'DESELECT', (False, True, False)), C(P(0, .25, 0), 'ca')), 'ed_path': (base('TOP', 'grid', 'EDIT', 'DESELECT'), C(P(-2, -2, 0)) + C(P(2, 1, 0), 'c')), 'ed_pick': (base('TOP', 'grid', 'EDIT', 'DESELECT'), C(P(-1, -1, 0)) + C(P(1, 1, 0), 's') + C(P(1, 1, 0), 's')),
 'ed_box': (base('TOP', 'grid', 'EDIT', 'DESELECT'), M(P(-1.2, 1.2, 0)) + K('B') + DR([P(-1.2, 1.2, 0), P(.7, -.7, 0)])), 'ed_box_sub': (base('TOP', 'grid', 'EDIT'), M(P(-1.2, 1.2, 0)) + K('B') + DR([P(-1.2, 1.2, 0), P(.7, -.7, 0)], 'c')), 'ed_circle': (base('TOP', 'grid', 'EDIT', 'DESELECT'), M(P(-1, 0, 0)) + K('C') + W(0, 2) + DR([P(-1, 0, 0), P(1, 1, 0)]) + K('ESC')), 'ed_lasso': (base('TOP', 'grid', 'EDIT', 'DESELECT'), DR([P(-1.7, -1.7, 0), P(1.2, -1.7, 0), P(1.2, .7, 0), P(-1.7, 1.2, 0)], 'c', 'RIGHTMOUSE')),
 'ed_linked': (base('FRONT', 'cube', 'EDIT', 'DESELECT'), M(P(1, -1, 1)) + K('L')), 'ed_more': (base('TOP', 'grid', 'EDIT', 'DESELECT'), C(P(0, 0, 0)) + K('c.NUMPAD_PLUS', 'c.NUMPAD_PLUS', 'c.NUMPAD_MINUS')), 'ed_prop': (base('TOP', 'grid', 'EDIT', 'DESELECT'), C(P(0, 0, 0)) + K('O', 'G', 'Z', 'ONE') + W(0, 3) + K('RET')), 'ed_merge': (base('TOP', 'grid', 'EDIT', 'DESELECT'), C(P(0, 0, 0)) + C(P(.5, 0, 0), 's') + K('M') + WAIT + K('C') + WAIT),
 'ed_rip': (base('TOP', 'grid', 'EDIT', 'DESELECT'), C(P(0, 0, 0)) + M(P(.2, .1, 0)) + K('V') + M(P(.5, .3, 0)) + C(P(.5, .3, 0))[1:]), 'ed_fill': (base('TOP', 'grid', 'EDIT', 'DESELECT', (False, False, True)), C(P(.25, .25, 0)) + K('X') + WAIT + K('F') + WAIT + C(P(.25, 0, 0), 'a') + K('F')), 'ed_dissolve': (base('TOP', 'grid', 'EDIT', 'DESELECT'), C(P(0, 0, 0)) + K('c.X')), 'ed_sep': (base('TOP', 'grid', 'EDIT', 'DESELECT', (False, False, True)), C(P(.25, .25, 0)) + K('P') + WAIT + K('S') + WAIT),
 'ed_undo': (base('TOP', 'grid', 'EDIT'), M(P(2.5, 0, 0)) + K('I', 'PERIOD', 'TWO', 'RET', 'E', 'ONE', 'RET', 'c.Z', 'c.Z', 'cs.Z', 'TAB', 'c.Z', 'cs.Z')), 'ed_modes': (base('TOP', 'grid', 'EDIT'), M(c0) + K('THREE', 'TWO', 'ONE', 'THREE')), 'ed_hide': (base('TOP', 'grid', 'EDIT', 'DESELECT', (False, False, True)), C(P(.25, .25, 0)) + K('s.H', 'A', 'a.H')), 'ed_mark': (base('TOP', 'grid', 'EDIT', 'DESELECT', (False, True, False)), C(P(0, .25, 0), 'a') + K('U') + WAIT + K('M') + WAIT),
 'ed_shrink': (base('TQ', mode='EDIT'), M(P(1, 0, 0)) + K('a.S', 'PERIOD', 'FIVE', 'RET')), 'ed_dup_split': (base('TOP', 'grid', 'EDIT', 'DESELECT', (False, False, True)), C(P(.25, .25, 0)) + K('s.D', 'Z', 'ONE', 'RET', 'Y') + WAIT),
 # other types
 'cu_extrude': (base('TOP', 'bez', 'EDIT'), C(P(1, 0, 0)) + K('E', 'X', 'ONE', 'RET', 'V') + WAIT + K('V') + WAIT), 'cu_g': (base('TOP', 'bez', 'EDIT'), C(P(1, 0, 0)) + K('G', 'Y', 'ONE', 'RET')), 'arm_extrude': (base('FRONT', 'arm', 'EDIT'), C(P(0, 0, 1)) + K('E', 'X', 'ONE', 'RET', 'E', 'Z', 'ONE', 'RET')), 'arm_pose': (base('FRONT', 'arm', 'POSE'), C(P(0, 0, .5)) + K('R', 'FOUR', 'FIVE', 'RET', 'G', 'X', 'ONE', 'RET', 'a.R')), 'txt_type': (base('TOP', 'txt', 'EDIT'), M(c0) + K('BACK_SPACE', 'H', 'I', 'RET', 'A')),
 # strokes
 'sc_draw': (base('FRONT', 'sphere', 'SCULPT'), M(c0) + DR([P(-.8, 0, 0), P(.8, 0, .4)], n=12) + WAIT), 'sc_undo': (base('FRONT', 'sphere', 'SCULPT'), DR([P(-.8, 0, 0), P(.8, 0, .4)], n=12) + WAIT + K('c.Z') + WAIT), 'sc_f': (base('FRONT', 'sphere', 'SCULPT'), M(c0) + K('F') + M(off(c0, 60, 0)) + C(off(c0, 60, 0))[1:] + DR([P(-.8, 0, 0), P(.8, 0, .4)], n=12) + WAIT),
 'wp_draw': (base('FRONT', 'sphere', 'WEIGHT_PAINT'), DR([P(-.8, 0, 0), P(.8, 0, .4)], n=12) + WAIT), 'vp_draw': (base('FRONT', 'sphere', 'VERTEX_PAINT'), DR([P(-.8, 0, 0), P(.8, 0, .4)], n=12) + WAIT), 'gp_draw': (base('FRONT', 'gp', 'PAINT_GREASE_PENCIL'), DR([P(-1, 0, 0), P(0, 0, 1), P(1, 0, 0)], n=12) + WAIT + DR([P(-1, 0, -1), P(1, 0, -1)], n=12) + WAIT), 'gp_undo': (base('FRONT', 'gp', 'PAINT_GREASE_PENCIL'), DR([P(-1, 0, 0), P(1, 0, 0)], n=12) + WAIT + DR([P(-1, 0, -1), P(1, 0, -1)], n=12) + WAIT + K('c.Z') + WAIT),
 # editors
 'n_move': (nodes, PY(nview) + WAIT + C(N('Noise Texture')) + K('G') + M(off(N('Noise Texture'), 40, 30)) + K('RET')), 'n_dup': (nodes, PY(nview) + WAIT + C(N('Noise Texture')) + K('s.D') + M(off(N('Noise Texture'), 40, 30)) + K('RET')), 'n_del': (nodes, PY(nview) + WAIT + C(N('Principled BSDF')) + K('X') + WAIT), 'n_mute': (nodes, PY(nview) + WAIT + C(N('Principled BSDF')) + K('M', 'H') + WAIT), 'n_group': (nodes, PY(nview) + WAIT + C(N('Noise Texture')) + K('c.G') + WAIT + K('TAB') + WAIT), 'n_box': (nodes, PY(nview) + WAIT + M(F(.02, .98, 'NODE_EDITOR')) + K('B') + DR([F(.02, .98, 'NODE_EDITOR'), F(.98, .02, 'NODE_EDITOR')])),
 'gr_g': (keys, PY(gview) + WAIT + M(F(.5, .5, 'GRAPH_EDITOR')) + K('A', 'G', 'X', 'FIVE', 'RET')), 'gr_s': (keys, PY(gview) + WAIT + M(F(.5, .5, 'GRAPH_EDITOR')) + K('A', 'S', 'Y', 'TWO', 'RET')), 'gr_click': (keys, PY(gview) + WAIT + C(V('GRAPH_EDITOR', 20, 2)) + K('G', 'Y', 'ONE', 'RET')), 'gr_t': (keys, PY(gview) + WAIT + M(F(.5, .5, 'GRAPH_EDITOR')) + K('A', 'T') + WAIT + K('L') + WAIT), 'gr_del': (keys, PY(gview) + WAIT + C(V('GRAPH_EDITOR', 20, 2)) + K('X') + WAIT + K('RET') + WAIT),
 # second batch: UV, dope sheet, NLA, sequencer, outliner, text editor, menus, view keys
 'uv_g': (uvs, PY(uview) + WAIT + M(F(.5, .5, 'IMAGE_EDITOR')) + K('A', 'G', 'X', 'PERIOD', 'TWO', 'RET')), 'uv_r': (uvs, PY(uview) + WAIT + M(F(.5, .5, 'IMAGE_EDITOR')) + K('A', 'R', 'NINE', 'ZERO', 'RET')), 'uv_box': (uvs, PY(uview) + WAIT + M(V('IMAGE_EDITOR', .1, .1)) + K('a.A', 'B') + DR([V('IMAGE_EDITOR', .1, .1), V('IMAGE_EDITOR', .6, .6)]) + K('G', 'Y', 'PERIOD', 'ONE', 'RET')), 'uv_click': (uvs, PY(uview) + WAIT + K('a.A') + C(V('IMAGE_EDITOR', .5, .5)) + K('G', 'X', 'PERIOD', 'ONE', 'RET')), 'uv_pin': (uvs, PY(uview) + WAIT + M(F(.5, .5, 'IMAGE_EDITOR')) + K('A', 'P', 'W') + WAIT + K('ESC')),
 'ds_g': (dope, PY(dview) + WAIT + M(F(.5, .5, 'DOPESHEET_EDITOR')) + K('A', 'G', 'FIVE', 'RET')), 'ds_dup': (dope, PY(dview) + WAIT + M(F(.5, .5, 'DOPESHEET_EDITOR')) + K('A', 's.D', 'NINE', 'RET')), 'ds_click': (dope, PY(dview) + WAIT + C(lambda: V('DOPESHEET_EDITOR', 20, -10)()) + K('X') + WAIT + K('RET') + WAIT), 'ds_frame': (dope, PY(dview) + WAIT + M(F(.5, .5, 'DOPESHEET_EDITOR')) + K('RIGHT_ARROW', 'RIGHT_ARROW', 'UP_ARROW', 's.LEFT_ARROW')),
 'sq_g': (seqs, PY(sview) + WAIT + C(V('SEQUENCE_EDITOR', 15, 1.5)) + K('G', 'ONE', 'ZERO', 'RET')), 'sq_cut': (seqs, PY(sview) + WAIT + C(V('SEQUENCE_EDITOR', 15, 1.5)) + K('K')), 'sq_dup': (seqs, PY(sview) + WAIT + C(V('SEQUENCE_EDITOR', 45, 2.5)) + K('s.D', 'FIVE', 'RET')), 'sq_del': (seqs, PY(sview) + WAIT + C(V('SEQUENCE_EDITOR', 45, 2.5)) + K('X') + WAIT), 'sq_mute': (seqs, PY(sview) + WAIT + C(V('SEQUENCE_EDITOR', 15, 1.5)) + K('H')), 'sq_handle': (seqs, PY(sview) + WAIT + C(V('SEQUENCE_EDITOR', 30.6, 1.5)) + K('G', 'FIVE', 'RET')),
 'ol_click': (base('FRONT', 'two'), C(lambda: outl(1)())), 'ol_click2': (base('FRONT', 'two'), C(lambda: outl(1)()) + C(lambda: outl(2)(), 'c')), 'ol_hide': (base('FRONT', 'two'), C(lambda: outl(1)()) + K('H') + WAIT), 'ol_del': (base('FRONT', 'two'), C(lambda: outl(2)()) + K('X') + WAIT), 'ol_parent': (base('FRONT', 'two'), DR([lambda: outl(2)(), lambda: outl(1)()], 's', n=10) + WAIT), 'ol_rename': (base('FRONT', 'two'), C(lambda: outl(1)()) + K('F2') + WAIT + K('A', 'B', 'RET') + WAIT),
 'tx_type': (txt, C(F(.4, .5, 'TEXT_EDITOR')) + K('A', 'B', 'RET', 'TAB', 'ONE') + K('c.A', 'c.C', 'RIGHT_ARROW', 'c.V')), 'tx_undo': (txt, C(F(.4, .5, 'TEXT_EDITOR')) + K('A', 'B', 'RET', 'C', 'c.Z', 'c.Z')), 'tx_comment': (txt, C(F(.4, .5, 'TEXT_EDITOR')) + K('A', 'RET', 'B', 'c.A', 'c.SLASH')),
 'mn_search': (base('TQ', mode='EDIT'), M(c0) + K('F3') + WAIT + K('T', 'R', 'I', 'A', 'N', 'G', 'U', 'L', 'A', 'T') + WAIT + K('RET') + WAIT), 'mn_subsurf': (base(), M(c0) + K('c.TWO')), 'mn_apply': (base(), M(c0) + K('S', 'TWO', 'RET', 'c.A') + WAIT + K('S') + WAIT), 'mn_context': (base('TQ', mode='EDIT'), M(c0) + C(c0, b='RIGHTMOUSE') + WAIT + K('S') + WAIT + K('ESC')), 'mn_shade': (base(), M(c0) + C(c0, b='RIGHTMOUSE') + WAIT + K('S') + WAIT), 'mn_origin': (base('FRONT', mode='EDIT'), M(c0) + K('G', 'X', 'TWO', 'RET', 'TAB') + C(c0, b='RIGHTMOUSE') + WAIT + K('T') + WAIT + K('G') + WAIT + K('ESC')),
 'an_insert': (base(), M(c0) + K('I') + WAIT + K('RIGHT_ARROW', 'G', 'X', 'TWO', 'RET', 'I') + WAIT), 'vw_numpad': (base('TQ', persp=True), M(c0) + K('NUMPAD_1', 'NUMPAD_5') + WAIT * 3 + PY(viewline)), 'vw_top': (base('TQ', persp=True), M(c0) + K('NUMPAD_7', 'NUMPAD_4', 'NUMPAD_4', 'NUMPAD_8') + WAIT * 3 + PY(viewline)), 'vw_orbit': (base('TQ', persp=True), DR([c0, P(1, 0, 1)], b='MIDDLEMOUSE') + PY(viewline)), 'vw_pan': (base('TQ', persp=True), DR([c0, off(c0, 120, 60)], 's', 'MIDDLEMOUSE') + PY(viewline)), 'vw_zoom': (base('TQ', persp=True), M(c0) + W(1, 3) + WAIT + PY(viewline)), 'vw_frame': (base('FRONT', 'two'), C(P(2, 0, 0)) + K('NUMPAD_PERIOD') + WAIT * 3 + PY(viewline)), 'vw_local': (base('FRONT', 'two'), C(P(2, 0, 0)) + K('NUMPAD_SLASH') + WAIT * 3 + PY(viewline)), 'vw_cursor': (base('FRONT', 'two'), C(P(1, 0, 1), 's', 'RIGHTMOUSE') + PY(viewline)), 'gz_move': (base('FRONT'), PY(lambda: O_tool('builtin.move')) + WAIT * 2 + M(P(.8, 0, 0), P(.85, 0, 0)) + WAIT + DR([P(.85, 0, 0), P(2, 0, 0)]) + WAIT), 'tl_extrude': (base('TOP', 'grid', 'EDIT', 'DESELECT', (False, False, True)), C(P(.25, .25, 0)) + PY(lambda: O_tool('builtin.inset_faces')) + WAIT * 2 + DR([P(1.5, .25, 0), P(1.3, .25, 0)]) + WAIT), 'tl_box': (base('TOP', 'grid', 'EDIT', 'DESELECT'), DR([P(-1.7, -1.7, 0), P(.2, .2, 0)])),
 # undo after reopening a file (A1)
 'reopen_undo': (reopen, M(c0) + K('G', 'X', 'TWO', 'RET', 'TAB', 'c.B', 'PERIOD', 'TWO', 'RET', 'TAB', 'c.Z', 'c.Z', 'c.Z', 'cs.Z')), 'reopen_undo_all': (reopen, M(c0) + K('G', 'X', 'TWO', 'RET', 'S', 'TWO', 'RET', 'c.Z', 'c.Z', 'c.Z', 'c.Z')),
}
# ---- the scene as text, independent of element order
def r3(v): return '(' + ','.join('%.4f' % (0 if abs(x) < 5e-5 else x) for x in v) + ')'
def canon():
    L = []; vl = win().view_layer
    for o in D.objects:
        if o.mode == 'EDIT': o.update_from_editmode()
    for o in sorted(D.objects, key=lambda o: o.name):
        L.append('obj %s %s mode=%s sel=%s act=%s hide=%s par=%s mods=%s loc=%s rot=%s sca=%s' % (o.name, o.type, o.mode, o.select_get(), o == vl.objects.active, o.hide_get(), o.parent and o.parent.name, [m.type for m in o.modifiers], r3(o.location), r3(o.rotation_euler), r3(o.scale)))
        d = o.data
        if o.type == 'MESH':
            co = [v.co for v in d.vertices]; L.append('  mesh v=%d e=%d f=%d sel=%d/%d/%d' % (len(d.vertices), len(d.edges), len(d.polygons), sum(v.select for v in d.vertices), sum(e.select for e in d.edges), sum(p.select for p in d.polygons)))
            s = [0.0] * 9
            for v in d.vertices: x, y, z = v.co; s = [a + b for a, b in zip(s, (x, y, z, x * x, y * y, z * z, x * y, y * z, x * z))]
            L.append('  moments ' + r3(s)); L.append('  selsum ' + r3(sum((v.co for v in d.vertices if v.select), Vector()))); L.append('  area %.4f hidden=%d seams=%d' % (sum(p.area for p in d.polygons), sum(p.hide for p in d.polygons), sum(e.use_seam for e in d.edges)))
            L.append('  elen %.3f' % sum((co[e.vertices[0]] - co[e.vertices[1]]).length for e in d.edges))
            if o.vertex_groups: L.append('  weights %.4f' % sum(g.weight for v in d.vertices for g in v.groups))
            for a in d.color_attributes: L.append('  color %s %.3f' % (a.name, sum(sum(x.color) for x in a.data)))
        elif o.type == 'CURVE':
            for sp in d.splines: L.append('  spline %s %s' % (sp.type, ' '.join(r3(p.co) + r3(p.handle_left) + p.handle_right_type + str(p.select_control_point) for p in sp.bezier_points)))
        elif o.type == 'ARMATURE':
            for b in (d.edit_bones if o.mode == 'EDIT' else d.bones): h, t = (b.head, b.tail) if o.mode == 'EDIT' else (b.head_local, b.tail_local); L.append('  bone %s %s %s par=%s' % (b.name, r3(h), r3(t), b.parent and b.parent.name))
            if o.pose: L += ['  pose %s %s %s' % (p.name, r3(p.location), r3(p.rotation_quaternion)) for p in o.pose.bones]
        elif o.type == 'FONT': L.append('  body ' + repr(d.body))
        elif o.type == 'GREASEPENCIL':
            for l in d.layers:
                for f in l.frames:
                    for st in f.drawing.strokes: L.append('  stroke len=%.2f a=%s b=%s' % (sum((st.points[i].position - st.points[i - 1].position).length for i in range(1, len(st.points))), r3(st.points[0].position), r3(st.points[-1].position)))
    for a in D.actions:
        for fc in a.layers[0].strips[0].channelbags[0].fcurves: L.append('fcurve ' + ' '.join('%s%s%s' % (r3(k.co), k.interpolation, k.select_control_point) for k in fc.keyframe_points))
    for m in D.materials:
        if m.node_tree:
            for n in sorted(m.node_tree.nodes, key=lambda n: n.name): L.append('node %s %s sel=%s mute=%s hide=%s (%.0f,%.0f)' % (n.bl_idname, n.name, n.select, n.mute, n.hide, *n.location))
            L += sorted('link %s.%s -> %s.%s' % (l.from_node.name, l.from_socket.name, l.to_node.name, l.to_socket.name) for l in m.node_tree.links)
    for t in D.texts: L.append('text ' + repr(t.as_string()))
    if win().scene.sequence_editor: L += ['strip %s ch=%d %d..%d sel=%s mute=%s' % (x.name, x.channel, x.left_handle, x.right_handle, x.select, x.mute) for x in sorted(win().scene.sequence_editor.strips, key=lambda x: x.name)]
    for m in D.meshes:
        for u in m.uv_layers: L.append('uv %s %s pin=%d' % (m.name, r3((sum(x.vector.x for x in u.uv), sum(x.vector.y for x in u.uv), sum(x.vector.x ** 2 for x in u.uv), sum(x.vector.y ** 2 for x in u.uv))), sum(p.value for p in u.pin) if u.pin else 0))
    L.append('frame %d smooth=%d' % (win().scene.frame_current, sum(p.use_smooth for m in D.meshes for p in m.polygons))); L += VL; VL.clear()
    for g in D.node_groups: L.append('group %s %d nodes' % (g.name, len(g.nodes)))
    return L
EV_SET = os.environ.get('EV_SET') or globals().get('EV_SET_', '')
if EV_SET == '2': exec(compile(globals().get('EV_SRC2_') or open('evsim2_cases.py', encoding='utf8').read(), 'evsim2_cases.py', 'exec'), globals()); CASES = CASES2; canon_ = canon; canon = lambda: canon_() + canon2()
ONLY = [x for x in os.environ.get('EV_ONLY', globals().get('EV_ONLY_', '')).split(',') if x]
SKIP = os.environ.get('EV_SKIP', globals().get('EV_SKIP_', '')).split(',')
names = [n for n in CASES if (not ONLY or n in ONLY) and n not in SKIP and n != 'sc_undo']   # sc_undo: with simulated events desktop 5.3.1 AND the web stop there the same way (undo with real keys: undo / sculpt2 tests)
FROM = os.environ.get('EV_FROM') or globals().get('EV_FROM_', '')   # go on after a crash
if FROM in names: names = names[names.index(FROM) + 1:]
st = {'i': -1, 'q': []}; UNDO = EV_SET == '2' and bool(os.environ.get('EV_UNDO') or globals().get('EV_UNDO_', ''))
def tick():
    try:
        if st['q']:
            f = st['q'].pop(0)
            if f: f()
            if st['q']: return 0.004 if FAST else 0.03
            return 0.25
        if UNDO and st['i'] >= 0 and st.get('esc') and st.get('un', 0) < 3 and not (act() and act().mode == 'SCULPT'):   # after ESC: what 2x undo and then 2x redo leave behind
            st['un'] = st.get('un', 0) + 1
            if st['un'] > 1:
                for l in canon(): out('EV', names[st['i']], 'ur'[st['un'] - 2] + ' ' + l)
            if st['un'] < 3: st['q'] = K(*(['c.Z'] if st['un'] == 1 else ['cs.Z']) * 2) + [None] * 6; return 0.03
        st['un'] = 0 if st['i'] < 0 or st.get('un') == 3 or not st.get('esc') else st.get('un', 0)
        if st['i'] >= 0 and not st.get('esc'):
            for l in canon(): out('EV', names[st['i']], l)
            if EV_SET == '2': st['esc'] = 1; st['q'] = K('ESC', 'ESC') + [None] * 3; return 0.03   # a popup or modal operator left open + read_homefile from a timer = access violation (desktop too)
        st['esc'] = 0
        st['i'] += 1
        if st['i'] >= len(names):
            out('EV_DONE', len(names))
            if sys.platform != 'emscripten': os._exit(0)
            return None
        n = names[st['i']]; out('EV_TRY', n); CASES[n][0](); st['q'] = [None] * 6 + list(CASES[n][1]) + [None] * 3; return 0.3
    except Exception as e: out('EV', names[st['i']] if st['i'] >= 0 else '-', 'ERR ' + traceback.format_exc().replace('\n', ' | ')[-300:]); st['q'] = []; return 0.3
bpy.app.timers.register(tick, first_interval=3.0, persistent=True)
