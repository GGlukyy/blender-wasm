# Random shader graphs, web = desktop 5.3.1 (scripts/shfuzz_win.sh): every page = one F12 of 10 x 6 spheres, each with its own random material, saved as float EXR.
# Even pages: 2-6 random nodes into Emission (exact numbers), odd pages: random closures (mixed, layered) with lights. Line: OPS sh <page>.<tile> <nodes + settings>.
import bpy, random, math, os, time
SH = '@SH@'; SEED, PAGES = (int(x) for x in (SH if SH[0] != '@' else '1 4').split()[:2]); ONLYP = [int(x) for x in SH.split()[2:] if x[0] != 'd'] if SH[0] != '@' else []; DBG = [x[1:] for x in SH.split()[2:] if x[0] == 'd'] if SH[0] != '@' else [] # d1.41 = material 41 of page 1 taken apart: one sphere per node output / closure
OUT = os.environ.get('RT_DIR') or '/tmp'; D = bpy.data; NX, NY = 10, 6
def out(*a): print('OPS', *a, flush=True)
N = 'ShaderNode'
TEX = [N + x for x in ('TexNoise', 'TexVoronoi', 'TexWave', 'TexMagic', 'TexGradient', 'TexChecker', 'TexBrick', 'TexWhiteNoise', 'TexGabor', 'TexImage', 'TexEnvironment')]
CONV = [N + x for x in ('Math', 'Math', 'VectorMath', 'VectorMath', 'MapRange', 'Clamp', 'ValToRGB', 'Mix', 'Mix', 'CombineColor', 'SeparateColor', 'CombineXYZ', 'SeparateXYZ', 'Blackbody', 'Wavelength', 'RGBCurve', 'VectorCurve', 'FloatCurve', 'HueSaturation', 'BrightContrast', 'Gamma', 'Invert', 'VectorRotate', 'Mapping',
    'VectorTransform', 'RGBToBW', 'RadialTiling', 'Normal', 'Squeeze', 'MixRGB')]
GEO = [N + x for x in ('TexCoord', 'NewGeometry', 'Fresnel', 'LayerWeight', 'ObjectInfo', 'Attribute', 'VertexColor', 'UVMap', 'Tangent', 'CameraData', 'LightPath', 'Bump', 'NormalMap', 'VectorDisplacement', 'Displacement', 'Wireframe', 'RGB', 'Value')]
BS = [N + x for x in ('BsdfDiffuse', 'BsdfAnisotropic', 'BsdfGlossy', 'BsdfGlass', 'BsdfRefraction', 'BsdfTranslucent', 'BsdfTransparent', 'BsdfSheen', 'BsdfToon', 'BsdfPrincipled', 'BsdfPrincipled', 'BsdfPrincipled', 'BsdfMetallic', 'SubsurfaceScattering', 'EeveeSpecular', 'Emission', 'Background', 'Holdout', 'BsdfHair', 'BsdfRayPortal')]
NO = {'name', 'label', 'location', 'width', 'height', 'color', 'select', 'mute', 'hide', 'show_options', 'show_preview', 'show_texture', 'use_custom_color', 'warning_propagation', 'interface', 'active_item', 'projection_blend', 'node_tree', 'is_active_output', 'uv_map', 'layer_name', 'attribute_name', 'attribute_type', 'from_instancer', 'location_absolute', 'bl_width_default', 'color_tag', 'width_hidden', 'height_hidden'}
def props(R, x):
    t = []
    for p in x.bl_rna.properties:
        k = p.identifier
        if p.is_readonly or k in NO or k.startswith('bl_') or p.type not in ('ENUM', 'BOOLEAN', 'INT', 'FLOAT') or R.random() < .4: continue
        try:
            if p.type == 'ENUM': v = R.choice([i.identifier for i in p.enum_items_static] or [None])
            elif p.type == 'BOOLEAN': v = R.random() < .5
            elif p.type == 'INT': v = R.randint(max(p.soft_min, -2), min(p.soft_max, 6))
            elif p.is_array: continue
            else: v = round(R.uniform(max(p.soft_min, -2), min(p.soft_max, 2)), 2)
            if v is None: continue
            setattr(x, k, v); t.append('%s=%s' % (k, v))
        except Exception: pass
    return t
