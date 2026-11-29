# Lov chyb (29. 11.): F12 CYCLES (CPU, jen PC build) se shader uzly (procedurální textury, bump, normal map, mix/glass/toon/translucent,
# color ramp, math, vector math, mapping, separate/combine, light path, fresnel, layer weight, AO, wireframe, attribute)
# vs desktop 5.3.0 — překlad shaderů do WGSL. Průměr RGBA ve 3 oknech, tolerance v v2_nodes2_win.sh.
import bpy, os, sys, shutil
def out(*a): print(*a); sys.stdout.flush()
DESK = os.environ.get('DESK') == '1'
D = 'C:/Users/lukil/p2win/out/v2ndc' if DESK else '/tmp/v2ndc'
sc = bpy.context.scene
shutil.rmtree(D, ignore_errors=True); os.makedirs(D)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 16; sc.cycles.use_denoising = False; sc.cycles.seed = 0; sc.cycles.use_adaptive_sampling = False; sc.render.resolution_x = 160; sc.render.resolution_y = 90; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; 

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
def v_noise(): t = tex('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 4
def v_voronoi(): t = tex('ShaderNodeTexVoronoi'); t.inputs['Scale'].default_value = 5
def v_wave(): tex('ShaderNodeTexWave')
def v_magic(): tex('ShaderNodeTexMagic')
def v_brick(): tex('ShaderNodeTexBrick')
def v_checker(): t = tex('ShaderNodeTexChecker'); t.inputs['Scale'].default_value = 8
def v_gradient(): tex('ShaderNodeTexGradient', gradient_type='SPHERICAL')
def v_gabor(): tex('ShaderNodeTexGabor')
def v_ramp():
    P, o = fresh(); n = N.new('ShaderNodeTexNoise'); r = N.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].color = (1, 0, 0, 1); r.color_ramp.elements[1].color = (0, 0, 1, 1); r.color_ramp.interpolation = 'CONSTANT'
    L.new(n.outputs['Fac'], r.inputs[0]); L.new(r.outputs[0], P.inputs['Base Color'])
def v_bump():
    P, o = fresh(); n = N.new('ShaderNodeTexNoise'); b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 1
    n.inputs['Scale'].default_value = 10; L.new(n.outputs['Fac'], b.inputs['Height']); L.new(b.outputs[0], P.inputs['Normal'])
def v_normalmap():
    P, o = fresh(); c = N.new('ShaderNodeTexChecker'); m = N.new('ShaderNodeNormalMap'); m.inputs['Strength'].default_value = 0.8
    L.new(c.outputs['Color'], m.inputs['Color']); L.new(m.outputs[0], P.inputs['Normal'])
def v_mixshader():
    P, o = fresh(); g = N.new('ShaderNodeBsdfGlossy'); d = N.new('ShaderNodeBsdfDiffuse'); m = N.new('ShaderNodeMixShader'); f = N.new('ShaderNodeFresnel')
    d.inputs[0].default_value = (0.1, 0.6, 0.2, 1)
    L.new(f.outputs[0], m.inputs[0]); L.new(d.outputs[0], m.inputs[1]); L.new(g.outputs[0], m.inputs[2]); L.new(m.outputs[0], o.inputs[0])
def v_glass():
    P, o = fresh(); g = N.new('ShaderNodeBsdfGlass'); L.new(g.outputs[0], o.inputs[0])
def v_toon():
    P, o = fresh(); t = N.new('ShaderNodeBsdfToon'); t.inputs[0].default_value = (0.9, 0.5, 0.1, 1); L.new(t.outputs[0], o.inputs[0])
def v_translucent():
    P, o = fresh(); t = N.new('ShaderNodeBsdfTranslucent'); L.new(t.outputs[0], o.inputs[0])
