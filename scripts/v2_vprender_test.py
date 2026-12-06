# Hunt (6. 12.): Viewport Render (render.opengl) image on web = black? OPS vpr PASS if the written PNG has content.
import bpy, sys, os
def out(*a): print(*a); sys.stdout.flush()
P = '/tmp/vpr_test.png'
def go():
    try:
        sc = bpy.context.scene; sc.render.resolution_x = 320; sc.render.resolution_y = 180; sc.render.resolution_percentage = 100
        sc.render.filepath = P; sc.render.image_settings.file_format = 'PNG'
        w = bpy.context.window_manager.windows[0]
        a = next(a for a in w.screen.areas if a.type == 'VIEW_3D')
        with bpy.context.temp_override(window=w, screen=w.screen, area=a, region=[r for r in a.regions if r.type == 'WINDOW'][0]):
            r = bpy.ops.render.opengl(write_still=True)
        if not os.path.exists(P): out('OPS vpr FAIL nofile', r); out('OPS_DONE'); return
        im = bpy.data.images.load(P); px = im.pixels[:]
        mx = max(px[i] for i in range(0, len(px), 4 * 13)); mean = sum(px[i] for i in range(0, len(px), 4 * 13)) / (len(px) / 52)
        out('OPS vpr %s size=%dx%d mean_r=%.3f max_r=%.3f' % ('PASS' if mx > 0.2 and mean > 0.03 else 'FAIL', im.size[0], im.size[1], mean, mx))
    except Exception as e:
        out('OPS vpr FAIL', str(e)[:150])
    out('OPS_DONE')
bpy.app.timers.register(go, first_interval=6.0)