def inputs(R, x, src, link, p=.6):
    t = []
    for i, s in enumerate(x.inputs):
        if not s.enabled or s.type == 'SHADER' or s.is_unavailable: continue
        if src and R.random() < p and s.type in ('VALUE', 'RGBA', 'VECTOR', 'INT', 'BOOLEAN', 'ROTATION'):
            a, o = R.choice(src)
            if x.type == 'TEX_WHITE_NOISE': continue # hash of the exact float bits: the last bit of a varying input decides
            link(o, s); t.append('%s<-%s.%s' % (s.name, a, o.name)); continue
        if not hasattr(s, 'default_value') or s.hide_value: continue
        if R.random() < .5:
            q = s.bl_rna.properties['default_value']
            try:
                if s.type in ('VALUE', 'INT'):
                    v = R.uniform(max(q.soft_min, -2), min(q.soft_max, 3)); v = int(v) if s.type == 'INT' else round(v, 2)
                    if s.name in ('Detail',): v = min(v, 4)
                elif s.type == 'RGBA': v = [round(R.random(), 2) for _ in range(3)] + [1]
                elif s.type == 'VECTOR': v = [round(R.uniform(-1.5, 1.5), 2) for _ in range(len(s.default_value))]
                elif s.type == 'MENU':
                    v = '?'
                    try: s.default_value = v
                    except TypeError as e: import re; v = R.choice(re.findall(r"'([^']+)'", str(e).split('not found in')[-1]))
                else: continue
                s.default_value = v; v = s.default_value; v = round(v, 2) if s.type == 'VALUE' else [round(q, 2) for q in v] if s.type in ('RGBA', 'VECTOR') else v; t.append('%s=%s' % (s.name, v)) # clamped by the node
            except Exception: pass
    return t
def extra(R, x):
    if hasattr(x, 'color_ramp'):
        c = x.color_ramp; c.interpolation = R.choice(('LINEAR', 'EASE', 'CONSTANT', 'B_SPLINE', 'CARDINAL')); c.color_mode = R.choice(('RGB', 'HSV', 'HSL'))
        for _ in range(R.randint(0, 3)): c.elements.new(R.random()).color = (R.random(), R.random(), R.random(), 1)
    if hasattr(x, 'mapping') and hasattr(x.mapping, 'curves'):
        for c in x.mapping.curves: c.points.new(R.uniform(.2, .8), R.uniform(0, 1))
        x.mapping.update()
    if x.type in ('TEX_IMAGE', 'TEX_ENVIRONMENT'): x.image = D.images[R.choice(('grid', 'gray', 'float'))]
def graph(R, m, closures):
    t = m.node_tree; t.nodes.clear(); L = lambda a, b: t.links.new(a, b); T = []; src = []
    pool = [x for x in GEO + TEX * 2 + CONV * 2 if hasattr(bpy.types, x)]
    c = t.nodes.new(N + 'TexCoord'); src += [('co', c.outputs[k]) for k in ('Object', 'UV', 'Normal', 'Generated')]
    for k in range(R.randint(1, 3) if closures else R.randint(2, 6)):
        x = t.nodes.new(R.choice(pool)); a = props(R, x); extra(R, x); a += inputs(R, x, src, L); n = 'n%d' % k; T.append('%s:%s(%s)' % (n, x.bl_idname[10:], ' '.join(a)))
        src += [(n, o) for o in x.outputs if o.enabled and not o.is_unavailable and o.type in ('VALUE', 'RGBA', 'VECTOR', 'INT', 'BOOLEAN')] * 2
    o = t.nodes.new(N + 'OutputMaterial')
    if not closures: e = t.nodes.new(N + 'Emission'); a, s = src[-1] if R.random() < .5 else R.choice(src[-6:]); L(s, e.inputs[0]); L(e.outputs[0], o.inputs[0]); T.append('out %s.%s' % (a, s.name)); return ' '.join(T)
    def shader(d):
        k = R.random()
        if d and k < .3: x = t.nodes.new(N + 'MixShader'); a = inputs(R, x, src, L, .4); L(shader(d - 1), x.inputs[1]); L(shader(d - 1), x.inputs[2]); T.append('Mix(%s)' % ' '.join(a)); return x.outputs[0]
        if d and k < .5: x = t.nodes.new(N + 'AddShader'); L(shader(d - 1), x.inputs[0]); L(shader(d - 1), x.inputs[1]); T.append('Add'); return x.outputs[0]
        x = t.nodes.new(R.choice([b for b in BS if hasattr(bpy.types, b)])); a = props(R, x) + inputs(R, x, src, L, .2); T.append('%s(%s)' % (x.bl_idname[10:], ' '.join(a))); return x.outputs[0]
    L(shader(2), o.inputs[0]); m.surface_render_method = R.choice(('DITHERED', 'DITHERED', 'BLENDED')); m.use_raytrace_refraction = R.random() < .5; m.thickness_mode = R.choice(('SPHERE', 'SLAB'))
    return m.surface_render_method + ' ' + ' '.join(T)
