import bpy, sys, json
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.mesh.primitive_cube_add(size=2); ob = bpy.context.object
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=2); bpy.ops.object.mode_set(mode='OBJECT')
res = {}
for case in ('surface', 'outside'):
    ng = bpy.data.node_groups.new('rc', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = ng.nodes; L = ng.links
    gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput'); rc = N.new('GeometryNodeRaycast')
    L.new(gi.outputs[0], rc.inputs['Target Geometry'])
    st = N.new('GeometryNodeStoreNamedAttribute'); st.data_type = 'FLOAT'; st.inputs['Name'].default_value = 'd'
    st2 = N.new('GeometryNodeStoreNamedAttribute'); st2.data_type = 'BOOLEAN'; st2.inputs['Name'].default_value = 'h'
    if case == 'outside':
        p = N.new('GeometryNodeInputPosition'); sc = N.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; sc.inputs['Scale'].default_value = 3.0
        ng_ = N.new('ShaderNodeVectorMath'); ng_.operation = 'SCALE'; ng_.inputs['Scale'].default_value = -1.0
        L.new(p.outputs[0], sc.inputs[0]); L.new(sc.outputs[0], rc.inputs['Source Position'])
        L.new(p.outputs[0], ng_.inputs[0]); L.new(ng_.outputs[0], rc.inputs['Ray Direction'])
    L.new(gi.outputs[0], st.inputs['Geometry']); L.new(rc.outputs['Hit Distance'], [s for s in st.inputs if s.name == 'Value' and s.enabled][0])
    L.new(st.outputs[0], st2.inputs['Geometry']); L.new(rc.outputs['Is Hit'], [s for s in st2.inputs if s.name == 'Value' and s.enabled][0])
    L.new(st2.outputs[0], go.inputs[0])
    m = ob.modifiers.new('GN', 'NODES'); m.node_group = ng
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh()
    h = [d.value for d in me.attributes['h'].data]; dd = [d.value for d in me.attributes['d'].data]
    res[case] = {'hits': sum(h), 'dist': round(sum(dd), 3), 'miss_idx': [i for i, x in enumerate(h) if not x][:20]}
    e.to_mesh_clear(); ob.modifiers.remove(m); bpy.data.node_groups.remove(ng)
print('K1INV 0/1 ' + json.dumps(res)); sys.stdout.flush()
