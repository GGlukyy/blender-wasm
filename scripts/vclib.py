# Put in front of every *_test.py that has the line "#VCLIB" (viewcmp_win.sh). run([(name, function or tuple of functions), ...]) makes one picture per entry,
# the first one should be ('warm', ...). Same script on the web and on desktop.
import bpy, sys, os, math
from mathutils import Quaternion, Vector, Euler, Matrix
DESK = sys.platform != 'emscripten'; D = os.environ.get('RT_DIR', '')
if DESK: bpy.context.preferences.view.show_splash = False
TMP = os.path.join(D or '.', 'tmp') if DESK else '/tmp/vc'; os.makedirs(TMP, exist_ok=True)
O = bpy.ops; M = bpy.ops.mesh
def out(*a): print('OPS', *a, flush=True)
def area(): return max(bpy.context.window_manager.windows[0].screen.areas, key=lambda a: a.width * a.height)
def ctx(): a = area(); return dict(window=bpy.context.window_manager.windows[0], area=a, region=next(r for r in a.regions if r.type == 'WINDOW'))
def at(fn, region='WINDOW', **kw):
    # Operator of the big editor. Not in the same step as a change of the editor type (its regions are new).
    k = ctx(); k['region'] = next(r for r in k['area'].regions if r.type == region)
    with bpy.context.temp_override(**k): return fn(**kw)
SH0 = {}
def clean(shade='RENDERED', dist=7, q=(.78, .48, .21, .33), overlays=False, sun=3, shadows=False):
    a = area(); a.type = 'VIEW_3D'; sc = bpy.context.scene
    if bpy.context.screen.is_animation_playing: O.screen.animation_play()
    if bpy.context.object and bpy.context.object.mode != 'OBJECT': O.object.mode_set(mode='OBJECT')
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    s = a.spaces[0]; sh = s.shading
    if not SH0: SH0.update({p.identifier: (list(getattr(sh, p.identifier)) if getattr(p, 'is_array', False) else getattr(sh, p.identifier)) for p in sh.bl_rna.properties if not p.is_readonly and p.type != 'POINTER'})
    sh.type = 'SOLID'
    for k, v in SH0.items():
        try: setattr(sh, k, v)
        except Exception: pass
    s.overlay.show_overlays = overlays; s.show_gizmo = False; s.clip_start = .01; s.clip_end = 1000; s.lens = 50; sh.type = shade
    r = s.region_3d; r.view_perspective = 'PERSP'; r.view_rotation = Quaternion(q).normalized(); r.view_location = (0, 0, 0); r.view_distance = dist
    e = sc.eevee; e.use_shadows = shadows; e.use_raytracing = False; sc.render.use_motion_blur = False; sc.render.film_transparent = False; sc.frame_set(1); sc.camera = None; sc.compositing_node_group = None; sc.render.engine = 'BLENDER_EEVEE'
    w = sc.world; w.use_nodes = True; w.node_tree.nodes.clear(); b = w.node_tree.nodes.new('ShaderNodeBackground'); b.inputs[0].default_value = (.05, .05, .05, 1); w.node_tree.links.new(b.outputs[0], w.node_tree.nodes.new('ShaderNodeOutputWorld').inputs[0])
    if sun: O.object.light_add(type='SUN', rotation=(.6, .4, 0)); bpy.context.object.data.energy = sun
    return s
def mat(name='m', color=None, metal=None, rough=None, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']
    if color: p.inputs['Base Color'].default_value = (*color, 1); m.diffuse_color = (*color, 1)
    if metal is not None: p.inputs['Metallic'].default_value = metal
    if rough is not None: p.inputs['Roughness'].default_value = rough
    for k, v in kw.items(): p.inputs[k.replace('_', ' ')].default_value = v
    return m
def add(fn, m=None, smooth=False, **kw):
    fn(**kw); o = bpy.context.object
    if m: o.data.materials.append(m)
    if smooth: O.object.shade_smooth()
    return o
def nodes(m): t = m.node_tree; return t, t.nodes.new, t.links.new, t.nodes['Principled BSDF']
def camera(loc=(7, -7, 5), at=(0, 0, 0), **kw):
    c = bpy.data.objects.new('C', bpy.data.cameras.new('C')); sc = bpy.context.scene; sc.collection.objects.link(c); sc.camera = c; c.location = loc; c.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    for k, v in kw.items(): setattr(c.data, k, v)
    area().spaces[0].region_3d.view_perspective = 'CAMERA'; return c
ONLY = '@ONLY@'.split()
def run(S, desk=3.0, web=4.0, warm=10.0, first=7.0):
    # Web: ops_test.mjs takes the picture when all pipelines are compiled and 4 s later, then it writes /tmp/vc_ok.
    if ONLY and ONLY != ['@' + 'ONLY@']: S = S[:1] + [s for s in S[1:] if s[0] in ONLY]
    def esc():
        # The splash: with --enable-event-simulate Blender ignores the real Esc of ops_test.mjs.
        if bpy.app.use_event_simulate: [bpy.context.window_manager.windows[0].event_simulate(type='ESC', value=v, x=20, y=20) for v in ('PRESS', 'RELEASE')]
    Q = [(esc, 1.0), ('warm', 2.0)] + [x for n, fs in S for x in [(f, desk if DESK else warm if n == 'warm' else web) for f in (fs if isinstance(fs, tuple) else (fs,))] + [(n, .8)]]
    st = {'want': None}
    def tick():
        x, w = Q.pop(0)
        try:
            if callable(x):
                with bpy.context.temp_override(window=bpy.context.window_manager.windows[0]): x()
                area().tag_redraw()
            elif DESK:
                with bpy.context.temp_override(**ctx()): O.screen.screenshot(filepath=os.path.join(D, x + '.png'))
                out('shot', x)
            elif os.path.exists('/tmp/vc_ok'): os.remove('/tmp/vc_ok'); st['want'] = None
            else:
                if st['want'] != x: st['want'] = x; out('want', x)
                Q.insert(0, (x, w)); return .3
        except Exception as e:
            import traceback; out('ERR', x if isinstance(x, str) else getattr(x, '__name__', ''), repr(e)[:300], traceback.format_exc().strip().split('\n')[-2].strip()[:120])
        if Q: return w
        out('OPS_DONE'); print('OPS_DONE', flush=True)
        if DESK: O.wm.quit_blender()
    bpy.app.timers.register(tick, first_interval=first)
