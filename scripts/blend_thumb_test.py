# .blend thumbnail on save (camera preview, default scene) web vs desktop: size + mean RGB + 4x4 luminance grid.
# Web: not /tmp — Blender skips thumbnails for .blend files inside the temp dir (imbuf thumbs.cc skip_thumbnails_for_filepath, desktop too).
import bpy, bpy.utils.previews, sys, os
def out(*a): print(*a); sys.stdout.flush()
WEB = sys.platform == 'emscripten'
P = os.path.expanduser('~/thumb_test.blend') if WEB else os.path.join(os.environ.get('VPR_DIR', '.'), 'thumb_test.blend')
def go():
    try:
        out('OPS thumbpref', bpy.context.preferences.filepaths.file_preview_type)  # default (web used to force NONE), not set here
        bpy.ops.wm.save_as_mainfile(filepath=P, copy=True)
        pc = bpy.utils.previews.new(); pv = pc.load('t', P, 'BLEND')
        W, H = pv.image_size
        px = list(pv.image_pixels_float) if W else []
        if not px:
            out('OPS thumb FAIL no thumbnail size=%dx%d' % (W, H))
        else:
            m = [sum(px[c::4]) / (W * H) for c in range(3)]
            g = []
            for gy in range(4):
                for gx in range(4):
                    s = n = 0
                    for y in range(gy * H // 4, (gy + 1) * H // 4):
                        for x in range(gx * W // 4, (gx + 1) * W // 4):
                            i = (y * W + x) * 4; s += 0.3 * px[i] + 0.59 * px[i + 1] + 0.11 * px[i + 2]; n += 1
                    g.append(s / n)
            out('OPS thumb size %dx%d mean %.3f %.3f %.3f' % (W, H, *m))
            out('OPS thumbgrid ' + ' '.join('%.3f' % v for v in g))
        bpy.utils.previews.remove(pc)
    except Exception as e:
        out('OPS thumb ERR', str(e)[:200])
    out('OPS_DONE')
    if not WEB: bpy.ops.wm.quit_blender()
bpy.app.timers.register(go, first_interval=6.0 if WEB else 3.0)
