# Upstream bug candidate: a font loaded after another one was unloaded can show no glyphs (empty boxes).
# blf_font_free() clears FreeType's character map cache only while the face is open. The cache holds 8 faces (BLF_CACHE_MAX_FACES); with more fonts in use a face
# is evicted (font->face = nullptr) and its entries stay. The entries are keyed by the address of FontBLF: a new font at the same address gets the old answers.
# blender -b --factory-startup --python blf_stale_cmap.py
import blf, bpy, glob, os, shutil, tempfile
S = '日本語한국어'
fonts = os.path.join(bpy.utils.system_resource('DATAFILES'), 'fonts')
tmp = tempfile.mkdtemp()
def copy(src, name): return shutil.copyfile(os.path.join(fonts, src), os.path.join(tmp, name))
def width(path, load=blf.load):
    f = load(path); blf.disable(f, blf.NO_FALLBACK); blf.enable(f, blf.NO_FALLBACK); blf.size(f, 20.0); return round(blf.dimensions(f, S)[0], 1)
good = width(copy('Noto Sans CJK Regular.woff2', 'ref.woff2'))
others = [copy('DejaVuSansMono.woff2', 'o%d.woff2' % i) for i in range(12)]
def run(name, evict, clean):
    bad = 0
    for n in range(8):
        a = copy('Inter.woff2', '%s_a%d.woff2' % (name, n))
        width(a)                        # Inter has no CJK glyphs: "no glyph" is cached
        if evict:
            for o in others: width(o)   # 12 more faces: the face of a is evicted
        if clean: blf.size(blf.load(a), 33.0); blf.unload(a)  # a new size opens the face again -> blf_font_free() clears the entries
        blf.unload(a)
        w = width(copy('Noto Sans CJK Regular.woff2', '%s_cjk%d.woff2' % (name, n)))
        if w != good: bad += 1
    print('BLF', name, 'wrong width in %d of 8 rounds' % bad); return bad
r = run('control_no_eviction', False, False), run('evicted', True, False), run('evicted_face_reopened', True, True)
print('BLF RESULT', 'REPRODUCED' if r[1] else 'not reproduced', r, bpy.app.version_string)
