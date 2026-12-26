#VCLIB
# 26. 12.: everything that clips its drawing to a part of an editor (curve widgets, color ramps, scopes, Spreadsheet, long texts) = desktop. The web flipped the clip rectangle vertically.
def ed(kind, ui=None, after=None):
    def f():
        a = area(); a.type = 'VIEW_3D'
        if bpy.context.object and bpy.context.object.mode != 'OBJECT': O.object.mode_set(mode='OBJECT')
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        M.primitive_monkey_add(); a.type = 'NODE_EDITOR' if kind in ('ShaderNodeTree', 'CompositorNodeTree') else kind
        if kind in ('ShaderNodeTree', 'CompositorNodeTree'): a.ui_type = kind
        if ui: ui(a)
    def g():
        if after: after(area())
    return (f, g)
def nodes_of(names):
    def ui(a):
        m = bpy.data.materials.new('m'); m.use_nodes = True; bpy.context.object.data.materials.append(m); t = m.node_tree; t.nodes.clear(); a.spaces[0].shader_type = 'OBJECT'
        for i, n in enumerate(names): x = t.nodes.new(n); x.location = (i * 300, 0); x.select = False
    return ui
def home(a): at(O.node.view_all)
def props(a):
    o = bpy.context.object; b = o.modifiers.new('b', 'BEVEL'); b.profile_type = 'CUSTOM'; h = o.modifiers.new('h', 'HOOK'); h.falloff_type = 'CURVE'; a.spaces[0].context = 'MODIFIER'
def tex(a):
    bpy.data.textures.get('T') or bpy.data.textures.new('T', 'CLOUDS'); t = bpy.data.textures['T']; t.use_color_ramp = True; o = bpy.context.object; d = o.modifiers.new('d', 'DISPLACE'); d.texture = t; a.spaces[0].context = 'MODIFIER'
def scene(a): v = bpy.context.scene.view_settings; v.use_curve_mapping = True; a.spaces[0].context = 'RENDER'
def scopes(a):
    i = bpy.data.images.get('g') or bpy.data.images.new('g', 128, 128); i.generated_type = 'COLOR_GRID'; s = a.spaces[0]; s.image = i; s.show_region_ui = True
def scopes2(a):
    r = next(r for r in a.regions if r.type == 'UI')
    try: r.active_panel_category = 'Scopes'
    except Exception as e: out('note', repr(e)[:100])
def sheet(a): a.spaces[0].show_region_ui = False
def vcol(a): bpy.context.object.vertex_groups.new(name='G').add(range(50), .5, 'REPLACE'); sheet(a)
def outl(a):
    for i in range(40): bpy.context.scene.collection.objects.link(bpy.data.objects.new('Object with a really long name that does not fit anywhere %02d' % i, None))
def info(a): pass
run([('warm', clean), ('nodes_curves', ed('ShaderNodeTree', nodes_of(['ShaderNodeRGBCurve', 'ShaderNodeValToRGB', 'ShaderNodeFloatCurve']), home)), ('nodes_curves2', ed('ShaderNodeTree', nodes_of(['ShaderNodeVectorCurve', 'ShaderNodeRGB', 'ShaderNodeNormal']), home)),
     ('props_mod', ed('PROPERTIES', props)), ('props_tex', ed('PROPERTIES', tex)), ('props_render', ed('PROPERTIES', scene)), ('image_scopes', ed('IMAGE_EDITOR', scopes, scopes2)), ('spreadsheet', ed('SPREADSHEET', sheet)), ('spreadsheet2', ed('SPREADSHEET', vcol)),
     ('outliner', ed('OUTLINER', outl)), ('prefs', ed('PREFERENCES', info)), ('text', ed('TEXT_EDITOR', info)), ('clip_view', (lambda: (setattr(area(), 'type', 'VIEW_3D'), clean('SOLID', overlays=True), O.curve.primitive_bezier_circle_add(), O.object.mode_set(mode='EDIT')), lambda: at(O.view3d.clip_border, xmin=400, xmax=900, ymin=150, ymax=450)))])
