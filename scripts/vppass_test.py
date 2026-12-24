# Render passes in the viewport compositor (viewcmp_win.sh vppass): every output of Render Layers + value and color AOV, web = desktop. Before 24. 12. the value
# passes (Mist, AO, Shadow, value AOV) were empty and Cryptomatte crashed Blender.
import bpy, sys, os
DESK = sys.platform != 'emscripten'; D = os.environ.get('RT_DIR', '')
if DESK: bpy.context.preferences.view.show_splash = False
def out(*a): print('OPS', *a, flush=True)
def ctx():
    w = bpy.context.window_manager.windows[0]; a = next(a for a in w.screen.areas if a.type == 'VIEW_3D'); return dict(window=w, area=a, region=next(r for r in a.regions if r.type == 'WINDOW'))
def build():
    global G
    m = bpy.data.objects['Cube'].active_material; t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.8, .15, .05, 1); b.inputs['Emission Color'].default_value = (.1, .5, 1, 1); b.inputs['Emission Strength'].default_value = .5
    for n, ty, v in (('val', 'VALUE', .6), ('col', 'COLOR', (.2, .9, .3, 1))):
        a = t.nodes.new('ShaderNodeOutputAOV'); a.aov_name = n; x = bpy.context.view_layer.aovs.add(); x.name = n; x.type = ty
        if ty == 'VALUE': a.inputs['Value'].default_value = v
        else: a.inputs['Color'].default_value = v
    bpy.ops.mesh.primitive_monkey_add(location=(2.2, -1.5, .5)); bpy.ops.object.shade_smooth(); bpy.ops.mesh.primitive_plane_add(size=9, location=(0, 0, -1))
    vl = bpy.context.view_layer
    for k in ('z', 'mist', 'normal', 'position', 'vector', 'diffuse_direct', 'diffuse_color', 'glossy_direct', 'glossy_color', 'emit', 'environment', 'shadow', 'ambient_occlusion', 'cryptomatte_object', 'cryptomatte_material'):
        try: setattr(vl, 'use_pass_' + k, True)
        except Exception as e: out('ERR pass', k, repr(e)[:80])
    vl.eevee.use_pass_transparent = True; bpy.context.scene.world.mist_settings.start = 3; bpy.context.scene.world.mist_settings.depth = 9
    k = ctx(); s = k['area'].spaces[0]; s.region_3d.view_perspective = 'CAMERA'; s.overlay.show_overlays = False; s.show_gizmo = False; s.shading.type = 'RENDERED'
    G = bpy.data.node_groups.new('C', 'CompositorNodeTree'); bpy.context.scene.compositing_node_group = G; G.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); s.shading.use_compositor = 'ALWAYS'
def rl(name):
    def f():
        G.nodes.clear(); n = G.nodes.new; r = n('CompositorNodeRLayers'); o = n('NodeGroupOutput'); s = r.outputs.get(name)
        if s is None: out('ERR no output', name, [x.name for x in r.outputs]); return
        G.links.new(s, o.inputs[0])
        if name == 'Depth': x = n('CompositorNodeMapRange') if hasattr(bpy.types, 'CompositorNodeMapRange') else n('ShaderNodeMapRange'); x.inputs[1].default_value = 4; x.inputs[2].default_value = 14; G.links.new(s, x.inputs[0]); G.links.new(x.outputs[0], o.inputs[0])
    return f
def crypto(layer, ident):
    def f():
        G.nodes.clear(); n = G.nodes.new; r = n('CompositorNodeRLayers'); o = n('NodeGroupOutput'); x = n('CompositorNodeCryptomatteV2'); x.scene = bpy.context.scene; x.layer_name = 'ViewLayer.' + layer; x.matte_id = ident; G.links.new(r.outputs['Image'], x.inputs[0]); G.links.new(x.outputs['Matte'], o.inputs[0])
    return f
T = [(n.lower().replace(' ', '_'), rl(n)) for n in ('Image', 'Alpha', 'Depth', 'Mist', 'Normal', 'Position', 'Diffuse Direct', 'Diffuse Color', 'Glossy Direct', 'Glossy Color', 'Emission', 'Environment', 'Shadow', 'Ambient Occlusion', 'Transparent', 'val', 'col')] + [('crypto_object', crypto('CryptoObject', 'Suzanne')), ('crypto_material', crypto('CryptoMaterial', 'Material'))]
Q = [(build, 9.0), ('warm', 1.0)] + [x for n, f in T for x in ((f, 2.5 if DESK else 5.0), (n, .8))]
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
