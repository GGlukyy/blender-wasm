# A grey Principled Volume in a sphere (Lukáš's H89 scene): no coloured streaks, = desktop (viewcmp_win.sh volgrey, VC_LIM=1).
import bpy, sys, os
DESK = sys.platform != 'emscripten'; D = os.environ.get('RT_DIR', '')
if DESK: bpy.context.preferences.view.show_splash = False
def out(*a): print('OPS', *a, flush=True)
def ctx():
    w = bpy.context.window_manager.windows[0]; a = next(a for a in w.screen.areas if a.type == 'VIEW_3D'); return dict(window=w, area=a, region=next(r for r in a.regions if r.type == 'WINDOW'))
def build():
    global V
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=56, ring_count=28, radius=1.6); m = bpy.data.materials.new('V'); n = m.node_tree; n.nodes.remove(n.nodes['Principled BSDF']); V = n.nodes.new('ShaderNodeVolumePrincipled'); V.inputs['Density'].default_value = 1.2
    n.links.new(V.outputs[0], n.nodes['Material Output'].inputs['Volume']); bpy.context.object.data.materials.append(m); bpy.ops.object.light_add(type='POINT', location=(1.8, -1.6, 1.9)); bpy.context.object.data.energy = 600; bpy.ops.object.select_all(action='DESELECT')
    s = ctx()['area'].spaces[0]; s.overlay.show_overlays = False; s.show_gizmo = False; r = s.region_3d; r.view_perspective = 'PERSP'; r.view_distance = 6; r.view_location = (0, 0, 0)
def sh(t, d=1.2):
    def f(): ctx()['area'].spaces[0].shading.type = t; V.inputs['Density'].default_value = d
    return f
def dist(d):
    def f(): ctx()['area'].spaces[0].region_3d.view_distance = d
    return f
def many():
    ctx()['area'].spaces[0].region_3d.view_distance = 9; m = bpy.data.materials['V']
    for i, (x, y, c) in enumerate([(-1.5, -.6, (1, .3, .2)), (1.2, -1, (.2, 1, .3)), (.2, 1.4, (.3, .4, 1))]):
        n = m.copy(); n.name = 'V%d' % i; n.node_tree.nodes['Principled Volume'].inputs['Color'].default_value = (*c, 1); n.node_tree.nodes['Principled Volume'].inputs['Density'].default_value = .5 + i; (bpy.ops.mesh.primitive_torus_add if i == 1 else bpy.ops.mesh.primitive_monkey_add)(location=(x, y, .3 * i)); bpy.context.object.data.materials.clear(); bpy.context.object.data.materials.append(n)
    bpy.ops.object.select_all(action='DESELECT')
def world():
    w = bpy.context.scene.world; t = w.node_tree; v = t.nodes.new('ShaderNodeVolumePrincipled'); v.inputs['Density'].default_value = .03; t.links.new(v.outputs[0], next(n for n in t.nodes if n.type == 'OUTPUT_WORLD').inputs['Volume'])
S = [('warm', sh('MATERIAL')), ('material', sh('MATERIAL')), ('rendered', sh('RENDERED')), ('rendered_thin', sh('RENDERED', .3)), ('rendered_dense', sh('RENDERED', 6)), ('close', dist(3)), ('many', many), ('many_world', world)]
Q = [(build, 4.0), ('warm', 2.0)] + [x for n, f in S for x in ((f, 20.0 if n == 'warm' and not DESK else 8.0), (n, .8))]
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
