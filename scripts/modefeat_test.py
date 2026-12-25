#VCLIB
# Modes of every object type + their overlays (viewcmp_win.sh modefeat, VC_LIM=1), web = desktop.
def base(dist=6, q=(.78, .48, .21, .33)): s = clean('SOLID', overlays=True, sun=0, dist=dist, q=q); s.overlay.show_floor = False; return s
def ov(**kw): o = area().spaces[0].overlay; [setattr(o, k, v) for k, v in kw.items()]
def mode(m): O.object.mode_set(mode=m)
def monkey(m=None, **kw): return add(M.primitive_monkey_add, m, size=3, **kw)
def weights():
    base(); o = monkey(); g = o.vertex_groups.new(name='A'); h = o.vertex_groups.new(name='B')
    for v in o.data.vertices: g.add([v.index], max(0, min(1, v.co.x * .5 + .5)), 'REPLACE'); h.add([v.index], max(0, v.co.y), 'REPLACE')
    return o
def wp(**kw):
    def f(): weights(); mode('WEIGHT_PAINT'); [setattr(area().spaces[0].overlay, k, v) for k, v in kw.items()]
    return f
def wp_mask(): o = weights(); mode('WEIGHT_PAINT'); o.data.use_paint_mask = True; [setattr(p, 'select', p.index % 3 == 0) for p in o.data.polygons]
def wp_vmask(): o = weights(); mode('WEIGHT_PAINT'); o.data.use_paint_mask_vertex = True; [setattr(v, 'select', v.index % 4 == 0) for v in o.data.vertices]
def wp_multi(): weights(); mode('WEIGHT_PAINT'); bpy.context.scene.tool_settings.vertex_group_user = 'ALL'; bpy.context.scene.tool_settings.use_multipaint = True
def vpaint(): base(); o = monkey(); c = o.data.color_attributes.new('C', 'FLOAT_COLOR', 'POINT'); [setattr(d, 'color', ((i % 7) / 6, (i % 5) / 4, .3, 1)) for i, d in enumerate(c.data)]; mode('VERTEX_PAINT'); o.data.use_paint_mask = True; [setattr(p, 'select', p.index % 2 == 0) for p in o.data.polygons]
def tpaint():
    s = base(); m = mat('t'); t, n, l, p = nodes(m); i = n('ShaderNodeTexImage'); i.image = bpy.data.images.new('g', 256, 256); i.image.generated_type = 'COLOR_GRID'; l(i.outputs[0], p.inputs['Base Color']); t.nodes.active = i; monkey(m); mode('TEXTURE_PAINT'); s.shading.color_type = 'TEXTURE'
def sculpt(kind):
    def f():
        base(); o = add(M.primitive_ico_sphere_add, subdivisions=5, radius=1.6); a = o.data.attributes
        if kind == 'mask': x = a.new('.sculpt_mask', 'FLOAT', 'POINT'); x.data.foreach_set('value', [max(0, v.co.x / 1.6) for v in o.data.vertices])
        if kind == 'faces': x = a.new('.sculpt_face_set', 'INT', 'FACE'); x.data.foreach_set('value', [1 + int((p.center.z + 1.6) * 3) for p in o.data.polygons])
        if kind == 'hide': [setattr(p, 'hide', p.center.x > .4) for p in o.data.polygons]
        if kind == 'multires': m = o.modifiers.new('m', 'MULTIRES'); O.object.multires_subdivide(modifier='m')
        mode('SCULPT')
        if kind == 'dyntopo': O.sculpt.dynamic_topology_toggle()
    return f
def edit(kind):
    def f():
        s = base(); o = monkey(); mode('EDIT'); M.select_all(action='DESELECT'); import bmesh; b = bmesh.from_edit_mesh(o.data); b.verts.ensure_lookup_table(); [v.select_set(v.co.x > .2) for v in b.verts]; b.select_flush(True); bmesh.update_edit_mesh(o.data)
        if kind == 'edge': M.select_mode(type='EDGE')
        if kind == 'face': M.select_mode(type='FACE'); ov(show_face_center=True)
        if kind == 'xray': s.shading.show_xray = True
        if kind == 'normals': ov(show_face_normals=True, show_vertex_normals=True, show_split_normals=True, normals_length=.15)
        if kind == 'orient': ov(show_face_orientation=True)
        if kind == 'retopo': ov(show_retopology=True, retopology_offset=.05)
        if kind == 'stat': ov(show_statvis=True); bpy.context.scene.tool_settings.statvis.type = 'OVERHANG'
        if kind == 'wires': ov(show_faces=False, show_edges=False) if hasattr(s.overlay, 'show_edges') else None
        if kind == 'mirror': m = o.modifiers.new('m', 'MIRROR'); m.use_axis = (False, True, False); m.show_on_cage = True; n = o.modifiers.new('s', 'SUBSURF'); n.show_on_cage = True
        if kind == 'hide': M.hide(unselected=False)
        if kind == 'prop': bpy.context.scene.tool_settings.use_proportional_edit = True; s.show_gizmo = True; s.show_gizmo_object_translate = True
    return f
