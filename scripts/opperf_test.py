# Speed of everyday operations on heavy data, web against desktop (scripts/opperf_win.sh). Each task: setup (not timed) + operation (timed), best of OPPERF_N (1).
# "OPS perf <task> <ms>". The usual web / desktop factor is 2-4; an operation far above it = something of the port (lock, readback, missing threads).
import bpy, bmesh, math, os, sys, time
def out(*a): print(*a); sys.stdout.flush()
C, D, O = bpy.context, bpy.data, bpy.ops
DESK = os.environ.get('DESK') == '1'; N = int(os.environ.get('OPPERF_N', '1')); ONLY = '@ONLY@'.split(); T = '/tmp/opperf'
os.makedirs(T, exist_ok=True)
def ob(): return C.view_layer.objects.active
def clear():
    if ob() and ob().mode != 'OBJECT': O.object.mode_set(mode='OBJECT')
    for c in (D.objects, D.meshes, D.curves, D.materials, D.images, D.node_groups, D.armatures, D.actions): [c.remove(x) for x in list(c)]
MESH = {}
def dense(level=4, name=None): # Suzanne, 500 * 4^level faces: 4 = 126k, 5 = 504k; kept as a mesh, a copy is cheap
    if level not in MESH:
        O.mesh.primitive_monkey_add(); o = ob(); O.mesh.uv_texture_add() if not o.data.uv_layers else None
        if level: o.modifiers.new('s', 'SUBSURF').levels = level; O.object.modifier_apply(modifier='s')
        me = o.data; me.use_fake_user = True; me.name = 'KEEP%d' % level; D.objects.remove(o); MESH[level] = me
    o = D.objects.new(name or 'M', MESH[level].copy()); o.data.name = 'copy'; C.scene.collection.objects.link(o); C.view_layer.objects.active = o
    for x in C.selected_objects: x.select_set(False)
    o.select_set(True); return o
def clear2():
    if ob() and ob().mode != 'OBJECT': O.object.mode_set(mode='OBJECT')
    for o in list(D.objects): D.objects.remove(o)
    for c in (D.meshes, D.curves, D.materials, D.images, D.node_groups, D.armatures, D.actions): [c.remove(x) for x in list(c) if not x.name.startswith('KEEP')]
def edit(level=4, sel='SELECT', mode=(True, False, False)):
    def f():
        dense(level); O.object.mode_set(mode='EDIT'); C.tool_settings.mesh_select_mode = mode; O.mesh.select_all(action=sel)
    return f
def part(level=4, frac=.1): # a cap of the mesh is selected (faces)
    def f():
        o = dense(level); import numpy as np
        n = len(o.data.polygons); v = np.zeros(n, bool); v[:int(n * frac)] = True
        O.object.mode_set(mode='EDIT'); C.tool_settings.mesh_select_mode = (False, False, True); O.mesh.select_all(action='DESELECT'); O.object.mode_set(mode='OBJECT')
        o.data.polygons.foreach_set('select', v); O.object.mode_set(mode='EDIT')
    return f
def ev(): dg = C.evaluated_depsgraph_get(); dg.update(); o = ob().evaluated_get(dg); m = o.to_mesh(); n = len(m.vertices); o.to_mesh_clear(); return n
def mod(t, level=4, **k):
    def s():
        o = dense(level); o.hide_viewport = False; C.view_layer.update()
    def f():
        m = ob().modifiers.new(t, t)
        for a, b in k.items(): setattr(m, a, b() if callable(b) else b)
        return ev()
    return s, f
def other(level=2):
    o = D.objects.get('OTHER')
    if o is None: a = ob(); o = dense(level, 'OTHER'); o.location = (.3, .2, .1); C.view_layer.objects.active = a
    return o
