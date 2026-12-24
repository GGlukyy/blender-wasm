# Wireframe shader node (H75): WebGPU has no barycentric coordinates, they come from a generated mesh attribute (viewcmp_win.sh wirenode, VC_LIM=1).
import bpy, sys, os
from mathutils import Quaternion
DESK = sys.platform != 'emscripten'; D = os.environ.get('RT_DIR', '')
if DESK: bpy.context.preferences.view.show_splash = False
def out(*a): print('OPS', *a, flush=True)
def ctx():
    w = bpy.context.window_manager.windows[0]; a = next(a for a in w.screen.areas if a.type == 'VIEW_3D'); return dict(window=w, area=a, region=next(r for r in a.regions if r.type == 'WINDOW'))
def mat(size=.05, pixel=False, blend=False):
    m = bpy.data.materials.new('w'); m.use_nodes = True; t = m.node_tree; p = t.nodes['Principled BSDF']; w = t.nodes.new('ShaderNodeWireframe'); w.use_pixel_size = pixel; w.inputs[0].default_value = size; x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs[6].default_value = (.7, .7, .7, 1); x.inputs[7].default_value = (.9, .05, .02, 1)
    t.links.new(w.outputs[0], x.inputs[0]); t.links.new(x.outputs[2], p.inputs['Base Color'])
    if blend: t.links.new(w.outputs[0], p.inputs['Alpha']); m.surface_render_method = 'BLENDED'
    return m
def scene(add, m, edit=False, dist=6):
    def f():
        if bpy.context.object and bpy.context.object.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        s = ctx()['area'].spaces[0]; s.overlay.show_overlays = False; s.show_gizmo = False; s.shading.type = 'RENDERED'; r = s.region_3d; r.view_perspective = 'PERSP'; r.view_rotation = Quaternion((.78, .48, .21, .33)).normalized(); r.view_location = (0, 0, 0); r.view_distance = dist
        bpy.context.scene.eevee.use_shadows = False; bpy.ops.object.light_add(type='SUN', rotation=(.6, .4, 0)); bpy.context.object.data.energy = 3
        add(); o = bpy.context.object; o.data.materials.append(m())
        if edit: bpy.ops.object.mode_set(mode='EDIT')
    return f
O = bpy.ops.mesh
def cube(): O.primitive_cube_add(size=2.4)
def cyl(): O.primitive_cylinder_add(vertices=11, radius=1.5, depth=1.2)
def star():
    import math
    v = [((1.8 if i % 2 else .8) * math.cos(i * math.pi / 7), (1.8 if i % 2 else .8) * math.sin(i * math.pi / 7), 0) for i in range(14)]; me = bpy.data.meshes.new('s'); me.from_pydata(v, [], [list(range(14))]); o = bpy.data.objects.new('s', me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o
def monkey(): O.primitive_monkey_add(size=3)
def sub(): cube(); m = bpy.context.object.modifiers.new('s', 'SUBSURF'); m.levels = 2
def grid(): O.primitive_grid_add(x_subdivisions=9, y_subdivisions=7, size=3.5)
S = [('warm', scene(cube, mat)), ('w_cube', scene(cube, mat)), ('w_ngon', scene(cyl, mat)), ('w_star', scene(star, mat)), ('w_monkey', scene(monkey, mat, dist=7)), ('w_subsurf', scene(sub, mat)), ('w_grid_edit', scene(grid, mat, True)), ('w_pixel', scene(monkey, lambda: mat(3.0, True), dist=7)), ('w_blend', scene(monkey, lambda: mat(.06, False, True), dist=7))]
Q = [('warm', 2.0)] + [x for n, f in S for x in ((f, 3.0 if DESK else 20.0 if n == 'warm' else 8.0), (n, .8))]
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
