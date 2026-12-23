# H62: the CJK font arrives while Blender runs (iPad build) -> UI fonts are reloaded. Runs _fonts_reload() taken from demo/src/main.js in desktop Blender, where the
# bug is deterministic: start without the font, add it, reload, 20x. raw = Blender's own reload (must stay wrong: else upstream fixed it and the workaround can go).
import bpy, blf, os, re, shutil
d = os.path.join(bpy.utils.system_resource('DATAFILES'), 'fonts'); _CJK_FONT = os.path.join(d, 'Noto Sans CJK Regular.woff2'); keep = os.path.join(d, '..', 'cjk.keep')
assert d.startswith(os.environ['BLENDER_SYSTEM_DATAFILES']), d
shutil.move(_CJK_FONT, keep)
src = open(os.environ['MAIN_JS'], encoding='utf-8').read()
exec(re.search(r'^def _fonts_reload\(\):\n(?:    .*\n)+', src, re.M)[0])
v = bpy.context.preferences.view; S = '日本語のテキスト 한국어 中文'
def raw(): v.font_path_ui = v.font_path_ui
def w(): blf.size(0, 20.0); return round(blf.dimensions(0, S)[0], 1)
raw(); w0 = w(); bad = {}
for name, f in (('raw', raw), ('fn', _fonts_reload), ('raw2', raw), ('fn2', _fonts_reload)):
    bad[name] = 0
    for i in range(20):
        if os.path.exists(_CJK_FONT): os.remove(_CJK_FONT)
        f(); a = w(); shutil.copyfile(keep, _CJK_FONT); f(); b = w()
        bad[name] += a != w0 or b == w0
print('CJK_RELOAD', bad, 'of 20, width without / with the font', w0, b)
print('CJK_RELOAD', 'PASS' if bad['fn'] == bad['fn2'] == 0 else 'FAIL', '' if bad['raw'] else '(Blender itself is right now: the workaround can go)')
