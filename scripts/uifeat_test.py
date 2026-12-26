#VCLIB
# The user interface web = desktop: every Properties tab for every object type, Preferences, editors, sidebars, menus and popovers
# (OPS_BARGS=--enable-event-simulate VC_LIM=.5 VC_MAXS=2400 viewcmp_win.sh uifeat).
W = lambda: bpy.context.window_manager.windows[0]
def esc(n=1): [W().event_simulate(type='ESC', value=v, x=20, y=20) for i in range(n) for v in ('PRESS', 'RELEASE')]
def big(t, f=None):
    def g(): a = area(); a.type = t; f and f(a.spaces[0])
    return g
def objs():
    s = clean('SOLID', overlays=True, sun=0); C = bpy.context
    def mk(name, fn, **kw): fn(**kw); C.object.name = name
    mk('mesh', M.primitive_cube_add); o = C.object; m = mat('M', (.8, .2, .1)); o.data.materials.append(m); o.vertex_groups.new(name='G'); o.shape_key_add(name='Basis'); o.shape_key_add(name='K'); o.data.color_attributes.new('C', 'BYTE_COLOR', 'CORNER')
    for t in ('SUBSURF', 'BEVEL', 'ARMATURE', 'PARTICLE_SYSTEM', 'CLOTH', 'COLLISION'): o.modifiers.new(t, t)
    c = o.constraints.new('COPY_LOCATION'); o.keyframe_insert('location', frame=1)
    mk('curve', O.curve.primitive_bezier_circle_add); mk('text', O.object.text_add); mk('mball', O.object.metaball_add, type='BALL'); mk('arm', O.object.armature_add); C.object.pose.bones[0].constraints.new('IK')
    mk('lattice', O.object.add, type='LATTICE'); mk('empty', O.object.empty_add); mk('speaker', O.object.speaker_add); mk('camera', O.object.camera_add); mk('gp', O.object.grease_pencil_add, type='MONKEY'); mk('volume', O.object.volume_add); mk('curves', O.object.curves_empty_hair_add) if hasattr(O.object, 'curves_empty_hair_add') else None
    for t in ('POINT', 'SUN', 'SPOT', 'AREA'): mk('light' + t, O.object.light_add, type=t)
    for t in ('SPHERE', 'PLANE', 'VOLUME'): mk('probe' + t, O.object.lightprobe_add, type=t)
def props(name, tab):
    def f():
        a = area(); a.type = 'PROPERTIES'; o = bpy.data.objects.get(name); bpy.context.view_layer.objects.active = o
        if o: [x.select_set(x == o) for x in bpy.context.view_layer.objects]
    def g(): area().spaces[0].context = tab
    return (f, g)
def side(cat, mode='OBJECT', name='mesh'):
    def f():
        a = area(); a.type = 'VIEW_3D'; o = bpy.data.objects[name]; bpy.context.view_layer.objects.active = o; o.select_set(True); O.object.mode_set(mode=mode); a.spaces[0].show_region_ui = True
    def g():
        r = next(r for r in area().regions if r.type == 'UI'); r.active_panel_category = cat
    return (f, g)
def side_off(): O.object.mode_set(mode='OBJECT'); area().spaces[0].show_region_ui = False
def menu(n, a='VIEW_3D', op='call_menu', mode=None):
    def f(): area().type = a; bpy.context.view_layer.objects.active = bpy.data.objects['mesh']; O.object.mode_set(mode=mode or 'OBJECT') if a == 'VIEW_3D' else None
    def g():
        r = ctx()['region']; [W().event_simulate(type='MOUSEMOVE', value='NOTHING', x=int(r.x + r.width * .35) + i, y=int(r.y + r.height * .8)) for i in (-2, -1, 0)]
    def h(): at(lambda: getattr(O.wm, op)(name=n))
    return (f, g, h)
