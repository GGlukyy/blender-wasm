# Lov chyb (8. 12.): all mesh modifiers default + perturbed on a monkey: evaluated vertex/face counts + position sums = desktop 5.3.0.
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
    try: wipe(); sc.frame_set(1); out('OPS v2mdp', name, fn())
    except Exception as e: out('OPS v2mdp', name, 'ERR', type(e).__name__, str(e)[:60])

SKIPM = ('GREASE_PENCIL', 'NODES', 'MESH_CACHE', 'MESH_SEQUENCE_CACHE', 'VOLUME', 'FLUID', 'CLOTH', 'SOFT_BODY', 'PARTICLE_SYSTEM', 'COLLISION', 'DYNAMIC_PAINT', 'OCEAN', 'SKIN_X', 'MULTIRES', 'BAKED', 'HOOK', 'LATTICE', 'ARMATURE', 'CURVE', 'SURFACE_DEFORM', 'MESH_DEFORM', 'EXPLODE', 'PARTICLE_INSTANCE', 'SIMULATION', 'UV_PROJECT', 'WARP', 'DATA_TRANSFER', 'MESH_TO_VOLUME', 'VOLUME_TO_MESH', 'NORMAL_EDIT', 'WEIGHTED_NORMAL')
mods = [i.identifier for i in bpy.types.Modifier.bl_rna.properties['type'].enum_items if not any(k in i.identifier for k in SKIPM)]
def gsig(o):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh(); vs = me.vertices; n = len(vs)
    r = [n, len(me.edges), len(me.polygons)]
    if n: r += [r3((sum(v.co.x for v in vs) / n, sum(v.co.y for v in vs) / n, sum(v.co.z for v in vs) / n)), r3((max(v.co.x for v in vs), max(v.co.y for v in vs), max(v.co.z for v in vs))), round(sum(v.co.x + 2 * v.co.y + 3 * v.co.z for v in vs), 2) + 0.0]
    e.to_mesh_clear(); return r
def run(t, pert):
    wipe(); bpy.ops.mesh.primitive_monkey_add(); o = bpy.context.object; bpy.ops.object.shade_smooth(); o.vertex_groups.new(name='g').add(list(range(0, 300)), 0.6, 'REPLACE')
    bpy.ops.object.empty_add(location=(0.3, 0.2, 1.5)); em = bpy.context.object; bpy.context.view_layer.objects.active = o
    m = o.modifiers.new('m', t)
    for pn in ('object', 'target', 'mirror_object', 'offset_object', 'start_cap', 'end_cap'):
        if hasattr(m, pn) and pn in ('object', 'mirror_object', 'offset_object'):
            try: setattr(m, pn, em)
            except Exception: pass
    if pert:
        for p in m.bl_rna.properties:
            try:
                if p.type == 'FLOAT' and not p.is_readonly and not p.is_array: setattr(m, p.identifier, getattr(m, p.identifier) * 1.6 + 0.07)
                elif p.type == 'INT' and not p.is_readonly and not p.is_array and p.identifier not in ('show_expanded', 'seed'): setattr(m, p.identifier, getattr(m, p.identifier) + 1)
            except Exception: pass
    return gsig(o)
for t in mods:
    for pert in (False, True):
        try: out('OPS v2mdp', t, pert, run(t, pert))
        except Exception as e: out('OPS v2mdp', t, pert, 'ERR', type(e).__name__, str(e)[:60])
out('OPS_DONE')
