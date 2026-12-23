# Hidden surfaces must not write into the picture (viewcmp_win.sh occl): WebGPU has no early depth test for shaders that write to storage images,
# EEVEE writes the 3rd+ closure of a material and the render passes that way. Overlapping objects, near one drawn first and last.
import bpy, sys, os
DESK = sys.platform != 'emscripten'; D = os.environ.get('RT_DIR', '')
if DESK: bpy.context.preferences.view.show_splash = False
def out(*a): print('OPS', *a, flush=True)
def ctx():
    w = bpy.context.window_manager.windows[0]; a = next(a for a in w.screen.areas if a.type == 'VIEW_3D'); return dict(window=w, area=a, region=next(r for r in a.regions if r.type == 'WINDOW'))
def mat(i, c):
    m = bpy.data.materials.new('M%d' % i); t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Metallic'].default_value = .3; b.inputs['Roughness'].default_value = .15 + .1 * i
    b.inputs['Coat Weight'].default_value = .8; b.inputs['Coat Tint'].default_value = (*c[::-1], 1); b.inputs['Coat Roughness'].default_value = .3; b.inputs['Subsurface Weight'].default_value = .5 if i % 2 else 0; b.inputs['Sheen Weight'].default_value = .4; b.inputs['Transmission Weight'].default_value = .3
    b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = .15 * i; a = t.nodes.new('ShaderNodeOutputAOV'); a.aov_name = 'A'; a.inputs[0].default_value = (*c, 1); return m
def build():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    C = [(.9, .1, .1), (.1, .8, .2), (.1, .2, .9), (.9, .8, .1), (.8, .1, .8), (.1, .8, .8), (.8, .8, .8)]
    for i in range(14):
        near = i if i < 7 else 13 - i; bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=.75, location=((near - 3) * .45, -near * .9 + 3, (1 if i < 7 else -1) * 1.0)); bpy.ops.object.shade_smooth(); bpy.context.object.data.materials.append(mat(i, C[(i * 3) % 7]))
    bpy.ops.object.light_add(type='SUN', rotation=(.8, .4, 0)); bpy.context.object.data.energy = 3; bpy.ops.object.select_all(action='DESELECT')
    c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); bpy.context.collection.objects.link(c); c.location = (0, -12, 0); c.rotation_euler = (1.5708, 0, 0); c.data.lens = 70; bpy.context.scene.camera = c
    v = bpy.context.view_layer; v.use_pass_cryptomatte_object = v.use_pass_cryptomatte_material = True; v.aovs.add().name = 'A'; s = ctx()['area'].spaces[0]; s.region_3d.view_perspective = 'CAMERA'; s.overlay.show_overlays = False; s.show_gizmo = False; s.shading.type = 'RENDERED'
def rp(n):
    def f():
        s = ctx()['area'].spaces[0].shading; s.render_pass = n
        pass
    return f
def rt(): bpy.context.scene.eevee.use_raytracing = True
P = ['COMBINED', 'EMISSION', 'DIFFUSE_LIGHT', 'DIFFUSE_COLOR', 'SPECULAR_LIGHT', 'SPECULAR_COLOR', 'NORMAL', 'MIST', 'POSITION', 'SHADOW', 'AO', 'ENVIRONMENT', 'CryptoObject', 'CryptoMaterial', 'A']
S = [('warm', rp('COMBINED'))] + [('p_' + n.lower(), rp(n)) for n in P] + [('raytraced', lambda: (rp('COMBINED')(), rt()))]
Q = [(build, 4.0), ('warm', 2.0)] + [x for n, f in S for x in ((f, 25.0 if n == 'warm' and not DESK else 5.0 if DESK else 12.0), (n, .8))]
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
