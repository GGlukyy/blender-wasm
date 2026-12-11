# H73 leftover (11. 12.): texture paint Quick Edit / Apply Camera Image take the viewport via
# ED_view3d_draw_offscreen_imbuf (paint.image_from_view). Desktop 5.3.0 GUI (Win, 1400x850): 512x512, transparent bg,
# nonzero=0.010 center=0.439 corner=0 — web PC + lean sim identical (H74 canvas readback). OPS qedit PASS = desktop numbers.
import bpy, sys
def out(*a): print(*a); sys.stdout.flush()
P = '/tmp/qedit_test.png'
def go():
    try:
        w = bpy.context.window_manager.windows[0]
        a = next(a for a in w.screen.areas if a.type == 'VIEW_3D'); rg = next(r for r in a.regions if r.type == 'WINDOW')
        with bpy.context.temp_override(window=w, screen=w.screen, area=a, region=rg):
            r = bpy.ops.paint.image_from_view(filepath=P)  # image 'image_view' (not saved)
        im = next(i for i in bpy.data.images if i.name.startswith('image_view')); px = im.pixels[:]; n = len(px) // 4; W, H = im.size
        mean = sum(px[i] for i in range(0, len(px), 4 * 97)) / (n / 97); mx = max(px[i] for i in range(0, len(px), 4 * 97))
        nz = sum(1 for i in range(0, len(px), 4 * 97) if px[i] > 0.01) / (n / 97); ma = sum(px[i + 3] for i in range(0, len(px), 4 * 97)) / (n / 97)
        out('OPS qedit_stats nonzero=%.3f mean_a=%.3f' % (nz, ma))
        c = 4 * ((H // 2) * W + W // 2); edge = 4 * (5 * W + 5)
        out('OPS qedit %s %s size=%dx%d mean_r=%.3f max_r=%.3f center=%.3f corner=%.3f' % ('PASS' if abs(nz - 0.010) < 0.004 and abs(px[c] - 0.439) < 0.03 and px[edge] == 0.0 else 'FAIL', r, W, H, mean, mx, px[c], px[edge]))
    except Exception as e:
        out('OPS qedit FAIL', repr(e))
    out('OPS_DONE')
    if sys.platform != 'emscripten': bpy.ops.wm.quit_blender()
bpy.app.timers.register(go, first_interval=6.0)
