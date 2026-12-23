# Operator effect parity (Stage 5.3 "existence != function"): every operator that polls in ~25 situations (edit mesh, UV editor, pose,
# Graph Editor…) runs with its defaults and with each option changed, on desktop Blender and on the web, from the same .blend. What it did to
# the file (every RNA property) must be the same. Steps (OPFX env / globals): build → tasks → run → detail. Driver: opfx_win.sh.
import bpy, os, sys, json, time, hashlib, math
E = globals().get('OPFX_ENV') or os.environ
DIR = E.get('OPFX_DIR', '/tmp/opfx'); D = bpy.data
def say(*a): print(*a); sys.stdout.flush()

KINDS = {  # name: (area ui_type, active object, mode)
 'object': ('VIEW_3D', 'Cube', 'OBJECT'), 'mesh_v': ('VIEW_3D', 'Edit', 'EDIT'), 'mesh_e': ('VIEW_3D', 'Edit', 'EDIT'), 'mesh_f': ('VIEW_3D', 'Edit', 'EDIT'),
 'uv': ('UV', 'Edit', 'EDIT'), 'curve': ('VIEW_3D', 'Bez', 'EDIT'), 'nurbs': ('VIEW_3D', 'Nurb', 'EDIT'), 'surf': ('VIEW_3D', 'Surf', 'EDIT'), 'mball': ('VIEW_3D', 'Ball', 'EDIT'),
 'arm': ('VIEW_3D', 'Rig', 'EDIT'), 'pose': ('VIEW_3D', 'Rig', 'POSE'), 'lattice': ('VIEW_3D', 'Lat', 'EDIT'), 'font': ('VIEW_3D', 'Txt', 'EDIT'),
 'hair': ('VIEW_3D', 'Hair', 'EDIT'), 'gp_edit': ('VIEW_3D', 'GP', 'EDIT'), 'gp_draw': ('VIEW_3D', 'GP', 'PAINT_GREASE_PENCIL'), 'points': ('VIEW_3D', 'Pts', 'EDIT'),
 'sculpt': ('VIEW_3D', 'Edit', 'SCULPT'), 'wpaint': ('VIEW_3D', 'Edit', 'WEIGHT_PAINT'), 'vpaint': ('VIEW_3D', 'Edit', 'VERTEX_PAINT'), 'tpaint': ('VIEW_3D', 'Edit', 'TEXTURE_PAINT'),
 'n_shader': ('ShaderNodeTree', 'Cube', 'OBJECT'), 'n_geo': ('GeometryNodeTree', 'Cube', 'OBJECT'), 'n_comp': ('CompositorNodeTree', 'Cube', 'OBJECT'),
 'graph': ('FCURVES', 'Cube', 'OBJECT'), 'drivers': ('DRIVERS', 'Cube', 'OBJECT'), 'dope': ('DOPESHEET', 'Cube', 'OBJECT'), 'action': ('DOPESHEET', 'Cube', 'OBJECT'), 'nla': ('NLA_EDITOR', 'Rig', 'OBJECT'),
 'seq': ('SEQUENCE_EDITOR', 'Cube', 'OBJECT'), 'image': ('IMAGE_EDITOR', 'Cube', 'OBJECT'), 'text': ('TEXT_EDITOR', 'Cube', 'OBJECT'), 'props': ('PROPERTIES', 'Cube', 'OBJECT'), 'outliner': ('OUTLINER', 'Cube', 'OBJECT')}
SKIP_MOD = {'wm', 'render', 'file', 'preferences', 'extensions', 'console', 'script', 'screen', 'sound', 'info', 'export_scene', 'import_scene', 'import_mesh', 'export_mesh', 'import_curve', 'import_anim', 'export_anim',
            'ed', 'workspace', 'ui', 'buttons', 'clip', 'fluid', 'cycles', 'spreadsheet', 'text_editor', 'project', 'asset', 'gizmogroup', 'bl_pkg', 'mcp'}
SKIP = {'uv.select_edge_ring', 'object.quick_liquid', 'object.quick_smoke', 'object.bake', 'object.bake_image', 'image.open', 'image.save', 'image.save_as', 'image.save_all_modified', 'image.save_sequence', 'image.external_edit',
        'image.project_edit', 'image.reload', 'text.open', 'text.save', 'text.save_as', 'text.reload', 'text.run_script', 'text.start_find', 'object.quadriflow_remesh', 'object.lightprobe_cache_bake', 'node.add_file', 'paint.image_from_view', 'paint.project_image',
        'uv.export_layout', 'view3d.toggle_xray', 'outliner.id_paste', 'object.assign_property_defaults', 'sequencer.export_subtitles', 'object.simulation_nodes_cache_bake', 'text.update_shader', 'poselib.create_pose_asset'}

