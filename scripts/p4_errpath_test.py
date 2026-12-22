# P4: library exceptions (OpenEXR, OpenVDB, Alembic, USD, OCIO, std::) must still be caught in Blender code; bad input = same answer as before, no crash.
# One line per case: "OPS P4 <case> <result>"; the shell compares with desktop 5.3.1.
import bpy, os, sys, struct
def out(*a): print(*a); sys.stdout.flush()
D = '/tmp/p4'; os.makedirs(D, exist_ok=True)
def w(n, b):
    p = os.path.join(D, n); open(p, 'wb').write(b); return p
def rd(p): return open(p, 'rb').read()
def case(n, f):
    try: r = f()
    except Exception as e: r = 'EXC ' + type(e).__name__
    out('OPS P4', n, r)
im = bpy.data.images.new('src', 64, 64, float_buffer=True); im.pixels[:] = [((i * 7) % 11) / 11 for i in range(64 * 64 * 4)]
def save(fmt, n):
    s = bpy.context.scene.render.image_settings; s.file_format = fmt; p = os.path.join(D, n); im.save_render(p); return p
def load(p):
    i = bpy.data.images.load(p); r = '%dx%d data=%s px=%d' % (i.size[0], i.size[1], i.has_data, len(i.pixels)); bpy.data.images.remove(i); return r
exr = save('OPEN_EXR', 'ok.exr'); b = rd(exr)
case('exr_ok', lambda: load(exr))
case('exr_trunc_half', lambda: load(w('a.exr', b[:len(b) // 2])))
case('exr_trunc_header', lambda: load(w('b.exr', b[:40])))
case('exr_magic_only', lambda: load(w('c.exr', b[:4])))
case('exr_garbage_data', lambda: load(w('d.exr', b[:400] + b'\xff' * (len(b) - 400))))
for fmt, ext in (('PNG', 'png'), ('JPEG', 'jpg'), ('HDR', 'hdr'), ('TIFF', 'tif')):
    p = save(fmt, 'ok.' + ext); d = rd(p); case(ext + '_trunc', lambda: load(w('t.' + ext, d[:60])))
def vol(p):
    v = bpy.data.volumes.new('v'); v.filepath = p; ok = v.grids.load(); r = 'load=%s n=%d err=%s' % (ok, len(v.grids), bool(v.grids.error_message)); bpy.data.volumes.remove(v); return r
case('vdb_missing', lambda: vol('/tmp/p4/none.vdb'))
case('vdb_trunc', lambda: vol(w('g.vdb', b'\x20BDV' + b'\0' * 4 + struct.pack('<III', 224, 11, 0) + b'\1' + b'a' * 36)))   # random counts instead of the end = endless loop in OpenVDB on desktop too
case('vdb_text', lambda: vol(w('t.vdb', b'hello')))
def remesh(size, clear=False):
    bpy.ops.mesh.primitive_uv_sphere_add(); o = bpy.context.object
    if clear: o.data.clear_geometry()
    o.data.remesh_voxel_size = size
    try: r = str(bpy.ops.object.voxel_remesh())
    except RuntimeError as e: r = 'RuntimeError'
    r += ' v=%d' % len(o.data.vertices); bpy.data.objects.remove(o); return r
case('remesh_ok', lambda: remesh(0.2))
case('remesh_empty', lambda: remesh(0.2, True))
def mod(t, **k):
    bpy.ops.mesh.primitive_uv_sphere_add(); o = bpy.context.object; m = o.modifiers.new('m', t)
    for a, v in k.items(): setattr(m, a, v)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); r = 'v=%d' % len(e.data.vertices); bpy.data.objects.remove(o); return r
case('mod_remesh_voxel', lambda: mod('REMESH', mode='VOXEL', voxel_size=0.2))
def imp(op, n, data):
    p = w(n, data); c = len(bpy.data.objects)
    try: r = str(eval('bpy.ops.' + op)(filepath=p))
    except AttributeError: return 'no operator'
    except RuntimeError: r = 'RuntimeError'
    return r + ' new=%d' % (len(bpy.data.objects) - c)
case('obj_bad', lambda: imp('wm.obj_import', 'b.obj', b'v 1 2\nv a b c\nf 1 2 99999\nf x y z\nf -9 -8 -7\n' + b'\xff' * 50))
case('obj_empty', lambda: imp('wm.obj_import', 'e.obj', b''))
case('stl_trunc', lambda: imp('wm.stl_import', 'b.stl', b'\0' * 80 + struct.pack('<I', 1000) + b'\1' * 70))
case('stl_empty', lambda: imp('wm.stl_import', 'e.stl', b''))
case('ply_bad', lambda: imp('wm.ply_import', 'b.ply', b'ply\nformat ascii 1.0\nelement vertex 100\nproperty float x\nproperty float y\nproperty float z\nend_header\n1 2 3\n'))
case('ply_noheader', lambda: imp('wm.ply_import', 'n.ply', b'nothing here\n'))
case('ply_huge', lambda: imp('wm.ply_import', 'h.ply', b'ply\nformat binary_little_endian 1.0\nelement vertex 9\nproperty float x\nproperty float y\nproperty float z\nelement face 5\nproperty list uchar int vertex_indices\nend_header\n' + b'\1' * 30))
case('svg_bad', lambda: imp('wm.grease_pencil_import_svg', 'b.svg', b'<svg><path d="M 1 2 L"'))
def snd():
    s = bpy.data.sounds.load(w('b.wav', b'RIFF\xff\xff\xff\xffWAVEfmt ' + b'\0' * 20)); r = 'ch=%s' % s.channels; bpy.data.sounds.remove(s); return r
case('wav_bad', snd)
def blend():
    try: 
        with bpy.data.libraries.load(w('bad.blend', b'BLENDER-v503' + b'\xff' * 300)) as (a, c): return 'objects=%d' % len(a.objects)
    except OSError: return 'OSError'
case('blend_bad', blend)
def ocio():
    i = bpy.data.images.new('c', 8, 8)
    try: i.colorspace_settings.name = 'nonsense'; return 'set'
    except TypeError: return 'TypeError'
    finally: bpy.data.images.remove(i)
case('ocio_bad_space', ocio)
case('still_alive', lambda: remesh(0.2))
out('OPS_DONE')
