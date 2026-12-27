# Random modeling, numbers after every step (web = desktop, scripts/geofuzz_win.sh): case %3 = 0: any mesh.* operator in Edit Mode with random settings, 1: random modifier stack,
# 2: random chain of Geometry Nodes with random inputs / fields. Line: OPS geo <case>.<step> <what> | <verts edges faces corners, sums>. Same seed = same steps on both sides.
import bpy, bmesh, random, time, math
from mathutils import Vector
GF = '@GF@'
SEED, N, NST = (int(x) for x in (GF if GF[0] != '@' else '1 60 8').split()[:3]); JIT = 2e-7 if GF.endswith('jitter') else 0; # jitter: the same steps with rounding noise in the start mesh: what changes a lot is unstable, not a port bug
O = bpy.ops; ONLY = '@ONLY@'.split() if '@ONLY@'[0:2] != '@O' else []
def out(*a): print('OPS', *a, flush=True)
def S(): return bpy.context.scene
NOPROP = {'rna_type', 'name', 'type', 'use_pin_to_last', 'show_expanded', 'show_viewport', 'show_render', 'show_in_editmode', 'show_on_cage', 'is_active', 'bl_idname', 'execution_time', 'persistent_uid', 'ui_expand_state', 'show_group_selector', 'show_manage_panel', 'open_output_attributes_panel', 'open_manage_panel', 'open_bake_panel', 'open_named_attributes_panel', 'open_warnings_panel', 'is_override_data', 'use_apply_on_spline'}
def val(R, p):
    k = p.identifier
    if p.type == 'BOOLEAN': return [R.random() < .5 for _ in range(p.array_length)] if p.is_array else R.random() < .5
    if p.type == 'ENUM':
        e = [i.identifier for i in p.enum_items]
        if not e: return None
        return set(R.sample(e, R.randint(1, len(e)))) if p.is_enum_flag else R.choice(e)
    if p.type == 'INT': f = lambda: R.randint(max(p.hard_min, p.soft_min, -2), max(p.hard_min, min(p.soft_max, 3 if 'level' in k or 'cut' in k or 'depth' in k else 5)))
    else: f = lambda: round(R.uniform(.1, .5) if 'voxel' in k else R.uniform(max(p.soft_min, -1.5), max(p.hard_min, min(p.soft_max, 1.5))), 3)
    return [f() for _ in range(p.array_length)] if p.is_array else f()
def fmt(v): return '%.3f' % v if isinstance(v, float) else str(sorted(v)) if isinstance(v, set) else str([round(x, 3) if isinstance(x, float) else x for x in v]) if isinstance(v, (list, tuple)) else str(v)
def setp(R, o, props, p=.35):
    t = []
    for q in props:
        if R.random() < p:
            try: v = val(R, q); setattr(o, q.identifier, v); t.append(q.identifier + '=' + fmt(v))
            except Exception: pass
    return ' '.join(t)
def nums(x): return ' '.join('%.5g' % (round(v, 6) + 0.) for v in x)
def meas(ob):
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); g = e.evaluated_geometry() if hasattr(e, 'evaluated_geometry') else None; t = ''
    me = e.to_mesh()
    if me and len(me.vertices): t = msum(me)
    e.to_mesh_clear()
    if g:
        for n, c in (('cu', g.curves), ('pt', g.pointcloud)):
            if c and len(c.points): a = c.attributes['position'].data; t += ' %s %d %s' % (n, len(a), nums(math.fsum(abs(x.vector[i]) for x in a) for i in range(3)))
        i = g.instances_pointcloud()
        if i and 'instance_transform' in i.attributes: a = i.attributes['instance_transform'].data; t += ' inst %d %s' % (len(a), nums([math.fsum(abs(y) for x in a for r in x.value for y in r)]))
    return t or 'empty'
def msum(me):
    import array
    nv, ne, nf, nl = len(me.vertices), len(me.edges), len(me.polygons), len(me.loops); a = array.array('f', bytes(12 * nv)); me.vertices.foreach_get('co', a); t = [math.fsum(map(abs, a[i::3])) for i in range(3)] + [math.fsum(x * x for x in a)]
    if nf:
        b = array.array('f', bytes(4 * nf)); me.polygons.foreach_get('area', b); t.append(math.fsum(b)); m = array.array('i', bytes(4 * nf)); me.polygons.foreach_get('material_index', m); t.append(sum(m))
        s = array.array('b', bytes(nf)); me.polygons.foreach_get('use_smooth', s); t.append(sum(s))
        if me.uv_layers.active: u = array.array('f', bytes(8 * nl)); me.uv_layers.active.uv.foreach_get('vector', u); t.append(math.fsum(map(abs, u)))
    return '%d %d %d %d ' % (nv, ne, nf, nl) + nums(t)