# ---------------------------------------------------------------- state as text (pass 1 = md5, detail = the text)
NO = {'rna_type', 'session_uid', 'is_evaluated', 'original', 'users', 'tag', 'is_updated', 'is_updated_data', 'preview', 'bindcode', 'is_dirty', 'has_data', 'is_loaded', 'pixels', 'icon_id', 'depsgraph', 'is_runtime_data',
      'loop_triangles', 'loop_triangle_polygons', 'execution_time', 'persistent_uid', 'is_outdated', 'runtime_data', 'warnings', 'collection_objects', 'collection_children', 'normal', 'vertex_normals', 'corner_normals', 'polygon_normals', 'normals', 'split_normals',
      'cycles', 'cycles_visibility', 'cycles_curves', 'ffmpeg', 'threads', 'threads_mode', 'brush', 'unified_paint_settings', 'particle_edit', 'image_paint', 'matrix_channel', 'cursor', 'point_cache', 'point_caches', 'display_name_active', 'is_editmode', 'edges_extra', 'windows', 'active_operator', 'select_mouse', 'sculpt_curves_cage'}
COLS = [c for c in ('objects', 'meshes', 'curves', 'metaballs', 'armatures', 'lattices', 'hair_curves', 'pointclouds', 'grease_pencils', 'materials', 'node_groups', 'actions', 'collections', 'images', 'texts', 'textures', 'worlds', 'cameras', 'lights', 'particles', 'scenes', 'shape_keys', 'linestyles', 'annotations') if hasattr(D, c)]
def sc(v):
    if isinstance(v, float): return '0' if abs(v) < 1e-5 else '%.3g' % v if PASS1 else '%.7g' % v
    if isinstance(v, (set, frozenset)): return str(sorted(v))
    if isinstance(v, (str, int, bool, bytes)) or v is None: return repr(v)
    try: return '(' + ','.join(sc(x) for x in v) + ')'
    except TypeError: return repr(v)
PASS1 = True; PROPS = {}
def props(x):
    k = x.bl_rna.identifier; r = PROPS.get(k)
    if r is None: r = PROPS[k] = [(p.identifier, p.type) for p in x.bl_rna.properties if p.identifier not in NO]
    return r
def state():
    L = []; seen = set(); ID = bpy.types.ID
    def walk(x, path, depth):
        key = (x.as_pointer(), x.bl_rna.identifier)
        if key in seen or depth > 6: return
        seen.add(key)
        for n, t in props(x):
            try: v = getattr(x, n)
            except Exception: continue
            if t == 'POINTER':
                if v is None: continue
                if isinstance(v, ID) and not getattr(v, 'is_embedded_data', False): L.append(path + '.' + n + ' = ' + v.name_full)
                else: walk(v, path + '.' + n, depth + 1)
            elif t == 'COLLECTION':
                try: it = v[:]
                except Exception: continue
                if it: L.append(path + '.' + n + '# ' + str(len(it)))
                for i, y in enumerate(it):
                    if y is None: continue
                    if isinstance(y, ID): L.append(path + '.%s[%d] ' % (n, i) + y.name_full)
                    else: walk(y, path + '.%s[%d]' % (n, i), depth + 1)
            else:
                try: L.append(path + '.' + n + ' = ' + sc(v))
                except Exception as e: L.append(path + '.' + n + ' = EXC') # getter of an add-on
    for c in COLS:
        for x in sorted(getattr(D, c), key=lambda i: i.name_full):
            if x.library is None: walk(x, c + '[' + x.name + ']', 0)
    return L

# ---------------------------------------------------------------- situations
def win(): return bpy.context.window or bpy.context.window_manager.windows[0]
def over(kind):
    ui, ob, mode = KINDS[kind]; w = win(); s = w.scene
    a = max((a for a in w.screen.areas if a.ui_type == ui), key=lambda a: a.width * a.height + a.x * 1e-6)
    return dict(window=w, screen=w.screen, area=a, region=next(r for r in a.regions if r.type == 'WINDOW'))
