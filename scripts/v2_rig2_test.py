# Lov chyb (29. 11.): animace/rig bez UI — constraints, driver, shape keys, lattice, armatura s auto vahami, NLA,
# particles (emitter + hair), curve → mesh. Výsledné vyhodnocené pozice/počty = desktop 5.3.0 (DESK=1 → scripts/v2_rig2_desk.txt).
import bpy, sys, math
def out(*a): print(*a); sys.stdout.flush()
def r3(v): return tuple(round(x, 3) + 0.0 for x in v)  # +0.0: -0.0 → 0.0
def wipe():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for c in (bpy.data.meshes, bpy.data.armatures, bpy.data.lattices, bpy.data.curves, bpy.data.actions, bpy.data.particles):
        for d in list(c): c.remove(d)
def ev(o):
    dg = bpy.context.evaluated_depsgraph_get(); return o.evaluated_get(dg)
def bbox_c(o):
    e = ev(o); me = e.to_mesh(); vs = [e.matrix_world @ v.co for v in me.vertices]; n = len(vs)
    c = tuple(sum(v[i] for v in vs) / n for i in range(3)); mx = tuple(max(v[i] for v in vs) for i in range(3)); e.to_mesh_clear()
    return n, r3(c), r3(mx)
def case(name, fn):
    try: out('OPS v2rig', name, fn())
    except Exception as e: out('OPS v2rig', name, 'ERR', type(e).__name__, str(e)[:60])
sc = bpy.context.scene

def constraints():
    wipe()
    bpy.ops.mesh.primitive_cube_add(location=(3, 0, 0)); tgt = bpy.context.object; tgt.name = 'T'
    bpy.ops.object.empty_add(location=(0, 0, 0)); e = bpy.context.object
    c = e.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    bpy.ops.object.empty_add(location=(0, 2, 0)); f = bpy.context.object
    cf = f.constraints.new('CHILD_OF'); cf.target = tgt
    bpy.ops.object.empty_add(location=(0, 0, 5)); g = bpy.context.object
    cl = g.constraints.new('LIMIT_DISTANCE'); cl.target = tgt; cl.distance = 1.0; cl.limit_mode = 'LIMITDIST_OUTSIDE'
    bpy.ops.object.empty_add(location=(1, 1, 1)); h = bpy.context.object
    cc = h.constraints.new('COPY_LOCATION'); cc.target = tgt; cc.use_offset = True
    tgt.location = (3, 1, 2); tgt.rotation_euler = (0, 0, math.radians(30)); bpy.context.view_layer.update()
    return [r3(ev(o).matrix_world.to_euler()) if o is e else r3(ev(o).matrix_world.translation) for o in (e, f, g, h)]

def driver():
    wipe()
    bpy.ops.mesh.primitive_cube_add(); a = bpy.context.object; a.name = 'A'
    bpy.ops.mesh.primitive_cube_add(location=(0, 3, 0)); b = bpy.context.object
    d = b.driver_add('location', 2).driver; d.type = 'SCRIPTED'
    v = d.variables.new(); v.name = 'x'; v.targets[0].id = a; v.targets[0].data_path = 'location.x'
    d.expression = 'x * 2 + sin(x)'
    d2 = b.driver_add('scale', 0).driver; d2.type = 'AVERAGE'
    v2 = d2.variables.new(); v2.type = 'TRANSFORMS'; v2.targets[0].id = a; v2.targets[0].transform_type = 'ROT_Z'
    a.location.x = 1.5; a.rotation_euler.z = 0.7; bpy.context.view_layer.update(); sc.frame_set(sc.frame_current)
    return r3((ev(b).location.z, ev(b).scale.x))

def shapekeys():
    wipe()
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8); o = bpy.context.object
    o.shape_key_add(name='Basis'); k = o.shape_key_add(name='Up'); k2 = o.shape_key_add(name='Wide', from_mix=False)
    for p in k.data: p.co.z += 1.0
    for p in k2.data: p.co.x *= 2.0
    k.value = 0.5; k2.value = 0.25; k2.relative_key = k
    k.keyframe_insert('value', frame=1); k.value = 1.0; k.keyframe_insert('value', frame=11)
    sc.frame_set(6)
    return bbox_c(o)

def lattice():
    wipe()
    bpy.ops.mesh.primitive_cube_add(); o = bpy.context.object
    bpy.ops.object.modifier_add(type='SUBSURF'); o.modifiers[-1].levels = 2
    bpy.ops.object.add(type='LATTICE'); L = bpy.context.object; L.scale = (1.5, 1.5, 1.5)
    L.data.points_u = L.data.points_v = L.data.points_w = 3
    for p in L.data.points:
        if p.co.z > 0.1: p.co_deform.x += 0.3 * (1 if p.co.x > 0 else 0); p.co_deform.z += 0.4
    m = o.modifiers.new('L', 'LATTICE'); m.object = L
    return bbox_c(o)

