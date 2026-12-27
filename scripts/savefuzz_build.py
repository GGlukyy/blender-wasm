# Random project for scripts/savefuzz_win.sh (desktop builds it, web opens + saves it, desktop compares every property): every ID type, modifier, constraint, node, strip,
# F-curve modifier, texture type, attribute type, custom property type ... with random settings. SF_SEED, SF_OUT (.blend). Objects are hidden: only the data counts, nothing is evaluated.
import bpy, os, random, math, sys, faulthandler; faulthandler.enable()
R = random.Random(int(os.environ['SF_SEED'])); D = bpy.data; O = bpy.ops; C = bpy.context; T = bpy.types; N = {}; DBG = os.environ.get('SF_DBG')
SKIP = {'uv_select_mode', 'mesh_select_mode', 'use_uv_select_sync', 'name', 'bl_socket_idname', 'socket_type', 'default_input', 'type', 'rna_type', 'bl_idname', 'use_nodes', 'library_weak_reference', 'frame_current', 'frame_current_final', 'frame_float', 'is_embedded_data', 'use_fake_user', 'tag', 'active_material_index', 'parent', 'data', 'hide_viewport', 'override_library',
        'filepath', 'filepath_raw', 'directory', 'filename', 'cache_directory', 'use_disk_cache', 'use_external', 'engine', 'source', 'mode', 'active_index', 'is_active_output', 'is_active', 'script', 'use_local_view', 'proxy', 'instance_collection', 'interpolation_type', 'parent_type', 'parent_bone',
        'mesh', 'use_multiview', 'views_format', 'use_simulation', 'use_module', 'sequence_editor_scene', 'use_preview_range', 'frame_start', 'frame_end', 'is_library_indirect', 'users', 'is_missing', 'active_section'}
CH = 'abcXYZ019 _-.žš中é"\\'
def word(n=12): return ''.join(R.choice(CH) for _ in range(R.randint(1, n)))
def val(p, cur):
    if p.type == 'BOOLEAN': return [R.random() < .5 for _ in range(len(cur))] if p.is_array else R.random() < .5
    if p.type == 'ENUM':
        e = [i.identifier for i in p.enum_items_static if i.identifier] # lists that depend on the context crash desktop too
        return None if not e else set(R.sample(e, R.randint(0, len(e)))) if p.is_enum_flag else R.choice(e)
    if p.type == 'STRING': return None if p.subtype in ('FILE_PATH', 'DIR_PATH', 'FILE_NAME', 'BYTE_STRING') else word()
    if p.type == 'INT': f = lambda: R.randint(max(p.hard_min, p.soft_min, -9), max(p.hard_min, min(p.soft_max, 12)))
    else: f = lambda: R.uniform(max(p.soft_min, -5), max(p.hard_min, min(p.soft_max, 5)))
    if not p.is_array: return f()
    try: n = len(cur); return [f() for _ in range(n)] if not n or not hasattr(cur[0], '__len__') else None
    except TypeError: return None
def pick(t):
    # A random existing ID of this RNA type.
    for c in D.bl_rna.properties:
        if c.type == 'COLLECTION' and c.fixed_type == t and c.identifier not in ('window_managers', 'screens', 'workspaces', 'libraries', 'scenes'): L = [x for x in getattr(D, c.identifier) if not x.name.startswith('Render')]; return R.choice(L) if L else None
def rsock(col, p=.7):
    # Sockets of a node: every change may create them again, so they are looked up for each property.
    for i in range(len(col)):
        for k in [q.identifier for q in col[i].bl_rna.properties]:
            if i < len(col) and k in col[i].bl_rna.properties: rnd(col[i], p, 3, only=k)
