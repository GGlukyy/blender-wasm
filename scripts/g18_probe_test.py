# G18 #5: planar light probe (mirror floor) = desktop, VC_LIM=0.5 viewcmp_win.sh g18_probe (no effect at all = 0.99). On the iPad (sim) read_write storage formats are missing.
import bpy, sys, os
DESK = sys.platform != 'emscripten'; D = os.environ.get('RT_DIR', '')
if DESK: bpy.context.preferences.view.show_splash = False
def out(*a): print('OPS', *a, flush=True)
def ctx():
    w = bpy.context.window_manager.windows[0]; a = next(a for a in w.screen.areas if a.type == 'VIEW_3D'); return dict(window=w, area=a, region=next(r for r in a.regions if r.type == 'WINDOW'))
def build():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    bpy.ops.mesh.primitive_plane_add(size=8); m = bpy.data.materials.new('mirror'); p = m.node_tree.nodes['Principled BSDF']; p.inputs['Metallic'].default_value = 1; p.inputs['Roughness'].default_value = 0; bpy.context.object.data.materials.append(m)
    for i, c in enumerate([(1, .1, .1), (.1, 1, .1), (.1, .2, 1)]):
        bpy.ops.mesh.primitive_monkey_add(location=((i - 1) * 2.2, 0, 1.2)); n = bpy.data.materials.new('c%d' % i); q = n.node_tree.nodes['Principled BSDF']; q.inputs['Base Color'].default_value = (*c, 1); q.inputs['Emission Color'].default_value = (*c, 1); q.inputs['Emission Strength'].default_value = .4; bpy.context.object.data.materials.append(n)
    s = ctx()['area'].spaces[0]; s.overlay.show_overlays = False; s.show_gizmo = False; s.region_3d.view_distance = 11; s.region_3d.view_location = (0, 0, 0); s.shading.type = 'RENDERED'; bpy.context.scene.eevee.use_shadows = False; bpy.context.scene.eevee.use_raytracing = True
def planar(): bpy.ops.object.lightprobe_add(type='PLANE', location=(0, 0, .01)); bpy.context.object.scale = (4, 4, 4); bpy.context.object.data.influence_distance = .5; bpy.ops.object.select_all(action='DESELECT')
Q = [(build, 6.0), ('warm', 2.0), (build, 4.0 if DESK else 20.0), ('no_probe', .8), (planar, 5.0 if DESK else 20.0), ('planar', .8)]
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
    except Exception as e: out('ERR', repr(e)[:300])
    if Q: return w
    out('OPS_DONE'); print('OPS_DONE', flush=True)
    if DESK: bpy.ops.wm.quit_blender()
bpy.app.timers.register(tick, first_interval=7.0)
