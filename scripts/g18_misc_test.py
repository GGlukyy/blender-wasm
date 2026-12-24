# G18 #7 #8 #11 #14 (viewcmp_win.sh g18_misc, VC_LIM=0.3): Sample Color in paint modes (shown as the background color), planar probe after the object left the
# mirror, F12 motion blur of curves + point cloud, texture read back of mips / cube maps / half floats, draws without depth test.
import bpy, sys, os, gpu
from mathutils import Quaternion, Vector
from gpu_extras.batch import batch_for_shader
DESK = sys.platform != 'emscripten'; D = os.environ.get('RT_DIR', '')
if DESK: bpy.context.preferences.view.show_splash = False
TMP = os.path.join(D or '.', 'tmp') if DESK else '/tmp/g18m'; os.makedirs(TMP, exist_ok=True)
H = []
def out(*a): print('OPS', *a, flush=True)
def area(): w = bpy.context.window_manager.windows[0]; return max(w.screen.areas, key=lambda a: a.width * a.height)
def ctx(): w = bpy.context.window_manager.windows[0]; a = area(); return dict(window=w, area=a, region=next(r for r in a.regions if r.type == 'WINDOW'))
def clean(shade='RENDERED', dist=7):
    a = area(); a.type = 'VIEW_3D'
    if bpy.context.object and bpy.context.object.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    while H: bpy.types.SpaceView3D.draw_handler_remove(H.pop(), 'WINDOW')
    s = a.spaces[0]; s.overlay.show_overlays = False; s.show_gizmo = False; s.shading.type = shade; s.shading.background_type = 'THEME'; r = s.region_3d; r.view_perspective = 'PERSP'; r.view_rotation = Quaternion((.78, .48, .21, .33)).normalized(); r.view_location = (0, 0, 0); r.view_distance = dist
    bpy.context.scene.eevee.use_shadows = False; bpy.context.scene.eevee.use_raytracing = False; bpy.context.scene.render.use_motion_blur = False; bpy.context.scene.frame_set(1)
    bpy.ops.object.light_add(type='SUN', rotation=(.6, .4, 0)); bpy.context.object.data.energy = 3; return s
