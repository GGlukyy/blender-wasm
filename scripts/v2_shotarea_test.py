# Hunt (6. 12.): bpy.ops.screen.screenshot on web = black? (WM_window_pixels_read, no sync GPU readback). OPS shotarea PASS if the PNG has UI content.
import bpy, sys, os
def out(*a): print(*a); sys.stdout.flush()
P = '/tmp/shotarea_test.png'
def go():
    try:
        w = bpy.context.window_manager.windows[0]
        with bpy.context.temp_override(window=w, screen=w.screen):
            a = next(a for a in w.screen.areas if a.type == 'VIEW_3D')
        with bpy.context.temp_override(window=w, screen=w.screen, area=a):
            r = bpy.ops.screen.screenshot_area(filepath=P)
        im = bpy.data.images.load(P); px = im.pixels[:]; n = len(px) // 4
        mean = sum(px[i] for i in range(0, len(px), 4 * 97)) / (n / 97); mx = max(px[i] for i in range(0, len(px), 4 * 97))
        out('OPS shotarea %s size=%dx%d mean_r=%.3f max_r=%.3f' % ('PASS' if mx > 0.5 and mean > 0.05 else 'FAIL', im.size[0], im.size[1], mean, mx))
    except Exception as e:
        out('OPS shotarea FAIL', e)
    out('OPS_DONE')
bpy.app.timers.register(go, first_interval=6.0)
