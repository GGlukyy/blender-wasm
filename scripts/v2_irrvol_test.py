# Lov chyb (6. 12.): F12 EEVEE Irradiance Volume bake (red emissive wall bounces onto floor + cube) vs desktop 5.3.0. DESK=1 = desktop.
import bpy, os, sys, shutil, mathutils
def out(*a): print(*a); sys.stdout.flush()
DESK = os.environ.get('DESK') == '1'
D = 'C:/Users/lukil/p2win/out/v2irr' if DESK else '/tmp/v2irr'
shutil.rmtree(D, ignore_errors=True); os.makedirs(D)
sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = 160; sc.render.resolution_y = 120; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.eevee.taa_render_samples = 8
sc.world = sc.world or bpy.data.worlds.new('W'); sc.world.use_nodes = True; sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.05
bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0))
bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 0, 1))
bpy.ops.mesh.primitive_plane_add(size=6, location=(-2.5, 0, 2), rotation=(0, 1.5708, 0))
m = bpy.data.materials.new('E'); m.use_nodes = True; b = m.node_tree.nodes.get('Principled BSDF')
b.inputs['Emission Color'].default_value = (1, 0, 0, 1); b.inputs['Emission Strength'].default_value = 30.0; b.inputs['Base Color'].default_value = (0, 0, 0, 1)
bpy.context.object.data.materials.append(m)
bpy.ops.object.lightprobe_add(type='VOLUME', location=(0, 0, 1.5)); vol = bpy.context.object; vol.scale = (3, 3, 3)
cam = bpy.data.objects.new('C', bpy.data.cameras.new('C')); sc.collection.objects.link(cam); sc.camera = cam
cam.location = mathutils.Vector((0, 0, 1)) + mathutils.Euler((1.1, 0, 0.5)).to_matrix() @ mathutils.Vector((0, 0, 14)); cam.rotation_euler = (1.1, 0, 0.5)
def bake():
    bpy.ops.object.select_all(action='DESELECT'); vol.select_set(True); bpy.context.view_layer.objects.active = vol
    out('OPS v2irr bake_op', bpy.ops.object.lightprobe_cache_bake(subset='ALL'))
V = [('nobake', lambda: None), ('bake', bake)]
WIN = {'cube': (70, 50, 90, 70), 'floor': (40, 15, 80, 30), 'wall': (5, 80, 25, 100)}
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
    for tag, _ in V: out('OPS v2irr', tag, res.get(tag))
    out('OPS_DONE')
if DESK:
    for tag, fn in V:
        fn(); sc.render.filepath = '%s/%s' % (D, tag); bpy.ops.render.render(write_still=True); res[tag] = stat(sc.render.filepath + '.png')
    report()
    if os.environ.get('SAVE'): bpy.ops.wm.save_as_mainfile(filepath=os.environ['SAVE'], compress=True); out('OPS v2irr saved')
else:
    st = {'i': 0, 'go': True, 'w': 0}
    def tick():
        i = st['i']
        if i >= len(V): report(); return None
        tag, fn = V[i]; p = '%s/%s.png' % (D, tag)
        if st['go']:
            fn(); sc.render.filepath = '%s/%s' % (D, tag); bpy.ops.render.render(write_still=True); st['go'] = False; st['w'] = 0; return 1.0
        if not os.path.exists(p) and st['w'] < 60: st['w'] += 1; return 1.0
        res[tag] = stat(p) if os.path.exists(p) else None; st['i'] += 1; st['go'] = True; return 0.5
    bpy.app.timers.register(tick, first_interval=3.0)
