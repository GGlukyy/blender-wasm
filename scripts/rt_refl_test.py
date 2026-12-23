# EEVEE raytraced reflections with every denoise setting: a mirror-like floor reflects a red emissive wall. Web and desktop print the mean colour of
# the floor in the viewport picture (web: Playwright reads the canvas, desktop: screenshot) — see rt_refl_win.sh.
import bpy, sys, os
DESK = sys.platform != 'emscripten'; D = os.environ.get('RT_DIR', '')
if DESK: bpy.context.preferences.view.show_splash = False
def out(*a): print('OPS', *a, flush=True)
def ctx():
    w = bpy.context.window_manager.windows[0]; a = next(a for a in w.screen.areas if a.type == 'VIEW_3D'); return dict(window=w, area=a, region=next(r for r in a.regions if r.type == 'WINDOW'))
def mat(n, **k):
    m = bpy.data.materials.new(n); b = m.node_tree.nodes['Principled BSDF']
    for a, v in k.items(): b.inputs[a.replace('_', ' ')].default_value = v
    return m
def build():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    bpy.context.scene.world.node_tree.nodes['Background'].inputs[1].default_value = 0.02
    bpy.ops.mesh.primitive_plane_add(size=8); bpy.context.object.name = 'Floor'; bpy.context.object.data.materials.append(mat('floor', Base_Color=(.8, .8, .8, 1), Roughness=.1, Metallic=1.0))
    bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 2, 2), rotation=(1.5708, 0, 0)); bpy.context.object.data.materials.append(mat('wall', Emission_Color=(1, .05, .05, 1), Emission_Strength=2.0))
    c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); bpy.context.collection.objects.link(o); o.location = (0, -7, 2.5); o.rotation_euler = (1.25, 0, 0); bpy.context.scene.camera = o
    k = ctx(); s = k['area'].spaces[0]; s.region_3d.view_perspective = 'CAMERA'; s.overlay.show_overlays = False; s.show_gizmo = False; s.shading.type = 'RENDERED'
    bpy.context.scene.eevee.use_raytracing = True
def rough(r): bpy.data.materials['floor'].node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = r
def o(): return bpy.context.scene.eevee.ray_tracing_options
def hair():
    # a material with the Intercept / Length / attribute inputs of hair (float buffers) must not vanish
    bpy.data.objects.remove(bpy.data.objects['Floor']); rough(.5)
    import numpy as np
    c = bpy.data.hair_curves.new('H'); n = 400; c.add_curves([4] * n); rng = np.random.default_rng(1); r = rng.uniform(-2, 2, (n, 2)); p = np.zeros((n, 4, 3), np.float32)
    for i in range(4): p[:, i, 0] = r[:, 0]; p[:, i, 1] = r[:, 1] * .4 - 1; p[:, i, 2] = i * .8
    c.position_data.foreach_set('vector', p.ravel()); c.attributes.new('radius', 'FLOAT', 'POINT').data.foreach_set('value', np.full(n * 4, .05, np.float32))
    a = c.attributes.new('tone', 'FLOAT', 'CURVE'); a.data.foreach_set('value', np.ones(n, np.float32)); v = c.attributes.new('two', 'FLOAT2', 'CURVE'); v.data.foreach_set('vector', np.tile(np.array([0, 1], np.float32), n))
    w = c.attributes.new('three', 'FLOAT_VECTOR', 'POINT'); w.data.foreach_set('vector', np.tile(np.array([0, 0, 1], np.float32), n * 4))
    ob = bpy.data.objects.new('H', c); bpy.context.collection.objects.link(ob); m = bpy.data.materials.new('hair'); t = m.node_tree; t.nodes.clear(); N = t.nodes.new; L = t.links.new
    e = N('ShaderNodeEmission'); u = N('ShaderNodeOutputMaterial'); L(e.outputs[0], u.inputs[0]); add = N('ShaderNodeCombineColor'); h = N('ShaderNodeHairInfo'); L(add.outputs[0], e.inputs[0])
    f = {}
    for q in ('tone', 'two', 'three'): f[q] = N('ShaderNodeAttribute'); f[q].attribute_name = q
    s2 = N('ShaderNodeSeparateXYZ'); L(f['two'].outputs['Vector'], s2.inputs[0]); s3 = N('ShaderNodeSeparateXYZ'); L(f['three'].outputs['Vector'], s3.inputs[0])
    mul = N('ShaderNodeMath'); mul.operation = 'MULTIPLY'; L(f['tone'].outputs['Factor'], mul.inputs[0]); L(h.outputs['Intercept'], mul.inputs[1])  # red = tone x intercept, green = two.y, blue = three.z
    L(mul.outputs[0], add.inputs[0]); L(s2.outputs[1], add.inputs[1]); L(s3.outputs[2], add.inputs[2]); c.materials.append(m)
def fgi(): rough(.6)
S = [('warm', build), ('denoise', lambda: None), ('spatial', lambda: setattr(o(), 'denoise_temporal', False)), ('nodenoise', lambda: setattr(o(), 'use_denoise', False)), ('nodenoise_full', lambda: setattr(o(), 'resolution_scale', '1')),
     ('mix_gi', lambda: (setattr(o(), 'use_denoise', True), setattr(o(), 'denoise_temporal', True), setattr(o(), 'resolution_scale', '2'), rough(.6))), ('hair', hair)]
Q = [x for n, f in S for x in ((f, 9.0), (n, 1.5))]
def tick():
    x, w = Q.pop(0)
    try:
        if callable(x): x(); ctx()['area'].tag_redraw()
        elif DESK:
            with bpy.context.temp_override(**ctx()): bpy.ops.screen.screenshot(filepath=os.path.join(D, x + '.png'))
            out('shot', x)
        else: out('shot', x)
    except Exception as e: out('ERR', repr(e)[:300])
    if Q: return w
    out('OPS_DONE'); print('OPS_DONE', flush=True)
    if DESK: bpy.ops.wm.quit_blender()
bpy.app.timers.register(tick, first_interval=7.0)
