# Lov chyb (29. 11.): F12 Grease Pencil (opička, stroke, line art, efekty) EEVEE + Workbench vs desktop 5.3.0. Průměr RGB(A) ve 3 oknech; DESK=1 = desktop.
# Porovnání s tolerancí dělá v2_eevee2_win.sh (GPU/šum se liší v setinách).
import bpy, os, sys, shutil
def out(*a): print(*a); sys.stdout.flush()
DESK = os.environ.get('DESK') == '1'
D = 'C:/Users/lukil/p2win/out/v2gp' if DESK else '/tmp/v2gp'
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
ob.hide_render = True; floor.hide_render = True
def reset():
    for o in [o for o in bpy.data.objects if o.type == 'GREASEPENCIL']: bpy.data.objects.remove(o, do_unlink=True)
    sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.use_shadows = True
def gp(kind, loc=(0, 0, 0)):
    bpy.ops.object.grease_pencil_add(type=kind, location=loc, rotation=(1.5708, 0, 0)); o = bpy.context.object; o.scale = (1.5, 1.5, 1.5); return o
def v_monkey(): gp('MONKEY')
def v_stroke(): gp('STROKE')
def v_monkey_wb(): gp('MONKEY'); sc.render.engine = 'BLENDER_WORKBENCH'
def v_blur(): o = gp('MONKEY'); f = o.shader_effects.new('B', 'FX_BLUR'); f.size = (8, 8)
def v_shadowfx(): o = gp('MONKEY'); f = o.shader_effects.new('S', 'FX_SHADOW'); f.offset = (10, -10)
def v_tint(): o = gp('MONKEY'); m = o.modifiers.new('T', 'GREASE_PENCIL_TINT'); m.color = (0, 1, 0); m.factor = 0.8
def v_thick(): o = gp('STROKE'); m = o.modifiers.new('T', 'GREASE_PENCIL_THICKNESS'); m.thickness_factor = 4.0
V = [('monkey', v_monkey), ('stroke', v_stroke), ('monkey_wb', v_monkey_wb), ('blur', v_blur), ('shadowfx', v_shadowfx), ('tint', v_tint), ('thick', v_thick)]
WIN = {'obj': (55, 25, 105, 65), 'left': (30, 20, 60, 70), 'right': (100, 20, 130, 70)}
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
    for tag, _ in V: out('OPS v2gp', tag, res.get(tag))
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