def armature():
    wipe()
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, depth=4, location=(0, 0, 2)); cyl = bpy.context.object
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.subdivide(number_cuts=3); bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.armature_add(location=(0, 0, 0)); arm = bpy.context.object
    bpy.ops.object.mode_set(mode='EDIT'); b0 = arm.data.edit_bones[0]; b0.head = (0, 0, 0); b0.tail = (0, 0, 2)
    b1 = arm.data.edit_bones.new('B1'); b1.head = (0, 0, 2); b1.tail = (0, 0, 4); b1.parent = b0; b1.use_connect = True
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT'); cyl.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    arm.pose.bones['B1'].rotation_mode = 'XYZ'; arm.pose.bones['B1'].rotation_euler = (math.radians(60), 0, 0)
    bpy.context.view_layer.update()
    return (len(cyl.vertex_groups), len(cyl.data.vertices)) + bbox_c(cyl)

def nla():
    wipe()
    bpy.ops.mesh.primitive_cube_add(); o = bpy.context.object
    o.location = (0, 0, 0); o.keyframe_insert('location', frame=1); o.location = (4, 0, 0); o.keyframe_insert('location', frame=21)
    act = o.animation_data.action; tr = o.animation_data.nla_tracks.new(); st = tr.strips.new('S', 1, act)
    o.animation_data.action = None
    st.scale = 2.0; st.repeat = 1.0; st.blend_in = 5
    tr2 = o.animation_data.nla_tracks.new()
    o.location = (0, 0, 0); o.keyframe_insert('location', index=2, frame=1); o.location = (0, 0, 2); o.keyframe_insert('location', index=2, frame=41)
    a2 = o.animation_data.action; o.animation_data.action = None; s2 = tr2.strips.new('Z', 1, a2); s2.blend_type = 'ADD'; s2.influence = 0.5; s2.use_animated_influence = False
    r = []
    for f in (1, 11, 21, 31, 41): sc.frame_set(f); r.append(r3(ev(o).matrix_world.translation))
    return r

def particles():
    wipe(); sc.frame_set(1)
    bpy.ops.mesh.primitive_plane_add(size=2); o = bpy.context.object
    bpy.ops.object.particle_system_add(); ps = o.particle_systems[0].settings
    ps.count = 200; ps.frame_start = 1; ps.frame_end = 10; ps.lifetime = 50; ps.normal_factor = 2.0; ps.effector_weights.gravity = 0.5
    o.particle_systems[0].seed = 3
    for f in range(1, 21): sc.frame_set(f)
    e = ev(o); pp = e.particle_systems[0].particles
    alive = [p for p in pp if p.alive_state == 'ALIVE']
    zs = [p.location.z for p in alive]
    res = (len(pp), len(alive), round(sum(zs) / max(1, len(zs)), 3) + 0.0, round(max(zs), 3) + 0.0)
    bpy.ops.mesh.primitive_plane_add(size=2, location=(5, 0, 0)); h = bpy.context.object
    bpy.ops.object.particle_system_add(); hs = h.particle_systems[0].settings; hs.type = 'HAIR'; hs.count = 50; hs.hair_length = 0.5
    h.particle_systems[0].seed = 1; bpy.context.view_layer.update()
    hp = ev(h).particle_systems[0].particles
    tip = [p.hair_keys[-1].co_object(h, h.modifiers[0], p) for p in hp] if len(hp) else []
    return res + (len(hp), round(sum(t.z for t in tip) / max(1, len(tip)), 3))

def curve2mesh():
    wipe()
    bpy.ops.curve.primitive_bezier_circle_add(radius=2); c = bpy.context.object
    c.data.bevel_depth = 0.2; c.data.bevel_resolution = 2; c.data.resolution_u = 8; c.data.extrude = 0.1
    bpy.ops.curve.primitive_nurbs_path_add(location=(0, 0, 3)); p = bpy.context.object
    bpy.ops.mesh.primitive_monkey_add(location=(0, 0, 3)); m = bpy.context.object
    cm = m.modifiers.new('C', 'CURVE'); cm.object = p
    r = bbox_c(c) + bbox_c(m)
    bpy.ops.object.select_all(action='DESELECT'); c.select_set(True); bpy.context.view_layer.objects.active = c
    bpy.ops.object.convert(target='MESH'); return r + (len(c.data.polygons),)

for n, f in (('constraints', constraints), ('driver', driver), ('shapekeys', shapekeys), ('lattice', lattice),
             ('armature', armature), ('nla', nla), ('particles', particles), ('curve2mesh', curve2mesh)):
    case(n, f)
out('OPS_DONE')
