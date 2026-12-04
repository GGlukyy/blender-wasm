# Lov chyb (4. 12.): fyzika mimo journey simapi vs desktop 5.3.0: cloth + kolize, self-collision, pin skupina, hair dynamika,
# částice + wind/turbulence/vortex pole, dynamic paint (weight), rigid body hinge constraint, soft body s goal.
# Podpis = (počet, součty souřadnic) po N snímcích. DESK: spustí se v -b stejně.
import bpy, sys, math
def out(*a): print(*a); sys.stdout.flush()
C = bpy.context; sc = C.scene
def clean():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for p in list(bpy.data.particles): bpy.data.particles.remove(p)
    sc.frame_set(1)
    if sc.rigidbody_world: bpy.ops.rigidbody.world_remove()
def goto(f):
    for i in range(2, f + 1): sc.frame_set(i)
def msig(o):
    e = o.evaluated_get(C.evaluated_depsgraph_get()); m = e.to_mesh(); s = [0.0] * 3
    for v in m.vertices:
        for i in range(3): s[i] += v.co[i]
    n = len(m.vertices); e.to_mesh_clear(); return (n,) + tuple(round(x, 2) for x in s)
def psig(o):
    e = o.evaluated_get(C.evaluated_depsgraph_get()); ps = e.particle_systems[0].particles; s = [0.0] * 3
    for p in ps:
        for i in range(3): s[i] += p.location[i]
    return (len(ps),) + tuple(round(x, 2) for x in s)
def cloth_collision():
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.8); bpy.ops.object.modifier_add(type='COLLISION')
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=16, y_subdivisions=16, size=3, location=(0, 0, 1.5)); o = C.object
    o.modifiers.new('C', 'CLOTH'); goto(20); return msig(o)
def cloth_self():
    bpy.ops.mesh.primitive_plane_add(size=6); bpy.ops.object.modifier_add(type='COLLISION')
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=14, y_subdivisions=14, size=2, location=(0, 0, 1), rotation=(0.6, 0, 0)); o = C.object
    m = o.modifiers.new('C', 'CLOTH'); m.collision_settings.use_self_collision = True; goto(20); return msig(o)
def cloth_pin():
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=12, y_subdivisions=12, size=2, location=(0, 0, 2), rotation=(1.5708, 0, 0)); o = C.object
    g = o.vertex_groups.new(name='P'); g.add([v.index for v in o.data.vertices if v.co.y > 0.95], 1.0, 'REPLACE')
    m = o.modifiers.new('C', 'CLOTH'); m.settings.vertex_group_mass = 'P'
    bpy.ops.object.effector_add(type='WIND', location=(0, -2, 2), rotation=(-1.5708, 0, 0)); C.object.field.strength = 300
    goto(20); return msig(o)
def hair_dyn():
    bpy.ops.mesh.primitive_plane_add(); o = C.object; o.modifiers.new('H', 'PARTICLE_SYSTEM'); ps = o.particle_systems[0]
    s = ps.settings; s.type = 'HAIR'; s.count = 30; s.hair_length = 1.0; ps.use_hair_dynamics = True; goto(12)
    e = o.evaluated_get(C.evaluated_depsgraph_get()); p = e.particle_systems[0].particles; t = 0.0; n = 0
    for pa in p:
        for k in pa.hair_keys: t += k.co[2]; n += 1
    return (len(p), n, round(t, 2))
def particles_field(kind):
    def f():
        bpy.ops.mesh.primitive_plane_add(); o = C.object; o.modifiers.new('P', 'PARTICLE_SYSTEM'); s = o.particle_systems[0].settings
        s.count = 80; s.frame_end = 5; s.lifetime = 100; s.normal_factor = 2.0
        bpy.ops.object.effector_add(type=kind, location=(1, 0, 1)); C.object.field.strength = 5
        goto(15); return psig(o)
    return f
def dyn_paint():
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=20, y_subdivisions=20, size=2); cv = C.object
    bpy.ops.object.modifier_add(type='DYNAMIC_PAINT'); cv.modifiers[-1].ui_type = 'CANVAS'; bpy.ops.dpaint.type_toggle(type='CANVAS')
    surf = cv.modifiers[-1].canvas_settings.canvas_surfaces[0]; surf.surface_type = 'WEIGHT'; surf.frame_end = 10
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, location=(-1, 0, 0)); br = C.object
    br.animation_data_create(); br.location.x = -1; br.keyframe_insert('location', frame=1); br.location.x = 1; br.keyframe_insert('location', frame=10)
    bpy.ops.object.modifier_add(type='DYNAMIC_PAINT'); br.modifiers[-1].ui_type = 'BRUSH'; bpy.ops.dpaint.type_toggle(type='BRUSH')
    goto(10)
    e = cv.evaluated_get(C.evaluated_depsgraph_get()); m = e.to_mesh()
    w = round(sum(g.weight for v in m.vertices for g in v.groups), 2); e.to_mesh_clear(); return (len(cv.data.vertices), w)
def rb_hinge():
    bpy.ops.mesh.primitive_cube_add(size=0.4, location=(0, 0, 3)); a = C.object; bpy.ops.rigidbody.object_add(); a.rigid_body.type = 'PASSIVE'
    bpy.ops.mesh.primitive_cube_add(size=0.4, location=(1, 0, 3)); b = C.object; bpy.ops.rigidbody.object_add()
    bpy.ops.object.empty_add(location=(0.5, 0, 3)); e = C.object; bpy.ops.rigidbody.constraint_add(); e.rigid_body_constraint.type = 'HINGE'
    e.rigid_body_constraint.object1 = a; e.rigid_body_constraint.object2 = b; goto(30)
    t = b.matrix_world.translation; return (round(t.x, 2), round(t.y, 2), round(t.z, 2))
def soft_goal():
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, location=(0, 0, 2)); o = C.object
    g = o.vertex_groups.new(name='G'); g.add([v.index for v in o.data.vertices if v.co.z > 0.5], 1.0, 'REPLACE')
    m = o.modifiers.new('S', 'SOFT_BODY'); m.settings.vertex_group_goal = 'G'; goto(20); return msig(o)
V = [('cloth_collision', cloth_collision), ('cloth_self', cloth_self), ('cloth_pin_wind', cloth_pin), ('hair_dyn', hair_dyn),
     ('part_wind', particles_field('WIND')), ('part_turb', particles_field('TURBULENCE')), ('part_vortex', particles_field('VORTEX')),
     ('dyn_paint', dyn_paint), ('rb_hinge', rb_hinge), ('soft_goal', soft_goal)]
res = {}
def go():
    for tag, fn in V:
        clean()
        try: res[tag] = fn()
        except Exception as e: res[tag] = 'ERR ' + str(e)[:70]
    clean()
    for tag, _ in V: out('OPS v2phys', tag, res.get(tag))
    out('OPS_DONE')
if bpy.app.background: go()
else: bpy.app.timers.register(lambda: (go(), None)[1], first_interval=2.0)
