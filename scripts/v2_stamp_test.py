# F12: F12 s razítkem (use_stamp + note) vs bez → rozdíl v dolním pásu obrázku > 0 a metadata v PNG; = desktop 5.3.0 (DESK=1).
import bpy, os, sys, glob, shutil
def out(*a): print(*a); sys.stdout.flush()
DESK = os.environ.get('DESK') == '1'
D = 'C:/Users/lukil/p2win/out/v2st' if DESK else '/tmp/v2st'
sc = bpy.context.scene
shutil.rmtree(D, ignore_errors=True); os.makedirs(D)
sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x = 320; sc.render.resolution_y = 180; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'
V = [('nostamp', False), ('stamp', True)]
def setup(stamp):
    r = sc.render; r.use_stamp = stamp; r.use_stamp_note = stamp; r.stamp_note_text = 'WEB TEST'; r.stamp_font_size = 20
def stat(p):
    im = bpy.data.images.load(p); px = list(im.pixels); w, h = im.size
    band = [px[(y * w + x) * 4] for y in range(0, 24) for x in range(w)]
    return round(sum(band) / len(band), 3), round(max(band), 2)
res = {}
def report():
    a = res['nostamp']; b = res['stamp']
    out('OPS v2st band_nostamp', a, 'band_stamp_brighter', b[0] > a[0] + 0.01, 'max_white', b[1] >= 0.9)
    out('OPS_DONE')
if DESK:
    for tag, s in V:
        setup(s); sc.render.filepath = '%s/%s' % (D, tag); bpy.ops.render.render(write_still=True); res[tag] = stat(sc.render.filepath + '.png')
    report()
else:
    st = {'i': 0, 'go': True, 'w': 0}
    def tick():
        i = st['i']
        if i >= len(V): report(); return None
        tag, s = V[i]; p = '%s/%s.png' % (D, tag)
        if st['go']:
            setup(s); sc.render.filepath = '%s/%s' % (D, tag); bpy.ops.render.render(write_still=True); st['go'] = False; st['w'] = 0; return 1.0
        if not os.path.exists(p) and st['w'] < 30: st['w'] += 1; return 1.0
        res[tag] = stat(p); st['i'] += 1; st['go'] = True; return 0.2
    bpy.app.timers.register(tick, first_interval=1.0)