def base(R):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for d in (bpy.data.meshes, bpy.data.node_groups, bpy.data.materials, bpy.data.curves, bpy.data.textures, bpy.data.lattices, bpy.data.armatures):
        for x in list(d): d.remove(x)
    k = R.choice(('cube', 'grid', 'uv_sphere', 'ico_sphere', 'cylinder', 'cone', 'torus', 'monkey', 'plane')); P = O.mesh
    {'cube': lambda: P.primitive_cube_add(), 'grid': lambda: P.primitive_grid_add(x_subdivisions=5, y_subdivisions=4), 'uv_sphere': lambda: P.primitive_uv_sphere_add(segments=10, ring_count=6), 'ico_sphere': lambda: P.primitive_ico_sphere_add(subdivisions=2), 'cylinder': lambda: P.primitive_cylinder_add(vertices=9),
     'cone': lambda: P.primitive_cone_add(vertices=7), 'torus': lambda: P.primitive_torus_add(major_segments=10, minor_segments=5), 'monkey': lambda: P.primitive_monkey_add(), 'plane': lambda: P.primitive_plane_add()}[k]()
    o = bpy.context.object; me = o.data
    for v in me.vertices: v.co += Vector((math.sin(v.index * 1.7), math.cos(v.index * 2.3), math.sin(v.index * .9))) * .05 + Vector((math.sin(v.index * 5.1), math.cos(v.index * 3.7), math.sin(v.index * 7.9))) * JIT
    return o, k
def aux(o, R):
    c = bpy.context.collection; me = bpy.data.meshes.new('h'); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=.8); bm.to_mesh(me); bm.free(); h = bpy.data.objects.new('h', me); h.location = (.5, .3, .4); c.objects.link(h)
    cu = bpy.data.curves.new('c', 'CURVE'); cu.dimensions = '3D'; s = cu.splines.new('BEZIER'); s.bezier_points.add(2)
    for i, b in enumerate(s.bezier_points): b.co = (i * 1.5 - 1.5, math.sin(i * 2), i * .3); b.handle_left_type = b.handle_right_type = 'AUTO'
    cu = bpy.data.objects.new('c', cu); c.objects.link(cu); la = bpy.data.lattices.new('l'); la.points_u = 3; l = bpy.data.objects.new('l', la); l.scale = (3, 3, 3); c.objects.link(l)
    for i, p in enumerate(la.points): p.co_deform = p.co_deform + Vector((.1 * math.sin(i), .1 * math.cos(i), .05 * i % .2))
    g = o.vertex_groups.new(name='G')
    for v in o.data.vertices: g.add([v.index], (math.sin(v.index) + 1) / 2, 'REPLACE')
    t = bpy.data.textures.new('T', 'CLOUDS'); bpy.context.view_layer.update(); return {'OBJECT': h, 'CURVE': cu, 'LATTICE': l, 'TEX': t}
# --- edit mode operators
SKIPOP = ('primitive_', 'knife', 'polybuild', 'separate', 'customdata', 'uv_texture', 'vertex_color', 'sculpt_vertex', 'reorder', 'attribute_set', 'attribute', 'paint_mask', 'face_set', 'screw_dummy', 'validate', 'select_random_dummy', 'eyedropper', 'dupli_extrude', 'loop_select', 'edgering_select', 'shortest_path_pick', 'loopcut', 'blend_from_shape', 'shape_propagate', 'rip', 'mark_freestyle', 'set_normals_from_faces_dummy', 'drop_named', 'point_normals', 'geometry_', 'unsubdivide_dummy')
def edit(R, o):
    ops = [x for x in sorted(dir(O.mesh)) if not x.startswith(SKIPOP)]; O.object.mode_set(mode='EDIT'); O.mesh.select_mode(type=R.choice(('VERT', 'EDGE', 'FACE'))); O.mesh.select_all(action='DESELECT'); bm = bmesh.from_edit_mesh(o.data)
    for s in (bm.verts, bm.edges, bm.faces): s.ensure_lookup_table()
    m = S().tool_settings.mesh_select_mode; L = bm.verts if m[0] else bm.edges if m[1] else bm.faces
    for e in L:
        if R.random() < .4: e.select = True
    bm.select_flush_mode(); bmesh.update_edit_mesh(o.data)
    for _ in range(NST):
        n = R.choice(ops); op = getattr(O.mesh, n); a = {}
        for p in op.get_rna_type().properties:
            if p.identifier == 'rna_type' or p.is_readonly or p.type not in ('BOOLEAN', 'ENUM', 'INT', 'FLOAT') or p.is_hidden and p.identifier not in ('type',) or R.random() < .5: continue
            v = val(R, p)
            if v is not None: a[p.identifier] = v
        t = n + ' ' + ' '.join('%s=%s' % (k, fmt(v)) for k, v in a.items())
        try: r = op(**a); t += ' ' + ''.join(sorted(r))
        except Exception as e: t += ' ERR ' + str(e).strip().replace('\n', ' ')[:90]
        o.update_from_editmode(); s = o.data.total_vert_sel, o.data.total_edge_sel, o.data.total_face_sel
        c = o.data.copy(); yield t, 'sel %d %d %d ' % s + (msum(c) if len(c.vertices) else 'empty'); bpy.data.meshes.remove(c)
        if len(o.data.vertices) > 8000 or not len(o.data.vertices): break
    O.object.mode_set(mode='OBJECT'); yield 'object mode', meas(o)
