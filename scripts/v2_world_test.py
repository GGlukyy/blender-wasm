# Lov chyb (29. 11.): F12 EEVEE world uzly (Sky Texture typy, gradient, noise, strength) vs desktop 5.3.0. Průměr RGB(A) ve 3 oknech; DESK=1 = desktop.
# Porovnání s tolerancí dělá v2_eevee2_win.sh (GPU/šum se liší v setinách).
import bpy, os, sys, shutil
def out(*a): print(*a); sys.stdout.flush()
DESK = os.environ.get('DESK') == '1'
D = 'C:/Users/lukil/p2win/out/v2wo' if DESK else '/tmp/v2wo'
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
wn = sc.world.node_tree.nodes; wl = sc.world.node_tree.links
def reset():
    for n in list(wn):
        if n.type not in ('BACKGROUND', 'OUTPUT_WORLD'): wn.remove(n)
    bg.inputs[0].default_value = (0.05, 0.08, 0.12, 1); bg.inputs[1].default_value = 1.0; sc.eevee.use_shadows = True  # iPad MP lite je vypíná
    for l in list(wl):
        if l.to_node == bg: wl.remove(l)
def sky(kind, **kw):
    t = wn.new('ShaderNodeTexSky')
    try: t.sky_type = kind
    except Exception as e: out('OPS v2wo skytype', kind, 'ERR', e)
    for k, v in kw.items():
        if hasattr(t, k): setattr(t, k, v)
    wl.new(t.outputs[0], bg.inputs[0]); return t
def v_sky_default(): sky(wn.new('ShaderNodeTexSky').sky_type)
def v_sky_hosek(): sky('HOSEK_WILKIE', turbidity=3.0)
def v_sky_preetham(): sky('PREETHAM', turbidity=3.0)
def v_sky_low(): sky(wn.new('ShaderNodeTexSky').sky_type, sun_elevation=0.1)
def v_grad():
    tc = wn.new('ShaderNodeTexCoord'); g = wn.new('ShaderNodeTexGradient'); wl.new(tc.outputs['Generated'], g.inputs[0]); wl.new(g.outputs[0], bg.inputs[0])
def v_noise():
    n = wn.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3; wl.new(n.outputs['Color'], bg.inputs[0])
def v_strength(): bg.inputs[0].default_value = (0.3, 0.5, 0.8, 1); bg.inputs[1].default_value = 3.0
V = [('sky_default', v_sky_default), ('sky_hosek', v_sky_hosek), ('sky_preetham', v_sky_preetham), ('sky_low', v_sky_low),
     ('grad', v_grad), ('noise', v_noise), ('strength', v_strength)]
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
    for tag, _ in V: out('OPS v2wo', tag, res.get(tag))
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
