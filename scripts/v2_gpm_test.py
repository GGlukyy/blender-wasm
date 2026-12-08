# Lov chyb (8. 12.): all GREASE_PENCIL_* modifiers (default + perturbed) on the monkey GP: evaluated stroke/point counts + position sums = desktop 5.3.0.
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
    try: wipe(); sc.frame_set(1); out('OPS v2gpm', name, fn())
    except Exception as e: out('OPS v2gpm', name, 'ERR', type(e).__name__, str(e)[:60])

mods = [i.identifier for i in bpy.types.Modifier.bl_rna.properties['type'].enum_items if i.identifier.startswith('GREASE_PENCIL_')]
def gsig(o):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); d = e.data; ns = npt = 0; sx = 0.0; sr = 0.0; so = 0.0
    for l in d.layers:
        for fr in l.frames:
            dr = fr.drawing; ns += len(dr.strokes)
            for st in dr.strokes:
                for p in st.points: npt += 1; sx += p.position.x + 2 * p.position.y + 3 * p.position.z; sr += p.radius; so += p.opacity
    return [len(d.layers), ns, npt, round(sx, 2) + 0.0, round(sr, 3), round(so, 2)]
def run(t, pert):
    wipe(); bpy.ops.object.grease_pencil_add(type='MONKEY'); o = bpy.context.object
    m = o.modifiers.new('m', t)
    if pert:
        for p in m.bl_rna.properties:
            try:
                if p.type == 'FLOAT' and not p.is_readonly and not p.is_array and p.identifier not in ('rna_type',): setattr(m, p.identifier, getattr(m, p.identifier) * 1.7 + 0.1)
                elif p.type == 'INT' and not p.is_readonly and not p.is_array and p.identifier not in ('show_expanded',): setattr(m, p.identifier, getattr(m, p.identifier) + 1)
            except Exception: pass
    return gsig(o)
base = None
for t in mods:
    for pert in (False, True):
        try: out('OPS v2gpm', t, pert, run(t, pert))
        except Exception as e: out('OPS v2gpm', t, pert, 'ERR', type(e).__name__, str(e)[:60])
try: wipe(); bpy.ops.object.grease_pencil_add(type='MONKEY'); out('OPS v2gpm base', gsig(bpy.context.object))
except Exception as e: out('OPS v2gpm base ERR', e)
out('OPS_DONE')
