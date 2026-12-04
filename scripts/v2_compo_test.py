# Lov chyb (4. 12., K1 TODO): F12 EEVEE + compositor (web nemá CPU compositor: WITH_COMPOSITOR_CPU=OFF) vs desktop 5.3.0.
# Průměr RGBA ve 3 oknech; DESK=1 = desktop. Varianty: invert, blur, glare, curves, color balance, alpha over, lens, filter, defocus, device CPU.
import bpy, os, sys, shutil
def out(*a): print(*a); sys.stdout.flush()
DESK = os.environ.get('DESK') == '1'
D = 'C:/Users/lukil/p2win/out/v2compo' if DESK else '/tmp/v2compo'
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
    sc.compositing_node_group = None; sc.render.compositor_device = 'GPU'
def tree():
    t = bpy.data.node_groups.new('C', 'CompositorNodeTree'); sc.compositing_node_group = t
    t.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    r = t.nodes.new('CompositorNodeRLayers'); o = t.nodes.new('NodeGroupOutput'); return t, r, o
def chain(kind, setup=None, sock_in=0, sock_out=0):
    t, r, o = tree(); n = t.nodes.new(kind)
    if setup: setup(n)
    t.links.new(r.outputs['Image'], n.inputs[sock_in]); t.links.new(n.outputs[sock_out], o.inputs['Image']); return n
def v_plain(): pass
def v_invert(): chain('CompositorNodeInvert', sock_in='Color')
def v_blur():
    n = chain('CompositorNodeBlur', sock_in='Image')
    try: n.inputs['Size'].default_value = (12, 12)
    except Exception as e: out('blur size', e)
def v_glare(): chain('CompositorNodeGlare', sock_in='Image')
def v_curves(): chain('CompositorNodeCurveRGB', sock_in='Image')
def v_bc(): n = chain('CompositorNodeBrightContrast', sock_in='Image'); n.inputs['Brightness'].default_value = 0.3; n.inputs['Contrast'].default_value = 0.4
def v_balance(): chain('CompositorNodeColorBalance', sock_in='Image')
def v_lens(): n = chain('CompositorNodeLensdist', sock_in='Image'); n.inputs['Distortion'].default_value = 0.3
def v_filter(): chain('CompositorNodeFilter', sock_in='Image')
def v_hsv(): n = chain('CompositorNodeHueSat', sock_in='Image'); n.inputs['Saturation'].default_value = 0.0
def v_cpu(): chain('CompositorNodeInvert', sock_in='Color'); sc.render.compositor_device = 'CPU'
V = [('plain', v_plain), ('invert', v_invert), ('blur', v_blur), ('glare', v_glare), ('curves', v_curves), ('bc', v_bc), ('balance', v_balance), ('lens', v_lens), ('filter', v_filter), ('hsv', v_hsv), ('cpu', v_cpu)]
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
    for tag, _ in V: out('OPS v2compo', tag, res.get(tag))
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
