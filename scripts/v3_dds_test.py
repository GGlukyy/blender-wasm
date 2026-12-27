#VCLIB
# 26. 12.: DDS textures (DXT1 / 3 / 5, BC4 / 5 / 7, RGBA, 565, size that is not a power of two): nothing loaded before (the image library was built without DDS). Materials, Solid + Texture, Image Editor, F12 = desktop.
import struct, tempfile, math
T = tempfile.mkdtemp()
def dds(name, w, h, body, fourcc=b'\0\0\0\0', bits=0, masks=(0, 0, 0, 0), flags=4, dx10=b''):
    p = os.path.join(T, name + '.dds'); open(p, 'wb').write(b'DDS ' + struct.pack('<7I44x', 124, 0x1007, h, w, 0, 0, 0) + struct.pack('<II4s5I', 32, flags, fourcc, bits, *masks) + struct.pack('<IIIII', 0x1000, 0, 0, 0, 0) + dx10 + body); return p
def c565(x, y, n): return int(31 * x / n) << 11 | int(63 * y / n) << 5 | (15 if (x // 4 + y // 4) % 2 else 0)
def dxt1(w, h): return [struct.pack('<HHI', max(c565(x, y, w), 1), c565(w - 1 - x, y, w) // 2, 0x1b1b1b1b if x % 3 else 0x00ffaa55) for y in range(0, h, 4) for x in range(0, w, 4)]
def alpha5(i): return struct.pack('<BB6s', 255, 40, bytes([(i * 40) % 256, 77, 130, 5, 9, 200]))
def files():
    n = 64; b = dxt1(n, n); raw = bytes(v for y in range(48) for x in range(80) for v in (x * 3, y * 5, 255 - x * 3, 255 if (x // 8 + y // 8) % 2 else 90))
    return [dds('dxt1', n, n, b''.join(b), b'DXT1'), dds('dxt3', n, n, b''.join(bytes([0xf0, 0x3c, 0xff, i % 256] * 2) + x for i, x in enumerate(b)), b'DXT3'), dds('dxt5', n, n, b''.join(alpha5(i) + x for i, x in enumerate(b)), b'DXT5'),
            dds('bc5', n, n, b''.join(alpha5(i) + alpha5(i * 3) for i in range(len(b))), b'ATI2'), dds('bc7', n, n, bytes((i * 37 + i // 16) % 256 | (64 if i % 16 == 0 else 0) for i in range(n * n)), b'DX10', dx10=struct.pack('<5I', 98, 3, 0, 1, 0)), dds('npot', 60, 36, b''.join(dxt1(60, 36)), b'DXT1'),
            dds('rgba', 80, 48, raw, bits=32, masks=(255, 255 << 8, 255 << 16, 255 << 24), flags=0x41), dds('x565', n, n, b''.join(struct.pack('<H', c565(x, y, n)) for y in range(n) for x in range(n)), bits=16, masks=(0xf800, 0x7e0, 0x1f, 0), flags=0x40)]
def scene(shade):
    def f():
        s = clean(shade, dist=11, q=(.7071, .7071, 0, 0))
        for i, p in enumerate(files()):
            m = mat(os.path.basename(p), (.8, .8, .8)); t = m.node_tree; im = t.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(p); b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); t.links.new(im.outputs[0], b.inputs['Base Color']); t.links.new(im.outputs[1], b.inputs['Alpha']); t.nodes.active = im
            M.primitive_plane_add(size=1.8, location=((i % 4 - 1.5) * 2, 0, (.5 - i // 4) * 2), rotation=(math.pi / 2, 0, 0)); bpy.context.object.data.materials.append(m)
        bpy.context.object.select_set(False)
        if shade == 'SOLID': s.shading.color_type = 'TEXTURE'
    return f
def editor(k):
    def f(): scene('SOLID')(); a = area(); a.type = 'IMAGE_EDITOR'; a.spaces[0].image = bpy.data.images[k + '.dds']
    return f
def back(): area().type = 'VIEW_3D'
def f12():
    scene('SOLID')(); sc = bpy.context.scene; c = bpy.data.objects.new('C', bpy.data.cameras.new('C')); bpy.context.collection.objects.link(c); c.location = (0, -12, 0); c.rotation_euler = (math.pi / 2, 0, 0); sc.camera = c; sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x, sc.render.resolution_y = 800, 500; sc.eevee.taa_render_samples = 16; sc.render.filepath = os.path.join(T, 'r.png')
    O.render.render(write_still=True); a = area(); a.type = 'IMAGE_EDITOR'; a.spaces[0].image = bpy.data.images.load(sc.render.filepath)
run([('warm', scene('MATERIAL')), ('material', scene('MATERIAL')), ('rendered', scene('RENDERED')), ('solid', scene('SOLID')), ('ed_dxt5', editor('dxt5')), ('ed_bc7', (back, editor('bc7'))), ('f12', (back, f12))])
