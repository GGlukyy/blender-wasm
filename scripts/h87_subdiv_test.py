# H87: GPU (OpenSubdiv compute) vs CPU subdivision must look the same. Each step draws the scene with use_gpu_subdivision off, then on
# ("OPS shot cpu_<step>" / "gpu_<step>"), the shell compares the pictures.
import bpy, sys, traceback
from mathutils import Quaternion
def out(*a): print(*a); sys.stdout.flush()
P = bpy.context.preferences.system
def win(): return bpy.context.window_manager.windows[0]
def area(): return max(win().screen.areas, key=lambda a: a.width * a.height)
def ov(**k):
    a = area(); return bpy.context.temp_override(window=win(), area=a, region=[r for r in a.regions if r.type == 'WINDOW'][0], **k)
def clean():
    if bpy.context.view_layer.objects.active and bpy.context.view_layer.objects.active.mode != 'OBJECT':
        with ov(): bpy.ops.object.mode_set(mode='OBJECT')
    for o in list(bpy.data.objects):
        if o.type not in {'LIGHT', 'CAMERA'}: bpy.data.objects.remove(o)
    s = area().spaces.active; s.shading.type = 'SOLID'; s.shading.color_type = 'MATERIAL'; s.overlay.show_wireframes = False; s.overlay.show_overlays = True
    s.shading.show_xray = False; s.region_3d.view_perspective = 'PERSP'; s.region_3d.view_rotation = Quaternion((0.78, 0.45, 0.2, 0.38)).normalized()
    s.region_3d.view_location = (0, 0, 0); s.region_3d.view_distance = 6
def monkey(levels=2, smooth=True, **mod):
    clean()
    with ov(): bpy.ops.mesh.primitive_monkey_add(size=2.6)
    o = bpy.context.view_layer.objects.active
    if smooth: o.data.shade_smooth()
    else: o.data.shade_flat()
    m = o.modifiers.new('sub', 'SUBSURF'); m.levels = levels
    for k, v in mod.items(): setattr(m, k, v)
    return o
