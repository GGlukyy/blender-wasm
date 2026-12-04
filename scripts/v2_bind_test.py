# Lov chyb (4. 12.): deformace s bindem a přenos dat vs desktop 5.3.0 (vícevláknové výpočty): Surface Deform, Mesh Deform,
# Laplacian Deform, Data Transfer (vertex group + custom normals), object.data_transfer (weights), Shrinkwrap 4 režimy, Corrective Smooth.
# Podpis = součet souřadnic vyhodnocených vrcholů (zaokr.) + počet. DESK=1 = desktop (stejný výstup do konzole).
import bpy, sys, math
def out(*a): print(*a); sys.stdout.flush()
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
C = bpy.context
def add(fn, **kw):
    fn(**kw); return C.object
def sig(ob):
    e = ob.evaluated_get(C.evaluated_depsgraph_get()); m = e.to_mesh()
    s = [0.0, 0.0, 0.0]
    for v in m.vertices:
        for i in range(3): s[i] += v.co[i]
    n = len(m.vertices); e.to_mesh_clear()
    return (n, round(s[0], 2), round(s[1], 2), round(s[2], 2))
def select_only(*obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    C.view_layer.objects.active = obs[-1]
res = {}
def run(tag, fn):
    try: res[tag] = fn()
    except Exception as e: res[tag] = 'ERR ' + str(e)[:70]
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
def surface_deform():
    tgt = add(bpy.ops.mesh.primitive_grid_add, x_subdivisions=10, y_subdivisions=10, size=2)
    ob = add(bpy.ops.mesh.primitive_uv_sphere_add, segments=16, ring_count=8, radius=0.5, location=(0, 0, 0.3))
    m = ob.modifiers.new('SD', 'SURFACE_DEFORM'); m.target = tgt; select_only(ob)
    bpy.ops.object.surfacedeform_bind(modifier='SD')
    for v in tgt.data.vertices: v.co.z += 0.3 * math.sin(v.co.x * 2)
    tgt.data.update(); return sig(ob)
def mesh_deform():
    cage = add(bpy.ops.mesh.primitive_cube_add, size=3)
    ob = add(bpy.ops.mesh.primitive_monkey_add, size=1)
    m = ob.modifiers.new('MD', 'MESH_DEFORM'); m.object = cage; m.precision = 4; select_only(ob)
    bpy.ops.object.meshdeform_bind(modifier='MD')
    for v in cage.data.vertices:
        if v.co.z > 0: v.co.x += 0.5
    cage.data.update(); return sig(ob)
def laplacian():
    ob = add(bpy.ops.mesh.primitive_cylinder_add, vertices=16, depth=2)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=3); bpy.ops.object.mode_set(mode='OBJECT')
    g = ob.vertex_groups.new(name='A'); g.add([v.index for v in ob.data.vertices if v.co.z > 0.9 or v.co.z < -0.9], 1.0, 'REPLACE')
    hook = add(bpy.ops.object.empty_add, location=(0, 0, 1))
    m = ob.modifiers.new('L', 'LAPLACIANDEFORM'); m.vertex_group = 'A'
    hm = ob.modifiers.new('H', 'HOOK'); hm.object = hook; hm.vertex_group = 'A'
    select_only(ob); bpy.ops.object.laplaciandeform_bind(modifier='L')
    hook.location.x = 0.6; return sig(ob)
def data_transfer_mod():
    src = add(bpy.ops.mesh.primitive_uv_sphere_add, segments=24, ring_count=12, radius=1.1)
    for v in src.data.vertices: v.co *= 1.0 + 0.2 * math.sin(v.co.z * 3)
    ob = add(bpy.ops.mesh.primitive_ico_sphere_add, subdivisions=3)
    m = ob.modifiers.new('DT', 'DATA_TRANSFER'); m.object = src; m.use_object_transform = True
    m.use_vert_data = True; m.data_types_verts = {'VGROUP_WEIGHTS'}
    g = src.vertex_groups.new(name='W'); g.add([v.index for v in src.data.vertices if v.co.x > 0], 1.0, 'REPLACE')
    ob.vertex_groups.new(name='W')
    disp = ob.modifiers.new('D', 'DISPLACE'); disp.vertex_group = 'W'; disp.strength = 0.4
    return sig(ob)
def weights_op():
    src = add(bpy.ops.mesh.primitive_plane_add, size=2); src.data.update()
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=6); bpy.ops.object.mode_set(mode='OBJECT')
    g = src.vertex_groups.new(name='W')
    for v in src.data.vertices: g.add([v.index], max(0.0, v.co.x), 'REPLACE')
    ob = add(bpy.ops.mesh.primitive_grid_add, x_subdivisions=9, y_subdivisions=9, size=2, location=(0, 0, 0.1))
    select_only(ob, src)
    bpy.ops.object.data_transfer(data_type='VGROUP_WEIGHTS', layers_select_src='ACTIVE', layers_select_dst='NAME')
    w = sum(ob.vertex_groups['W'].weight(v.index) for v in ob.data.vertices if any(gg.group == 0 for gg in v.groups))
    return (len(ob.vertex_groups), round(w, 2))
def shrink(mode):
    def f():
        tgt = add(bpy.ops.mesh.primitive_uv_sphere_add, radius=1.0)
        ob = add(bpy.ops.mesh.primitive_grid_add, x_subdivisions=8, y_subdivisions=8, size=1.5, location=(0.2, 0, 1.5))
        m = ob.modifiers.new('S', 'SHRINKWRAP'); m.target = tgt; m.wrap_method = mode
        if mode == 'PROJECT': m.use_negative_direction = True
        return sig(ob)
    return f
def corrective():
    ob = add(bpy.ops.mesh.primitive_monkey_add)
    t = bpy.data.textures.new('N', 'CLOUDS'); d = ob.modifiers.new('D', 'DISPLACE'); d.texture = t; d.strength = 0.3
    cs = ob.modifiers.new('CS', 'CORRECTIVE_SMOOTH'); cs.iterations = 10
    return sig(ob)
V = [('surface_deform', surface_deform), ('mesh_deform', mesh_deform), ('laplacian', laplacian), ('data_transfer', data_transfer_mod),
     ('weights_op', weights_op), ('shrink_nearest', shrink('NEAREST_SURFACEPOINT')), ('shrink_project', shrink('PROJECT')),
     ('shrink_vertex', shrink('NEAREST_VERTEX')), ('shrink_target_normal', shrink('TARGET_PROJECT')), ('corrective', corrective)]
def go():
    for tag, fn in V: run(tag, fn)
    for tag, _ in V: out('OPS v2bind', tag, res.get(tag))
    out('OPS_DONE')
if bpy.app.background: go()
else: bpy.app.timers.register(lambda: (go(), None)[1], first_interval=2.0)
