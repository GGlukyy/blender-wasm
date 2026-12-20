# H84: web saves .blend files → desktop Blender must open them with the same data.
# Web (ops_test.mjs): build scenes, save, reopen on web, print "OPS w2d <tag> ..." reports + the file as base64 chunks.
# Desktop (W2D_DESK=<dir>): open every <dir>/*.blend, print the same report (web2desk_win.sh diffs both).
import bpy, os, sys, base64, glob
def out(*a): print(*a); sys.stdout.flush()
D = os.environ.get('W2D_DIR', '/tmp/w2d')

def clear():
    # read_homefile in a timer breaks the context (LESSONS) → delete by hand
    for c in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.curves, bpy.data.armatures,
              bpy.data.actions, bpy.data.cameras, bpy.data.lights, bpy.data.node_groups, bpy.data.grease_pencils):
        [c.remove(x) for x in list(c)]

def scene_all():
    """Every common ID type + scene settings that live behind Scene.customdata_mask."""
    clear(); sc = bpy.context.scene
    bpy.ops.mesh.primitive_monkey_add(); o = bpy.context.view_layer.objects.active; o.name = 'Opice'
    o.modifiers.new('sub', 'SUBSURF').levels = 1; o.modifiers.new('bev', 'BEVEL').width = 0.03
    o.shape_key_add(name='Basis'); k = o.shape_key_add(name='Up'); k.data[0].co.z += 0.5; k.value = 0.3
    o.data.uv_layers.new(name='UV2'); o.data.attributes.new('w', 'FLOAT', 'POINT').data[3].value = 0.75
    o.location = (1.25, -0.5, 0.125); o.keyframe_insert('location', frame=1); o.location.x = 3.0; o.keyframe_insert('location', frame=40)
    im = bpy.data.images.new('Tex', 16, 16); im.pixels = [0.2, 0.4, 0.6, 1.0] * 256; im.pack()
    mat = bpy.data.materials.new('M'); mat.use_nodes = True; nt = mat.node_tree
    n = nt.nodes.new('ShaderNodeTexImage'); n.image = im; nt.links.new(n.outputs[0], nt.nodes['Principled BSDF'].inputs[0])
    nt.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.33; o.data.materials.append(mat)
    bpy.ops.object.text_add(location=(0, 3, 0)); bpy.context.view_layer.objects.active.data.body = 'žluťoučký kůň'
    bpy.ops.curve.primitive_bezier_circle_add(location=(-3, 0, 0))
    bpy.ops.object.camera_add(location=(0, -8, 2)); sc.camera = bpy.context.view_layer.objects.active
    bpy.ops.object.light_add(type='AREA', location=(2, 2, 4)); bpy.context.view_layer.objects.active.data.energy = 321.0
    bpy.ops.object.empty_add(location=(0, 0, 3))
    bpy.ops.object.grease_pencil_add(type='STROKE', location=(0, 0, -3))
    g = bpy.data.node_groups.new('GN', 'GeometryNodeTree')
    g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    gi = g.nodes.new('NodeGroupInput'); go = g.nodes.new('NodeGroupOutput'); g.links.new(gi.outputs[0], go.inputs[0])
    bpy.ops.mesh.primitive_cube_add(location=(3, 3, 0)); c = bpy.context.view_layer.objects.active; c.modifiers.new('gn', 'NODES').node_group = g
    col = bpy.data.collections.new('Extra'); sc.collection.children.link(col)
    # settings stored after customdata_mask in Scene (wrong offsets = garbage here)
    sc.view_settings.view_transform = 'Filmic' if 'Filmic' in [i.identifier for i in sc.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Standard'
    sc.view_settings.look = 'None'; sc.view_settings.exposure = 0.5; sc.view_settings.gamma = 1.25
    sc.render.resolution_x = 1234; sc.render.resolution_y = 567; sc.frame_end = 77; sc.render.fps = 30
    sc.unit_settings.system = 'IMPERIAL'; sc.unit_settings.scale_length = 0.5
    if not sc.rigidbody_world: bpy.ops.rigidbody.world_add()
    sc.rigidbody_world.substeps_per_frame = 7
    sc.view_layers[0].name = 'VL_main'

def ctx(ob, sel):
    """Explicit context: web runs this from a timer (no active object/area in bpy.context)."""
    kw = dict(active_object=ob, object=ob, selected_objects=sel, selected_editable_objects=sel)
    w = bpy.context.window_manager.windows[0] if bpy.context.window_manager.windows else None
    if w:
        kw['window'] = w
        for ar in w.screen.areas:
            if ar.type == 'VIEW_3D':
                kw.update(area=ar, region=[r for r in ar.regions if r.type == 'WINDOW'][0])
    return bpy.context.temp_override(**kw)

def scene_character():
    """Lukáš-like character: armature + skinned mesh + materials + packed image."""
    clear(); col = bpy.context.scene.collection; vl = bpy.context.view_layer
    arm = bpy.data.objects.new('Rig', bpy.data.armatures.new('Rig')); col.objects.link(arm)
    vl.objects.active = arm
    with ctx(arm, [arm]):
        bpy.ops.object.mode_set(mode='EDIT')
        eb = arm.data.edit_bones
        b1 = eb.new('Root'); b1.head = (0, 0, 0); b1.tail = (0, 0, 1)
        b2 = eb.new('Spine'); b2.head = (0, 0, 1); b2.tail = (0, 0, 2); b2.parent = b1
        b3 = eb.new('Head'); b3.head = (0, 0, 2); b3.tail = (0, 0, 2.6); b3.parent = b2
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, depth=2.6, location=(0, 0, 1.3))
    body = [o for o in bpy.data.objects if o.type == 'MESH'][0]; body.name = 'Body'
    vl.objects.active = body
    with ctx(body, [body]):
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.subdivide(number_cuts=4)
        bpy.ops.object.mode_set(mode='OBJECT')
    body.select_set(True); arm.select_set(True); vl.objects.active = arm
    with ctx(arm, [body, arm]):
        bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    for i, nm in enumerate(('Skin', 'Cloth')):
        m = bpy.data.materials.new(nm); m.use_nodes = True; m.diffuse_color = (0.1 * i + 0.2, 0.5, 0.3, 1); body.data.materials.append(m)
    im = bpy.data.images.new('Face', 32, 32); im.pixels = [0.9, 0.7, 0.6, 1.0] * 1024; im.pack()
    bpy.data.materials['Skin'].node_tree.nodes.new('ShaderNodeTexImage').image = im
    pb = arm.pose.bones['Head']; pb.rotation_mode = 'XYZ'; pb.rotation_euler = (0.2, 0, 0); pb.keyframe_insert('rotation_euler', frame=1)
    pb.rotation_euler = (-0.3, 0, 0.1); pb.keyframe_insert('rotation_euler', frame=24)

