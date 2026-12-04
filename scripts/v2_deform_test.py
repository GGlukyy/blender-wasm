# Lov chyb (4. 12.): deformace řízené objekty vs desktop 5.3.0: Lattice (posunuté body), Hook (empty), Cast, Warp (2 empty),
# Curve modifier (podél Bezier), Wave čas, Smooth Laplacian.
import bpy, sys
def out(*a): print(*a); sys.stdout.flush()
C = bpy.context
def clean():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
def target():
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8); return C.object
def sig(o):
    e = o.evaluated_get(C.evaluated_depsgraph_get()); m = e.to_mesh(); s = [0.0] * 3
    for v in m.vertices:
        for i in range(3): s[i] += v.co[i]
    n = len(m.vertices); e.to_mesh_clear(); return (n,) + tuple(round(x, 3) + 0.0 for x in s)
def t_lattice():
    bpy.ops.object.add(type='LATTICE'); L = C.object; L.scale = (2.2, 2.2, 2.2); L.data.points_u = L.data.points_v = L.data.points_w = 3
    for p in L.data.points:
        if p.co.z > 0.1: p.co_deform.x += 0.3
    o = target(); m = o.modifiers.new('L', 'LATTICE'); m.object = L; return sig(o)
def t_hook():
    bpy.ops.object.empty_add(location=(0, 0, 1)); h = C.object; o = target()
    g = o.vertex_groups.new(name='T'); g.add([v.index for v in o.data.vertices if v.co.z > 0.7], 1.0, 'REPLACE')
    m = o.modifiers.new('H', 'HOOK'); m.object = h; m.vertex_group = 'T'; h.location = (0.5, 0, 1.5); return sig(o)
def t_cast():
    bpy.ops.mesh.primitive_cube_add(); o = C.object; o.modifiers.new('S', 'SUBSURF').levels = 2
    m = o.modifiers.new('C', 'CAST'); m.factor = 0.8; return sig(o)
def t_warp():
    bpy.ops.object.empty_add(location=(0, 0, 0)); a = C.object; bpy.ops.object.empty_add(location=(1, 0, 0.5)); b = C.object
    o = target(); m = o.modifiers.new('W', 'WARP'); m.object_from = a; m.object_to = b; m.falloff_radius = 1.5; return sig(o)
def t_curve():
    bpy.ops.curve.primitive_bezier_circle_add(radius=3); cv = C.object
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, depth=4, rotation=(0, 1.5708, 0)); o = C.object
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=6); bpy.ops.object.mode_set(mode='OBJECT')
    m = o.modifiers.new('C', 'CURVE'); m.object = cv; return sig(o)
def t_laplace():
    bpy.ops.mesh.primitive_monkey_add(); o = C.object; m = o.modifiers.new('L', 'LAPLACIANSMOOTH'); m.iterations = 5; m.lambda_factor = 0.8; return sig(o)
V = [('lattice', t_lattice), ('hook', t_hook), ('cast', t_cast), ('warp', t_warp), ('curve', t_curve), ('laplacian_smooth', t_laplace)]
def go():
    res = {}
    for tag, fn in V:
        clean()
        try: res[tag] = fn()
        except Exception as e: res[tag] = 'ERR ' + str(e)[-120:].replace('\n', ' ')
    clean()
    for k, _ in V: out('OPS v2deform', k, res[k])
    out('OPS_DONE')
if bpy.app.background: go()
else: bpy.app.timers.register(lambda: (go(), None)[1], first_interval=2.0)
