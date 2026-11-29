# Lov chyb (29. 11.): F12 EEVEE typy světel vs desktop 5.3.0 — point, spot (blend, size), area (square/disk/ellipse/rect), sun úhel, barva/teplota, soft shadows. Průměr RGB(A) ve 3 oknech; DESK=1 = desktop.
# Porovnání s tolerancí dělá v2_eevee2_win.sh (GPU/šum se liší v setinách).
import bpy, os, sys, shutil
def out(*a): print(*a); sys.stdout.flush()
DESK = os.environ.get('DESK') == '1'
D = 'C:/Users/lukil/p2win/out/v2lt' if DESK else '/tmp/v2lt'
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
    for o in [o for o in bpy.data.objects if o.type == 'LIGHT' and o.name != sun.name]: bpy.data.objects.remove(o, do_unlink=True)
    sun.hide_render = True; sc.eevee.use_shadows = True; sc.eevee.use_raytracing = False
def add(kind, loc=(2, -2, 3), **kw):
    bpy.ops.object.light_add(type=kind, location=loc); l = bpy.context.object
    d = l.data; d.energy = kw.pop('energy', 500)
    for k, v in kw.items(): setattr(d, k, v)
    c = l.constraints.new('TRACK_TO'); c.target = ob; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'; return l
def v_point(): add('POINT', shadow_soft_size=0.1)
def v_point_soft(): add('POINT', shadow_soft_size=1.5)
def v_spot(): add('SPOT', spot_size=0.6, spot_blend=0.1)
def v_spot_blend(): add('SPOT', spot_size=0.9, spot_blend=0.9, shadow_soft_size=0.5)
def v_area_sq(): add('AREA', shape='SQUARE', size=1.0)
def v_area_disk(): add('AREA', shape='DISK', size=2.0)
def v_area_rect(): add('AREA', shape='RECTANGLE', size=2.0, size_y=0.3)
def v_area_ell(): add('AREA', shape='ELLIPSE', size=2.0, size_y=0.8)
def v_sun_angle(): sun.hide_render = False; sun.data.angle = 0.3
def v_color(): add('POINT', color=(1, 0.2, 0.1))
def v_temp():
    l = add('POINT'); l.data.use_temperature = True if hasattr(l.data, 'use_temperature') else None
    if hasattr(l.data, 'temperature'): l.data.temperature = 3000
V = [('point', v_point), ('point_soft', v_point_soft), ('spot', v_spot), ('spot_blend', v_spot_blend), ('area_sq', v_area_sq),
     ('area_disk', v_area_disk), ('area_rect', v_area_rect), ('area_ell', v_area_ell), ('sun_angle', v_sun_angle), ('color', v_color), ('temp', v_temp)]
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
    for tag, _ in V: out('OPS v2lt', tag, res.get(tag))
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
