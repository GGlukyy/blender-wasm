# G18 #5: compositor nodes whose shaders read AND write one image (viewcmp_win.sh g18_rw): iPad Safari allows that only for 32-bit one-channel formats
# (sim: Q="cycles=0&webkit_sim=1&ipad=1"), the whole frame was dropped there. Glare types, Dilate / Erode feather, Kuwahara classic (summed area table).
import bpy, sys, os
DESK = sys.platform != 'emscripten'; D = os.environ.get('RT_DIR', '')
if DESK: bpy.context.preferences.view.show_splash = False
def out(*a): print('OPS', *a, flush=True)
def ctx():
    w = bpy.context.window_manager.windows[0]; a = next(a for a in w.screen.areas if a.type == 'VIEW_3D'); return dict(window=w, area=a, region=next(r for r in a.regions if r.type == 'WINDOW'))
def build():
    global G
    m = bpy.data.objects['Cube'].active_material; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.8, .15, .05, 1); b.inputs['Emission Color'].default_value = (.1, .5, 1, 1); b.inputs['Emission Strength'].default_value = 3
    bpy.ops.mesh.primitive_monkey_add(location=(2.2, -1.5, .5)); bpy.ops.object.shade_smooth()
    k = ctx(); s = k['area'].spaces[0]; s.region_3d.view_perspective = 'CAMERA'; s.overlay.show_overlays = False; s.show_gizmo = False; s.shading.type = 'RENDERED'; bpy.context.scene.eevee.use_shadows = False
    G = bpy.data.node_groups.new('C', 'CompositorNodeTree'); bpy.context.scene.compositing_node_group = G; G.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); s.shading.use_compositor = 'ALWAYS'
def node(name, **kw):
    def f():
        G.nodes.clear(); n = G.nodes.new; rl = n('CompositorNodeRLayers'); o = n('NodeGroupOutput'); x = n(name)
        for k, v in kw.items():
            if k in x.inputs: x.inputs[k].default_value = v
            elif hasattr(x, k): setattr(x, k, v)
            else: out('ERR no', name, k, [i.name for i in x.inputs])
        s = next((i for i in x.inputs if i.type == 'RGBA' and i.enabled), None) or next(i for i in x.inputs if i.type == 'VALUE' and i.enabled)
        G.links.new(rl.outputs['Alpha' if s.type == 'VALUE' else 'Image'], s); G.links.new(x.outputs[0], o.inputs[0])
    return f
def glare(t, **kw): return node('CompositorNodeGlare', Type=t, Threshold=.6, Strength=1.0, **kw)
T = [('ghosts', glare('Ghosts')), ('streaks', glare('Streaks')), ('fog', glare('Fog Glow')), ('bloom', glare('Bloom')), ('star', glare('Simple Star')), ('star_diag', node('CompositorNodeGlare', Type='Simple Star', Threshold=.6, Strength=1.0, **{'Diagonal': True})), ('sun', glare('Sun Beams')),
     ('feather', node('CompositorNodeDilateErode', Type='Feather', Size=14)), ('feather_erode', node('CompositorNodeDilateErode', Type='Feather', Size=-14)), ('kuwahara', node('CompositorNodeKuwahara', Type='Classic', Size=9.0, **{'High Precision': True})), ('invert', node('CompositorNodeInvert'))]
Q = [(build, 9.0), ('warm', 1.0), (node('CompositorNodeInvert'), 5.0)] + [x for n, f in T for x in ((f, 2.5 if DESK else 4.0), (n, .8))]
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
