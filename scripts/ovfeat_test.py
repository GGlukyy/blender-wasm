#VCLIB
# Overlays of every object type (viewcmp_win.sh ovfeat, VC_LIM=1), web = desktop.
def base(dist=7, **kw): s = clean('SOLID', overlays=True, sun=0, dist=dist, **kw); s.overlay.show_floor = True; return s
def img(name='ref'):
    i = bpy.data.images.get(name) or bpy.data.images.new(name, 128, 96, alpha=True); i.generated_type = 'COLOR_GRID'; return i
def empties():
    base(9)
    for i, t in enumerate(('PLAIN_AXES', 'ARROWS', 'SINGLE_ARROW', 'CIRCLE', 'CUBE', 'SPHERE', 'CONE')): O.object.empty_add(type=t, location=((i - 3) * 1.4, 0, 0), radius=.6); bpy.context.object.show_name = True; bpy.context.object.show_axis = i % 2 == 0
def refimg():
    base()
    for i, (d, op) in enumerate((('DEFAULT', 1), ('FRONT', .5), ('BACK', .4))): O.object.empty_add(type='IMAGE', location=((i - 1) * 2, 0, 0)); o = bpy.context.object; o.data = img(); o.empty_display_size = 1.8; o.empty_image_depth = d; o.use_empty_image_alpha = True; o.color[3] = op; o.rotation_euler = (.6, 0, .4)
    add(M.primitive_cube_add, size=1.2)
def cambg(): base(); add(M.primitive_monkey_add, size=2); c = camera((4, -4, 3)); c.data.show_background_images = True; b = c.data.background_images.new(); b.image = img(); b.alpha = .6; c.data.passepartout_alpha = .8; c.data.show_composition_thirds = True; c.data.show_safe_areas = True; c.data.show_name = True
def cams(): base(11); [bpy.context.scene.collection.objects.link(o) for o in (bpy.data.objects.new('c%d' % i, bpy.data.cameras.new('c%d' % i)) for i in range(3))]; a = [bpy.data.objects['c%d' % i] for i in range(3)]; a[1].data.type = 'ORTHO'; a[2].data.type = 'PANO'; [setattr(o, 'location', ((i - 1) * 3, 0, 0)) for i, o in enumerate(a)]; a[0].data.show_limits = True; a[0].data.show_mist = True; a[0].data.clip_end = 4
def lamps():
    base(9)
    for i, (t, kw) in enumerate([('POINT', {}), ('SUN', {}), ('SPOT', dict(show_cone=True)), ('AREA', dict(shape='RECTANGLE', size_y=.4)), ('AREA', dict(shape='DISK'))]): O.object.light_add(type=t, location=((i - 2) * 1.8, 0, 1)); [setattr(bpy.context.object.data, k, v) for k, v in kw.items()]
def probes(): base(9); [O.object.lightprobe_add(type=t, location=((i - 1) * 3, 0, 0)) for i, t in enumerate(('SPHERE', 'PLANE', 'VOLUME'))]
def fields(): base(9); [O.object.effector_add(type=t, location=((i - 2) * 1.8, 0, 0)) for i, t in enumerate(('FORCE', 'WIND', 'VORTEX', "TURBULENCE", 'DRAG'))]; O.object.speaker_add(location=(0, 2, 0))
def arm(disp, mode='OBJECT'):
    def f():
        base(5, q=(.75, .62, .1, .2)); O.object.armature_add(location=(0, 0, -1)); o = bpy.context.object; o.data.display_type = disp; O.object.mode_set(mode='EDIT'); e = o.data.edit_bones; b = e[0]; b.tail = (0, 0, 1)
        for i in range(3): n = e.new('b%d' % i); n.head = b.tail; n.tail = (math.sin(i * 2) * .8, math.cos(i * 2) * .3, 1.8); n.parent = b; n.use_connect = True; n.bbone_segments = 6
        o.data.show_names = True; o.data.show_axes = True; O.object.mode_set(mode='OBJECT'); P = o.pose.bones; P[0].color.palette = 'THEME03'; P[1].rotation_mode = 'XYZ'; P[1].rotation_euler = (.5, .3, 0)
        for i, t in enumerate(('COPY_ROTATION', 'IK')): c = P[i + 1].constraints.new(t); c.target = o; c.subtarget = 'b2'; c.influence = .3
        O.object.mode_set(mode=mode)
    return f
def curves():
    base(8); O.curve.primitive_bezier_circle_add(location=(-2, 0, 0)); o = bpy.context.object; o.data.bevel_depth = .15; O.curve.primitive_nurbs_path_add(location=(1, 0, 1)); O.surface.primitive_nurbs_surface_sphere_add(location=(2, 0, -.5)); O.object.metaball_add(type='BALL', location=(0, -2, 0)); O.object.text_add(location=(-1, 2, 0)); bpy.context.object.data.body = 'Čau 5'; O.object.add(type='LATTICE', location=(3, 2, 0)); bpy.context.object.data.points_u = 3