def show(c): s = clean('SOLID'); s.shading.background_type = 'VIEWPORT'; s.shading.background_color = [max(0, min(1, v)) for v in c[:3]]; out('color', [round(v, 3) for v in c])
def paint(mode, fy):
    def f():
        s = clean('SOLID'); bpy.ops.mesh.primitive_plane_add(size=30); m = bpy.data.materials.new('p'); m.diffuse_color = (.1, .5, .9, 1); bpy.context.object.data.materials.append(m); s.shading.light = 'FLAT'; s.shading.color_type = 'MATERIAL'; s.region_3d.view_rotation = (1, 0, 0, 0); bpy.ops.object.mode_set(mode=mode)
    def g():
        k = ctx(); ts = bpy.context.scene.tool_settings; p = ts.image_paint if mode == 'TEXTURE_PAINT' else ts.vertex_paint; p.unified_paint_settings.color = (0, 0, 0)
        with bpy.context.temp_override(**k): bpy.ops.paint.sample_color('EXEC_DEFAULT', location=(k['region'].width // 2, int(k['region'].height * fy)))
        show(list(p.unified_paint_settings.color))
    return f, g
def mirror():
    clean(dist=11); bpy.context.scene.eevee.use_raytracing = True; bpy.ops.mesh.primitive_plane_add(size=8); m = bpy.data.materials.new('mirror'); p = m.node_tree.nodes['Principled BSDF']; p.inputs['Metallic'].default_value = 1; p.inputs['Roughness'].default_value = 0; bpy.context.object.data.materials.append(m)
    bpy.ops.mesh.primitive_monkey_add(location=(0, 0, 1.2)); n = bpy.data.materials.new('c'); q = n.node_tree.nodes['Principled BSDF']; q.inputs['Emission Color'].default_value = (1, .1, .1, 1); q.inputs['Emission Strength'].default_value = 1; bpy.context.object.data.materials.append(n); bpy.context.object.name = 'M'
    bpy.ops.object.lightprobe_add(type='PLANE', location=(0, 0, .01)); bpy.context.object.scale = (4, 4, 4); bpy.context.object.data.influence_distance = .5; bpy.ops.object.select_all(action='DESELECT')
def mirror_gone(): bpy.data.objects['M'].location = (200, 0, 0)
def f12(kind):
    def f():
        clean('SOLID'); sc = bpy.context.scene; import numpy as np
        if kind == 'curves':
            c = bpy.data.hair_curves.new('h'); c.add_curves([12] * 60); P = np.zeros((720, 3), 'f')
            for i in range(60):
                for j in range(12): P[i * 12 + j] = (2 + (i % 10) * .15, (i // 10) * .15, j * .15)
            c.position_data.foreach_set('vector', P.ravel()); c.attributes.new('radius', 'FLOAT', 'POINT').data.foreach_set('value', np.full(720, .03, 'f')); o = bpy.data.objects.new('h', c)
        else:
            c = bpy.data.pointclouds.new('h'); me = bpy.data.meshes.new('m'); me.from_pydata([(2 + (i % 8) * .25, (i // 8) * .25, 1) for i in range(64)], [], []); o = bpy.data.objects.new('h', me)
        sc.collection.objects.link(o); g = bpy.data.node_groups.new('g', 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N = g.nodes.new; L = g.links.new
        i = N('NodeGroupInput'); u = N('NodeGroupOutput'); sp = N('GeometryNodeSetPosition'); t = N('GeometryNodeInputSceneTime'); x = N('ShaderNodeCombineXYZ'); p = N('GeometryNodeInputPosition'); xyz = N('ShaderNodeSeparateXYZ'); mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu2 = N('ShaderNodeMath'); mu2.operation = 'MULTIPLY'; mu2.inputs[1].default_value = .4
        L(t.outputs['Frame'], mu.inputs[0]); L(p.outputs[0], xyz.inputs[0]); L(xyz.outputs[2], mu.inputs[1]); L(mu.outputs[0], mu2.inputs[0]); L(mu2.outputs[0], x.inputs[0]); L(x.outputs[0], sp.inputs['Offset']); src = i.outputs[0]
        if kind != 'curves': mp = N('GeometryNodeMeshToPoints'); mp.inputs['Radius'].default_value = .08; L(src, mp.inputs[0]); src = mp.outputs[0]
        L(src, sp.inputs[0]); L(sp.outputs[0], u.inputs[0]); o.modifiers.new('g', 'NODES').node_group = g
        cam = bpy.data.objects.new('C', bpy.data.cameras.new('C')); sc.collection.objects.link(cam); sc.camera = cam; cam.location = (4, -12, 1.5); cam.rotation_euler = (1.5, 0, 0)
        sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = 640; sc.render.resolution_y = 400; sc.render.resolution_percentage = 100; sc.eevee.taa_render_samples = 16; sc.eevee.motion_blur_steps = 1; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 1; sc.frame_set(4); sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = os.path.join(TMP, kind); bpy.ops.render.render(write_still=True)
    def g(): a = area(); a.type = 'IMAGE_EDITOR'; im = bpy.data.images.load(os.path.join(TMP, kind + '.png')); a.spaces[0].image = im
    return f, g
def readback():
    # colors that only fit when mips, faces and half floats are read from the right place
    o = gpu.types.GPUOffScreen(8, 8, format='RGBA16F')
    with o.bind(): fb = gpu.state.active_framebuffer_get(); fb.clear(color=(.25, .5, .75, 1)); b = fb.read_color(0, 0, 8, 8, 4, 0, 'FLOAT')
    b.dimensions = 8 * 8 * 4; c = list(b[-4:]); o.free()
    t = gpu.types.GPUTexture((4, 4), format='RGBA8', data=gpu.types.Buffer('FLOAT', 64, [.8, .2, .4, 1] * 16)); r = t.read(); r.dimensions = 64; c2 = [v / 255 if v > 1 else v for v in r[-4:]]
    show([(a + b) / 2 for a, b in zip(c, c2)])
def nodepth():
    clean('SOLID'); bpy.ops.mesh.primitive_monkey_add(size=3); sh = gpu.shader.from_builtin('UNIFORM_COLOR'); q = [(-3, -3, -2), (3, -3, -2), (3, 3, -2), (-3, 3, -2)]; b = batch_for_shader(sh, 'TRIS', {'pos': q}, indices=[(0, 1, 2), (0, 2, 3)]); b2 = batch_for_shader(sh, 'TRIS', {'pos': [(x, y, -1.2) for x, y, z in q]}, indices=[(0, 1, 2), (0, 2, 3)])
    def draw():
        sh.bind(); gpu.state.blend_set('ALPHA'); gpu.state.depth_mask_set(True); gpu.state.depth_test_set('NONE'); sh.uniform_float('color', (1, .2, .1, .3)); b.draw(sh); gpu.state.depth_test_set('LESS_EQUAL'); sh.uniform_float('color', (.1, .9, .2, .6)); b2.draw(sh); gpu.state.depth_mask_set(False); gpu.state.depth_test_set('NONE'); gpu.state.blend_set('NONE')
    H.append(bpy.types.SpaceView3D.draw_handler_add(draw, (), 'WINDOW', 'POST_VIEW'))
P = {'tp_hi': paint('TEXTURE_PAINT', .85), 'tp_lo': paint('TEXTURE_PAINT', .2), 'vp_hi': paint('VERTEX_PAINT', .85)}; F = {k: f12(k) for k in ('curves', 'points')}
S = [('warm', (mirror,))] + list(P.items()) + [('mirror', (mirror,)), ('mirror_gone', (mirror_gone,)), ('mb_curves', F['curves']), ('mb_points', F['points']), ('readback', (readback,)), ('nodepth', (nodepth,))]
Q = [('warm', 2.0)] + [x for n, fs in S for x in [(f, 3.0 if DESK else 20.0 if n in ('warm', 'mirror') else 6.0) for f in fs] + [(n, .8)]]
def tick():
    x, w = Q.pop(0)
    try:
        if callable(x):
            with bpy.context.temp_override(**ctx()): x()
            area().tag_redraw()
        elif DESK:
            with bpy.context.temp_override(**ctx()): bpy.ops.screen.screenshot(filepath=os.path.join(D, x + '.png'))
            out('shot', x)
        else: out('shot', x)
    except Exception as e: out('ERR', x if isinstance(x, str) else getattr(x, '__name__', ''), repr(e)[:300])
    if Q: return w
    out('OPS_DONE'); print('OPS_DONE', flush=True)
    if DESK: bpy.ops.wm.quit_blender()
bpy.app.timers.register(tick, first_interval=7.0)