def scene_rich():
    """A1: shape keys + driver + Geometry Nodes modifier + custom properties."""
    clear(); bpy.ops.mesh.primitive_cube_add(); o = bpy.context.view_layer.objects.active; o.name = 'Rich'
    o.shape_key_add(name='Basis'); k = o.shape_key_add(name='Tall'); k.data[0].co.z += 1.0; k.value = 0.4
    o['web_prop'] = 7; o.data['mesh_prop'] = 'hello'; bpy.context.scene['scene_prop'] = 2.5
    fc = o.driver_add('location', 2); fc.driver.expression = 'frame * 0.1'
    g = bpy.data.node_groups.new('GNweb', 'GeometryNodeTree')
    g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    i = g.nodes.new('NodeGroupInput'); oo = g.nodes.new('NodeGroupOutput'); t = g.nodes.new('GeometryNodeTransform')
    g.links.new(i.outputs[0], t.inputs[0]); g.links.new(t.outputs[0], oo.inputs[0])
    o.modifiers.new('GN', 'NODES').node_group = g

def report(tag):
    d = bpy.data; sc = bpy.context.scene
    cnt = ' '.join('%s=%d' % (n, len(getattr(d, n))) for n in ('objects', 'meshes', 'materials', 'images', 'armatures', 'actions', 'curves', 'cameras', 'lights', 'node_groups', 'collections', 'grease_pencils', 'scenes', 'worlds'))
    v = sum(len(m.vertices) for m in d.meshes); f = sum(len(m.polygons) for m in d.meshes)
    bones = sum(len(a.bones) for a in d.armatures)
    vg = sum(len(o.vertex_groups) for o in d.objects)
    keys = sum(len(fc.keyframe_points) for a in d.actions for fc in getattr(a, 'fcurves', [])) if d.actions and hasattr(d.actions[0], 'fcurves') else \
        sum(len(fc.keyframe_points) for a in d.actions for l in a.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves)
    mods = sorted('%s:%s' % (o.name, ','.join(m.type for m in o.modifiers)) for o in d.objects if o.modifiers)
    loc = sorted('%s:%.3f,%.3f,%.3f' % (o.name, *o.location) for o in d.objects)
    px = ['%s:%s:%s' % (i.name, i.packed_file is not None, [round(x, 2) for x in i.pixels[:4]]) for i in d.images if i.has_data or i.packed_file]
    vs = sc.view_settings
    st = 'vt=%s look=%s exp=%.2f gam=%.2f disp=%s res=%dx%d fe=%d fps=%d unit=%s/%.2f rbw=%s vl=%s cam=%s eng=%s' % (
        vs.view_transform, vs.look, vs.exposure, vs.gamma, sc.display_settings.display_device, sc.render.resolution_x,
        sc.render.resolution_y, sc.frame_end, sc.render.fps, sc.unit_settings.system, sc.unit_settings.scale_length,
        sc.rigidbody_world.substeps_per_frame if sc.rigidbody_world else None, [l.name for l in sc.view_layers],
        sc.camera.name if sc.camera else None, sc.render.engine)
    out('OPS w2d', tag, cnt, 'v=%d f=%d bones=%d vg=%d keys=%d' % (v, f, bones, vg, keys))
    out('OPS w2d', tag, 'mods', mods)
    out('OPS w2d', tag, 'loc', loc)
    out('OPS w2d', tag, 'img', px, [o.data.body for o in d.objects if o.type == 'FONT'])
    out('OPS w2d', tag, 'scene', st)
    sk = sorted('%s:%s' % (o.name, ','.join('%s=%.2f' % (b.name, b.value) for b in o.data.shape_keys.key_blocks)) for o in d.objects if o.type == 'MESH' and o.data.shape_keys)
    dr = sorted('%s:%s' % (o.name, ','.join('%s[%d]=%s' % (f.data_path, f.array_index, f.driver.expression) for f in o.animation_data.drivers)) for o in d.objects if o.animation_data and o.animation_data.drivers)
    cp = sorted('%s:%s' % (x.name, {k: (x[k] if isinstance(x[k], (int, float, str)) else '?') for k in x.keys()}) for x in list(d.objects) + list(d.meshes) + list(d.scenes) if x.keys())
    out('OPS w2d', tag, 'extra', sk, dr, cp)