def rnd(x, p=.6, depth=0, skip=(), only=None):
    if x is None or depth > 3: return
    if 'SocketMenu' in x.bl_rna.identifier: skip = tuple(skip) + ('default_value',) # its list needs a context (crash on desktop)
    for q in x.bl_rna.properties:
        k = q.identifier
        if k in SKIP or k in skip or q.is_deprecated or (only and k != only): continue
        if q.is_readonly and q.type not in ('POINTER', 'COLLECTION'): continue
        if DBG: print('DBG', x.bl_rna.identifier, k, flush=True)
        try: v = getattr(x, k)
        except Exception: continue
        if q.type == 'POINTER':
            if isinstance(v, T.ID) or issubclass(getattr(T, q.fixed_type.identifier, object), T.ID):
                if not q.is_readonly and R.random() < p and k not in ('camera', 'world', 'compositing_node_group', 'node_tree', 'node_group'): # no cycles between node groups
                    try: setattr(x, k, pick(q.fixed_type)); N['ptr'] = N.get('ptr', 0) + 1
                    except Exception: pass
            elif v is not None and not isinstance(v, T.bpy_struct if hasattr(T, 'bpy_struct') else ()) : pass
            elif v is not None and k not in ('id_data', 'original', 'active', 'point_cache', 'effector_weights_x', 'view', 'image_settings') and v != x: rnd(v, p, depth + 1, skip)
        elif q.type == 'COLLECTION': pass
        elif not q.is_readonly and R.random() < p:
            v = val(q, v)
            if v is None: continue
            try: setattr(x, k, v); N['prop'] = N.get('prop', 0) + 1
            except Exception: pass
def tries(f, *a, **k):
    try: return f(*a, **k)
    except Exception as e: N['fail ' + str(e)[:50]] = 1
def types(base, prefix=''): return sorted(n for n in dir(T) if isinstance(getattr(T, n), type) and issubclass(getattr(T, n), base) and getattr(T, n) is not base and n.startswith(prefix))
def enum(s, p): return [i.identifier for i in s.bl_rna.properties[p].enum_items if i.identifier]
def newtypes(c, f='new'): return [i.identifier for i in c.bl_rna.functions[f].parameters['type'].enum_items if i.identifier]
def idprops(x):
    x['int'] = R.randint(-2**31, 2**31 - 1); x['float'] = R.uniform(-1e9, 1e9); x['bool'] = R.random() < .5; x['str'] = word(40); x['ints'] = [R.randint(-99, 99) for _ in range(R.randint(1, 9))]; x['floats'] = [R.random() for _ in range(5)]
    x['bools'] = [True, False, R.random() < .5]; x['bytes'] = bytes(R.randint(0, 255) for _ in range(9)); x['dict'] = {'a': 1, 'b': [1.5, 2.5], 'c': {word(5): word(9), 'z': []}}; x['list'] = [{'k': i} for i in range(3)]; tries(x.__setitem__, 'ob', R.choice(list(D.objects)))
    tries(x.id_properties_ui('float').update, min=-1.5, max=2e9, soft_max=R.random() * 1e9, description=word(30), subtype='DISTANCE', default=.25); tries(x.id_properties_ui('int').update, min=-5, max=100, step=3, default=7)
    tries(x.id_properties_ui('floats').update, subtype='COLOR', min=0, max=1); tries(x.id_properties_ui('str').update, default=word(), description=word())
# IDs that others point to
sc = C.scene; coll = sc.collection
for i in range(3): im = D.images.new('Im%d ' % i + word(5), R.randint(1, 9), R.randint(1, 9), alpha=R.random() < .5, float_buffer=i == 1); im.pixels = [R.random() for _ in im.pixels]; im.pack(); rnd(im, .4, skip=('generated_width', 'generated_height', 'use_generated_float', 'alpha_mode'))
for t in enum(T.Texture, 'type'): x = D.textures.new('T' + t, t); rnd(x); x.use_color_ramp = True; [x.color_ramp.elements.new(R.random()) for _ in range(R.randint(0, 5))]; rnd(x.color_ramp)
for i in range(3): t = D.texts.new('Text%d ' % i); t.write('\n'.join(word(60) for _ in range(R.randint(0, 40))))
for i in range(2): p = D.palettes.new('Pal'); [setattr(p.colors.new(), 'color', [R.random() for _ in range(3)]) for _ in range(R.randint(1, 20))]
CL = [coll]
for i in range(3): c = D.collections.new('Coll ' + word(6)); R.choice(CL).children.link(c); rnd(c); CL.append(c)
for i in range(2): m = D.masks.new('Mask'); [(lambda l: (rnd(l), [(lambda s: (s.points.add(R.randint(1, 6)), rnd(s), [rnd(q) for q in s.points]))(l.splines.new()) for _ in range(2)]))(m.layers.new(name=word(6))) for _ in range(2)]
def ramp(x):
    for q in x.bl_rna.properties:
        if q.type != 'POINTER': continue
        v = getattr(x, q.identifier, None)
        if isinstance(v, T.ColorRamp): [setattr(v.elements.new(R.random()), 'color', [R.random() for _ in range(4)]) for _ in range(R.randint(0, 6))]; rnd(v)
        elif isinstance(v, T.CurveMapping):
            for c in v.curves: [setattr(c.points.new(R.random(), R.random()), 'handle_type', R.choice(('AUTO', 'VECTOR'))) for _ in range(R.randint(0, 5))]
            rnd(v); v.update()
        elif isinstance(v, T.CurveProfile): [v.points.add(R.random(), R.random()) for _ in range(3)]; v.update()