def curve_edit(): base(5); O.curve.primitive_bezier_curve_add(radius=1.6); O.object.mode_set(mode='EDIT'); O.curve.select_all(action='SELECT'); area().spaces[0].overlay.show_curve_normals = True; area().spaces[0].overlay.normals_length = .2
def bounds():
    base(9)
    for i, t in enumerate(('BOX', 'SPHERE', 'CYLINDER', 'CONE', 'CAPSULE')): o = add(M.primitive_monkey_add, size=1.4, location=((i - 2) * 1.9, 0, 0)); o.show_bounds = True; o.display_bounds_type = t; o.show_texture_space = i == 1
def wires(): s = base(); add(M.primitive_monkey_add, None, True, size=3); s.overlay.show_wireframes = True; s.overlay.wireframe_threshold = .6
def display():
    base(8)
    for i, t in enumerate(('BOUNDS', 'WIRE', 'SOLID', 'TEXTURED')): o = add(M.primitive_monkey_add, size=1.6, location=((i - 1.5) * 2, 0, 0)); o.display_type = t; o.show_in_front = i == 1; o.show_wire = i == 2
def paths(): base(8); o = add(M.primitive_cube_add, size=.5); [(setattr(o, 'location', (math.sin(i) * 2, i - 3, math.cos(i))), o.keyframe_insert('location', frame=1 + i * 8)) for i in range(7)]; O.object.paths_calculate(display_type='RANGE', range='SCENE'); bpy.context.scene.frame_set(20)
def parts(kind):
    def f():
        base(6); o = add(M.primitive_monkey_add, size=2); m = o.modifiers.new('p', 'PARTICLE_SYSTEM'); p = o.particle_systems[0].settings; p.type = kind; p.count = 300
        if kind == 'HAIR': p.hair_length = 1.2; p.child_type = 'SIMPLE'; p.child_percent = 5
        else: p.frame_end = 20; p.lifetime = 60; [bpy.context.scene.frame_set(i) for i in range(1, 16)]
    return f
def grid_ortho(): s = base(q=(1, 0, 0, 0)); s.region_3d.view_perspective = 'ORTHO'; add(M.primitive_cube_add, size=1); s.overlay.grid_scale = .5; s.overlay.show_axis_z = True
def cursor(): s = base(); bpy.context.scene.cursor.location = (1, .5, .8); bpy.context.scene.cursor.rotation_euler = (.4, .3, 0); s.show_gizmo = True; s.show_gizmo_object_translate = s.show_gizmo_object_rotate = True; add(M.primitive_cube_add, size=1)
def edges():
    base(5); o = add(M.primitive_cube_add, size=2); O.object.mode_set(mode='EDIT'); M.select_all(action='SELECT'); M.subdivide(number_cuts=2); M.mark_seam(); M.select_all(action='DESELECT'); import bmesh; b = bmesh.from_edit_mesh(o.data); b.edges.ensure_lookup_table(); cr = b.edges.layers.float.new('crease_edge'); bw = b.edges.layers.float.new('bevel_weight_edge')
    for i, e in enumerate(b.edges): e[cr] = (i % 3) / 2; e[bw] = (i % 2) * .7; e.smooth = i % 5 != 0
    bmesh.update_edit_mesh(o.data); v = area().spaces[0].overlay; v.show_extra_edge_length = v.show_extra_face_area = v.show_extra_edge_angle = False; v.show_edge_seams = v.show_edge_sharp = v.show_edge_crease = v.show_edge_bevel_weight = True
def measure(): edges(); bpy.context.scene.unit_settings.system = 'METRIC'; M.select_all(action='SELECT'); area().spaces[0].overlay.show_extra_edge_length = True; area().spaces[0].overlay.show_extra_indices = True
def rigid(): base(); o = add(M.primitive_cube_add, size=1.5); O.rigidbody.object_add(); p = add(M.primitive_cube_add, size=1, location=(2, 0, 0)); O.rigidbody.object_add(); O.object.empty_add(location=(1, 0, 0)); O.rigidbody.constraint_add(); c = bpy.context.object.rigid_body_constraint; c.type = 'HINGE'; c.object1 = o; c.object2 = p
def relation(): base(8); a = add(M.primitive_cube_add, size=1); b = add(M.primitive_cube_add, size=.7, location=(2.5, 1, 1)); b.parent = a; c = add(M.primitive_cube_add, size=.7, location=(-2.5, 1, 1)); k = c.constraints.new('TRACK_TO'); k.target = b
S = [('warm', wires)] + [(f.__name__, f) for f in (empties, refimg, cambg, cams, lamps, probes, fields, curves, curve_edit, bounds, wires, display, paths, grid_ortho, cursor, edges, measure, rigid, relation)] + [('arm_%s' % d.lower(), arm(d)) for d in ('OCTAHEDRAL', 'STICK', 'BBONE', 'ENVELOPE', 'WIRE')] + [('arm_pose', arm('OCTAHEDRAL', 'POSE')), ('arm_edit', arm('OCTAHEDRAL', 'EDIT')), ('arm_edit_bb', arm('BBONE', 'EDIT')), ('arm_edit_env', arm('ENVELOPE', 'EDIT')), ('part_hair', parts('HAIR')), ('part_emit', parts('EMITTER'))]
run(S, web=2.5)
