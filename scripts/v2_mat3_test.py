# Lov chyb (29. 11.): F12 EEVEE nastavení materiálu vs desktop 5.3.0 — backface culling, bez stínu, průhledný stín, displacement, thickness, refrakce. Průměr RGB(A) ve 3 oknech; DESK=1 = desktop.
# Porovnání s tolerancí dělá v2_eevee2_win.sh (GPU/šum se liší v setinách).
import bpy, os, sys, shutil
def out(*a): print(*a); sys.stdout.flush()
DESK = os.environ.get('DESK') == '1'
D = 'C:/Users/lukil/p2win/out/v2mt' if DESK else '/tmp/v2mt'
sc = bpy.context.scene
shutil.rmtree(D, ignore_errors=True); os.makedirs(D)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = 160; sc.render.resolution_y = 90; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.eevee.taa_render_samples = 16
sc.world = sc.world or bpy.data.worlds.new('W'); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.05, 0.08, 0.12, 1); bg.inputs[1].default_value = 1.0
bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 0, -1)); floor = bpy.context.object
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=(0, 0, 0)); ob = bpy.context.object; bpy.ops.object.shade_smooth()
bpy.ops.object.light_add(type='SUN', location=(2, -2, 4), rotation=(0.6, 0.3, 0.4)); sun = bpy.context.object; sun.data.energy = 3
bpy.ops.object.camera_add(location=(0, -6, 1.5), rotation=(1.35, 0, 0)); cam = bpy.context.object; sc.camera = cam
mat = bpy.data.materials.new('M'); mat.use_nodes = True; ob.data.materials.append(mat)
P = mat.node_tree.nodes['Principled BSDF']; P.inputs['Base Color'].default_value = (0.8, 0.3, 0.2, 1)
def reset():
    sc.render.film_transparent = False; sc.render.use_motion_blur = False; cam.data.dof.use_dof = False
    sc.eevee.use_shadows = True; sc.eevee.use_raytracing = False; sc.eevee.use_volumetric_shadows = False
    P.inputs['Alpha'].default_value = 1.0; P.inputs['Subsurface Weight'].default_value = 0.0
    P.inputs['Emission Strength'].default_value = 0.0; mat.surface_render_method = 'DITHERED'
    mat.node_tree.nodes.get('VOL') and mat.node_tree.nodes.remove(mat.node_tree.nodes['VOL'])
    ob.location = (0, 0, 0); ob.animation_data_clear(); sc.frame_set(1); sun.data.energy = 3
def v_shadow_off(): sc.eevee.use_shadows = False
def v_raytrace(): sc.eevee.use_raytracing = True; P.inputs['Roughness'].default_value = 0.2
def v_volume():
    n = mat.node_tree.nodes.new('ShaderNodeVolumePrincipled'); n.name = 'VOL'; n.inputs['Density'].default_value = 2.0
    mat.node_tree.links.new(n.outputs[0], mat.node_tree.nodes['Material Output'].inputs['Volume'])
def v_sss(): P.inputs['Subsurface Weight'].default_value = 1.0; P.inputs['Subsurface Radius'].default_value = (1, 0.2, 0.1)
def v_blended(): mat.surface_render_method = 'BLENDED'; P.inputs['Alpha'].default_value = 0.4
def v_dithered(): P.inputs['Alpha'].default_value = 0.4
def v_emission(): P.inputs['Emission Color'].default_value = (1, 0.8, 0.2, 1); P.inputs['Emission Strength'].default_value = 8.0
def v_motion():
    sc.render.use_motion_blur = True; ob.location = (-1, 0, 0); ob.keyframe_insert('location', frame=1)
    ob.location = (1, 0, 0); ob.keyframe_insert('location', frame=2); sc.frame_set(1)
def v_dof(): cam.data.dof.use_dof = True; cam.data.dof.focus_distance = 2.0; cam.data.dof.aperture_fstop = 0.5
def v_transparent(): sc.render.film_transparent = True
def _mreset():
    for a in ('use_backface_culling', 'use_transparent_shadow', 'use_screen_refraction', 'use_raytrace_refraction'):
        if hasattr(mat, a): setattr(mat, a, False)
    if hasattr(mat, 'displacement_method'): mat.displacement_method = 'BUMP'
    ob.visible_shadow = True; P.inputs['Transmission Weight'].default_value = 0.0; P.inputs['Roughness'].default_value = 0.5
    for n in [n for n in mat.node_tree.nodes if n.name in ('DISP', 'NOISE')]: mat.node_tree.nodes.remove(n)
_r0 = reset
def reset(): _r0(); _mreset()
def v_culling(): mat.use_backface_culling = True; P.inputs['Alpha'].default_value = 0.5
def v_noshadow(): ob.visible_shadow = False
def v_transshadow(): P.inputs['Alpha'].default_value = 0.3; mat.use_transparent_shadow = True
def v_disp():
    nt = mat.node_tree; n = nt.nodes.new('ShaderNodeTexNoise'); n.name = 'NOISE'; n.inputs['Scale'].default_value = 8
    d = nt.nodes.new('ShaderNodeDisplacement'); d.name = 'DISP'; d.inputs['Scale'].default_value = 0.3
    nt.links.new(n.outputs['Fac'], d.inputs['Height']); nt.links.new(d.outputs[0], nt.nodes['Material Output'].inputs['Displacement'])
def v_refract():
    sc.eevee.use_raytracing = True; P.inputs['Transmission Weight'].default_value = 1.0; P.inputs['Roughness'].default_value = 0.05
    if hasattr(mat, 'use_raytrace_refraction'): mat.use_raytrace_refraction = True
V = [('base', lambda: None), ('culling', v_culling), ('noshadow', v_noshadow), ('transshadow', v_transshadow), ('disp', v_disp), ('refract', v_refract)]
WIN = {'obj': (65, 30, 95, 60), 'floor': (10, 5, 50, 20), 'sky': (10, 75, 150, 88)}
def stat(p):
    im = bpy.data.images.load(p); px = im.pixels[:]; w, h = im.size; r = {}
    for k, (x0, y0, x1, y1) in WIN.items():
        acc = [0.0] * 4; n = 0
        for y in range(y0, y1):
            for x in range(x0, x1):
                i = (y * w + x) * 4; n += 1
                for c in range(4): acc[c] += px[i + c]
        r[k] = tuple(round(a / n, 3) for a in acc)
    bpy.data.images.remove(im); return r
res = {}
def report():
    for tag, _ in V: out('OPS v2mt', tag, res.get(tag))
    out('OPS_DONE')
if DESK:
    for tag, fn in V:
        reset(); fn(); sc.render.filepath = '%s/%s' % (D, tag); bpy.ops.render.render(write_still=True); res[tag] = stat(sc.render.filepath + '.png')
    report()
else:
    st = {'i': 0, 'go': True, 'w': 0}
    def tick():
        i = st['i']
        if i >= len(V): report(); return None
        tag, fn = V[i]; p = '%s/%s.png' % (D, tag)
        if st['go']:
            reset(); fn(); sc.render.filepath = '%s/%s' % (D, tag); bpy.ops.render.render(write_still=True); st['go'] = False; st['w'] = 0; return 1.0
        if not os.path.exists(p) and st['w'] < 60: st['w'] += 1; return 1.0
        res[tag] = stat(p) if os.path.exists(p) else 'NO_FILE'; st['i'] += 1; st['go'] = True; return 0.5
    bpy.app.timers.register(tick, first_interval=1.0)