# node trees: every node type, random settings, sockets and links
def tree(tr, names):
    for n in names:
        try: x = tr.nodes.new(n)
        except Exception: continue
        rnd(x, .5); ramp(x); N['node'] = N.get('node', 0) + 1
        rsock(x.inputs); rsock(x.outputs)
        for q in x.bl_rna.properties: # items of zones, switches, bundles, File Output ...
            v = getattr(x, q.identifier, None) if q.type == 'COLLECTION' and q.identifier not in ('inputs', 'outputs', 'internal_links') else None
            if v is not None and hasattr(v, 'new'):
                for _ in range(R.randint(0, 3)):
                    for a in ((), (word(5),), ('FLOAT', word(5)), ('VECTOR', word(5)), ('GEOMETRY', word(5))):
                        try: v.new(*a); break
                        except Exception: pass
                [rnd(i) for i in v]
    L = list(tr.nodes); inn = {n.name: n for n in L}
    for a in L:
        for b in L:
            if hasattr(a, 'pair_with_output') and getattr(a, 'paired_output', 1) is None and b.bl_idname == a.bl_idname.replace('Input', 'Output'): tries(a.pair_with_output, b)
    for _ in range(len(L)):
        a, b = R.randrange(len(L)), R.randrange(len(L))
        if a < b and L[a].outputs and L[b].inputs: tries(tr.links.new, R.choice(L[a].outputs), R.choice(L[b].inputs)) # left to right = no loops
    for _ in range(3):
        f = tr.nodes.new('NodeFrame'); f.label = word(); f.parent = None
        for n in R.sample(L, min(3, len(L))): n.parent = f
    if hasattr(tr, 'interface'):
        ty = ('NodeSocketFloat', 'NodeSocketInt', 'NodeSocketBool', 'NodeSocketVector', 'NodeSocketColor', 'NodeSocketString', 'NodeSocketObject', 'NodeSocketMaterial', 'NodeSocketMenu', 'NodeSocketRotation', 'NodeSocketMatrix', 'NodeSocketImage', 'NodeSocketCollection', 'NodeSocketShader', 'NodeSocketBundle', 'NodeSocketClosure')
        P = [None] + [p for p in (tries(tr.interface.new_panel, word(8), description=word()) for _ in range(3)) if p]
        for t in ty:
            s = tries(tr.interface.new_socket, word(8), in_out=R.choice(('INPUT', 'OUTPUT')), socket_type=t)
            if s: rnd(s, .5, skip=('in_out', 'socket_type')); tries(tr.interface.move_to_parent, s, R.choice(P), 0)
        [rnd(p) for p in P if p]
