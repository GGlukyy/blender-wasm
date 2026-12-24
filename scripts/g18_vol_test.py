# G18 #2, other users of the texture swizzle WebGPU does not have (viewcmp_win.sh g18_vol, VC_LIM=1): one-channel volume grids used as a color (Solid view,
# Attribute node), viewport motion blur during playback, light probe volume baked on desktop (scripts/testdata/irr_baked.blend).
import bpy, sys, os, base64
from mathutils import Quaternion
DESK = sys.platform != 'emscripten'; D = os.environ.get('RT_DIR', '')
if DESK: bpy.context.preferences.view.show_splash = False
TMP = os.path.join(D or '.', 'tmp') if DESK else '/tmp/g18v'; os.makedirs(TMP, exist_ok=True)
IRR = '@IRR@'
def out(*a): print('OPS', *a, flush=True)
def ctx():
    w = bpy.context.window_manager.windows[0]; a = next(a for a in w.screen.areas if a.type == 'VIEW_3D'); return dict(window=w, area=a, region=next(r for r in a.regions if r.type == 'WINDOW'))
def view(shade, dist=7, q=(.78, .48, .21, .33)):
    s = ctx()['area'].spaces[0]; s.overlay.show_overlays = False; s.show_gizmo = False; s.shading.type = shade; r = s.region_3d; r.view_perspective = 'PERSP'; r.view_rotation = Quaternion(q).normalized(); r.view_location = (0, 0, 0); r.view_distance = dist
def clean(shade='RENDERED', dist=7):
    if bpy.context.screen.is_animation_playing: bpy.ops.screen.animation_play()
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    bpy.context.scene.render.use_motion_blur = False; bpy.context.scene.eevee.use_shadows = False
    view(shade, dist); bpy.ops.object.light_add(type='SUN', rotation=(.6, .4, 0)); bpy.context.object.data.energy = 3
def volume(mat):
    me = bpy.data.meshes.new('v'); o = bpy.data.objects.new('v', me); bpy.context.scene.collection.objects.link(o)
    g = bpy.data.node_groups.new('g', 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); n = g.nodes.new
    c = n('GeometryNodeVolumeCube'); u = n('NodeGroupOutput'); p = n('GeometryNodeInputPosition'); x = n('ShaderNodeSeparateXYZ'); a = n('ShaderNodeMath'); a.inputs[1].default_value = 1.0; sm = n('GeometryNodeSetMaterial'); sm.inputs['Material'].default_value = mat
    for k in ('Resolution X', 'Resolution Y', 'Resolution Z'): c.inputs[k].default_value = 24
    L = g.links.new; L(p.outputs[0], x.inputs[0]); L(x.outputs[2], a.inputs[0]); L(a.outputs[0], c.inputs['Density']); L(c.outputs[0], sm.inputs[0]); L(sm.outputs[0], u.inputs[0])
    m = o.modifiers.new('g', 'NODES'); m.node_group = g; return o
def vmat(build):
    m = bpy.data.materials.new('vm'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o = t.nodes.new('ShaderNodeOutputMaterial'); s = build(t); t.links.new(s.outputs[0], o.inputs['Volume']); return m
def attr_color(t):
    s = t.nodes.new('ShaderNodeVolumeScatter'); a = t.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'density'; t.links.new(a.outputs['Color'], s.inputs['Color']); s.inputs['Density'].default_value = 1.5; return s
def attr_fac(t):
    s = t.nodes.new('ShaderNodeVolumeScatter'); a = t.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'density'; t.links.new(a.outputs['Fac'], s.inputs['Density']); return s
def principled(t): s = t.nodes.new('ShaderNodeVolumePrincipled'); s.inputs['Density'].default_value = 2; return s
def vol(shade, build):
    def f(): clean(shade); volume(vmat(build))
    return f
def mblur():
    clean(); bpy.ops.mesh.primitive_monkey_add(size=3); sc = bpy.context.scene; sc.render.use_motion_blur = True; sc.frame_end = 20; bpy.ops.screen.animation_play()
def irr():
    p = os.path.join(TMP, 'irr.blend'); open(p, 'wb').write(base64.b64decode(IRR)); clean()
    with bpy.data.libraries.load(p) as (a, b): b.scenes = a.scenes; b.worlds = a.worlds
    sc = b.scenes[0]; bpy.context.window_manager.windows[0].scene = sc; view('RENDERED', 14, (.85, .5, .12, .2)); sc.eevee.use_shadows = False
def irr_no(): bpy.context.window_manager.windows[0].scene = bpy.data.scenes[0]
S = [('warm', vol('RENDERED', principled)), ('vol_solid', vol('SOLID', principled)), ('vol_principled', vol('RENDERED', principled)), ('vol_attr_color', vol('RENDERED', attr_color)), ('vol_attr_fac', vol('RENDERED', attr_fac)), ('mblur_static', mblur), ('irr_baked', irr)]
Q = [('warm', 2.0)] + [x for n, f in S for x in ((f, 4.0 if DESK else 20.0 if n in ('warm', 'irr_baked') else 9.0), (n, .8))]
def tick():
    x, w = Q.pop(0)
    try:
        if callable(x):
            with bpy.context.temp_override(**ctx()): x()
            ctx()['area'].tag_redraw()
        elif DESK:
            with bpy.context.temp_override(**ctx()): bpy.ops.screen.screenshot(filepath=os.path.join(D, x + '.png'))
            out('shot', x)
        else: out('shot', x)
    except Exception as e: out('ERR', x if isinstance(x, str) else getattr(x, '__name__', ''), repr(e)[:300])
    if Q: return w
    out('OPS_DONE'); print('OPS_DONE', flush=True)
    if DESK: bpy.ops.wm.quit_blender()
bpy.app.timers.register(tick, first_interval=7.0)