def mball(): base(); O.object.metaball_add(type='CAPSULE'); mode('EDIT')
def lattice(): base(); O.object.add(type='LATTICE'); d = bpy.context.object.data; d.points_u = d.points_v = d.points_w = 4; bpy.context.object.scale = (1.5, 1.5, 1.5); mode('EDIT'); O.lattice.select_random(ratio=.4, seed=1)
def text(): base(5, (1, 0, 0, 0)); O.object.text_add(location=(-1.8, 0, 0)); o = bpy.context.object; o.data.body = 'Blender'; mode('EDIT'); O.font.select_all()
def surf(): base(); O.surface.primitive_nurbs_surface_torus_add(); mode('EDIT')
def curve(t, sel=True):
    def f():
        base(5, (1, 0, 0, 0)); (O.curve.primitive_bezier_circle_add if t == 'BEZIER' else O.curve.primitive_nurbs_circle_add)(radius=1.5); mode('EDIT'); O.curve.select_all(action='DESELECT'); O.curve.select_random(ratio=.5, seed=2)
        if t == 'BEZIER': O.curve.handle_type_set(type='VECTOR') if not sel else None
    return f
def hair(m):
    def f():
        base(); import numpy as np; s = add(M.primitive_plane_add, size=3); c = bpy.data.hair_curves.new('h'); c.add_curves([6] * 49); P = np.array([((i % 7 - 3) * .4 + j * .05, (i // 7 - 3) * .4, j * .25) for i in range(49) for j in range(6)], 'f'); c.position_data.foreach_set('vector', P.ravel()); c.surface = s; o = bpy.data.objects.new('h', c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True); s.select_set(False); mode(m)
        if m == 'EDIT': O.curves.select_all(action='DESELECT'); O.curves.select_random(probability=.4, seed=3)
        else: ov(show_sculpt_curves_cage=True, sculpt_curves_cage_opacity=1)
    return f
def gp(m, pre=None):
    def f():
        base(5, (.707, .707, 0, 0)); O.object.grease_pencil_add(type='MONKEY'); mode(m)
        if m == 'EDIT': O.grease_pencil.select_all(action='SELECT')
        if pre: pre()
    return f
def gp_multi(): O.grease_pencil.select_all(action='DESELECT'); O.grease_pencil.select_random(ratio=.3, seed=1)
def points_edit(): base(); O.object.pointcloud_random_add() if hasattr(O.object, 'pointcloud_random_add') else None; mode('EDIT')
def particle_edit(): base(); o = add(M.primitive_ico_sphere_add, subdivisions=3, radius=1); m = o.modifiers.new('p', 'PARTICLE_SYSTEM'); p = o.particle_systems[0].settings; p.type = 'HAIR'; p.count = 200; p.hair_length = 1; mode('PARTICLE_EDIT')
def pose_ov(): base(); O.object.armature_add(); o = bpy.context.object; mode('EDIT'); O.armature.subdivide(number_cuts=3); mode('POSE'); [setattr(b, 'rotation_quaternion', (1, .2, .1, 0)) for b in o.pose.bones]; ov(show_xray_bone=True); O.pose.select_all(action='SELECT')
def two_edit(): base(8); a = add(M.primitive_cube_add, size=1.5, location=(-1.5, 0, 0)); b = add(M.primitive_uv_sphere_add, segments=12, ring_count=8, location=(1.5, 0, 0)); a.select_set(True); mode('EDIT'); M.select_all(action='SELECT')
S = [('warm', weights)] + [('wp', wp()), ('wp_contours', wp(show_wpaint_contours=True, weight_paint_mode_opacity=.6)), ('wp_mask', wp_mask), ('wp_vmask', wp_vmask), ('wp_multi', wp_multi), ('vpaint', vpaint), ('tpaint', tpaint)] + [('sc_' + k, sculpt(k)) for k in ('plain', 'mask', 'faces', 'hide', 'multires', 'dyntopo')] + [('ed_' + k, edit(k)) for k in ('vert', 'edge', 'face', 'xray', 'normals', 'orient', 'retopo', 'stat', 'mirror', 'hide', 'prop')] + [
    ('mball', mball), ('lattice', lattice), ('text', text), ('surf', surf), ('bezier', curve('BEZIER')), ('nurbs', curve('NURBS')), ('hair_edit', hair('EDIT')), ('hair_sculpt', hair('SCULPT_CURVES')), ('gp_edit', gp('EDIT')), ('gp_edit_some', gp('EDIT', gp_multi)), ('gp_draw', gp('PAINT_GREASE_PENCIL')), ('gp_sculpt', gp('SCULPT_GREASE_PENCIL')), ('gp_weight', gp('WEIGHT_GREASE_PENCIL')), ('gp_vertex', gp('VERTEX_GREASE_PENCIL')), ('points_edit', points_edit), ('particle_edit', particle_edit), ('pose_ov', pose_ov), ('two_edit', two_edit)]
run(S, web=2.5)