common = ['NodeReroute', 'NodeGroupInput', 'NodeGroupOutput', 'NodeEvaluateClosure', 'NodeClosureInput', 'NodeClosureOutput', 'NodeCombineBundle', 'NodeSeparateBundle', 'NodeEnableOutput', 'NodeImplicitConversion']
for kind, base, pre in (('ShaderNodeTree', T.ShaderNode, 'ShaderNode'), ('GeometryNodeTree', T.GeometryNode, 'GeometryNode'), ('CompositorNodeTree', T.CompositorNode, 'CompositorNode'), ('TextureNodeTree', T.TextureNode, 'TextureNode'), ('GeometryNodeTree', T.FunctionNode, 'FunctionNode')):
    names = [n for n in types(T.Node, pre) if not n.endswith(('Group', 'CustomGroup', 'Tree')) and 'NodeGroup' not in n]; R.shuffle(names); inner = D.node_groups.new('G' + word(4), kind); tree(inner, common + names[:len(names) // 2]); g = D.node_groups.new('H' + word(4), kind); tree(g, names[len(names) // 2:] + common)
    x = tries(g.nodes.new, pre.replace('Function', 'Geometry') + 'Group')
    if x: x.node_tree = inner; rsock(x.inputs)
GN = [g for g in D.node_groups if g.bl_idname == 'GeometryNodeTree']; sc.compositing_node_group = next(g for g in D.node_groups if g.bl_idname == 'CompositorNodeTree')
for i in range(3): m = D.materials.new('Mat ' + word(4)); rnd(m); tree(m.node_tree, R.sample(types(T.ShaderNode, 'ShaderNode'), 9)); rnd(m.grease_pencil) if m.grease_pencil else None
m = D.materials.new('GPmat'); D.materials.create_gpencil_data(m); rnd(m.grease_pencil); rnd(m)
for i in range(2): w = D.worlds.new('W'); rnd(w); w.node_tree and tree(w.node_tree, ['ShaderNodeTexSky', 'ShaderNodeTexEnvironment'])
for i in range(2):
    l = D.linestyles.new('LS'); rnd(l, .6)
    for kind in ('color', 'alpha', 'thickness', 'geometry'):
        c = getattr(l, kind + '_modifiers')
        for t in newtypes(c): x = tries(c.new, word(6), t); x and (rnd(x), ramp(x))
for i in range(2): b = D.brushes.new('Br' + word(3), mode=R.choice(('SCULPT', 'TEXTURE_PAINT', 'WEIGHT_PAINT'))); rnd(b, .6); ramp(b)
for i in range(2): p = D.particles.new('PS' + word(3)); rnd(p, .6, skip=('count', 'hair_step', 'child_count', 'child_percent', 'rendered_child_count')); p.texture_slots.add().texture = R.choice(list(D.textures)); rnd(p.texture_slots[0])
# object data
def mesh():
    me = D.meshes.new('Me' + word(3)); n = R.randint(3, 9); me.from_pydata([[R.uniform(-2, 2) for _ in range(3)] for _ in range(n * 3)], [], [tuple(range(i * 3, i * 3 + 3)) for i in range(n)])
    for t in enum(T.Attribute, 'data_type'):
        for d in R.sample(('POINT', 'EDGE', 'FACE', 'CORNER'), 2):
            a = tries(me.attributes.new, t.lower() + d[0], t, d)
            if a:
                for x in a.data:
                    for q in x.bl_rna.properties:
                        if q.is_readonly or q.type in ('POINTER', 'COLLECTION') or q.identifier == 'color_srgb': continue
                        try: v = val(q, getattr(x, q.identifier)); setattr(x, q.identifier, v if q.type != 'STRING' else word(20).encode())
                        except Exception: pass
    for i in range(2): [setattr(u, 'vector', (R.random(), R.random())) for u in me.uv_layers.new(name='UV%d' % i).uv]
    for m in R.sample(list(D.materials), 2): me.materials.append(m)
    for p in me.polygons: p.material_index = R.randint(0, 1); p.use_smooth = R.random() < .5
    rnd(me); tries(me.normals_split_custom_set, [(0, 0, 1)] * len(me.loops)); return me
def curve(k):
    c = D.curves.new('Cu' + word(3), k); rnd(c, .5, skip=('resolution_u', 'resolution_v', 'render_resolution_u', 'body', 'body_format'))
    if k == 'FONT':
        c.body = word(40) or 'x'; rnd(c.edit_format); [rnd(f, .5) for f in c.body_format]; [rnd(b) for b in c.text_boxes]; return c
    for t in ('BEZIER', 'NURBS', 'POLY')[: 3 if k == 'CURVE' else 0]:
        s = c.splines.new(t); q = s.bezier_points if t == 'BEZIER' else s.points; q.add(R.randint(1, 6)); [rnd(x, .8) for x in q]; rnd(s, .5, skip=('resolution_u', 'resolution_v'))
    return c
def gp():
    g = D.grease_pencils.new('GP' + word(3)); rnd(g, .5); g.materials.append(D.materials['GPmat'])
    for i in range(3):
        l = g.layers.new(word(6)); rnd(l, .5, skip=('lock', 'lock_frame'))
        for f in R.sample(range(1, 60), 3):
            d = l.frames.new(f).drawing; d.add_strokes([R.randint(1, 5) for _ in range(3)])
            for s in d.strokes:
                s.cyclic = R.random() < .5; s.fill_color = [R.random() for _ in range(4)]; s.softness = R.random()
                for q in s.points: q.position = [R.uniform(-3, 3) for _ in range(3)]; q.radius = R.random(); q.opacity = R.random(); q.vertex_color = [R.random() for _ in range(4)]
        for m in list(g.layers)[:-1]: tries(l.mask_layers.add, m)
        [rnd(m) for m in l.mask_layers]
    for i in range(2): q = g.layer_groups.new(word(5)); rnd(q); tries(g.layers.move_to_layer_group, R.choice(list(g.layers)), q)
    return g
def lat(): l = D.lattices.new('La'); l.points_u = R.randint(1, 4); l.points_w = R.randint(1, 4); rnd(l, skip=('points_u', 'points_v', 'points_w')); [setattr(p, 'co_deform', [R.random() for _ in range(3)]) for p in l.points]; return l
def mball(): m = D.metaballs.new('MB'); rnd(m, skip=('resolution', 'render_resolution', 'threshold')); [rnd(m.elements.new(type=t)) for t in enum(T.MetaElement, 'type')]; return m
def hair(): h = D.hair_curves.new('HC'); h.add_curves([R.randint(2, 6) for _ in range(5)]); [setattr(p, 'position', [R.random() for _ in range(3)]) for p in h.points]; rnd(h); a = h.attributes.new('f', 'FLOAT', 'CURVE'); [setattr(x, 'value', R.random()) for x in a.data]; return h
def cam():
    c = D.cameras.new('Cam'); rnd(c)
    for i in range(2): b = c.background_images.new(); rnd(b); b.image = R.choice(list(D.images))
    return c
def ld(t): l = D.lights.new('L' + t, t); rnd(l); l.node_tree and tree(l.node_tree, ['ShaderNodeLightFalloff', 'ShaderNodeBlackbody']); return l
def arm(): return D.armatures.new('Arm' + word(3))
makers = [mesh] * 4 + [lambda: curve('CURVE'), lambda: curve('SURFACE'), lambda: curve('FONT'), gp, gp, lat, mball, hair, cam, arm, arm, lambda: None, lambda: None, lambda: D.speakers.new('Sp'), lambda: D.volumes.new('Vol'), lambda: D.pointclouds.new('Pc')] + [lambda t=t: ld(t) for t in ('POINT', 'SUN', 'SPOT', 'AREA')] + [lambda t=t: D.lightprobes.new('Pr' + t, t) for t in ('SPHERE', 'PLANE', 'VOLUME')]
OBS = []
for mk in makers:
    d = mk(); o = D.objects.new('O ' + word(5), d); R.choice(CL).objects.link(o); OBS.append(o)
    if d and not isinstance(d, (T.Mesh, T.Curve, T.GreasePencil, T.Lattice, T.MetaBall, T.Curves, T.Camera, T.Light, T.Armature)): rnd(d)
    if d is None and R.random() < .7: o.empty_display_type = 'IMAGE'; o.data = R.choice(list(D.images))
C.view_layer.update()
for o in OBS: # armatures need edit mode
    if o.type != 'ARMATURE' or o.name not in C.view_layer.objects: continue
    C.view_layer.objects.active = o; O.object.mode_set(mode='EDIT'); last = None; a = o.data
    for i in range(R.randint(3, 7)):
        b = a.edit_bones.new('B' + word(6)); b.head = [R.uniform(-2, 2) for _ in range(3)]; b.tail = [R.uniform(-2, 2) for _ in range(3)]; b.parent = last; rnd(b, .5, skip=('head', 'tail', 'use_connect', 'length', 'matrix', 'bbone_segments')); last = b if R.random() < .7 else None
    O.object.mode_set(mode='OBJECT'); rnd(a, .5); cs = [a.collections.new(word(6)) for _ in range(3)]; a.collections.new(word(5), parent=cs[0])
    for c in cs: rnd(c); [c.assign(b) for b in a.bones if R.random() < .5]
    for b in o.pose.bones: rnd(b, .5, skip=('matrix', 'matrix_basis')); idprops(b); b.custom_shape = R.choice([q for q in OBS if q.type != 'ARMATURE']); [rnd(b.constraints.new(t), .5) for t in R.sample(enum(T.Constraint, 'type'), 4)]
for o in OBS:
    if o.name not in C.view_layer.objects or R.random() < .5: continue
    C.view_layer.objects.active = o
    if o.type == 'MESH': tries(O.rigidbody.object_add); o.rigid_body and rnd(o.rigid_body)
    if o.type == 'EMPTY': tries(O.rigidbody.constraint_add, type=R.choice(enum(T.RigidBodyConstraint, 'type'))); o.rigid_body_constraint and rnd(o.rigid_body_constraint, skip=('type',))
    if o.type in ('MESH', 'EMPTY', 'CURVE'): tries(O.object.forcefield_toggle); o.field and rnd(o.field)
C.window.scene = D.scenes.new('Empty') # nothing may be evaluated (random settings crash or take minutes), also when the file is opened
CT = [t for t in enum(T.Constraint, 'type')]; R.shuffle(CT); MT = [t for t in enum(T.Modifier, 'type') if t not in ('SURFACE', 'PARTICLE_INSTANCE')]; R.shuffle(MT)
for i, t in enumerate(CT):
    c = tries(R.choice(OBS).constraints.new, t)
    if not c: continue
    rnd(c, .6)
    if hasattr(c, 'targets') and hasattr(c.targets, 'new'): [rnd(c.targets.new()) for _ in range(2)]
for t in MT:
    for o in R.sample(OBS, len(OBS)):
        try: m = o.modifiers.new(word(6), t)
        except Exception: continue
        if m is None: continue
        N['mod'] = N.get('mod', 0) + 1
        for q in ('object', 'mirror_object', 'offset_object', 'node_group', 'collection', 'texture', 'target'):
            if q in m.bl_rna.properties and R.random() < .8: tries(setattr, m, q, R.choice(GN) if q == 'node_group' else pick(m.bl_rna.properties[q].fixed_type))
        rnd(m, .5, skip=('levels', 'render_levels', 'quality', 'resolution_max')); ramp(m)
        if t == 'NODES' and m.node_group:
            for q in m.bl_rna.properties: # inputs of the group (5.3: m.properties.inputs)
                if q.identifier == 'properties' and q.type == 'POINTER' and m.properties:
                    for k in m.properties.bl_rna.properties:
                        if k.type == 'POINTER' and k.identifier != 'rna_type':
                            for z in getattr(m.properties, k.identifier).bl_rna.properties:
                                if z.type == 'POINTER' and z.identifier != 'rna_type': rnd(getattr(getattr(m.properties, k.identifier), z.identifier), .8)
        break
for o in OBS:
    for i in range(R.randint(0, 3)): v = tries(o.vertex_groups.new, name=word(5)); v and o.type == 'MESH' and [v.add([j], R.random(), 'REPLACE') for j in range(len(o.data.vertices)) if R.random() < .5]
    if o.type in ('MESH', 'CURVE', 'SURFACE', 'LATTICE') and R.random() < .7:
        for i in range(3): k = o.shape_key_add(name=word(5)); rnd(k, .7); [setattr(p, 'co', [R.random() for _ in range(3)]) for p in k.data if hasattr(p, 'co')]
    rnd(o, .5, skip=('location', 'scale', 'dimensions', 'matrix_world', 'matrix_local', 'matrix_basis', 'matrix_parent_inverse', 'active_shape_key_index', 'instance_type')); o.location = [R.uniform(-9, 9) for _ in range(3)]
    if R.random() < .6: idprops(o)
    if R.random() < .5: o.parent = next((q for q in R.sample(OBS, len(OBS)) if q != o and not any(p == o for p in iter(lambda s=[q]: (s.__setitem__(0, s[0].parent) or s[0]) if s[0] else None, None))), None)
# animation: actions, layers, F-curves, modifiers, drivers, NLA
for x in R.sample(OBS, 8) + list(D.materials)[:2] + list(D.node_groups)[:3] + [sc] + list(D.cameras):
    ad = tries(x.animation_data_create)
    if ad is None: continue
    ac = D.actions.new('Ac ' + word(4)); rnd(ac, .5, skip=('id_root',)); tries(setattr, ad, 'action', ac)
    sl = ac.slots.new(x.id_type, word(5)) if hasattr(x, 'id_type') else None
    if sl: tries(setattr, ad, 'action_slot', sl); bag = ac.layers.new('L').strips.new(type='KEYFRAME').channelbag(sl, ensure=True)
    else: continue
    for i in range(3):
        fc = bag.fcurves.new(R.choice(('location', 'scale', '["float"]', 'pass_index', word(9))), index=i); fc.keyframe_points.add(R.randint(1, 8)); [(rnd(k, .8, skip=('co_ui',)), setattr(k, 'co', (j * 3 + R.random(), R.uniform(-5, 5)))) for j, k in enumerate(fc.keyframe_points)]; fc.update(); rnd(fc, .5, skip=('data_path', 'array_index'))
        for t in enum(T.FModifier, 'type'):
            if t != 'NULL' and R.random() < .5: m = tries(fc.modifiers.new, t); m and rnd(m, .7); t == 'ENVELOPE' and m and [rnd(m.control_points.add(f)) for f in (1, 5)]
        g = bag.groups.new(word(5)); fc.group = g; rnd(g)
    tr = ad.nla_tracks.new(); rnd(tr, .5, skip=('is_solo',)); s = tries(tr.strips.new, word(5), R.randint(1, 50), ac); s and rnd(s, .5, skip=('action_slot', 'action', 'frame_start', 'frame_end', 'frame_start_ui', 'frame_end_ui', 'action_frame_start', 'action_frame_end'))
    if isinstance(x, T.Object):
        for i in range(2):
            dr = tries(x.driver_add, 'delta_location', i)
            if not dr: continue
            rnd(dr.driver, .7, skip=('expression',)); dr.driver.expression = 'var + %d' % i
            for t in enum(T.DriverVariable, 'type'): v = dr.driver.variables.new(); v.type = t; v.name = 'v' + word(3).strip(' ."\\-'); [(rnd(q, .7, skip=('id_type',)), tries(setattr, q, 'id', R.choice(OBS))) for q in v.targets if t != 'CONTEXT_PROP']
# scene, view layers, freestyle, markers, keying sets, sequencer
for s in (sc, D.scenes.new('Sc ' + word(5))):
    for i in range(2):
        v = s.view_layers.new(word(6)); rnd(v, .5); [rnd(v.aovs.add()) for _ in range(2)]; [setattr(v.lightgroups.add(), 'name', word(6)) for _ in range(2)]; fs = v.freestyle_settings; rnd(fs)
        for _ in range(2): l = fs.linesets.new(word(5)); rnd(l, .6); l.linestyle = R.choice(list(D.linestyles))
        for a in v.layer_collection.children: rnd(a, .5)
    for i in range(4): m = s.timeline_markers.new(word(8), frame=R.randint(-9, 200)); m.camera = R.choice([None] + [o for o in OBS if o.type == 'CAMERA'])
    rnd(s, .5, skip=('active_clip', 'use_gravity')); rnd(s.render, .5, skip=('resolution_x', 'resolution_y', 'resolution_percentage', 'threads', 'threads_mode', 'use_freestyle', 'fps', 'preview_pixel_size')); rnd(s.eevee, .5); rnd(s.unit_settings); rnd(s.tool_settings, .5, skip=('uv_select_mode', 'mesh_select_mode', 'use_uv_select_sync')); idprops(s)
    for p in (s.tool_settings.curve_paint_settings, s.tool_settings.unified_paint_settings if hasattr(s.tool_settings, 'unified_paint_settings') else None): p and (rnd(p), ramp(p))
    k = s.keying_sets.new(idname='KS' + str(R.randint(0, 9)), name=word(5)); [rnd(k.paths.add(R.choice(OBS), 'location', index=i), .4, skip=('data_path', 'id', 'id_type')) for i in range(3)]
    se = s.sequence_editor_create(); st = []; rnd(se, .5)
    for t in newtypes(se.strips, 'new_effect'):
        two = [q for q in st if q.type == 'COLOR'][:2]; kw = {}
        n = {'CROSS': 2, 'ADD': 2, 'SUBTRACT': 2, 'ALPHA_OVER': 2, 'ALPHA_UNDER': 2, 'GAMMA_CROSS': 2, 'MULTIPLY': 2, 'WIPE': 2, 'COLORMIX': 2, 'COMPOSITOR': 2, 'GLOW': 1, 'TRANSFORM': 1, 'SPEED': 1, 'GAUSSIAN_BLUR': 1}.get(t, 0)
        if len(st) < 2: [st.append(se.strips.new_effect('c%d' % i, 'COLOR', i + 1, 1, length=50)) for i in range(2)]; two = st[:2]
        if n: kw['input1'] = two[0]
        if n == 2: kw['input2'] = two[1]
        q = tries(se.strips.new_effect, word(5), t, len(st) + 1, R.randint(1, 20), **({'length': 20} if not n else {}), **kw)
        if q: st.append(q)
    q = tries(se.strips.new_scene, 'scn', D.scenes[0] if s != D.scenes[0] else D.scenes[-1], len(st) + 1, 5); q and st.append(q); q = tries(se.strips.new_mask, 'msk', D.masks[0], len(st) + 1, 5); q and st.append(q)
    for q in st:
        rnd(q, .5, skip=('channel', 'frame_final_start', 'frame_final_end', 'frame_final_duration', 'frame_start', 'left_handle', 'right_handle', 'content_start', 'content_end', 'duration', 'left_handle_offset', 'right_handle_offset', 'frame_offset_start', 'frame_offset_end', 'speed_factor', 'scene', 'strip_modifiers'))
        for t in R.sample(enum(T.StripModifier, 'type'), 3): m = tries(q.modifiers.new, word(5), t); m and (rnd(m), ramp(m))
sc.render.resolution_x = R.randint(4, 300); sc.render.engine = R.choice(('BLENDER_EEVEE', 'BLENDER_WORKBENCH', 'CYCLES')); tries(lambda: rnd(sc.cycles, .5)); sc.frame_current = R.randint(1, 9)
for x in R.sample([i for c in (D.objects, D.materials, D.node_groups, D.collections, D.worlds, D.actions, D.brushes) for i in c], 14):
    x.use_fake_user = True; tries(x.asset_mark); a = x.asset_data
    if a: rnd(a, skip=('catalog_id',)); [a.tags.new(word(5)) for _ in range(3)]; idprops(a) if hasattr(a, 'id_properties_ui') else None
    tries(idprops, x)
for q in D.bl_rna.properties:
    if q.type == 'COLLECTION' and q.identifier not in ('scenes', 'screens', 'workspaces', 'window_managers', 'libraries', 'shape_keys', 'all_ids'):
        for x in getattr(D, q.identifier): tries(setattr, x, 'use_fake_user', True)
for v in sc.view_layers: v.use = False if v != sc.view_layers[0] else True
bpy.ops.wm.save_as_mainfile(filepath=os.environ['SF_OUT'], compress=R.random() < .5, relative_remap=False)
print('SF_BUILT', os.environ['SF_SEED'], 'objects', len(D.objects), 'nodes', N.get('node'), 'modifiers', N.get('mod'), 'properties set', N.get('prop'), 'pointers', N.get('ptr'), 'bytes', os.path.getsize(os.environ['SF_OUT']))
if os.environ.get('SF_LOG'): print('\n'.join(k for k in N if k.startswith('fail')))
