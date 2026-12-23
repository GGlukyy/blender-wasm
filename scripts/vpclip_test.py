# WebGPU has no CLAMP_TO_BORDER: everything that samples outside of an image with a transparent border (Image Texture "Clip" in Solid > Texture and
# EEVEE, the compositor's images smaller than the frame, distortion, blur, glare) = desktop (viewcmp_win.sh vpclip).
import bpy, sys, os
DESK = sys.platform != 'emscripten'; D = os.environ.get('RT_DIR', '')
if DESK: bpy.context.preferences.view.show_splash = False
def out(*a): print('OPS', *a, flush=True)
def ctx():
    w = bpy.context.window_manager.windows[0]; a = next(a for a in w.screen.areas if a.type == 'VIEW_3D'); return dict(window=w, area=a, region=next(r for r in a.regions if r.type == 'WINDOW'))
def build():
    global G, T
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    im = bpy.data.images.new('grid', 64, 64); im.generated_type = 'COLOR_GRID'; k = ctx(); s = k['area'].spaces[0]
    bpy.ops.mesh.primitive_plane_add(size=4); o = bpy.context.object; m = bpy.data.materials.new('M'); o.data.materials.append(m); t = m.node_tree
    for l in o.data.uv_layers[0].data: l.uv = l.uv * 2 - l.uv.__class__((.5, .5))
    T = t.nodes.new('ShaderNodeTexImage'); T.image = im; T.extension = 'CLIP'; b = t.nodes['Principled BSDF']; t.links.new(T.outputs[0], b.inputs['Base Color']); t.links.new(T.outputs[1], b.inputs['Alpha']); t.nodes.active = T; T.select = True
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-1.4, 1.2, -.8)); bpy.ops.object.light_add(type='SUN', rotation=(.5, .3, 0)); bpy.context.object.data.energy = 3
    c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); bpy.context.collection.objects.link(c); c.location = (0, 0, 9); bpy.context.scene.camera = c
    r = s.region_3d; r.view_perspective = 'CAMERA'; s.overlay.show_overlays = False; s.show_gizmo = False; s.shading.type = 'SOLID'; s.shading.color_type = 'TEXTURE'
    G = bpy.data.node_groups.new('C', 'CompositorNodeTree'); G.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
def solid(interp, alpha):
    def f(): T.interpolation = interp; bpy.data.images['grid'].alpha_mode = alpha
    return f
def eevee():
    solid('Linear', 'STRAIGHT')(); ctx()['area'].spaces[0].shading.type = 'RENDERED'
def proj(p):
    def f():
        t = bpy.data.materials['M'].node_tree; T.projection = p; m = t.nodes.get('Map') or t.nodes.new('ShaderNodeMapping'); m.name = 'Map'; c = t.nodes.new('ShaderNodeTexCoord'); m.inputs['Scale'].default_value = (2, 2, 2); m.inputs['Location'].default_value = (-.5, -.5, -.5)
        t.links.new(c.outputs['Generated'], m.inputs[0]); t.links.new(m.outputs[0], T.inputs[0]); o = bpy.data.objects['Cube']; o.location = (0, 0, 1); o.scale = (3, 3, 3); o.rotation_euler = (.5, .4, .3); o.data.materials.clear(); o.data.materials.append(bpy.data.materials['M'])
    return f
def comp_on():
    bpy.context.scene.compositing_node_group = G; ctx()['area'].spaces[0].shading.use_compositor = 'ALWAYS'
def comp(name, **kw):
    def f():
        G.nodes.clear(); n = G.nodes.new; rl = n('CompositorNodeRLayers'); im = n('CompositorNodeImage'); im.image = bpy.data.images['grid']; o = n('NodeGroupOutput'); ov = n('CompositorNodeAlphaOver')
        tr = n('CompositorNodeTransform')
        for k, v in dict(Scale=3.0, Angle=.3, X=120, **{a: b for a, b in kw.items() if a in ('Interpolation',)}).items(): tr.inputs[k].default_value = v
        G.links.new(im.outputs[0], tr.inputs[0]); last = tr.outputs[0]
        if name:
            x = n(name)
            for k, v in kw.items():
                if k != 'Interpolation': x.inputs[k.replace('_', ' ')].default_value = v
            G.links.new(rl.outputs[0], ov.inputs[0 if ov.inputs[0].type == 'RGBA' else 1]); G.links.new(last, [i for i in ov.inputs if i.type == 'RGBA'][1]); G.links.new(ov.outputs[0], x.inputs[0]); G.links.new(x.outputs[0], o.inputs[0])
        else:
            c = [i for i in ov.inputs if i.type == 'RGBA']; G.links.new(rl.outputs[0], c[0]); G.links.new(last, c[1]); G.links.new(ov.outputs[0], o.inputs[0])
    return f
S = [('solid_linear', solid('Linear', 'STRAIGHT')), ('solid_closest', solid('Closest', 'STRAIGHT')), ('solid_noalpha', solid('Linear', 'NONE')), ('eevee', eevee), ('p_box', proj('BOX')), ('p_sphere', proj('SPHERE')), ('p_tube', proj('TUBE')), ('p_flat', proj('FLAT')), ('warm', comp_on),
     ('c_nearest', comp('', Interpolation='Nearest')), ('c_bilinear', comp('', Interpolation='Bilinear')), ('c_bicubic', comp('', Interpolation='Bicubic')), ('c_aniso', comp('', Interpolation='Anisotropic')),
     ('c_lens', comp('CompositorNodeLensdist', Distortion=-.4, Dispersion=.1)), ('c_lens_fit', comp('CompositorNodeLensdist', Distortion=.5)), ('c_lens_horizontal', comp('CompositorNodeLensdist', Type='Horizontal', Dispersion=.9)),
     ('c_dblur', comp('CompositorNodeDBlur', Samples=5, Scale=.4, Rotation=.5)),
     ('c_ghosts', comp('CompositorNodeGlare', Type='Ghosts', Threshold=.05, Strength=1.0)), ('c_streaks', comp('CompositorNodeGlare', Type='Streaks', Threshold=.05, Strength=1.0)), ('c_sunbeams', comp('CompositorNodeGlare', Type='Sun Beams', Threshold=.05, Strength=1.0))]
Q = [(build, 6.0), ('warm', 2.0)] + [x for n, f in S for x in ((f, 25.0 if n == 'eevee' and not DESK else 9.0 if (n in ('eevee', 'warm') or n[:2] == 'p_') and not DESK else 3.0), (n, .8))]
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