# --- modifiers
SKIPMOD = {'FLUID', 'PARTICLE_SYSTEM', 'PARTICLE_INSTANCE', 'CLOTH', 'SOFT_BODY', 'DYNAMIC_PAINT', 'OCEAN', 'EXPLODE', 'COLLISION', 'MESH_SEQUENCE_CACHE', 'SURFACE', 'NODES', 'MULTIRES', 'SURFACE_DEFORM', 'MESH_DEFORM', 'LAPLACIANDEFORM', 'CORRECTIVE_SMOOTH_DUMMY', 'MESH_CACHE', 'ARMATURE', 'HOOK', 'VOLUME_TO_MESH', 'MESH_TO_VOLUME', 'VOLUME_DISPLACE'}
def mods(R, o):
    X = aux(o, R); T = [i.identifier for i in bpy.types.Modifier.bl_rna.properties['type'].enum_items if i.identifier not in SKIPMOD and not i.identifier.startswith(('GREASE', 'LINEART'))]; r = ''
    for _ in range(max(2, NST // 2)):
        k = R.choice(T)
        if k == 'SKIN' and r and r[0].isdigit() and int(r.split()[0]) > 400: k = 'WELD' # skin is slow
        try: m = o.modifiers.new('m', k)
        except Exception as e: yield k + ' ERR ' + str(e)[:60], ''; continue
        if not m: continue
        t = setp(R, m, [p for p in m.bl_rna.properties if p.identifier not in NOPROP and not p.is_readonly and p.type in ('BOOLEAN', 'ENUM', 'INT', 'FLOAT')])
        for p in m.bl_rna.properties:
            if p.type == 'POINTER' and not p.is_readonly and p.fixed_type.identifier in ('Object', 'Texture') and (R.random() < .6 or k in ('CURVE', 'LATTICE', 'BOOLEAN', 'SHRINKWRAP')):
                v = X['CURVE'] if k == 'CURVE' or p.identifier == 'curve' else X['LATTICE'] if k == 'LATTICE' else X['TEX'] if p.fixed_type.identifier == 'Texture' else X['OBJECT']
                try: setattr(m, p.identifier, v); t += ' %s=%s' % (p.identifier, v.name)
                except Exception: pass
            if p.identifier.startswith('vertex_group') and p.type == 'STRING' and R.random() < .3:
                try: setattr(m, p.identifier, 'G'); t += ' ' + p.identifier
                except Exception: pass
        if k == 'SUBSURF': m.levels = min(m.levels, 2)
        bpy.context.view_layer.update(); r = meas(o); yield k + ' ' + t, r
        if r[0].isdigit() and int(r.split()[0]) > 6000: break
# --- geometry nodes
GEO = {'GEOMETRY'}; BADN = ('Bake', 'Import', 'Simulation', 'Repeat', 'Foreach', 'ForEach', 'Viewer', 'Tool', 'StringTo', 'Warning', 'Volume', 'SDF', 'Grid', 'Group', 'Object', 'Collection', 'Image', 'SelfObject', 'ActiveCamera', 'Closure', 'Menu')
def nodes(R, o):
    X = aux(o, R); G = bpy.data.node_groups.new('G', 'GeometryNodeTree'); G.interface.new_socket('g', in_out='INPUT', socket_type='NodeSocketGeometry'); G.interface.new_socket('g', in_out='OUTPUT', socket_type='NodeSocketGeometry'); I = G.nodes.new('NodeGroupInput'); Z = G.nodes.new('NodeGroupOutput'); G.links.new(I.outputs[0], Z.inputs[0])
    o.modifiers.new('n', 'NODES').node_group = G; geo, field = catalog(); last = I.outputs[0]
    def fill(n, depth):
        t = ''
        for i in n.inputs:
            if not i.enabled or i.is_linked or i.type in GEO or i.is_unavailable: continue
            r = R.random()
            if depth and r < .3 and i.type in ('VALUE', 'INT', 'VECTOR', 'BOOLEAN', 'RGBA', 'ROTATION') and i.display_shape in ('DIAMOND', 'DIAMOND_DOT', 'LINE', 'CIRCLE'):
                f = G.nodes.new(R.choice(field)); t += ' {' + f.bl_idname + ' ' + setp(R, f, own(f)) + fill(f, depth - 1); q = [x for x in f.outputs if x.enabled and x.type not in GEO and x.type in ('VALUE', 'INT', 'VECTOR', 'BOOLEAN', 'RGBA', 'ROTATION')]
                if q: x = R.choice(q); G.links.new(x, i); t += ' .' + x.name + '>' + i.name + '}'
            elif r < .75 and i.type in ('VALUE', 'INT', 'VECTOR', 'BOOLEAN', 'ROTATION') and hasattr(i, 'default_value'):
                p = i.bl_rna.properties['default_value']
                try:
                    v = val(R, p)
                    if i.type == 'INT': v = min(v, 4)
                    if i.name in ('Voxel Size', 'Distance Min'): v = .3
                    if i.name in ('Density', 'Density Max'): v = 3 * R.random()
                    if i.name == 'Length' and 'Resample' in n.bl_idname or i.name == 'Length': v = .2 + R.random()
                    i.default_value = v; t += ' %s=%s' % (i.name, fmt(v))
                except Exception: pass
        return t
    for _ in range(max(2, NST // 2)):
        n = G.nodes.new(R.choice(geo)); t = n.bl_idname + ' ' + setp(R, n, own(n)); a = [i for i in n.inputs if i.enabled and i.type in GEO]; b = [x for x in n.outputs if x.enabled and x.type in GEO]
        if not b: G.nodes.remove(n); continue
        if a: G.links.new(last, a[0])
        for i in a[1:]:
            q = G.nodes.new('GeometryNodeObjectInfo'); q.inputs['Object'].default_value = X['OBJECT']; G.links.new(q.outputs['Geometry'], i)
        t += fill(n, 2); x = R.choice(b)
        if not a: j = G.nodes.new('GeometryNodeJoinGeometry'); G.links.new(last, j.inputs[0]); G.links.new(x, j.inputs[0]); x = j.outputs[0]
        G.links.new(x, Z.inputs[0]); last = x; bpy.context.view_layer.update(); r = meas(o); yield t, r
        if r[0].isdigit() and int(r.split()[0]) > 6000: break
def own(n): return [p for p in n.bl_rna.properties if p.identifier not in bpy.types.Node.bl_rna.properties and not p.is_readonly and p.type in ('BOOLEAN', 'ENUM', 'INT', 'FLOAT') and not p.identifier.startswith(('bl_', 'active_', 'is_', 'warning')) and p.identifier != 'pin_gizmo']
CAT = []
def catalog():
    if CAT: return CAT
    T = bpy.data.node_groups.new('cat', 'GeometryNodeTree'); geo, field = [], []
    for k in sorted(x for x in dir(bpy.types) if x.startswith(('GeometryNode', 'FunctionNode', 'ShaderNode'))):
        if any(b in k for b in BADN): continue
        try: n = T.nodes.new(k)
        except Exception: continue
        i, x = {s.type for s in n.inputs if s.enabled}, {s.type for s in n.outputs if s.enabled}
        if x & GEO: geo.append(k)
        elif x and not i & (GEO | {'OBJECT', 'COLLECTION', 'IMAGE', 'MATERIAL', 'STRING', 'MATRIX', 'SHADER'}) and not x & {'SHADER', 'STRING', 'MATRIX', 'MATERIAL', 'OBJECT', 'IMAGE'}: field.append(k)
        T.nodes.remove(n)
    bpy.data.node_groups.remove(T); CAT[:] = geo, field; out('note catalog', len(geo), 'geometry nodes', len(field), 'field nodes'); return CAT
def case(k):
    R = random.Random(SEED * 10007 + k)
    if bpy.context.mode != 'OBJECT': O.object.mode_set(mode='OBJECT')
    o, b = base(R); out('geo c%04d.0 %s | %s' % (k, b, meas(o)))
    for i, (t, r) in enumerate((edit, mods, nodes)[k % 3](R, o)): out('geo c%04d.%d %s | %s' % (k, i + 1, t, r))
K = [k for k in range(N) if not ONLY or 'c%04d' % k in ONLY]
def tick():
    t0 = time.time()
    while K and time.time() - t0 < .5:
        k = K.pop(0); t = time.time()
        try: case(k)
        except Exception as e: import traceback; out('geo c%04d.x EXC %s | %s' % (k, repr(e)[:150].replace('\n', ' '), traceback.format_exc().strip().split('\n')[-2].strip()[:120]))
        if time.time() - t > 3: out('note slow c%04d %.1f s' % (k, time.time() - t))
    if K: return .02
    out('geofuzz END'); print('OPS_DONE', flush=True)
if bpy.app.background:
    while tick(): pass
else: bpy.context.preferences.view.show_splash = False; bpy.app.timers.register(tick, first_interval=1)