def load(kind):
    bpy.ops.wm.open_mainfile(filepath=DIR + '/' + kind + '.blend', load_ui=True, use_scripts=False)
    ui, ob, mode = KINDS[kind]; o = bpy.context.view_layer.objects.active if bpy.context.window else win().view_layer.objects.active
    if mode != 'OBJECT' and o.mode != mode:
        with bpy.context.temp_override(**over(kind)): bpy.ops.object.mode_set(mode=mode)
def flush(kind):
    try:
        with bpy.context.temp_override(**over(kind)):
            o = bpy.context.view_layer.objects.active
            if o and o.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
    except Exception as e: return 'FLUSH ' + str(e)[:80]
def op(name): m, n = name.split('.'); return getattr(getattr(bpy.ops, m), n)
def run(t):
    kind, name, args = t
    load(kind); import random; random.seed(1)
    try:
        import contextlib, io # some add-ons print thousands of lines
        with bpy.context.temp_override(**over(kind)), contextlib.redirect_stdout(io.StringIO()): r = str(sorted(op(name)(**{k: tuple(v) if isinstance(v, list) else set(v['set']) if isinstance(v, dict) else v for k, v in args.items()})))
    except Exception as e: r = 'EXC ' + str(e).strip().replace('\n', ' | ').replace('\t', ' ')[:200]
    f = flush(kind) or ''
    return r + f, state()