def mat(name, col, tex=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.diffuse_color = col; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = col
    if tex:
        im = bpy.data.images.new('grid', 256, 256); im.generated_type = 'COLOR_GRID'; t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = im
        m.node_tree.links.new(t.outputs[0], b.inputs['Base Color']); m.node_tree.nodes.active = t
    return m
def mode(o, m):
    with ov(active_object=o, object=o): bpy.ops.object.mode_set(mode=m)
def sel(o, f):
    import bmesh
    b = bmesh.from_edit_mesh(o.data); b.faces.ensure_lookup_table(); f(b); bmesh.update_edit_mesh(o.data)
def s_smooth(): monkey()
def s_flat(): monkey(smooth=False)
def s_simple(): monkey(subdivision_type='SIMPLE', levels=2)
def s_level4(): monkey(levels=4)
def s_wire(): monkey(); area().spaces.active.overlay.show_wireframes = True
def s_optimal_off(): monkey(show_only_control_edges=False); area().spaces.active.overlay.show_wireframes = True
def s_wireshade(): monkey(); area().spaces.active.shading.type = 'WIREFRAME'
def s_xray(): monkey(); area().spaces.active.shading.show_xray = True
def s_crease():
    o = monkey(); a = o.data.attributes.new('crease_edge', 'FLOAT', 'EDGE')
    for i, d in enumerate(a.data): d.value = 1.0 if i % 7 == 0 else 0.0
def s_mats():
    o = monkey()
    for i, c in enumerate([(1, .1, .1, 1), (.1, 1, .1, 1), (.1, .2, 1, 1)]): o.data.materials.append(mat('m%d' % i, c))
    for i, p in enumerate(o.data.polygons): p.material_index = i % 3
def s_flat_mix():
    o = monkey()
    for i, p in enumerate(o.data.polygons): p.use_smooth = i % 2 == 0
def s_uvtex():
    o = monkey(); o.data.materials.append(mat('t', (1, 1, 1, 1), True)); area().spaces.active.shading.color_type = 'TEXTURE'
def s_vcol():
    o = monkey(); a = o.data.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
    for i, d in enumerate(a.data): d.color = ((i % 5) / 4, (i % 3) / 2, (i % 2), 1)
    area().spaces.active.shading.color_type = 'VERTEX'
def s_eevee():
    o = monkey(); o.data.materials.append(mat('t', (1, 1, 1, 1), True)); area().spaces.active.shading.type = 'MATERIAL'
def s_eevee_mats(): s_mats(); area().spaces.active.shading.type = 'MATERIAL'
def s_loose():
    o = monkey(); me = o.data; n = len(me.vertices); me.vertices.add(4)
    for i, c in enumerate([(2, 0, 0), (2, 1, 0), (2, 1, 1), (2.4, 1, 1)]): me.vertices[n + i].co = c
    e = len(me.edges); me.edges.add(3)
    for i in range(3): me.edges[e + i].vertices = (n + i, n + i + 1)
    me.update(); area().spaces.active.overlay.show_wireframes = True
def s_ngon():
    clean()
    with ov(): bpy.ops.mesh.primitive_cylinder_add(vertices=9, radius=1.3)
    o = bpy.context.view_layer.objects.active; o.modifiers.new('s', 'SUBSURF').levels = 3; o.data.shade_smooth()
def s_open():
    import bmesh
    o = monkey(); b = bmesh.new(); b.from_mesh(o.data); b.faces.ensure_lookup_table()
    bmesh.ops.delete(b, geom=[f for i, f in enumerate(b.faces) if i % 9 == 0], context='FACES'); b.to_mesh(o.data); b.free()
def s_edit(): mode(monkey(show_on_cage=False), 'EDIT')
def s_edit_oncage(): mode(monkey(show_on_cage=True), 'EDIT')
def s_edit_noedit(): mode(monkey(show_in_editmode=False), 'EDIT')
def s_edit_facesel():
    o = monkey(); mode(o, 'EDIT'); bpy.context.tool_settings.mesh_select_mode = (False, False, True)
    def f(b):
        for i, p in enumerate(b.faces): p.select_set(i % 4 == 0)
    sel(o, f)
def s_edit_hide():
    o = monkey(); mode(o, 'EDIT')
    def f(b):
        for i, p in enumerate(b.faces): p.hide_set(i % 5 == 0)
    sel(o, f)
def s_weight():
    o = monkey(); g = o.vertex_groups.new(name='g')
    for v in o.data.vertices: g.add([v.index], max(.05, min(1, v.co.x + .5)), 'REPLACE')   # not 0: desktop's GPU path mixes the -1 'zero weight' marker (extract_weights), CPU does not
    mode(o, 'WEIGHT_PAINT')
def s_vpaint(): s_vcol(); mode(bpy.context.view_layer.objects.active, 'VERTEX_PAINT')
def first(o, name):
    with ov(active_object=o, object=o): bpy.ops.object.modifier_move_to_index(modifier=name, index=0)
def s_mirror_before(): o = monkey(); m = o.modifiers.new('mir', 'MIRROR'); m.use_axis = (False, False, True); first(o, 'mir')
def s_after(): o = monkey(); o.modifiers.new('c', 'CAST').factor = 0.4   # a modifier after Subsurf: always CPU
def s_two_objects():
    o = monkey(); c = o.copy(); c.location = (2.4, 0, 0); c.scale = (.5, .5, .5); bpy.context.collection.objects.link(c)
def s_rig():
    o = monkey(levels=1); a = bpy.data.armatures.new('A'); r = bpy.data.objects.new('Rig', a); bpy.context.collection.objects.link(r)
    bpy.context.view_layer.objects.active = r; mode(r, 'EDIT'); b = a.edit_bones.new('B'); b.head = (0, 0, -1); b.tail = (0, 0, 1); mode(r, 'OBJECT')
    g = o.vertex_groups.new(name='B')
    for v in o.data.vertices: g.add([v.index], max(0, min(1, v.co.z * .5 + .5)), 'REPLACE')
    o.modifiers.new('arm', 'ARMATURE').object = r; bpy.context.view_layer.objects.active = o; first(o, 'arm')
    bpy.context.view_layer.objects.active = r; mode(r, 'POSE'); b = r.pose.bones['B']; b.rotation_mode = 'XYZ'; b.rotation_euler = (0.5, 0.3, 0.2)
ALL = [k[2:] for k in list(globals()) if k.startswith('s_')]
ONLY = globals().get('H87ONLY', ''); STEPS = ONLY.split(',') if ONLY else ALL
STEPS = STEPS[:1] + STEPS   # first one twice: the splash is still open in the first shot
seq = [(s, p) for s in STEPS for p in ('cpu', 'gpu')]; st = {'i': 0, 'ph': 0}
def tick():
    if st['i'] >= len(seq): out('OPS_DONE'); return None
    s, p = seq[st['i']]
    try:
        if st['ph'] == 0:
            P.use_gpu_subdivision = p == 'gpu'
            if p == 'cpu': globals()['s_' + s]()
            else:
                for o in bpy.data.objects:
                    if o.type == 'MESH': o.data.update_tag()
            bpy.context.view_layer.update(); area().tag_redraw(); st['ph'] = 1; return (25.0 if p == 'cpu' else 10.0) if 'eevee' in s else 1.2   # cpu = first shot: shader compile + samples, slow on a loaded PC
        out('OPS shot %s_%s' % (p, s)); st['ph'] = 0; st['i'] += 1; return 1.0
    except Exception as e:
        traceback.print_exc(); out('OPS ERR', s, p, repr(e)); st['ph'] = 0; st['i'] += 1; return 0.5
bpy.app.timers.register(tick, first_interval=1.0)