def gn(*chain, level=4):
    def s(): dense(level); C.view_layer.update()
    def f():
        t = D.node_groups.new('g', 'GeometryNodeTree'); t.interface.new_socket('G', in_out='INPUT', socket_type='NodeSocketGeometry'); t.interface.new_socket('G', in_out='OUTPUT', socket_type='NodeSocketGeometry')
        p = t.nodes.new('NodeGroupInput').outputs[0]
        for c in chain:
            n = t.nodes.new(c[0])
            for k, v in (c[1] if len(c) > 1 else {}).items():
                if isinstance(v, tuple) and len(v) == 2 and isinstance(v[0], str): x = t.nodes.new(v[0]); x.__class__.__name__ == 'FunctionNodeRandomValue' and setattr(x, 'data_type', 'BOOLEAN'); t.links.new(next(o for o in x.outputs if o.type == v[1]) if isinstance(v[1], str) else x.outputs[v[1]], n.inputs[k])
                else: n.inputs[k].default_value = v
            t.links.new(p, next(i for i in n.inputs if i.type == 'GEOMETRY')); p = n.outputs[0]
        t.links.new(p, t.nodes.new('NodeGroupOutput').inputs[0]); ob().modifiers.new('g', 'NODES').node_group = t; return ev()
    return s, f
def seams():
    edit(2, 'SELECT', (False, True, False))(); O.mesh.select_all(action='DESELECT'); O.mesh.edges_select_sharp(sharpness=.6); O.mesh.mark_seam(); O.mesh.select_all(action='SELECT')