def v_math():
    P, o = fresh(); tc = N.new('ShaderNodeTexCoord'); sx = N.new('ShaderNodeSeparateXYZ'); m = N.new('ShaderNodeMath'); m.operation = 'SINE'
    m2 = N.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; m2.inputs[1].default_value = 6; cc = N.new('ShaderNodeCombineColor')
    L.new(tc.outputs['Object'], sx.inputs[0]); L.new(sx.outputs[0], m2.inputs[0]); L.new(m2.outputs[0], m.inputs[0])
    L.new(m.outputs[0], cc.inputs[0]); L.new(sx.outputs[2], cc.inputs[1]); L.new(cc.outputs[0], P.inputs['Base Color'])
def v_vecmath():
    P, o = fresh(); tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0.3, 0.5, 0.7)
    vm = N.new('ShaderNodeVectorMath'); vm.operation = 'ABSOLUTE'
    L.new(tc.outputs['Generated'], mp.inputs[0]); L.new(mp.outputs[0], vm.inputs[0]); L.new(vm.outputs[0], P.inputs['Base Color'])
def v_layerweight():
    P, o = fresh(); lw = N.new('ShaderNodeLayerWeight'); L.new(lw.outputs['Facing'], P.inputs['Base Color'])
def v_lightpath():
    P, o = fresh(); lp = N.new('ShaderNodeLightPath'); e = N.new('ShaderNodeEmission'); L.new(lp.outputs['Is Camera Ray'], e.inputs['Strength']); L.new(e.outputs[0], o.inputs[0])
def v_ao():
    P, o = fresh(); a = N.new('ShaderNodeAmbientOcclusion'); L.new(a.outputs['AO'], P.inputs['Base Color'])
def v_wireframe():
    P, o = fresh(); w = N.new('ShaderNodeWireframe'); w.use_pixel_size = True; w.inputs[0].default_value = 2; L.new(w.outputs[0], P.inputs['Base Color'])
def v_hsv():
    P, o = fresh(); c = N.new('ShaderNodeTexChecker'); h = N.new('ShaderNodeHueSaturation'); h.inputs['Hue'].default_value = 0.3
    L.new(c.outputs['Color'], h.inputs['Color']); L.new(h.outputs[0], P.inputs['Base Color'])
V = [('base', lambda: fresh()), ('noise', v_noise), ('voronoi', v_voronoi), ('wave', v_wave), ('magic', v_magic), ('brick', v_brick),
     ('checker', v_checker), ('gradient', v_gradient), ('gabor', v_gabor), ('ramp', v_ramp), ('bump', v_bump), ('normalmap', v_normalmap),
     ('mixshader', v_mixshader), ('glass', v_glass), ('toon', v_toon), ('translucent', v_translucent), ('math', v_math),
     ('vecmath', v_vecmath), ('layerweight', v_layerweight), ('lightpath', v_lightpath), ('ao', v_ao), ('wireframe', v_wireframe), ('hsv', v_hsv)]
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
    for tag, _ in V: out('OPS v2ndc', tag, res.get(tag))
    out('OPS_DONE')
if DESK:
    for tag, fn in V:
        fn(); sc.render.filepath = '%s/%s' % (D, tag); bpy.ops.render.render(write_still=True); res[tag] = stat(sc.render.filepath + '.png')
    report()
else:
    st = {'i': 0, 'go': True, 'w': 0}
    def tick():
        i = st['i']
        if i >= len(V): report(); return None
        tag, fn = V[i]; p = '%s/%s.png' % (D, tag)
        if st['go']:
            fn(); sc.render.filepath = '%s/%s' % (D, tag); bpy.ops.render.render(write_still=True); st['go'] = False; st['w'] = 0; return 1.0
        if not os.path.exists(p) and st['w'] < 90: st['w'] += 1; return 1.0
        res[tag] = stat(p) if os.path.exists(p) else 'NO_FILE'; st['i'] += 1; st['go'] = True; return 0.5
    bpy.app.timers.register(tick, first_interval=1.0)
