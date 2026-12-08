# Lov chyb (8. 12.): image ops (scale/resize/invert/flip/rotate/colorspace/pack/save formats/reload) (noise, kdtree, bvhtree, geometry, Matrix/Quaternion/Euler/Color, interpolate) = desktop 5.3.0.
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
    try: wipe(); sc.frame_set(1); out('OPS v2im', name, fn())
    except Exception as e: out('OPS v2im', name, 'ERR', type(e).__name__, str(e)[:60])

import os
def mk(w=8, h=6, float_buffer=False):
    im = bpy.data.images.new('t', w, h, float_buffer=float_buffer, alpha=True); im.pixels = [v for y in range(h) for x in range(w) for v in (x / (w - 1), y / (h - 1), ((x * 3 + y) % 7) / 6, 0.5 + 0.5 * (x % 2))]; return im
def st(im): px = list(im.pixels); n = len(px) // 4; return [im.size[0], im.size[1], im.channels, [round(sum(px[c::4]) / n, 3) + 0.0 for c in range(4)]]
def i_scale(): im = mk(); im.scale(13, 5); return st(im)
def i_scale_up(): im = mk(float_buffer=True); im.scale(32, 24); return st(im)
def i_invert():
    im = mk(); bpy.context.view_layer.update(); bpy.ops.image.invert(invert_r=True, invert_g=False, invert_b=True, invert_a=False) if False else None; px = list(im.pixels); return st(im)
def i_cs(): im = mk(); im.colorspace_settings.name = 'Non-Color'; a = st(im); im.colorspace_settings.name = 'sRGB'; return a + st(im)
def i_alpha(): im = mk(); im.alpha_mode = 'PREMUL'; a = st(im); im.alpha_mode = 'NONE'; return a + st(im)
def rt(fmt, ext, **kw):
    im = mk(); sc.render.image_settings.file_format = fmt
    for k, v in kw.items(): setattr(sc.render.image_settings, k, v)
    p = '/tmp/v2im_t' + ext; im.save_render(p, scene=sc); r = bpy.data.images.load(p); return [os.path.getsize(p) > 0] + st(r)
def i_png8(): return rt('PNG', '.png', color_depth='8', color_mode='RGBA', compression=15)
def i_png16(): return rt('PNG', '.png', color_depth='16', color_mode='RGBA', compression=15)
def i_bmp(): return rt('BMP', '.bmp', color_mode='RGB')
def i_tga(): return rt('TARGA', '.tga', color_mode='RGBA')
def i_tgaraw(): return rt('TARGA_RAW', '.tga', color_mode='RGB')
def i_jpg(): return rt('JPEG', '.jpg', color_mode='RGB', quality=100)
def i_exr(): return rt('OPEN_EXR', '.exr', color_depth='32', color_mode='RGBA', exr_codec='ZIP')
def i_exr16(): return rt('OPEN_EXR', '.exr', color_depth='16', color_mode='RGBA', exr_codec='PIZ')
def i_hdr(): return rt('HDR', '.hdr', color_mode='RGB')
def i_tif(): return rt('TIFF', '.tif', color_depth='16', color_mode='RGBA', tiff_codec='DEFLATE')
def i_webp(): return rt('WEBP', '.webp', color_mode='RGBA', quality=100)
def i_pack(): im = mk(); im.filepath_raw = '/tmp/v2im_pack.png'; im.file_format = 'PNG'; im.save(); im2 = bpy.data.images.load('/tmp/v2im_pack.png'); im2.pack(); a = [im2.packed_file is not None, len(im2.packed_file.data) > 0]; im2.unpack(method='USE_ORIGINAL'); return a + st(im2)
def i_gen(): im = bpy.data.images.new('g', 16, 16); im.generated_type = 'COLOR_GRID'; a = st(im); im.generated_type = 'UV_GRID'; im.generated_color = (0.2, 0.4, 0.6, 1); return a + st(im)
def i_copy(): im = mk(); c = im.copy(); c.scale(4, 3); return st(im) + st(c)
def i_reload(): im = mk(); im.filepath_raw = '/tmp/v2im_rl.png'; im.file_format = 'PNG'; im.save(); r = bpy.data.images.load('/tmp/v2im_rl.png'); a = st(r); r.reload(); return a + st(r)
def i_bake_pixels(): im = mk(); px = list(im.pixels); im.pixels[:] = [1 - v for v in px]; return st(im)
CASES = [(k, v) for k, v in list(globals().items()) if callable(v) and k.startswith('i_')]
for n, fn in CASES: case(n, fn)
out('OPS_DONE')
