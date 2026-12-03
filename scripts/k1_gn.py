# K1 (4): smoke every Geometry Node type in a minimal tree on a subdivided cube; signature = evaluated mesh/points/curves
# counts + rounded sum of a stored attribute. Same script desktop (-- out.json) and web (prints K1GN chunks).
import bpy, sys, json, math

bpy.ops.wm.read_factory_settings(use_empty=True) if bpy.app.background else None
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
bpy.ops.mesh.primitive_cube_add(size=2)
ob = bpy.context.object
ob.name = 'K1Cube'
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.subdivide(number_cuts=2)
bpy.ops.object.mode_set(mode='OBJECT')
mod = ob.modifiers.new('GN', 'NODES')

types = sorted(n for n in dir(bpy.types) if n.startswith('GeometryNode') and isinstance(getattr(bpy.types, n), type)
               and issubclass(getattr(bpy.types, n), bpy.types.GeometryNode))
SKIP_PREFIX = ('GeometryNodeTool', 'GeometryNodeGroup', 'GeometryNodeCustomGroup')

def sig(dep):
    e = ob.evaluated_get(dep)
    out = {}
    try:
        m = e.to_mesh()
        out['v'] = len(m.vertices); out['e'] = len(m.edges); out['f'] = len(m.polygons)
        a = m.attributes.get('k1')
        if a is not None:
            s = 0.0
            for d in a.data:
                v = getattr(d, 'value', None)
                if v is None:
                    v = getattr(d, 'vector', None) or getattr(d, 'color', None)
                if v is None:
                    continue
                if isinstance(v, (bool, int, float)):
                    s += float(v)
                else:
                    s += sum(float(x) for x in v)
            out['a'] = round(s, 2) if math.isfinite(s) else str(s)
        e.to_mesh_clear()
    except Exception as ex:
        out['mesh_err'] = str(ex)[:60]
    g = e.evaluated_geometry() if hasattr(e, 'evaluated_geometry') else None
    if g is not None:
        try:
            out['pc'] = len(g.pointcloud.points) if g.pointcloud else 0
            out['cv'] = len(g.curves.points) if g.curves else 0
            out['in'] = len(g.instances_pointcloud().points) if g.instances_pointcloud() else 0
        except Exception:
            pass
    return out

res = {}
for t in types:
    if t.startswith(SKIP_PREFIX):
        continue
    ng = bpy.data.node_groups.new('k1_' + t, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    gi = ng.nodes.new('NodeGroupInput'); go = ng.nodes.new('NodeGroupOutput')
    try:
        n = ng.nodes.new(t)
    except Exception as ex:
        res[t] = {'new_err': str(ex)[:60]}
        bpy.data.node_groups.remove(ng)
        continue
    gin = [s for s in n.inputs if s.type == 'GEOMETRY' and s.enabled]
    gout = [s for s in n.outputs if s.type == 'GEOMETRY' and s.enabled]
    if gin:
        ng.links.new(gi.outputs[0], gin[0])
    if gout:
        ng.links.new(gout[0], go.inputs[0])
    else:
        val = [s for s in n.outputs if s.enabled and s.type in ('VALUE', 'INT', 'BOOLEAN', 'VECTOR', 'RGBA')]
        if val:
            st = ng.nodes.new('GeometryNodeStoreNamedAttribute')
            st.data_type = {'VALUE': 'FLOAT', 'INT': 'INT', 'BOOLEAN': 'BOOLEAN', 'VECTOR': 'FLOAT_VECTOR', 'RGBA': 'FLOAT_COLOR'}[val[0].type]
            st.inputs['Name'].default_value = 'k1'
            ng.links.new(gi.outputs[0], st.inputs['Geometry'])
            vin = [s for s in st.inputs if s.name == 'Value' and s.enabled][0]
            ng.links.new(val[0], vin)
            ng.links.new(st.outputs[0], go.inputs[0])
        else:
            ng.links.new(gi.outputs[0], go.inputs[0])
    mod.node_group = ng
    try:
        dep = bpy.context.evaluated_depsgraph_get()
        dep.update()
        res[t] = sig(dep)
    except Exception as ex:
        res[t] = {'eval_err': str(ex)[:60]}
    mod.node_group = None
    bpy.data.node_groups.remove(ng)

s = json.dumps(res, sort_keys=True)
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if argv:
    open(argv[0], 'w').write(s)
    print('K1GN written', argv[0], len(res))
else:
    n = 8000
    parts = [s[i:i + n] for i in range(0, len(s), n)]
    for i, p in enumerate(parts):
        print('K1INV %d/%d %s' % (i, len(parts), p))
    sys.stdout.flush()