def pre(s): return lambda: (setattr(area(), 'type', 'PREFERENCES'), setattr(bpy.context.preferences, 'active_section', s))
T = {'mesh': 'OBJECT MODIFIER PARTICLES PHYSICS CONSTRAINT DATA MATERIAL TEXTURE', 'curve': 'DATA', 'text': 'DATA', 'mball': 'DATA', 'arm': 'DATA BONE BONE_CONSTRAINT', 'lattice': 'DATA', 'empty': 'DATA', 'speaker': 'DATA', 'camera': 'DATA', 'gp': 'DATA MODIFIER MATERIAL', 'volume': 'DATA', 'lightPOINT': 'DATA', 'lightSUN': 'DATA', 'lightSPOT': 'DATA', 'lightAREA': 'DATA', 'probeSPHERE': 'DATA', 'probePLANE': 'DATA', 'probeVOLUME': 'DATA'}
S = [('warm', objs)] + [('p_%s' % t, props('mesh', t)) for t in 'TOOL RENDER OUTPUT VIEW_LAYER SCENE WORLD COLLECTION'.split()] + [('p_%s_%s' % (n, t), props(n, t)) for n in T for t in T[n].split()]
S += [('u_' + s, pre(s)) for s in 'INTERFACE THEMES VIEWPORT LIGHTS EDITING ANIMATION EXTENSIONS ADDONS INPUT NAVIGATION KEYMAP SAVE_LOAD EXPERIMENTAL'.split()]
S += [('e_' + n, big(t, f)) for n, t, f in (('outliner', 'OUTLINER', None), ('outl_file', 'OUTLINER', lambda s: setattr(s, 'display_mode', 'LIBRARIES')), ('outl_data', 'OUTLINER', lambda s: setattr(s, 'display_mode', 'DATA_API')), ('outl_vl', 'OUTLINER', lambda s: setattr(s, 'display_mode', 'VIEW_LAYER')), ('sheet', 'SPREADSHEET', None), ('text', 'TEXT_EDITOR', lambda s: setattr(s, 'text', bpy.data.texts.get('T') or bpy.data.texts.new('T'))), ('drivers', 'GRAPH_EDITOR', lambda s: setattr(s, 'mode', 'DRIVERS')), ('nla', 'NLA_EDITOR', None), ('clip', 'CLIP_EDITOR', None))]
S += [('s_' + n, side(c, m, o)) for n, c, m, o in (('item', 'Item', 'OBJECT', 'mesh'), ('tool', 'Tool', 'OBJECT', 'mesh'), ('view', 'View', 'OBJECT', 'mesh'), ('edit', 'Item', 'EDIT', 'mesh'), ('edit_tool', 'Tool', 'EDIT', 'mesh'), ('sculpt', 'Tool', 'SCULPT', 'mesh'), ('vpaint', 'Tool', 'VERTEX_PAINT', 'mesh'), ('wpaint', 'Tool', 'WEIGHT_PAINT', 'mesh'), ('tpaint', 'Tool', 'TEXTURE_PAINT', 'mesh'), ('pose', 'Item', 'POSE', 'arm'), ('gpdraw', 'Tool', 'PAINT_GREASE_PENCIL', 'gp'))] + [('s_off', side_off)]
MN = [('add', 'VIEW3D_MT_add'), ('ob', 'VIEW3D_MT_object'), ('sel', 'VIEW3D_MT_select_object'), ('view', 'VIEW3D_MT_view'), ('ctx', 'VIEW3D_MT_object_context_menu'), ('file', 'TOPBAR_MT_file'), ('imp', 'TOPBAR_MT_file_import'), ('exp', 'TOPBAR_MT_file_export'), ('ed', 'TOPBAR_MT_edit'), ('rend', 'TOPBAR_MT_render'), ('win', 'TOPBAR_MT_window')]
ME = [('mesh', 'VIEW3D_MT_edit_mesh'), ('vert', 'VIEW3D_MT_edit_mesh_vertices'), ('edge', 'VIEW3D_MT_edit_mesh_edges'), ('face', 'VIEW3D_MT_edit_mesh_faces'), ('uv', 'VIEW3D_MT_uv_map'), ('sel', 'VIEW3D_MT_select_edit_mesh'), ('ctx', 'VIEW3D_MT_edit_mesh_context_menu')]
PO = [('ov', 'VIEW3D_PT_overlay'), ('sh', 'VIEW3D_PT_shading'), ('giz', 'VIEW3D_PT_gizmo_display'), ('snap', 'VIEW3D_PT_snapping'), ('prop', 'VIEW3D_PT_proportional_edit'), ('vis', 'VIEW3D_PT_object_type_visibility')]
S += [x for n, m in MN for x in (('m_' + n, menu(m)), ('m_%s_x' % n, lambda: esc(2)))] + [x for n, m in ME for x in (('n_' + n, menu(m, mode='EDIT')), ('n_%s_x' % n, lambda: esc(2)))] + [x for n, m in PO for x in (('o_' + n, menu(m, op='call_panel')), ('o_%s_x' % n, lambda: esc(2)))]
run(S, desk=.8, web=.8)
