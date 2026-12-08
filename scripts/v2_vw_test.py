# Lov chyb (8. 12.): Vertex Weight Edit / Mix / Proximity modifikátory (+ Mask a Displace přes ně) = desktop 5.3.0.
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
    try: wipe(); sc.frame_set(1); out('OPS v2vw', name, fn())
    except Exception as e: out('OPS v2vw', name, 'ERR', type(e).__name__, str(e)[:60])

def vsum(o, g):
    vg = o.vertex_groups[g]; w = []
    for v in o.data.vertices:
        try: w.append(vg.weight(v.index))
        except RuntimeError: w.append(-1)
    return [round(x, 3) for x in w]
def wstat(o, g):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh()
    idx = e.vertex_groups[g].index; w = []
    for v in me.vertices:
        w.append(round(next((x.weight for x in v.groups if x.group == idx), -1), 3))
    n = len(w); e.to_mesh_clear(); return [n, round(sum(w), 2), min(w), max(w), w[:6]]
def two(n=6):
    o = grid(n); a = o.vertex_groups.new(name='A'); b = o.vertex_groups.new(name='B')
    for v in o.data.vertices:
        a.add([v.index], (v.co.x + 1) / 2, 'REPLACE')
        if v.co.y > 0: b.add([v.index], 0.5, 'REPLACE')
    return o
def vwedit():
    o = two(); m = o.modifiers.new('E', 'VERTEX_WEIGHT_EDIT'); m.vertex_group = 'A'; m.default_weight = 0.25; m.use_add = True; m.add_threshold = 0.2
    m.use_remove = True; m.remove_threshold = 0.9; m.falloff_type = 'SHARP'
    r = [wstat(o, 'A')]; m.falloff_type = 'RANDOM'; r.append(wstat(o, 'A')); m.falloff_type = 'LINEAR'; m.use_add = False; m.use_remove = False
    r.append(wstat(o, 'A')); m.mask_constant = 0.5; r.append(wstat(o, 'A')); return r
def vwmix():
    r = []
    for mode in ('SET', 'ADD', 'SUB', 'MUL', 'DIV', 'DIF', 'AVG'):
        wipe(); o = two(); m = o.modifiers.new('X', 'VERTEX_WEIGHT_MIX'); m.vertex_group_a = 'A'; m.vertex_group_b = 'B'
        m.mix_mode = mode; m.mix_set = 'ALL'; m.default_weight_a = 0.1; m.default_weight_b = 0.7; r.append((mode, wstat(o, 'A')))
    return r
def vwprox():
    o = two(8); bpy.ops.object.empty_add(location=(1, 0, 0)); t = bpy.context.object
    o.select_set(True); m = o.modifiers.new('P', 'VERTEX_WEIGHT_PROXIMITY'); m.vertex_group = 'A'; m.target = t
    m.proximity_mode = 'GEOMETRY' if False else 'OBJECT'; m.min_dist = 0.0; m.max_dist = 2.0; m.falloff_type = 'LINEAR'
    r = [wstat(o, 'A')]; m.falloff_type = 'SHARP'; r.append(wstat(o, 'A')); m.normalize = True; r.append(wstat(o, 'A')); return r
def vwprox_geom():
    o = two(8); bpy.ops.mesh.primitive_cube_add(location=(2, 0, 0.5), size=0.5); t = bpy.context.object
    m = o.modifiers.new('P', 'VERTEX_WEIGHT_PROXIMITY'); m.vertex_group = 'A'; m.target = t; m.proximity_mode = 'GEOMETRY'
    m.proximity_geometry = {'VERTEX'}; m.min_dist = 0.0; m.max_dist = 3.0; r = [wstat(o, 'A')]
    m.proximity_geometry = {'FACE'}; r.append(wstat(o, 'A')); return r
def vwmask():
    o = two(); m = o.modifiers.new('E', 'VERTEX_WEIGHT_EDIT'); m.vertex_group = 'A'; m.default_weight = 0.0; m.use_remove = True; m.remove_threshold = 0.5
    k = o.modifiers.new('M', 'MASK'); k.vertex_group = 'A'; dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh()
    n = [len(me.vertices), len(me.polygons)]; e.to_mesh_clear(); return n

for n, f in (('vwedit', vwedit), ('vwmix', vwmix), ('vwprox', vwprox), ('vwprox_geom', vwprox_geom), ('vwmask', vwmask)):
    case(n, f)
out('OPS_DONE')
