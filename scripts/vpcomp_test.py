# Viewport compositor (Rendered + Compositor: Always): every compositor node between Render Layers and the output, web = desktop (viewcmp_win.sh).
# Before 23. 12. none worked on the web: all its shaders failed to compile (texture_size overloads).
import bpy, sys, os
DESK = sys.platform != 'emscripten'; D = os.environ.get('RT_DIR', '')
if DESK: bpy.context.preferences.view.show_splash = False
def out(*a): print('OPS', *a, flush=True)
def ctx():
    w = bpy.context.window_manager.windows[0]; a = next(a for a in w.screen.areas if a.type == 'VIEW_3D'); return dict(window=w, area=a, region=next(r for r in a.regions if r.type == 'WINDOW'))
def build():
    global G
    m = bpy.data.objects['Cube'].active_material; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.8, .15, .05, 1); b.inputs['Emission Color'].default_value = (.1, .5, 1, 1); b.inputs['Emission Strength'].default_value = .4
    bpy.ops.mesh.primitive_monkey_add(location=(2.2, -1.5, .5)); bpy.ops.object.shade_smooth()
    im = bpy.data.images.new('grid', 256, 256); im.generated_type = 'COLOR_GRID'
    k = ctx(); s = k['area'].spaces[0]; s.region_3d.view_perspective = 'CAMERA'; s.overlay.show_overlays = False; s.show_gizmo = False; s.shading.type = 'RENDERED'
    G = bpy.data.node_groups.new('C', 'CompositorNodeTree'); bpy.context.scene.compositing_node_group = G; G.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); s.shading.use_compositor = 'ALWAYS'
SKIP = {'CompositorNodeCustomGroup', 'CompositorNodeGroup', 'CompositorNodeRLayers', 'CompositorNodeTree', 'CompositorNodeOutputFile', 'CompositorNodeViewer', 'CompositorNodeMovieClip', 'CompositorNodeTrackPos', 'CompositorNodePlaneTrackDeform',
        'CompositorNodeStabilize', 'CompositorNodeMovieDistortion', 'CompositorNodeKeyingScreen', 'CompositorNodeMask', 'CompositorNodeCryptomatte', 'CompositorNodeCryptomatteV2', 'CompositorNodeDenoise', 'CompositorNodeTime', 'CompositorNode', 'CompositorNodeSwitchView', 'CompositorNodeSceneTime', 'CompositorNodeImageInfo'}
SET = {'Blur': {'Size': (20, 12)}, 'Rotate': {'Angle': .4}, 'Scale': {'X': .6, 'Y': .7}, 'Translate': {'X': 60, 'Y': 30}, 'Pixelate': {'Size': 12}, 'Exposure': {'Exposure': 1.0}, 'BrightContrast': {'Brightness': .2, 'Contrast': .3}, 'HueSat': {'Hue': .3, 'Saturation': 1.4}, 'Gamma': {'Gamma': 1.8},
       'Lensdist': {'Distortion': .3, 'Dispersion': .1}, 'Dilate': {'Size': 8}, 'DilateErode': {'Size': 8}, 'Posterize': {'Steps': 5}, 'Kuwahara': {'Size': 8}, 'DBlur': {'Samples': 4, 'Rotation': .2, 'Scale': .1}, 'DirectionalBlur': {'Samples': 4, 'Rotation': .2, 'Scale': .1}, 'BilateralBlur': {'Size': 6}, 'Crop': {'Width': 500, 'Height': 300}, 'Bokehblur': {'Size': .05}, 'BokehBlur': {'Size': .05}, 'Defocus': {}, 'Glare': {'Threshold': .2, 'Strength': 1.0}, 'Flip': {}, 'Displace': {'Displacement': (20, 10)}}
def node(name):
    def f():
        G.nodes.clear(); n = G.nodes.new; rl = n('CompositorNodeRLayers'); o = n('NodeGroupOutput'); x = n(name); im = n('CompositorNodeImage'); im.image = bpy.data.images['grid']
        short = name[len('CompositorNode'):]
        for k, v in SET.get(short, {}).items():
            if k in x.inputs: x.inputs[k].default_value = v
            elif hasattr(x, k.lower()): setattr(x, k.lower(), v)
        ims = [i for i in x.inputs if i.type == 'RGBA' and i.enabled]; src = [rl.outputs[0], im.outputs[0]]
        for i, s in zip(ims[:2], src): G.links.new(s, i)
        if not ims:
            v = [i for i in x.inputs if i.type in ('VALUE', 'VECTOR') and i.enabled]
            if v: G.links.new(rl.outputs[0], v[0])
        outs = [s for s in x.outputs if s.enabled]
        if outs: G.links.new(outs[0], o.inputs[0])
    return f
names = sorted(n for n in dir(bpy.types) if n.startswith('CompositorNode') and n not in SKIP and issubclass(getattr(bpy.types, n), bpy.types.Node))
Q = [(build, 9.0), ('warm', 1.0), (node('CompositorNodeInvert'), 5.0)] + [x for n in names for x in ((node(n), 2.2 if DESK else 3.0), (n[len('CompositorNode'):], .8))]
def tick():
    x, w = Q.pop(0)
    try:
        if callable(x): x(); ctx()['area'].tag_redraw()
        elif DESK:
            with bpy.context.temp_override(**ctx()): bpy.ops.screen.screenshot(filepath=os.path.join(D, x + '.png'))
            out('shot', x)
        else: out('shot', x)
    except Exception as e: out('ERR', x if isinstance(x, str) else '', repr(e)[:300])
    if Q: return w
    out('OPS_DONE'); print('OPS_DONE', flush=True)
    if DESK: bpy.ops.wm.quit_blender()
bpy.app.timers.register(tick, first_interval=7.0)