# ---------------------------------------------------------------- files
def build():
    os.makedirs(DIR, exist_ok=True); O = bpy.ops
    for kind, (ui, active, mode) in KINDS.items():
        O.wm.read_homefile(use_factory_startup=True); w = win(); sc_ = w.scene
        for a in w.screen.areas:
            if a.type == 'VIEW_3D': big = a
        for o in list(D.objects): D.objects.remove(o)
        for m in list(D.meshes) + list(D.materials): (D.meshes if isinstance(m, bpy.types.Mesh) else D.materials).remove(m)
        col = sc_.collection; vl = w.view_layer; made = {}
        def link(n, data, loc=(0, 0, 0), sel=True):
            o = D.objects.new(n, data); col.objects.link(o); o.location = loc; o.select_set(sel); made[n] = o; return o
        def grid(n, nx, ny, bump=.1):
            me = D.meshes.new(n); vs = [(x * .5 - 1, y * .5 - 1, bump * math.sin(x * 1.3 + y)) for y in range(ny) for x in range(nx)]
            me.from_pydata(vs, [], [(y * nx + x, y * nx + x + 1, (y + 1) * nx + x + 1, (y + 1) * nx + x) for y in range(ny - 1) for x in range(nx - 1)])
            uv = me.uv_layers.new(name='UVMap')
            for l in me.loops: p = me.vertices[l.vertex_index].co; uv.data[l.index].uv = (p.x * .3 + .5, p.y * .4 + .5)
            return me
        needs = {active} | ({'Cube', 'Other', 'Emp'} if mode == 'OBJECT' else set()) | ({'GP', 'Bez', 'Txt', 'Lat', 'Ball', 'Rig', 'Hair', 'Pts', 'Lamp', 'Cam'} if kind == 'object' else set())
        if 'Edit' in needs:
            me = grid('Edit', 5, 5); o = link('Edit', me); me.materials.append(D.materials.new('A')); me.materials.append(D.materials.new('B'))
            for p in me.polygons: p.material_index = p.index % 2
            vg = o.vertex_groups.new(name='G1'); vg.add(list(range(12)), .5, 'REPLACE'); o.vertex_groups.new(name='G2').add([1, 2, 3, 20], 1, 'REPLACE')
            me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); me.color_attributes['Col'].data[3].color = (1, 0, 0, 1); me.attributes.new('w', 'FLOAT', 'POINT')
            o.shape_key_add(name='Basis'); o.shape_key_add(name='K1').data[6].co.z += 1; o.active_shape_key_index = 0
            sel = {6, 7, 8, 11, 12, 13}
            for v in me.vertices: v.select = v.index in sel
            for e in me.edges: e.select = all(v in sel for v in e.vertices)
            for p in me.polygons: p.select = all(v in sel for v in p.vertices)
            me.edges[5].use_seam = True; me.edges[9].use_edge_sharp = True; me.polygons.active = 5
            sc_.tool_settings.mesh_select_mode = (kind in ('mesh_v', 'uv'), kind == 'mesh_e', kind == 'mesh_f')
            im = D.images.new('Paint', 16, 16); mt = D.materials['A']; mt.use_nodes = True; n = mt.node_tree.nodes.new('ShaderNodeTexImage'); n.image = im; mt.node_tree.nodes.active = n
        if 'Cube' in needs:
            O.mesh.primitive_cube_add(); c = w.view_layer.objects.active; c.name = 'Cube'; made['Cube'] = c; mt = D.materials.new('Mat'); mt.use_nodes = True; c.data.materials.append(mt); nt = mt.node_tree
            a = nt.nodes.new('ShaderNodeTexNoise'); a.location = (-300, 0); b = nt.nodes.new('ShaderNodeMath'); b.location = (-150, -200); nt.links.new(a.outputs[0], b.inputs[0]); nt.links.new(b.outputs[0], nt.nodes['Principled BSDF'].inputs['Roughness'])
            for x in nt.nodes: x.select = x in (a, b)
            nt.nodes.active = b
            c.modifiers.new('Sub', 'SUBSURF').levels = 1; c.modifiers.new('Mir', 'MIRROR').use_axis = (False, True, False); c.vertex_groups.new(name='VG').add([0, 1, 2], .7, 'REPLACE'); c.shape_key_add(name='Basis'); c.shape_key_add(name='K').data[0].co.x -= .5
            for f, v in ((1, 0), (10, 2), (20, 1)): c.location.x = v; c.rotation_euler.z = v * .2; c.keyframe_insert('location', frame=f); c.keyframe_insert('rotation_euler', index=2, frame=f)
            c.driver_add('scale', 0).driver.expression = 'frame*0.1+1'; c.constraints.new('LIMIT_LOCATION'); c.constraints.new('COPY_SCALE')
            if kind == 'n_geo':
                g = D.node_groups.new('Geo', 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
                i, s, o = (g.nodes.new(x) for x in ('NodeGroupInput', 'GeometryNodeSetPosition', 'NodeGroupOutput')); s.location.x = 200; o.location.x = 400; g.links.new(i.outputs[0], s.inputs[0]); g.links.new(s.outputs[0], o.inputs[0]); v = g.nodes.new('ShaderNodeCombineXYZ'); g.links.new(v.outputs[0], s.inputs['Offset'])
                for x in g.nodes: x.select = x in (s, v)
                g.nodes.active = s; c.modifiers.new('Geo', 'NODES').node_group = g; c.modifiers.active = c.modifiers['Geo']
        if 'Other' in needs: link('Other', grid('Other', 3, 3), (.5, .5, .2)).modifiers.new('Arr', 'SOLIDIFY')
        if 'Emp' in needs: e = link('Emp', None, (2, 0, 0), False); made['Other'].parent = e
        if needs & {'Bez', 'Nurb', 'Surf'}:
            for n in needs & {'Bez', 'Nurb'}:
                cu = D.curves.new(n, 'CURVE'); cu.dimensions = '3D'; o = link(n, cu, (0, 3, 0)); s = cu.splines.new('BEZIER' if n == 'Bez' else 'NURBS')
                if n == 'Bez':
                    s.bezier_points.add(3)
                    for i, p in enumerate(s.bezier_points): p.co = (i, i % 2, 0); p.handle_left = (i - .3, i % 2 - .1, 0); p.handle_right = (i + .3, i % 2 + .1, .1); p.select_control_point = p.select_left_handle = p.select_right_handle = i in (1, 2)
                    s2 = cu.splines.new('BEZIER'); s2.bezier_points.add(1); s2.bezier_points[1].co = (0, -2, 0); s2.use_cyclic_u = True
                else:
                    s.points.add(5)
                    for i, p in enumerate(s.points): p.co = (i, (i % 3) * .5, 0, 1); p.select = i in (1, 2, 3)
                    s.order_u = 3
            if 'Surf' in needs: O.surface.primitive_nurbs_surface_surface_add(); made['Surf'] = w.view_layer.objects.active; made['Surf'].name = 'Surf'
            if 'Surf' in needs:
                for i, p in enumerate(made['Surf'].data.splines[0].points): p.select = i < 4
        if 'Ball' in needs: mb = D.metaballs.new('Ball'); link('Ball', mb, (0, -3, 0)); mb.elements.new().co = (0, 0, 0); mb.elements.new(type='CUBE').co = (1, 0, 0); mb.elements[1].select = False
        if 'Lat' in needs:
            la = D.lattices.new('Lat'); la.points_u = 3; link('Lat', la, (4, 0, 0), kind != 'object'); la.points[0].select = la.points[3].select = True
        if 'Txt' in needs: t = D.curves.new('Txt', 'FONT'); t.body = 'Hello World'; link('Txt', t, (0, 5, 0), kind != 'object')
        if 'Hair' in needs:
            h = D.hair_curves.new('Hair'); h.add_curves([4, 3, 5]); link('Hair', h, (0, 0, 2), kind != 'object')
            for i, p in enumerate(h.points): p.position = (i * .1, i // 4, (i % 4) * .2); 
            h.attributes.new('.selection', 'BOOLEAN', 'POINT'); [setattr(x, 'value', i < 6) for i, x in enumerate(h.attributes['.selection'].data)]
        if 'Pts' in needs:
            p = D.pointclouds.new('Pts'); p.resize(8) if hasattr(p, 'resize') else None; link('Pts', p, (0, 0, 4), kind != 'object')
        if 'Rig' in needs:
            ar = D.armatures.new('Rig'); r = link('Rig', ar, (-3, 0, 0), kind != 'object'); vl.objects.active = r
            with bpy.context.temp_override(window=w, area=big, region=next(x for x in big.regions if x.type == 'WINDOW')):
                O.object.mode_set(mode='EDIT'); prev = None
                for i, n in enumerate(('Root', 'Arm.L', 'Hand.L', 'Arm.R')):
                    b = ar.edit_bones.new(n); b.head = (0 if i < 2 else 1 if i == 2 else 0, 0, 1 if i else 0); b.tail = (0, 0, 1) if not i else (1, 0, 1.2) if i == 1 else (2, 0, 1.1) if i == 2 else (-1, 0, 1.2); b.parent = ar.edit_bones[{1: 'Root', 2: 'Arm.L', 3: 'Root'}[i]] if i else None
                    b.select = b.select_head = b.select_tail = i in (1, 2); prev = b
                ar.edit_bones.active = ar.edit_bones['Arm.L']; O.object.mode_set(mode='POSE')
            for f in (1, 12):
                for n in ('Arm.L', 'Root'): pb = r.pose.bones[n]; pb.rotation_quaternion = (1, f * .02, 0, .1); pb.location.y = f * .01; pb.keyframe_insert('rotation_quaternion', frame=f); pb.keyframe_insert('location', frame=f)
            for pb in r.pose.bones: pb.select = pb.name in ('Arm.L', 'Hand.L')
            ar.collections.new('BC').assign(ar.bones['Arm.L']); r.pose.bones['Hand.L'].constraints.new('IK').chain_count = 2
            with bpy.context.temp_override(window=w, area=big, region=next(x for x in big.regions if x.type == 'WINDOW')): O.object.mode_set(mode='OBJECT')
            if kind == 'nla':
                act = r.animation_data.action; tr = r.animation_data.nla_tracks.new(); s = tr.strips.new('S', 3, act); s.select = True; tr.select = True; tr.strips.new('S2', 40, act).select = False; r.animation_data.action = None; r.animation_data.nla_tracks.active = tr
        if 'GP' in needs:
            O.object.grease_pencil_add(type='STROKE', location=(0, 0, 6)); g = w.view_layer.objects.active; g.name = 'GP'; made['GP'] = g; dr = g.data.layers[0].frames[0].drawing
            if len(dr.strokes) and kind != 'gp_draw':
                for i, p in enumerate(dr.strokes[0].points): p.select = i % 7 < 4
            g.data.layers.new('L2').frames.new(5)
        if 'Lamp' in needs: link('Lamp', D.lights.new('Lamp', 'POINT'), (0, 0, 8), False)
        if 'Cam' in needs: sc_.camera = link('Cam', D.cameras.new('Cam'), (0, -9, 0), False)
        for o in vl.objects: o.select_set(o.name in ({'Cube', 'Other', 'Bez'} if mode == 'OBJECT' and active == 'Cube' else {active}))
        vl.objects.active = made[active]
        if kind == 'object':
            made['Other'].modifiers.new('PS', 'PARTICLE_SYSTEM'); D.collections.new('Col2'); sc_.collection.children.link(D.collections['Col2']); D.collections['Col2'].objects.link(made['Emp'])
        if kind == 'n_comp':
            t = D.node_groups.new('Comp', 'CompositorNodeTree'); t.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); r, b, o = (t.nodes.new(x) for x in ('CompositorNodeRLayers', 'CompositorNodeBlur', 'NodeGroupOutput')); b.location.x = 300; o.location.x = 600; t.links.new(r.outputs[0], b.inputs[0]); t.links.new(b.outputs[0], o.inputs[0]); sc_.compositing_node_group = t
            for x in t.nodes: x.select = x == b
            t.nodes.active = b
        if kind == 'seq':
            se = sc_.sequence_editor_create(); st = se.strips
            for i in range(3): x = st.new_effect('C%d' % i, 'COLOR', i + 1, 1 + i * 10, length=25); x.color = (i / 3, .5, 0); x.select = i < 2
            t = st.new_effect('T', 'TEXT', 5, 30, length=20); t.text = 'Ahoj'; t.select = False; se.active_strip = st['C1'] if 'C1' in st else x
            w.workspace.sequencer_scene = sc_ if hasattr(w.workspace, 'sequencer_scene') else None
        if kind == 'image': D.images.new('Img', 16, 16).generated_type = 'UV_GRID'
        if kind == 'text': tx = D.texts.new('T.py'); tx.write('import bpy\ndef f(a):\n    return a\nprint(f(1))\n'); tx.select_set(1, 0, 2, 4)
        sc_.timeline_markers.new('M1', frame=5); sc_.timeline_markers.new('M2', frame=15).select = False; sc_.frame_set(7)
        big.ui_type = ui
        sp = big.spaces.active
        if kind == 'image': sp.image = D.images['Img']
        if kind == 'text': sp.text = D.texts['T.py']
        if kind == 'action': sp.mode = 'ACTION'
        if kind == 'uv': sc_.tool_settings.use_uv_select_sync = False
        O.wm.save_as_mainfile(filepath=DIR + '/' + kind + '.blend', compress=False)
        say('OPFX_BUILT', kind, os.path.getsize(DIR + '/' + kind + '.blend'))

def all_ops():
    for m in sorted(dir(bpy.ops)):
        if m.startswith('_') or m in SKIP_MOD: continue
        for n in sorted(dir(getattr(bpy.ops, m))):
            if n.startswith('_') or m + '.' + n in SKIP: continue
            yield m + '.' + n
def polls(kind):
    if ADD['ops']: globals()['all_ops'] = lambda: sorted(ADD['ops'] - SKIP)
    load(kind); r = []
    with bpy.context.temp_override(**over(kind)):
        for n in all_ops():
            try:
                if op(n).poll(): r.append(n)
            except Exception: pass
    return r
def variants(name):
    yield {}
    for p in op(name).get_rna_type().properties:
        n = p.identifier
        if n in ('rna_type',) or p.is_readonly or n.startswith('use_snap') or n in ('snap', 'release_confirm', 'gpencil_strokes', 'texture_space', 'remove_on_cancel', 'view2d_edge_pan', 'cursor_transform', 'use_accurate', 'filepath', 'use_interactive'): continue
        if p.type == 'BOOLEAN': yield {n: [True] * p.array_length} if p.is_array else {n: not p.default}
        elif p.type == 'ENUM':
            it = [i.identifier for i in p.enum_items]
            if p.is_enum_flag: yield from ({n: {'set': [i]}} for i in it[:6])
            else: yield from ({n: i} for i in [i for i in it if i != p.default][:10])
        elif p.type == 'INT' and not p.is_array: yield {n: int(max(p.hard_min, min(p.hard_max, p.default + 2)))}
        elif p.type == 'FLOAT':
            if p.is_array: yield {n: [[.3, -.2, .5, 1][i % 4] for i in range(p.array_length)]} if p.array_length <= 4 else {}
            else: yield {n: round(max(p.hard_min, min(p.hard_max, max(p.soft_min, min(p.soft_max, p.default * 1.7 + .3)))), 4)}
WHERE = {'mesh': 'mesh_v mesh_e mesh_f', 'uv': 'uv mesh_f', 'curve': 'curve nurbs', 'surface': 'surf object', 'font': 'font', 'mball': 'mball', 'armature': 'arm pose', 'pose': 'pose', 'lattice': 'lattice', 'curves': 'hair', 'grease_pencil': 'gp_edit gp_draw object',
         'pointcloud': 'points', 'sculpt': 'sculpt', 'sculpt_curves': 'hair', 'paint': 'wpaint vpaint tpaint sculpt', 'transform': 'object mesh_v uv curve arm pose lattice gp_edit hair', 'node': 'n_shader n_geo n_comp', 'graph': 'graph drivers', 'action': 'dope action', 'nla': 'nla',
         'sequencer': 'seq', 'image': 'image tpaint', 'text': 'text', 'outliner': 'outliner', 'marker': 'dope', 'anim': 'object graph pose seq', 'constraint': 'object pose', 'geometry': 'object mesh_v', 'palette': 'tpaint', 'mask': 'image', 'object': 'object'}
# Stage 6.3: OPFX_ADDONS=<dir of .zip>: the add-ons are installed first ("OPFX_ADDON id ok|error"), the tasks are their operators only.
ADD = {'ops': set(), 'log': {}}
def addons(path):
    ls = lambda: {m + '.' + n for m in dir(bpy.ops) if not m.startswith('_') for n in dir(getattr(bpy.ops, m)) if not n.startswith('_')}
    old = ls()
    for f in sorted(os.listdir(path)):
        if not f.endswith('.zip'): continue
        i = f[:-4]; m = 'bl_ext.user_default.' + i
        try:
            r = bpy.ops.extensions.package_install_files(filepath=path + '/' + f, repo='user_default', enable_on_install=True, overwrite=True)
            if m not in bpy.context.preferences.addons: bpy.ops.preferences.addon_enable(module=m)
            new = ls() - old; old |= new; ADD['ops'] |= new; ADD['log'][i] = 'ok %d operators' % len(new) if m in bpy.context.preferences.addons and m in sys.modules else 'NOT ENABLED ' + str(r)
        except Exception as e: ADD['log'][i] = 'ERROR ' + str(e).replace('\n', ' | ')[:300]
        say('OPFX_ADDON', i, ADD['log'][i])
ADDON_KINDS = 'object mesh_v mesh_e mesh_f uv'.split()
def natural(kind, n):
    if ADD['ops']: return n in ADD['ops'] and kind in ADDON_KINDS
    m, o = n.split('.')
    if kind in WHERE.get(m, 'object').split(): return True
    if o.startswith('primitive_') or o == 'add': return kind == 'object'
    return m == 'object' and (o.startswith('vertex_') and kind in ('mesh_v', 'wpaint', 'lattice') or o.startswith('shape_key') and kind in ('mesh_v', 'lattice') or o.startswith(('mode_', 'editmode', 'posemode')) and kind in ('mesh_v', 'pose'))
def tasks():
    T = []; P = {}
    for k in KINDS:
        if E.get('OPFX_KINDS') and k not in E['OPFX_KINDS'].split(','): continue
        P[k] = polls(k)
        for n in P[k]:
            if not natural(k, n): continue
            seen = set()
            for a in variants(n):
                j = json.dumps(a, sort_keys=True)
                if j not in seen: seen.add(j); T.append([k, n, a])
        say('OPFX_POLL', k, len(P[k]), len(T))
    json.dump({'tasks': T, 'polls': P}, open(DIR + '/tasks.json', 'w'))
def step(T, i, detail=None):
    say('OPFX_TRY', i, T[i][0], T[i][1]); r, s = run(T[i])
    if detail: open('%s/%d.txt' % (detail, i), 'w', encoding='utf8').write(r + '\n' + '\n'.join(s))
    say('OPFX %d\t%s\t%s\t%d' % (i, r, hashlib.md5('\n'.join(s).encode()).hexdigest()[:12], len(s)))
def main():
    global PASS1
    m = E.get('OPFX')
    if E.get('OPFX_ADDONS') and m != 'build': addons(E['OPFX_ADDONS'])
    if m == 'build': return build()
    if m == 'tasks': return tasks()
    T = json.load(open(DIR + '/tasks.json'))['tasks']
    if m == 'run':
        for i in range(int(E.get('OPFX_START', 0)), len(T)): step(T, i)
        return say('OPFX_END')
    if m == 'detail':
        PASS1 = False; os.makedirs(E['OPFX_OUT'], exist_ok=True)
        L = json.load(open(DIR + '/detail.json'))
        for i in L[int(E.get('OPFX_START', 0)):]: step(T, i, E['OPFX_OUT'])
        return say('OPFX_END')
if E.get('OPFX') and __name__ == '__main__': main()
