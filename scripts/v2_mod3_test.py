# Lov chyb (29. 11.): modifikátory, které journey nepokrývá — Wave, Build, Mask, Explode, Mesh Deform, Surface Deform,
# Normal Edit, UV Project, UV Warp, Laplacian Deform, Particle Instance, Mesh to Volume → Volume to Mesh.
# Počty + střed/max = desktop 5.3.0 (DESK=1 → scripts/v2_mod3_desk.txt).
import bpy, sys, math
def out(*a): print(*a); sys.stdout.flush()
def r3(v): return tuple(round(x, 3) + 0.0 for x in v)
def wipe():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for d in list(bpy.data.meshes): bpy.data.meshes.remove(d)
sc = bpy.context.scene
def stat(o, uv=False, nor=False):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh()
    vs = [v.co for v in me.vertices]; n = len(vs)
    r = [n, len(me.polygons)]
    if n:
        r += [r3(tuple(sum(v[i] for v in vs) / n for i in range(3))), r3(tuple(max(v[i] for v in vs) for i in range(3)))]
    if uv and me.uv_layers.active:
        u = [l.uv for l in me.uv_layers.active.data]; r.append(r3((sum(x[0] for x in u) / len(u), sum(x[1] for x in u) / len(u))))
    if nor:
        cn = me.corner_normals; r.append(r3(tuple(sum(c.vector[i] for c in cn) / len(cn) for i in range(3))))
    e.to_mesh_clear(); return r
def grid(n=10, **k):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=n, y_subdivisions=n, size=2, **k); return bpy.context.object
def case(name, fn):
    try: wipe(); sc.frame_set(1); out('OPS v2mod3', name, fn())
    except Exception as e: out('OPS v2mod3', name, 'ERR', type(e).__name__, str(e)[:60])

def wave():
    o = grid(); m = o.modifiers.new('W', 'WAVE'); m.height = 0.3; m.width = 0.8; m.speed = 0.1; sc.frame_set(7); return stat(o)
def build():
    o = grid(); m = o.modifiers.new('B', 'BUILD'); m.frame_start = 1; m.frame_duration = 20; m.use_random_order = True; m.seed = 4
    sc.frame_set(8); return stat(o)
def mask():
    o = grid(); vg = o.vertex_groups.new(name='G'); vg.add([v.index for v in o.data.vertices if v.co.x > 0.1], 1.0, 'REPLACE')
    m = o.modifiers.new('M', 'MASK'); m.vertex_group = 'G'; a = stat(o); m.invert_vertex_group = True; return a + stat(o)
def explode():
    o = grid(6); bpy.ops.object.particle_system_add(); p = o.particle_systems[0]; s = p.settings
    s.count = 36; s.frame_start = 1; s.frame_end = 1; s.normal_factor = 1.0; s.emit_from = 'FACE'; s.use_emit_random = False; p.seed = 2
    m = o.modifiers.new('E', 'EXPLODE')
    for f in range(1, 11): sc.frame_set(f)
    return stat(o)
def meshdeform():
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=0.8); o = bpy.context.object
    bpy.ops.mesh.primitive_cube_add(size=2.2); cage = bpy.context.object; cage.display_type = 'WIRE'
    bpy.context.view_layer.objects.active = o
    m = o.modifiers.new('MD', 'MESH_DEFORM'); m.object = cage; m.precision = 4
    bpy.ops.object.meshdeform_bind(modifier='MD')
    for v in cage.data.vertices:
        if v.co.z > 0: v.co.z += 0.5; v.co.x += 0.3
    cage.data.update(); return [m.is_bound] + stat(o)
def surfdeform():
    o = grid(4); t = grid(4, location=(0, 0, 0.2))
    bpy.context.view_layer.objects.active = o
    m = o.modifiers.new('SD', 'SURFACE_DEFORM'); m.target = t
    bpy.ops.object.surfacedeform_bind(modifier='SD')
    for v in t.data.vertices: v.co.z += v.co.x * 0.5
    t.data.update(); return [m.is_bound] + stat(o)
def normaledit():
    bpy.ops.mesh.primitive_cube_add(); o = bpy.context.object
    m = o.modifiers.new('N', 'NORMAL_EDIT'); m.mode = 'RADIAL'; m.offset = (0.5, 0, 0); return stat(o, nor=True)
def uvproject():
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6); o = bpy.context.object
    bpy.ops.object.empty_add(location=(0, 0, 3)); e = bpy.context.object
    m = o.modifiers.new('U', 'UV_PROJECT'); m.uv_layer = o.data.uv_layers[0].name; m.projectors[0].object = e; m.scale_x = 2.0
    return stat(o, uv=True)
def uvwarp():
    o = grid(4); m = o.modifiers.new('U', 'UV_WARP'); m.offset = (0.25, -0.1); m.scale = (2, 0.5); m.rotation = math.radians(30)
    return stat(o, uv=True)
def laplaciandeform():
    o = grid(8); a = o.vertex_groups.new(name='A')
    a.add([v.index for v in o.data.vertices if abs(v.co.x) > 0.9], 1.0, 'REPLACE')
    bpy.ops.object.empty_add(location=(1, 0, 0)); h = bpy.context.object
    hm = o.modifiers.new('H', 'HOOK'); hm.object = h; hm.vertex_group = 'A'
    bpy.context.view_layer.objects.active = o
    m = o.modifiers.new('L', 'LAPLACIANDEFORM'); m.vertex_group = 'A'
    bpy.ops.object.laplaciandeform_bind(modifier='L')
    h.location.z = 0.6; bpy.context.view_layer.update()
    return [m.is_bind] + stat(o)
def particleinst():
    o = grid(3); bpy.ops.object.particle_system_add(); s = o.particle_systems[0].settings; s.count = 9; s.frame_start = s.frame_end = 1
    s.emit_from = 'VERT'; s.normal_factor = 0.0; s.effector_weights.gravity = 0.0; s.use_emit_random = False; o.particle_systems[0].seed = 1
    bpy.ops.mesh.primitive_cube_add(size=0.2, location=(5, 0, 0)); c = bpy.context.object
    m = c.modifiers.new('P', 'PARTICLE_INSTANCE'); m.object = o; m.use_normal = True
    for f in (1, 2, 3): sc.frame_set(f)
    return stat(c)
def volume():
    bpy.ops.mesh.primitive_monkey_add(); mk = bpy.context.object
    bpy.ops.object.volume_add(); v = bpy.context.object
    m = v.modifiers.new('MV', 'MESH_TO_VOLUME'); m.object = mk; m.resolution_mode = 'VOXEL_SIZE'; m.voxel_size = 0.1
    bpy.ops.mesh.primitive_plane_add(location=(4, 0, 0)); p = bpy.context.object
    vm = p.modifiers.new('VM', 'VOLUME_TO_MESH'); vm.object = v; vm.resolution_mode = 'GRID'
    s = stat(p); return [s[0] > 500, s[1] > 500] + [r3(tuple(round(x, 1) for x in s[2]))]

for n, f in (('wave', wave), ('build', build), ('mask', mask), ('explode', explode), ('meshdeform', meshdeform),
             ('surfdeform', surfdeform), ('normaledit', normaledit), ('uvproject', uvproject), ('uvwarp', uvwarp),
             ('laplaciandeform', laplaciandeform), ('particleinst', particleinst), ('volume', volume)):
    case(n, f)
out('OPS_DONE')
