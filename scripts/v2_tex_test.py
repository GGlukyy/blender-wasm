# Lov chyb (29. 11.): F12 obrázkové textury (generated UV/Color grid, interpolace, extension, mapping, alpha, Workbench Texture) vs desktop 5.3.0. Průměr RGBA ve 3 oknech, tolerance v v2_nodes2_win.sh.
import bpy, os, sys, shutil
def out(*a): print(*a); sys.stdout.flush()
DESK = os.environ.get('DESK') == '1'
D = 'C:/Users/lukil/p2win/out/v2tx' if DESK else '/tmp/v2tx'
sc = bpy.context.scene
shutil.rmtree(D, ignore_errors=True); os.makedirs(D)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = 160; sc.render.resolution_y = 90; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.eevee.taa_render_samples = 8
sc.eevee.use_shadows = True; sc.eevee.use_raytracing = False
sc.world = sc.world or bpy.data.worlds.new('W'); sc.world.use_nodes = True
sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.05, 0.05, 0.05, 1)
bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1.3); ob = bpy.context.object; bpy.ops.object.shade_smooth()
bpy.ops.object.light_add(type='SUN', rotation=(0.5, 0.2, 0.3)); bpy.context.object.data.energy = 3
bpy.ops.object.camera_add(location=(0, -5, 0), rotation=(1.5708, 0, 0)); sc.camera = bpy.context.object
mat = bpy.data.materials.new('M'); mat.use_nodes = True; ob.data.materials.append(mat)
nt = mat.node_tree; N = nt.nodes; L = nt.links
def fresh():
    for n in list(N):
        if n.type not in ('BSDF_PRINCIPLED', 'OUTPUT_MATERIAL'): N.remove(n)
    P = N['Principled BSDF']; out_ = N['Material Output']
    for l in list(L): L.remove(l)
    L.new(P.outputs[0], out_.inputs[0]); return P, out_
def tex(kind, **kw):
    P, o = fresh(); t = N.new(kind)
    for k, v in kw.items(): setattr(t, k, v)
    L.new(t.outputs[0], P.inputs['Base Color']); return t
IMG = bpy.data.images.new('UVG', 256, 256); IMG.generated_type = 'COLOR_GRID'
IMG2 = bpy.data.images.new('UVG2', 64, 64, alpha=True); IMG2.generated_type = 'UV_GRID'
def img(interp='Linear', ext='REPEAT', scale=1.0, im=IMG, alpha=False):
    P, o = fresh(); t = N.new('ShaderNodeTexImage'); t.image = im; t.interpolation = interp; t.extension = ext
    if scale != 1.0:
        tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale)
        L.new(tc.outputs['UV'], mp.inputs[0]); L.new(mp.outputs[0], t.inputs[0])
    L.new(t.outputs['Color'], P.inputs['Base Color'])
    if alpha: L.new(t.outputs['Alpha'], P.inputs['Alpha'])
    return t
def v_img(): img()
def v_closest(): img('Closest', im=IMG2)
def v_cubic(): img('Cubic', im=IMG2)
def v_clip(): img(ext='CLIP', scale=2.0)
def v_mirror(): img(ext='MIRROR', scale=3.0)
def v_extend(): img(ext='EXTEND', scale=2.0)
def v_alpha(): img(im=IMG2, alpha=True)
def v_wb_tex(): img(); sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.color_type = 'TEXTURE'
V = [('img', v_img), ('closest', v_closest), ('cubic', v_cubic), ('clip', v_clip), ('mirror', v_mirror), ('extend', v_extend), ('alpha', v_alpha), ('wb_tex', v_wb_tex)]
WIN = {'c': (60, 25, 100, 65), 'l': (35, 30, 55, 60), 'r': (105, 30, 125, 60)}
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
    for tag, _ in V: out('OPS v2tx', tag, res.get(tag))
    out('OPS_DONE')
if DESK:
    for tag, fn in V:
        sc.render.engine = 'BLENDER_EEVEE'; fn(); sc.render.filepath = '%s/%s' % (D, tag); bpy.ops.render.render(write_still=True); res[tag] = stat(sc.render.filepath + '.png')
    report()
else:
    st = {'i': 0, 'go': True, 'w': 0}
    def tick():
        i = st['i']
        if i >= len(V): report(); return None
        tag, fn = V[i]; p = '%s/%s.png' % (D, tag)
        if st['go']:
            sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.use_shadows = True; fn(); sc.render.filepath = '%s/%s' % (D, tag); bpy.ops.render.render(write_still=True); st['go'] = False; st['w'] = 0; return 1.0
        if not os.path.exists(p) and st['w'] < 90: st['w'] += 1; return 1.0
        res[tag] = stat(p) if os.path.exists(p) else 'NO_FILE'; st['i'] += 1; st['go'] = True; return 0.5
    bpy.app.timers.register(tick, first_interval=1.0)
