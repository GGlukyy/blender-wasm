# Keying node "Postprocess Dilate Size"=1 (uses morphological_distance): GPU vs CPU compositor differ at an image-edge pixel.
# Suspect: compositor_morphological_distance.glsl inner loop `x < end.y` (should be end.x).
import bpy
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x = sc.render.resolution_y = 16; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'
img = bpy.data.images.new('g', 16, 16, float_buffer=True)
img.pixels = [v for y in range(16) for x in range(16) for v in (x / 15, y / 15, ((x + y) % 5) / 4, 1.0)]
res = {}
for dev in ('CPU', 'GPU'):
    sc.render.compositor_device = dev; sc.use_nodes = True; nt = bpy.data.node_groups.new('c', 'CompositorNodeTree'); sc.compositing_node_group = nt
    im = nt.nodes.new('CompositorNodeImage'); im.image = img; k = nt.nodes.new('CompositorNodeKeying'); k.inputs['Postprocess Dilate Size'].default_value = 1
    nt.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); go = nt.nodes.new('NodeGroupOutput')
    nt.links.new(im.outputs[0], k.inputs['Image']); nt.links.new(k.outputs[0], go.inputs[0])
    sc.render.filepath = '/tmp/dil_%s.exr' % dev; bpy.ops.render.render(write_still=True)
    r = bpy.data.images.load('/tmp/dil_%s.exr' % dev); res[dev] = list(r.pixels)[3::4]; bpy.data.node_groups.remove(nt)
d = [(i % 16, i // 16, round(a, 3), round(b, 3)) for i, (a, b) in enumerate(zip(res['CPU'], res['GPU'])) if abs(a - b) > 1e-4]
print('DILATE differing pixels (x, y, cpu, gpu):', d)
