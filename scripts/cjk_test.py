# P0: CJK font líně. Před: font v /assets není (lean), japonský text = náhradní znaky. Žádost WEB_CJK_NEED (tu tiskne main.js
# timer při jazyce zh/ja/ko; web build je ale bez WITH_INTERNATIONAL, jazyk přepnout nejde) → JS font dotáhne, Blender znovu
# načte fonty → šířka textu jako s fontem od startu (PC build). OPS řádky čte scripts/cjk_win.sh.
import bpy, sys, os, blf
def out(*a):
    print(*a); sys.stdout.flush()
FONT = os.path.join(bpy.utils.system_resource('DATAFILES'), 'fonts', 'Noto Sans CJK Regular.woff2')
S = '日本語のテキスト 한국어 中文'
def w():
    blf.size(0, 20.0); return round(blf.dimensions(0, S)[0], 1)
st = {'t': 0, 'w0': w()}
out('OPS cjk before exists', os.path.exists(FONT), 'w', st['w0'], 'lang', bpy.context.preferences.view.language)
if not os.path.exists(FONT): print('WEB_CJK_NEED test', flush=True)
def _wait():
    st['t'] += 1
    # font existuje → Blender ho přenačte až v dalším ticku main.js timeru (~1 s): čekat na změnu šířky (max 20 s)
    if os.path.exists(FONT) and st['t'] > 3 and (w() != st['w0'] or st['t'] > 40) or st['t'] > 60:
        out('OPS cjk after exists', os.path.exists(FONT), 'w', w())
        try:
            fid = blf.load(FONT); blf.size(fid, 20.0); out('WEB_CJKDBG direct id', fid, 'w', round(blf.dimensions(fid, S)[0], 1))
            import shutil; shutil.copyfile(FONT, '/tmp/cjk_copy.woff2'); f2 = blf.load('/tmp/cjk_copy.woff2'); blf.size(f2, 20.0)
            out('WEB_CJKDBG fresh id', f2, 'w', round(blf.dimensions(f2, S)[0], 1))
            import hashlib; b = open(FONT, 'rb').read(); out('WEB_CJKDBG size', os.path.getsize(FONT), 'read', len(b), 'md5', hashlib.md5(b).hexdigest(), 'head', b[:4])
        except Exception as e: out('WEB_CJKDBG read ERR', e)
        # H62: 20 more reloads of the UI fonts, the Japanese text must keep its width every time (the late-font case itself, deterministic: cjk_reload.sh)
        fn = bpy.app.driver_namespace.get('_web_fonts_reload'); v = bpy.context.preferences.view; good = w(); res = {}
        def raw(): v.font_path_ui = v.font_path_ui
        for name, f in (('raw', raw), ('fn', fn or raw)):
            res[name] = 0
            for i in range(20): w(); f(); res[name] += w() != good
        if fn: fn()
        out('OPS cjk reload wrong raw', res['raw'], 'fn', res['fn'], 'of 20')
        for a in bpy.context.screen.areas: a.tag_redraw()
        bpy.app.timers.register(lambda: (out('OPS_DONE'), None)[1], first_interval=4.0)
        return None
    return 0.5
bpy.app.timers.register(_wait, first_interval=0.5)
