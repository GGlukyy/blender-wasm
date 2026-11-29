# F8: obří obrázky (images.new) — web nesmí spadnout; buď vznikne, nebo chyba. Po každém pokusu jednoduchá akce (kostka) musí dál jít.
import bpy, sys
def out(*a): print(*a); sys.stdout.flush()
S = [(4096, 4096, True), (8192, 8192, False), (8192, 8192, True), (16384, 16384, False), (16384, 16384, True)]
st = {'i': 0}
def tick():
    i = st['i']
    if i >= len(S):
        out('OPS_DONE'); return None
    w, h, fl = S[i]; st['i'] += 1
    try:
        im = bpy.data.images.new('big%d' % i, w, h, float_buffer=fl); ok = im.has_data
        out('OPS v2big', w, h, 'float' if fl else 'byte', 'created has_data=%s' % ok)
        if ok:  # F8: im.pixels na obřím obrázku shodil celý web (wasm32: 4 GB kopie) → teď prázdné pole
            try: n = len(im.pixels); v = im.pixels[0] if n and w != 8192 else None; out('OPS v2big pixels', w, h, 'len', n, 'ok')  # 8192² = 1 GB kopie, přeskočit
            except Exception as e: out('OPS v2big pixels', w, h, 'ERR', type(e).__name__)
        bpy.data.images.remove(im)
    except Exception as e:
        out('OPS v2big', w, h, 'float' if fl else 'byte', 'ERR', str(e)[:80])
    bpy.ops.mesh.primitive_cube_add(); out('OPS v2big alive', len(bpy.data.objects))
    return 2.0
bpy.app.timers.register(tick, first_interval=1.0)
