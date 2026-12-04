# Lov chyb (4. 12.): operace s obrázky vs desktop 5.3.0 GUI: image.flip/invert/resize (editor obrázků), Image.scale, pack/unpack,
# save PNG → reload, generated typy, pixels foreach. Podpis = součty kanálů. DESK=1: desktop GUI, výsledek do souboru, quit.
import bpy, sys, os
DESK = os.environ.get('DESK') == '1'
OUTF = 'C:/Users/lukil/p2win/out/v2img_desk.txt'
D = 'C:/Users/lukil/p2win/out/v2img' if DESK else '/tmp/v2img'
os.makedirs(D, exist_ok=True)
if DESK and os.path.exists(OUTF): os.remove(OUTF)
def out(*a):
    print(*a); sys.stdout.flush()
    if DESK: open(OUTF, 'a').write(' '.join(str(x) for x in a) + '\n')
C = bpy.context
def sums(img):
    px = img.pixels[:]; return tuple(round(sum(px[c::4]), 2) for c in range(4)) + (img.size[0], img.size[1])
def grad(name='G', w=32, h=16):
    img = bpy.data.images.new(name, w, h, alpha=True); px = []
    for y in range(h):
        for x in range(w): px += [x / (w - 1), y / (h - 1), 0.25, 1.0]
    img.pixels = px; return img
def ie(img, fn):
    w = C.window_manager.windows[0]; a = max(w.screen.areas, key=lambda a: a.width * a.height); old = a.type
    a.type = 'IMAGE_EDITOR'; a.spaces[0].image = img
    r = [r for r in a.regions if r.type == 'WINDOW'][0]
    try:
        with C.temp_override(window=w, area=a, region=r, edit_image=img): fn()
    finally: a.type = old
res = {}
def t_flip_x(): img = grad(); ie(img, lambda: bpy.ops.image.flip(use_flip_x=True)); return sums(img) + (round(img.pixels[0], 3),)
def t_flip_y(): img = grad(); ie(img, lambda: bpy.ops.image.flip(use_flip_y=True)); return sums(img) + (round(img.pixels[1], 3),)
def t_invert(): img = grad(); ie(img, lambda: bpy.ops.image.invert(invert_r=True, invert_g=True)); return sums(img)
def t_resize(): img = grad(); ie(img, lambda: bpy.ops.image.resize(size=(13, 7))); return sums(img)
def t_scale(): img = grad(); img.scale(64, 8); return sums(img)
def t_pack():
    img = grad(); img.filepath_raw = D + '/p.png'; img.file_format = 'PNG'; img.save(); img.pack(); n = len(img.packed_file.data) > 100
    img.unpack(method='WRITE_ORIGINAL'); img.reload(); return sums(img) + (n,)
def t_save_reload():
    img = grad(); p = D + '/s.png'; img.save(filepath=p) if hasattr(img, 'save') else None
    i2 = bpy.data.images.load(p, check_existing=False); return sums(i2)
def t_generated(kind):
    def f(): img = bpy.data.images.new('X' + kind, 64, 64); img.generated_type = kind; img.update(); return sums(img)
    return f
def t_float(): img = bpy.data.images.new('F', 8, 8, float_buffer=True); img.pixels = [2.0, 0.5, -1.0, 1.0] * 64; return sums(img)
V = [('flip_x', t_flip_x), ('flip_y', t_flip_y), ('invert', t_invert), ('resize', t_resize), ('scale', t_scale), ('pack', t_pack),
     ('save_reload', t_save_reload), ('gen_uv', t_generated('UV_GRID')), ('gen_color', t_generated('COLOR_GRID')), ('float', t_float)]
def go():
    for tag, fn in V:
        try: res[tag] = fn()
        except Exception as e: res[tag] = 'ERR ' + str(e)[-150:].replace('\n', ' ')
    for tag, _ in V: out('OPS v2img', tag, res.get(tag))
    out('OPS_DONE')
    if DESK: bpy.ops.wm.quit_blender()
bpy.app.timers.register(lambda: (go(), None)[1], first_interval=4.0)
