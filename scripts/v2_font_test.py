# F7: 3D text s fonty z datafiles (woff2) + vestavěný, extrude/bevel, převod na mesh → počty vrcholů/ploch = desktop 5.3.0.
import bpy, os, sys
def out(*a): print(*a); sys.stdout.flush()
R = bpy.utils.system_resource('DATAFILES', path='fonts')
def run():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for f in ('builtin', 'DejaVuSansMono.woff2', 'Inter.woff2', 'NotoSansArabic-VariableFont_wdth,wght.woff2'):
        try:
            bpy.ops.object.text_add(); o = bpy.context.object; o.data.body = 'Ahoj Blender 123 ščř' if 'Arabic' not in f else 'مرحبا'
            if f != 'builtin': o.data.font = bpy.data.fonts.load(os.path.join(R, f), check_existing=True)
            o.data.extrude = 0.1; o.data.bevel_depth = 0.02; o.data.resolution_u = 4
            bpy.ops.object.convert(target='MESH'); m = bpy.context.object.data
            out('OPS v2font', f, 'v=%d f=%d' % (len(m.vertices), len(m.polygons)))
            bpy.data.objects.remove(bpy.context.object)
        except Exception as e: out('OPS v2font', f, 'ERR', str(e).strip()[:80])
    out('OPS_DONE')
if os.environ.get('DESK') == '1': run()
else: bpy.app.timers.register(lambda: run(), first_interval=1.0)
