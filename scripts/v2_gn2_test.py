# Lov chyb (8. 12.): all Geometry Nodes node types with perturbed inputs (float 0.7/int 3/vec/bool) on a grid: evaluated geometry signature = desktop 5.3.0.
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
    try: wipe(); sc.frame_set(1); out('OPS v2gn2', name, fn())
    except Exception as e: out('OPS v2gn2', name, 'ERR', type(e).__name__, str(e)[:60])

SKIP = ('Import', 'Gizmo', 'Viewer', 'Bake', 'Simulation', 'Repeat', 'ForEach', 'Closure', 'Evaluate', 'Menu', 'Warning', 'Group', 'Capture', 'Foreach', 'Script', 'Bundle', 'Field', 'Grid')
names = sorted(n for n in dir(bpy.types) if n.startswith('GeometryNode') and n not in ('GeometryNode', 'GeometryNodeCustomGroup') and not any(k in n for k in SKIP))
def gsig(o):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); g = e.evaluated_geometry() if hasattr(e, 'evaluated_geometry') else None
    r = []
    me = e.to_mesh()
    if me and len(me.vertices): vs = me.vertices; r += ['M', len(vs), len(me.edges), len(me.polygons), r3((sum(v.co.x for v in vs) / len(vs), sum(v.co.y for v in vs) / len(vs), sum(v.co.z for v in vs) / len(vs)))]
    e.to_mesh_clear()
    if g is not None:
        try:
            cv = g.curves
            if cv and len(cv.points): r += ['C', len(cv.points), len(cv.curves)]
        except Exception: pass
        try:
            pc = g.pointcloud
            if pc and len(pc.points): r += ['P', len(pc.points)]
        except Exception: pass
        try:
            ic = g.instances_pointcloud() if hasattr(g, 'instances_pointcloud') else None
            if ic and len(ic.points): r += ['I', len(ic.points)]
        except Exception: pass
        try:
            r += ['grease', len(g.grease_pencil.layers)] if g.grease_pencil else []
        except Exception: pass
    return r
def run(name):
    wipe(); bpy.ops.mesh.primitive_grid_add(x_subdivisions=4, y_subdivisions=4, size=2); o = bpy.context.object
    md = o.modifiers.new('g', 'NODES'); nt = bpy.data.node_groups.new('t', 'GeometryNodeTree'); md.node_group = nt
    nt.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); nt.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    gi = nt.nodes.new('NodeGroupInput'); go = nt.nodes.new('NodeGroupOutput'); n = nt.nodes.new(name)
    gin = next((s for s in n.inputs if s.type == 'GEOMETRY' and s.enabled), None); gout = next((s for s in n.outputs if s.type == 'GEOMETRY'), None)
    for sk in n.inputs:
        if not sk.enabled or sk.is_linked or sk.type == 'GEOMETRY': continue
        try:
            if sk.type == 'VALUE': sk.default_value = 0.7
            elif sk.type == 'INT': sk.default_value = 3
            elif sk.type == 'VECTOR': sk.default_value = (0.3, 0.6, 0.9)
            elif sk.type == 'BOOLEAN': sk.default_value = not sk.default_value
        except Exception: pass
    if gin: nt.links.new(gi.outputs[0], gin)
    nt.links.new(gout if gout else gi.outputs[0], go.inputs[0])
    return gsig(o)
for nm in names:
    try:
        wipe(); out('OPS v2gn2', nm, run(nm))
    except Exception as e: out('OPS v2gn2', nm, 'ERR', type(e).__name__, str(e)[:50])
    for ng in list(bpy.data.node_groups): bpy.data.node_groups.remove(ng)
out('OPS_DONE')