def dump(tag, p):
    b = base64.b64encode(open(p, 'rb').read()).decode(); n = 30000
    for i in range(0, len(b), n):
        out('OPS w2db', tag, i // n, b[i:i + n])
    out('OPS w2db', tag, 'end', len(b))

def run():
    os.makedirs(D, exist_ok=True)
    V = [('default', None, dict(compress=False)), ('default_z', None, dict(compress=True)),
         ('all', scene_all, dict(compress=False)), ('all_z', None, dict(compress=True)),
         ('character', scene_character, dict(compress=True)),
         ('char_copy', None, dict(copy=True)), ('char_resave', None, dict(resave=True)),
         ('rich', scene_rich, dict(compress=True))]
    for tag, build, kw in V:
        try:
            if build: build()
            p = '%s/%s.blend' % (D, tag)
            if kw.get('copy'):   # A1: File > Save Copy (current file stays the old one)
                bpy.ops.wm.save_as_mainfile(filepath=p, **kw)
            elif kw.get('resave'):   # A1: Ctrl+S on an already saved file after an edit (writes x.blend@ → rename, keeps .blend1)
                bpy.ops.wm.save_as_mainfile(filepath=p); bpy.data.objects[0].location.x += 1.5; bpy.ops.wm.save_mainfile()
            else:
                bpy.ops.wm.save_as_mainfile(filepath=p, **kw)
            bpy.ops.wm.open_mainfile(filepath=p); report(tag); dump(tag, p)
        except Exception as e: out('OPS w2d', tag, 'ERR', str(e).strip()[:120])
    out('OPS_DONE')

def run_old():
    # OLD = {tag: base64} prepended by web2desk_old_win.sh: files saved by an OLD web build (implicit Scene padding)
    for tag, b in sorted(OLD.items()):
        try:
            p = '%s/old_%s.blend' % (D, tag); os.makedirs(D, exist_ok=True); open(p, 'wb').write(base64.b64decode(b))
            bpy.ops.wm.open_mainfile(filepath=p); report(tag)
        except Exception as e: out('OPS w2d', tag, 'ERR', str(e).strip()[:120])
    out('OPS_DONE')

if 'OLD' in globals(): bpy.app.timers.register(lambda: run_old(), first_interval=1.0)
elif os.environ.get('W2D_DESK'):
    # desktop: one file per process (blender -b file --python this)
    report(os.path.splitext(os.path.basename(bpy.data.filepath))[0])
elif os.environ.get('W2D_LOCAL'): run()  # desktop self-check of the scene builders
else: bpy.app.timers.register(lambda: run(), first_interval=1.0)
