# Lov chyb (29. 11.): F12 Workbench volby vs desktop 5.3.0 — stíny, cavity, X-ray, outline, DoF, matcap, flat, barvy, AA. Průměr RGB(A) ve 3 oknech; DESK=1 = desktop.
# Porovnání s tolerancí dělá v2_eevee2_win.sh (GPU/šum se liší v setinách).
import bpy, os, sys, shutil
def out(*a): print(*a); sys.stdout.flush()
DESK = os.environ.get('DESK') == '1'
D = 'C:/Users/lukil/p2win/out/v2wb2' if DESK else '/tmp/v2wb2'
sc = bpy.context.scene
shutil.rmtree(D, ignore_errors=True); os.makedirs(D)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x = 160; sc.render.resolution_y = 90; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sh = sc.display.shading; sc.display.render_aa = '8'
sc.world = sc.world or bpy.data.worlds.new('W'); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.05, 0.08, 0.12, 1); bg.inputs[1].default_value = 1.0
bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 0, -1)); floor = bpy.context.object
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=(0, 0, 0)); ob = bpy.context.object; bpy.ops.object.shade_smooth()
bpy.ops.object.light_add(type='SUN', location=(2, -2, 4), rotation=(0.6, 0.3, 0.4)); sun = bpy.context.object; sun.data.energy = 3
bpy.ops.object.camera_add(location=(0, -6, 1.5), rotation=(1.35, 0, 0)); cam = bpy.context.object; sc.camera = cam
mat = bpy.data.materials.new('M'); mat.use_nodes = True; ob.data.materials.append(mat)
P = mat.node_tree.nodes['Principled BSDF']; P.inputs['Base Color'].default_value = (0.8, 0.3, 0.2, 1)
def reset():
    sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_shadows = False; sh.show_cavity = False; sh.show_xray = False
    sh.show_object_outline = False; sh.show_specular_highlight = True; sh.use_dof = False; cam.data.dof.use_dof = False; sc.render.film_transparent = False
    sh.background_type = 'THEME' if hasattr(sh, 'background_type') else None
def v_shadows(): sh.show_shadows = True; sh.shadow_intensity = 0.7
def v_cavity(): sh.show_cavity = True; sh.cavity_type = 'BOTH'
def v_xray(): sh.show_xray = True; sh.xray_alpha = 0.5
def v_outline(): sh.show_object_outline = True; sh.object_outline_color = (1, 0, 0)
def v_dof(): sh.use_dof = True; cam.data.dof.use_dof = True; cam.data.dof.focus_distance = 2.0; cam.data.dof.aperture_fstop = 0.5
def v_matcap(): sh.light = 'MATCAP'
def v_flat(): sh.light = 'FLAT'
def v_random(): sh.color_type = 'RANDOM'
def v_single(): sh.color_type = 'SINGLE'; sh.single_color = (0.2, 0.6, 0.3)
def v_nospec(): sh.show_specular_highlight = False
def v_transparent(): sc.render.film_transparent = True
V = [('base', lambda: None), ('shadows', v_shadows), ('cavity', v_cavity), ('xray', v_xray), ('outline', v_outline), ('dof', v_dof),
     ('matcap', v_matcap), ('flat', v_flat), ('random', v_random), ('single', v_single), ('nospec', v_nospec), ('transparent', v_transparent)]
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
    for tag, _ in V: out('OPS v2wb2', tag, res.get(tag))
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