def many(n, link):
    def f():
        for i in range(n):
            o = D.objects.new('o%d' % i, MESH0() if link else MESH0().copy()); o.data.name = 'copy' if not link else o.data.name; o.location = (i % 30 * 3, i // 30 * 3, 0); C.scene.collection.objects.link(o); o.select_set(True); C.view_layer.objects.active = o
        C.view_layer.update()
    return f
def MESH0():
    if 0 not in MESH: x = dense(0); D.objects.remove(x)
    return MESH[0]
def img(n=4096, fl=False):
    def f(): i = D.images.new('i', n, n, float_buffer=fl); i.generated_type = 'COLOR_GRID'; i.pixels[0] = i.pixels[0]; i.file_format = 'PNG'
    return f
def rig():
    o = dense(4); O.object.armature_add(enter_editmode=True); a = ob()
    for i in range(20): O.armature.bone_primitive_add(name='b%d' % i); a.data.edit_bones[-1].head = (0, 0, i * .1 - 1); a.data.edit_bones[-1].tail = (0, 0, i * .1 - .9)
    O.object.mode_set(mode='OBJECT'); o.select_set(True); a.select_set(True); C.view_layer.objects.active = a; return o, a
def rigged():
    o, a = rig(); m = o.modifiers.new('a', 'ARMATURE'); m.object = a; import numpy as np
    for b in a.data.bones: o.vertex_groups.new(name=b.name).add(range(0, len(o.data.vertices), 2), .1, 'REPLACE')
    C.view_layer.update()
def pose(): a = ob(); r = [setattr(a.pose.bones[i % 20], 'location', (i * .01, 0, 0)) or C.view_layer.update() for i in range(10)]
def sculpt(level=5):
    def f(): dense(level); O.object.mode_set(mode='SCULPT')
    return f
def exp(op, ext, **k): return lambda: op(filepath=T + '/x.' + ext, **k)
def imp(op, ext, e):
    def s(): dense(4); e(); O.object.select_all(action='SELECT'); O.object.delete()
    return s, lambda: op(filepath=T + '/x.' + ext)
def py():
    s = 0
    for i in range(1_000_000): s += i * i % 7
def curve(): O.curve.primitive_bezier_circle_add(); c = ob().data; c.resolution_u = 64; O.object.mode_set(mode='EDIT'); O.curve.subdivide(number_cuts=200); O.object.mode_set(mode='OBJECT'); c.bevel_depth = .1; c.bevel_resolution = 16
def parts(n): o = dense(1); m = o.modifiers.new('p', 'PARTICLE_SYSTEM'); s = m.particle_system.settings; s.count = n; s.frame_start = s.frame_end = 1; s.lifetime = 100
def frames(n): C.scene.frame_set(1); [C.scene.frame_set(i) for i in range(2, n)]
def cloth(): O.mesh.primitive_grid_add(x_subdivisions=60, y_subdivisions=60, size=4); ob().modifiers.new('c', 'CLOTH')
def rb():
    for i in range(300): O.mesh.primitive_cube_add(size=.5, location=(i % 7, i // 7 % 7, i // 49 + 1)); O.rigidbody.object_add()
def shapes(): o = dense(4); [o.shape_key_add(name='k%d' % i) for i in range(10)]; [setattr(k, 'value', .1) for k in o.data.shape_keys.key_blocks[1:]]
E = O.mesh; G = 'GeometryNode'
X = [
 ('py_loop', None, py),
 ('mode_edit', lambda: dense(5), lambda: O.object.mode_set(mode='EDIT')), ('mode_object', edit(5), lambda: O.object.mode_set(mode='OBJECT')),
 ('sel_all', edit(5, 'DESELECT'), lambda: E.select_all(action='SELECT')), ('sel_more', part(4), lambda: E.select_more()), ('sel_linked', part(4, .001), lambda: E.select_linked()), ('sel_sharp', edit(4, 'DESELECT', (False, True, False)), lambda: E.edges_select_sharp(sharpness=.1)), ('sel_random', edit(5, 'DESELECT'), lambda: E.select_random()), ('sel_nonman', edit(4, 'DESELECT'), lambda: E.select_non_manifold()),
 ('subdivide', edit(3), lambda: E.subdivide(number_cuts=1)), ('extrude', part(4), lambda: E.extrude_region_move(TRANSFORM_OT_translate={'value': (0, 0, .1)})), ('extrude_ind', part(3, .5), lambda: E.extrude_faces_move(TRANSFORM_OT_shrink_fatten={'value': .01})), ('inset', part(4), lambda: E.inset(thickness=.001)), ('bevel', edit(2), lambda: E.bevel(offset=.002, segments=2)), ('merge_dist', edit(4), lambda: E.remove_doubles(threshold=.002)), ('del_faces', part(4), lambda: E.delete(type='FACE')), ('dissolve_lim', edit(4), lambda: E.dissolve_limited(angle_limit=.05)), ('decimate_ed', edit(3), lambda: E.decimate(ratio=.5)), ('recalc_normals', edit(4), lambda: E.normals_make_consistent()), ('to_tris', edit(4), lambda: E.quads_convert_to_tris()), ('to_quads', lambda: (edit(3)(), E.quads_convert_to_tris()), lambda: E.tris_convert_to_quads()), ('smooth_v', edit(4), lambda: E.vertices_smooth(repeat=5)), ('duplicate_ed', part(4), lambda: E.duplicate()), ('separate', part(4), lambda: E.separate(type='SELECTED')), ('separate_loose', edit(4), lambda: E.separate(type='LOOSE')), ('symmetrize', edit(4), lambda: E.symmetrize()), ('bisect', edit(4), lambda: E.bisect(plane_co=(0, 0, 0), plane_no=(0, 0, 1))), ('translate', edit(5), lambda: O.transform.translate(value=(.1, 0, 0))), ('rotate_prop', part(4, .01), lambda: O.transform.rotate(value=.2, use_proportional_edit=True, proportional_size=1)), ('hide', part(5), lambda: E.hide()), ('fill_holes', edit(4), lambda: E.fill_holes()), ('mark_seam', edit(4, 'SELECT', (False, True, False)), lambda: E.mark_seam()),
 ('undo_push', edit(5), lambda: O.ed.undo_push(message='x')), ('undo_push_ob', lambda: dense(5), lambda: O.ed.undo_push(message='x')),
 ('uv_unwrap', seams, lambda: O.uv.unwrap(method='ANGLE_BASED')), ('uv_conformal', seams, lambda: O.uv.unwrap(method='CONFORMAL')), ('uv_slim', seams, lambda: O.uv.unwrap(method='MINIMUM_STRETCH')), ('uv_smart', edit(3), lambda: O.uv.smart_project()), ('uv_pack', lambda: (edit(2)(), O.uv.smart_project()), lambda: O.uv.pack_islands()), ('uv_lightmap', edit(1), lambda: O.uv.lightmap_pack()), ('uv_cube', edit(4), lambda: O.uv.cube_project()),
 ('ob_join', many(300, False), lambda: O.object.join()), ('ob_dup', many(300, True), lambda: O.object.duplicate()), ('ob_apply', many(300, False), lambda: O.object.transform_apply()), ('ob_delete', many(500, True), lambda: O.object.delete()), ('ob_single', many(300, True), lambda: O.object.make_single_user(object=True, obdata=True)), ('ob_smooth', lambda: dense(5), lambda: O.object.shade_smooth()), ('ob_origin', lambda: dense(5), lambda: O.object.origin_set(type='ORIGIN_GEOMETRY')), ('ob_autosmooth', lambda: dense(4), lambda: (O.object.shade_smooth_by_angle(), ev())), 
 ('m_subsurf',) + mod('SUBSURF', 1, levels=4), ('m_subsurf_simple',) + mod('SUBSURF', 1, levels=4, subdivision_type='SIMPLE'), ('m_array',) + mod('ARRAY', count=5), ('m_mirror',) + mod('MIRROR'), ('m_solidify',) + mod('SOLIDIFY'), ('m_solidify_cx',) + mod('SOLIDIFY', 3, solidify_mode='NON_MANIFOLD'), ('m_bevel',) + mod('BEVEL', 3, width=.002), ('m_bevel_clamp',) + mod('BEVEL', 2, width=.02, segments=3, limit_method='NONE'), ('m_decimate',) + mod('DECIMATE', ratio=.3), ('m_decimate_pl',) + mod('DECIMATE', decimate_type='DISSOLVE'), ('m_weld',) + mod('WELD', merge_threshold=.002), ('m_wireframe',) + mod('WIREFRAME', 3), ('m_triangulate',) + mod('TRIANGULATE'), ('m_remesh_vox',) + mod('REMESH', 2, voxel_size=.01), ('m_remesh_sharp',) + mod('REMESH', 2, mode='SHARP', octree_depth=7), ('m_bool_exact',) + mod('BOOLEAN', 2, object=other, solver='EXACT'), ('m_bool_man',) + mod('BOOLEAN', 3, object=lambda: other(3), solver='MANIFOLD'), ('m_bool_float',) + mod('BOOLEAN', 3, object=lambda: other(3), solver='FLOAT'), ('m_edgesplit',) + mod('EDGE_SPLIT'), ('m_weighted',) + mod('WEIGHTED_NORMAL'), ('m_smooth',) + mod('SMOOTH', iterations=10), ('m_corr_smooth',) + mod('CORRECTIVE_SMOOTH', iterations=10), ('m_lapl_smooth',) + mod('LAPLACIANSMOOTH', 3), ('m_shrinkwrap',) + mod('SHRINKWRAP', target=lambda: other(3)), ('m_displace',) + mod('DISPLACE', strength=.1), ('m_simple_def',) + mod('SIMPLE_DEFORM', angle=1), ('m_ocean',) + mod('OCEAN', 0, resolution=12, viewport_resolution=12), ('m_skin', lambda: O.mesh.primitive_grid_add(x_subdivisions=20, y_subdivisions=20), lambda: (ob().modifiers.new('s', 'SKIN'), ev())), ('m_screw',) + mod('SCREW', 2, steps=16), ('m_wave',) + mod('WAVE'), ('m_multires', lambda: dense(1).modifiers.new('m', 'MULTIRES'), lambda: [O.object.multires_subdivide(modifier='m') for i in range(3)] and None),
 ('g_scatter',) + gn((G + 'DistributePointsOnFaces', {'Density': 3000.}), (G + 'InstanceOnPoints', {}), level=2), ('g_scatter_real',) + gn((G + 'DistributePointsOnFaces', {'Density': 1500.}), (G + 'InstanceOnPoints', {'Instance': (G + 'MeshCube', 0)}), (G + 'RealizeInstances',), level=2), ('g_subdiv',) + gn((G + 'SubdivideMesh', {'Level': 2}), level=3), ('g_noise_pos',) + gn((G + 'SetPosition', {'Offset': ('ShaderNodeTexNoise', 1)}), level=5), ('g_extrude',) + gn((G + 'ExtrudeMesh', {}), level=3), ('g_dual',) + gn((G + 'DualMesh',), level=4), ('g_hull',) + gn((G + 'ConvexHull',), level=5), ('g_split',) + gn((G + 'SplitEdges',), level=4), ('g_tri',) + gn((G + 'Triangulate',), level=4), ('g_merge',) + gn((G + 'MergeByDistance', {'Distance': .002}), level=4), ('g_blur',) + gn((G + 'SetPosition', {'Position': (G + 'InputPosition', 0)}), (G + 'ScaleElements', {'Scale': .5}), level=4), ('g_m2v',) + gn((G + 'MeshToVolume', {}), (G + 'VolumeToMesh', {}), level=3), ('g_delete',) + gn((G + 'DeleteGeometry', {'Selection': ('FunctionNodeRandomValue', 'BOOLEAN')}), level=4),
 ('sc_enter', lambda: dense(5), lambda: O.object.mode_set(mode='SCULPT')), ('sc_exit', sculpt(), lambda: O.object.mode_set(mode='OBJECT')), ('sc_mask', sculpt(), lambda: O.paint.mask_flood_fill(mode='VALUE', value=1)), ('sc_mask_filter', lambda: (sculpt()(), O.paint.mask_flood_fill(mode='VALUE', value=.5)), lambda: O.sculpt.mask_filter(filter_type='SMOOTH')), ('sc_facesets', sculpt(4), lambda: O.sculpt.face_sets_init(mode='NORMALS')), ('sc_symm', sculpt(4), lambda: O.sculpt.symmetrize()), ('sc_dyntopo', sculpt(4), lambda: O.sculpt.dynamic_topology_toggle()), ('sc_remesh', lambda: setattr(dense(3).data, 'remesh_voxel_size', .015), lambda: O.object.voxel_remesh()), ('sc_quadriflow', lambda: dense(2), lambda: O.object.quadriflow_remesh(target_faces=3000)),
 ('wp_auto', rig, lambda: O.object.parent_set(type='ARMATURE_AUTO')), ('arm_pose10', rigged, pose), ('shape_keys', shapes, lambda: (setattr(ob().data.shape_keys.key_blocks[1], 'value', .5), ev())), ('curve_bevel', curve, lambda: (ob().data.update_tag(), ev())), ('curve_to_mesh', curve, lambda: O.object.convert(target='MESH')), ('text3d', lambda: O.object.text_add(), lambda: (setattr(ob().data, 'body', 'Blender on the web ' * 40), setattr(ob().data, 'extrude', .1), setattr(ob().data, 'bevel_depth', .01), ev())),
 ('sim_cloth', cloth, lambda: frames(15)), ('sim_rigid', rb, lambda: frames(40)), ('sim_parts', lambda: parts(20000), lambda: frames(15)), ('hair', lambda: dense(2), lambda: (setattr(ob().modifiers.new('p', 'PARTICLE_SYSTEM').particle_system.settings, 'type', 'HAIR'), setattr(ob().particle_systems[0].settings, 'count', 20000), ev())),
 ('blend_save', lambda: dense(5), lambda: O.wm.save_as_mainfile(filepath=T + '/x.blend', copy=True, compress=False)), ('blend_save_zstd', lambda: dense(5), lambda: O.wm.save_as_mainfile(filepath=T + '/y.blend', copy=True, compress=True)), ('blend_append', lambda: ([D.libraries.remove(x) for x in list(D.libraries)], dense(5, 'APP'), O.wm.save_as_mainfile(filepath=T + '/a.blend', copy=True, compress=False)), lambda: O.wm.append(directory=T + '/a.blend/Object/', filename='APP')),
 ('ex_obj', lambda: dense(4), exp(O.wm.obj_export, 'obj')), ('ex_stl', lambda: dense(4), exp(O.wm.stl_export, 'stl')), ('ex_ply', lambda: dense(4), exp(O.wm.ply_export, 'ply')), ('ex_glb', lambda: dense(4), exp(O.export_scene.gltf, 'glb')), ('ex_fbx', lambda: dense(3), exp(O.export_scene.fbx, 'fbx')),
 ('im_obj',) + imp(O.wm.obj_import, 'obj', exp(O.wm.obj_export, 'obj')), ('im_stl',) + imp(O.wm.stl_import, 'stl', exp(O.wm.stl_export, 'stl')), ('im_ply',) + imp(O.wm.ply_import, 'ply', exp(O.wm.ply_export, 'ply')), ('im_glb',) + imp(O.import_scene.gltf, 'glb', exp(O.export_scene.gltf, 'glb')), ('im_fbx',) + imp(O.wm.fbx_import, 'fbx', exp(O.export_scene.fbx, 'fbx')),
 ('img_png', img(), lambda: (setattr(D.images[0], 'filepath_raw', T + '/i.png'), D.images[0].save())), ('img_jpg', img(), lambda: (setattr(D.images[0], 'file_format', 'JPEG'), setattr(D.images[0], 'filepath_raw', T + '/i.jpg'), D.images[0].save())), ('img_exr', img(2048, True), lambda: (setattr(D.images[0], 'file_format', 'OPEN_EXR'), setattr(D.images[0], 'filepath_raw', T + '/i.exr'), D.images[0].save())), ('img_load', lambda: (img()(), setattr(D.images[0], 'filepath_raw', T + '/i.png'), D.images[0].save(), D.images.remove(D.images[0])), lambda: D.images.load(T + '/i.png').pixels[0]), ('img_scale', img(), lambda: D.images[0].scale(2048, 2048)), ('img_pack', img(), lambda: D.images[0].pack()), ('img_new_f', None, img(4096, True)),
]
def run_one(n, s, f):
    ms = []
    for i in range(N):
        clear2()
        if s: s()
        C.view_layer.update(); t = time.perf_counter(); f(); ms.append((time.perf_counter() - t) * 1000)
        if ms[-1] > 15000: break
    out('OPS perf', n, '%.1f' % min(ms))
def cx():
    if DESK: return C.temp_override()
    w = C.window_manager.windows[0]; a = max((a for a in w.screen.areas if a.type == 'VIEW_3D'), key=lambda a: a.width); return C.temp_override(window=w, area=a, region=next(r for r in a.regions if r.type == 'WINDOW'))
Q = [x for x in X if not ONLY or ONLY[0].startswith('@') or x[0] in ONLY]
st = {}; CLEAN = '@CLEAN@' == '1'
def step():
    if not Q: out('OPS_DONE'); return None
    n, s, f = Q.pop(0)
    if os.environ.get('OPPERF_CLEAN') or CLEAN: # leak hunt: heap in use with an empty scene before every task
        with cx(): clear2()
        if st.get('w', 0) < 2: st['w'] = st.get('w', 0) + 1; Q.insert(0, (n, s, f)); return .6
        st['w'] = 0
    out('OPS now', n)
    try:
        with cx(): run_one(n, s, f)
    except Exception as e: out('OPS perf', n, 'ERR', str(e).strip().replace('\n', ' ')[:160])
    return .05
clear()
if DESK:
    while step() is not None: pass
else: bpy.app.timers.register(step, first_interval=2)
