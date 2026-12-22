# A1 matrix, desktop part 1: a small project like a real one (A1_DIR): scene.blend + lib/props.blend (linked object, collection
# instance, library override) + tex/ (relative image, UDIM, sequence) + baked caches on disk + data that a lossy save would drop.
import bpy, os, math, random
D = os.environ['A1_DIR']; O = bpy.ops; C = bpy.context; d = bpy.data
for s in ('lib', 'tex', 'snd'): os.makedirs(D + '/' + s, exist_ok=True)
def png(name, col, n=8):
    im = d.images.new('_t', n, n); im.pixels = list(col) * (n * n); im.filepath_raw = D + '/tex/' + name; im.file_format = 'PNG'; im.save(); d.images.remove(im)
png('wood.png', (.5, .3, .1, 1)); png('skin.1001.png', (.9, .1, .1, 1)); png('skin.1002.png', (.1, .9, .1, 1))
for i in range(1, 4): png('seq_%03d.png' % i, (i / 4, 0, 0, 1))
import wave
w = wave.open(D + '/snd/beep.wav', 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(b'\x00\x10' * 4000); w.close()
def clear():
    O.wm.read_homefile(use_factory_startup=True, use_empty=True)
def mat(name, img=None):
    m = d.materials.new(name); m.use_nodes = True
    if img: n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = img; m.node_tree.links.new(n.outputs[0], m.node_tree.nodes['Principled BSDF'].inputs[0])
    return m
# --- library
clear(); C.scene.name = 'LibScene'
O.mesh.primitive_monkey_add(); o = C.object; o.name = 'LibMonkey'; o.data.materials.append(mat('LibMat', d.images.load(D + '/tex/wood.png')))
col = d.collections.new('LibRig'); C.scene.collection.children.link(col)
O.object.armature_add(); a = C.object; a.name = 'LibArm'; col.objects.link(a); C.scene.collection.objects.unlink(a)
O.mesh.primitive_cube_add(); c = C.object; c.name = 'LibCube'; c.parent = a; col.objects.link(c); C.scene.collection.objects.unlink(c)
O.wm.save_as_mainfile(filepath=D + '/lib/props.blend'); O.file.make_paths_relative(); O.wm.save_mainfile()
# --- main file
clear(); sc = C.scene; sc.name = 'Main'; O.wm.save_as_mainfile(filepath=D + '/scene.blend')
with d.libraries.load(D + '/lib/props.blend', link=True, relative=True) as (a, b): b.objects = ['LibMonkey']; b.collections = ['LibRig']
sc.collection.objects.link(d.objects['LibMonkey']); e = d.objects.new('RigInst', None); e.instance_type = 'COLLECTION'; e.instance_collection = d.collections['LibRig']; e.location = (4, 0, 0); sc.collection.objects.link(e)
ov = d.collections['LibRig'].override_hierarchy_create(sc, C.view_layer); [x for x in ov.all_objects if x.type == 'ARMATURE'][0].location = (0, 5, 1)
# materials + images: relative, UDIM, sequence, packed, painted (dirty, never saved)
im = d.images.load(D + '/tex/wood.png'); ud = d.images.load(D + '/tex/skin.1001.png'); ud.source = 'TILED'; ud.filepath = D + '/tex/skin.<UDIM>.png'
if len(ud.tiles) < 2: ud.tiles.new(1002)
sq = d.images.load(D + '/tex/seq_001.png'); sq.source = 'SEQUENCE'; pk = d.images.new('Packed', 16, 16, float_buffer=True); pk.pixels = [.25, 2.5, .75, 1] * 256; pk.pack()
gen = d.images.new('Gen', 32, 32); gen.generated_type = 'UV_GRID'
mats = [mat('MWood', im), mat('MUdim', ud), mat('MSeq', sq), mat('MPack', pk), mat('MGen', gen)]
mats[2].node_tree.nodes['Image Texture'].image_user.frame_duration = 3
# mesh with every kind of layer
O.mesh.primitive_grid_add(x_subdivisions=12, y_subdivisions=12); g = C.object; g.name = 'Layers'; me = g.data
for m in mats: me.materials.append(m)
random.seed(3)
for p in me.polygons: p.material_index = p.index % 5; p.use_smooth = p.index % 2 == 0
for n, t, dom in (('f', 'FLOAT', 'POINT'), ('v', 'FLOAT_VECTOR', 'CORNER'), ('c', 'FLOAT_COLOR', 'POINT'), ('b', 'BYTE_COLOR', 'CORNER'), ('i', 'INT', 'FACE'), ('bo', 'BOOLEAN', 'EDGE'), ('q', 'QUATERNION', 'POINT'), ('i8', 'INT8', 'POINT'), ('i2', 'INT32_2D', 'POINT'), ('crease_edge', 'FLOAT', 'EDGE'), ('bevel_weight_vert', 'FLOAT', 'POINT')):
    at = me.attributes.new(n, t, dom)
    for k, x in enumerate(at.data):
        if t in ('FLOAT', 'INT', 'INT8'): x.value = (k % 7) if t != 'FLOAT' else k * .01 % 1
        elif t == 'BOOLEAN': x.value = k % 3 == 0
        elif 'COLOR' in t: x.color = (k % 5 / 5, .5, .25, 1)
        elif t == 'FLOAT_VECTOR': x.vector = (k, .5, -k)
        elif t == 'INT32_2D': x.value = (k, -k)
        else: x.value = (1, 0, 0, k * .001)
me.normals_split_custom_set([(0, math.sin(l.index), math.cos(l.index)) for l in me.loops])
vg = g.vertex_groups.new(name='Half'); vg.add(list(range(80)), .5, 'REPLACE'); g.vertex_groups.new(name='Empty').lock_weight = True
g.shape_key_add(name='Basis'); k = g.shape_key_add(name='Wave'); k.vertex_group = 'Half'; k.slider_max = 2
for i, x in enumerate(k.data): x.co.z = math.sin(i)
k.value = .5; k.driver_add('value').driver.expression = 'frame/100'
# multires sculpt data, custom props with UI data, asset, constraint, modifiers
O.mesh.primitive_cube_add(location=(0, -4, 0)); mr = C.object; mr.name = 'Multires'; mr.modifiers.new('MR', 'MULTIRES')
for _ in range(3): O.object.multires_subdivide(modifier='MR')
O.object.multires_base_apply(modifier='MR')
mr['num'] = 1.5; mr.id_properties_ui('num').update(min=0, max=3, description='hi'); mr['arr'] = [1, 2, 3]; mr['grp'] = {'a': 1, 'b': 'x'}; mr['ref'] = g; mr['b'] = True
g.asset_mark(); g.asset_data.author = 'me'; g.asset_data.tags.new('t1'); g.asset_generate_preview()
cn = mr.constraints.new('CHILD_OF'); cn.target = g; cn.influence = .3
for t in ('BEVEL', 'ARRAY', 'MIRROR', 'SOLIDIFY', 'BOOLEAN', 'SUBSURF', 'WEIGHTED_NORMAL'):
    try: mr.modifiers.new(t, t)
    except Exception: pass
mr.modifiers['BOOLEAN'].object = g if 'BOOLEAN' in mr.modifiers else None
# armature with NLA, bone collections, IK, pose library-ish action, custom shape
O.object.armature_add(enter_editmode=True, location=(-4, 0, 0)); ar = C.object; ar.name = 'Rig'
for i in range(3): O.armature.extrude_forked(TRANSFORM_OT_translate={'value': (0, 0, 1)})
O.object.mode_set(mode='POSE'); pb = ar.pose.bones[-1]; ik = pb.constraints.new('IK'); ik.target = e; ik.chain_count = 2; pb.custom_shape = mr; pb.lock_rotation[1] = True; pb['ctl'] = .5
bc = ar.data.collections.new('Ctl'); bc.assign(pb.bone); bc.is_visible = False
for f in (1, 20): ar.pose.bones[0].rotation_quaternion = (1, f * .01, 0, 0); ar.pose.bones[0].keyframe_insert('rotation_quaternion', frame=f)
act = ar.animation_data.action; tr = ar.animation_data.nla_tracks.new(); st = tr.strips.new('S1', 5, act); st.blend_type = 'COMBINE'; st.scale = 1.5; ar.animation_data.action = None
O.object.mode_set(mode='OBJECT')
# f-curve modifiers, markers, texts, curves, GP, lattice, metaball, speaker, volume-less, light probe
e.keyframe_insert('location', frame=1); e.location.x = 9; e.keyframe_insert('location', frame=30)
fc = e.animation_data.action.layers[0].strips[0].channelbags[0].fcurves[0]; fc.modifiers.new('NOISE').strength = .2; fc.keyframe_points[0].interpolation = 'ELASTIC'
sc.timeline_markers.new('Go', frame=12); t = d.texts.new('note.py'); t.write('print("žluťoučký")\n# řádek 2\n'); t.use_module = True
O.curve.primitive_nurbs_path_add(); O.curve.primitive_bezier_curve_add(location=(0, 6, 0)); C.object.data.bevel_depth = .1; C.object.data.splines[0].bezier_points[1].radius = .3
O.object.text_add(); C.object.data.body = 'Příliš žluťoučký kůň'; C.object.data.extrude = .1
O.object.add(type='LATTICE'); C.object.data.points_u = 4; O.object.metaball_add(type='CAPSULE'); O.object.speaker_add(); C.object.data.sound = d.sounds.load(D + '/snd/beep.wav')
O.object.grease_pencil_add(type='MONKEY', location=(0, 0, 5)); O.object.light_add(type='SPOT'); C.object.data.spot_size = .7; O.object.camera_add(); sc.camera = C.object; C.object.data.dof.use_dof = True
O.object.empty_add(type='IMAGE'); C.object.data = im; C.object.empty_image_offset = (-.2, .1)
# geometry nodes with a baked simulation on disk, cloth with a disk cache
ng = d.node_groups.new('Sim', 'GeometryNodeTree'); ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); v = ng.interface.new_socket('Amount', in_out='INPUT', socket_type='NodeSocketFloat'); v.default_value = .2; v.min_value = -1; ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
N = ng.nodes; gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput'); si = N.new('GeometryNodeSimulationInput'); so = N.new('GeometryNodeSimulationOutput'); si.pair_with_output(so); sp = N.new('GeometryNodeSetPosition'); sp.inputs['Offset'].default_value = (0, 0, .1)
L = ng.links; L.new(gi.outputs[0], si.inputs['Geometry']); L.new(si.outputs['Geometry'], sp.inputs[0]); L.new(sp.outputs[0], so.inputs['Geometry']); L.new(so.outputs['Geometry'], go.inputs[0]); fr = N.new('NodeFrame'); fr.label = 'Rám'; sp.parent = fr
O.mesh.primitive_cube_add(location=(6, 6, 0)); s = C.object; s.name = 'SimCube'; mo = s.modifiers.new('Sim', 'NODES'); mo.node_group = ng; sc.frame_end = 10
O.mesh.primitive_plane_add(location=(9, 9, 2)); cl = C.object; cl.name = 'Cloth'; O.object.mode_set(mode='EDIT'); O.mesh.subdivide(number_cuts=6); O.object.mode_set(mode='OBJECT'); cm = cl.modifiers.new('Cloth', 'CLOTH'); cm.point_cache.use_disk_cache = True; cm.point_cache.frame_end = 10
# scene settings, view layers, compositor, sequencer, world
sc.render.resolution_x = 321; sc.render.film_transparent = True; sc.unit_settings.scale_length = .01; vl = sc.view_layers.new('Second'); vl.use_pass_z = True; sc.eevee.taa_render_samples = 7
sc2 = d.scenes.new('Edit'); sc2.background_set = sc; se = sc2.sequence_editor_create(); q = se.strips.new_image('pic', D + '/tex/wood.png', 1, 1); q.blend_alpha = .5; se.strips.new_sound('snd', D + '/snd/beep.wav', 2, 5); se.strips.new_effect('col', 'COLOR', 3, 1, length=20).color = (1, .5, 0)
cn = d.node_groups.new('Comp', 'CompositorNodeTree'); cn.nodes.new('CompositorNodeBlur'); sc.compositing_node_group = cn
sc.world = d.worlds.new('W'); sc.world.use_nodes = True; sc.world.node_tree.nodes['Background'].inputs[1].default_value = 3
C.view_layer.objects.active = mr; g.hide_set(True); cl.hide_render = True
O.file.make_paths_relative(); O.wm.save_mainfile()
for ob in (s, cl): ob.select_set(True)
O.object.simulation_nodes_cache_bake(selected=False); O.ptcache.bake_all(bake=True); O.wm.save_mainfile()
print('A1_BUILT', len(d.objects), len(d.libraries), sorted(os.listdir(D)))
