import bpy, os, random
bpy.ops.wm.read_homefile(use_factory_startup=True)
bpy.ops.mesh.primitive_grid_add(x_subdivisions=900, y_subdivisions=900, size=4); o = bpy.context.object; o.name = 'BIG'
me = o.data; import array
n = len(me.vertices); a = array.array('f', bytes(12 * n)); me.vertices.foreach_get('co', a)
random.seed(1)
for i in range(2, len(a), 3): a[i] = random.random() * .05
me.vertices.foreach_set('co', a)
for k in range(4):
    im = bpy.data.images.new('N%d' % k, 2048, 2048, float_buffer=False); im.pixels.foreach_set(array.array('f', (random.random() for _ in range(2048 * 2048 * 4)))); im.pack(); im.use_fake_user = True
bpy.ops.wm.save_as_mainfile(filepath='/tmp/a1big/big.blend', compress=False); print('SIZE', os.path.getsize('/tmp/a1big/big.blend') / 1e6)