def apart(R, m, closures, st, j):
    R.setstate(st); T = graph(R, m, closures); t = m.node_tree; o = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'); A = [(n, x) for n in t.nodes if n != o for x in n.outputs if x.enabled and not x.is_unavailable and (x.type != 'SHADER' or n.type != 'EMISSION' or closures)]
    if j == 0: return T
    if j > len(A): return 'none'
    n, x = A[j - 1]; ids = [q.name for q in t.nodes]
    if x.type != 'SHADER': e = t.nodes.new(N + 'Emission'); t.links.new(x, e.inputs[0]); x2 = e.outputs[0]
    else: x2 = x
    t.links.new(x2, o.inputs[0]); return 'dbg %s.%s (node %d)' % (n.bl_idname[10:], x.name, ids.index(n.name) - 1)
def page(k, dbg=None):
    R = random.Random(SEED * 1000 + k); sc = bpy.context.scene
    for o in list(D.objects): D.objects.remove(o)
    for c in (D.materials, D.meshes, D.lights): [c.remove(x) for x in list(c)]
    if 'grid' not in D.images:
        for n, g in (('grid', 'COLOR_GRID'), ('gray', 'UV_GRID'), ('float', 'COLOR_GRID')): D.images.new(n, 64, 48, float_buffer=n == 'float').generated_type = g
    closures = k % 2 == 1; bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=.47); s = bpy.context.object; bpy.ops.object.shade_smooth(); me = s.data; me.materials.append(None)
    c = me.color_attributes.new('C', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', [v for i in range(len(c.data)) for v in ((i % 7) / 6, (i % 5) / 4, (i % 3) / 2, 1)])
    if dbg is not None:
        for i in range(dbg + 1): st = R.getstate(); m = D.materials.new('x'); graph(R, m, closures); R.random() # = o.color below
    for i in range(NX * NY):
        m = D.materials.new('t%02d' % i); m.use_nodes = True; T = graph(R, m, closures) if dbg is None else apart(R, m, closures, st, i); out('sh', '%d.%02d' % (k, i), T); o = s if i == 0 else D.objects.new('o%d' % i, me)
        if i: sc.collection.objects.link(o)
        o.location = (i % NX - NX / 2 + .5, 0, NY / 2 - .5 - i // NX); o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = m; o.rotation_euler = (.3, .2, .1 * (i if dbg is None else dbg)); o.color = (R.random(), .5, .2, 1); o.pass_index = i
    c = D.objects.new('Cam', D.cameras.new('Cam')); sc.collection.objects.link(c); sc.camera = c; c.location = (0, -10, 0); c.rotation_euler = (math.pi / 2, 0, 0); c.data.type = 'ORTHO'; c.data.ortho_scale = NX
    for loc, e, ty in (((-3, -6, 4), 400, 'POINT'), ((4, -5, 1), 300, 'AREA'), ((0, -5, 5), 1.5, 'SUN')): l = D.lights.new('L', ty); l.energy = e; o = D.objects.new('L', l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (1.1, 0, .3)
    r = sc.render; r.engine = 'BLENDER_EEVEE'; r.resolution_x, r.resolution_y, r.resolution_percentage = NX * 64, NY * 64, 100; r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_depth = '32'; r.image_settings.color_mode = 'RGBA'; r.film_transparent = closures; r.filter_size = 0
    e = sc.eevee; e.taa_render_samples = 16 if closures else 1; e.use_raytracing = closures and k % 4 == 3; e.use_shadows = closures; sc.world.use_nodes = True; b = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'); b.inputs[0].default_value = (.2, .3, .5, 1)
    r.filepath = os.path.join(OUT, 'sh%d_%02d.exr' % (SEED, k)); t0 = time.time(); bpy.ops.render.render(write_still=True); out('page %d %.0fs' % (k, time.time() - t0))
Q = DBG or ONLYP or list(range(PAGES)); bpy.context.preferences.view.show_splash = False
try: import gpu; out('backend', gpu.platform.backend_type_get(), gpu.platform.renderer_get())
except Exception as e: out('backend ?', e)
def tick():
    if Q:
        try: q = Q.pop(0); page(q) if isinstance(q, int) else page(*(int(x) for x in q.split('.')))
        except Exception as e: import traceback; out('EXC', traceback.format_exc().replace('\n', ' | ')[-600:])
        return .5
    out('OPS_DONE'); print('OPS_DONE', flush=True)
    if os.environ.get('RT_DIR'): bpy.ops.wm.quit_blender()
bpy.app.timers.register(tick, first_interval=3.0)
