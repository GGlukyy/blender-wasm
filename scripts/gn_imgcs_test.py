# 13. 12. (5.3.1 fix a8fbf5fbdb6 "GN Image Texture node wrong byte image colorspace"): byte image (generated, flat colour) in
# sRGB / Non-Color / Linear Rec.709, sampled by Geometry Nodes Image Texture into a point attribute. Web = desktop 5.3.1.
import bpy

def sample(cs):
    img = bpy.data.images.new("gncs_" + cs, 8, 8, alpha=True, float_buffer=False)
    img.generated_color = (0.5, 0.25, 0.75, 1.0)
    img.colorspace_settings.name = cs
    me = bpy.data.meshes.new("gncs"); me.from_pydata([(0, 0, 0)], [], [])
    ob = bpy.data.objects.new("gncs_" + cs, me); bpy.context.scene.collection.objects.link(ob)
    ng = bpy.data.node_groups.new("gncs_" + cs, 'GeometryNodeTree')
    ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = ng.nodes; L = ng.links
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    tex = N.new("GeometryNodeImageTexture"); tex.inputs["Image"].default_value = img
    st = N.new("GeometryNodeStoreNamedAttribute"); st.data_type = 'FLOAT_COLOR'; st.domain = 'POINT'
    st.inputs["Name"].default_value = "c"
    L.new(gi.outputs[0], st.inputs["Geometry"]); L.new(tex.outputs["Color"], st.inputs["Value"]); L.new(st.outputs[0], go.inputs[0])
    md = ob.modifiers.new("gn", 'NODES'); md.node_group = ng
    dg = bpy.context.evaluated_depsgraph_get()
    m = ob.evaluated_get(dg).to_mesh()
    return tuple(round(x, 3) for x in m.attributes["c"].data[0].color)

def run():
    out = [cs + "=" + ",".join(map(str, sample(cs))) for cs in ("sRGB", "Non-Color", "Linear Rec.709")]
    print("OPS GNCS " + " ".join(out), flush=True)

try:
    run()
except Exception as e:
    print("OPS GNCS error", repr(e), flush=True)
print("OPS_DONE", flush=True)
