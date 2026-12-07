# Viewport Render (render.opengl, scene camera, Solid) web vs desktop 5.3.0: per-channel mean + 8x4 luminance grid.
# Runs on web (ops_test.mjs) and in desktop GUI (quits itself). Also writes the PNG for a visual check.
import bpy, sys, os
def out(*a): print(*a); sys.stdout.flush()
WEB = sys.platform == 'emscripten'
P = '/tmp/vpr_cmp.png' if WEB else os.path.join(os.environ.get('VPR_DIR', '.'), 'vpr_cmp_desk.png')
def stats(tag, path):
    im = bpy.data.images.load(path, check_existing=False); W, H = im.size; px = im.pixels[:]
    m = [sum(px[c::4]) / (W * H) for c in range(4)]
    g = []
    for gy in range(4):
        for gx in range(8):
            s = n = 0
            for y in range(gy * H // 4, (gy + 1) * H // 4, 2):
                for x in range(gx * W // 8, (gx + 1) * W // 8, 2):
                    i = (y * W + x) * 4; s += 0.3 * px[i] + 0.59 * px[i + 1] + 0.11 * px[i + 2]; n += 1
            g.append(round(s / n, 3))
    out('OPS vpr', tag, '%dx%d' % (W, H), 'mean', ' '.join('%.4f' % v for v in m))
    out('OPS vprgrid', tag, ' '.join('%.3f' % v for v in g))
def go():
    try:
        sc = bpy.context.scene; sc.render.resolution_x = 320; sc.render.resolution_y = 180; sc.render.resolution_percentage = 100
        sc.render.filepath = P; sc.render.image_settings.file_format = 'PNG'
        w = bpy.context.window_manager.windows[0]
        a = next(a for a in w.screen.areas if a.type == 'VIEW_3D')
        if os.path.exists(P): os.remove(P)
        with bpy.context.temp_override(window=w, screen=w.screen, area=a, region=[r for r in a.regions if r.type == 'WINDOW'][0]):
            bpy.ops.render.opengl(write_still=True, view_context=False)
        stats('solid', P)
        sc.display.shading.color_type = 'RANDOM'; sc.display.shading.show_cavity = True   # view_context=False uses scene display shading
        with bpy.context.temp_override(window=w, screen=w.screen, area=a, region=[r for r in a.regions if r.type == 'WINDOW'][0]):
            bpy.ops.render.opengl(write_still=True, view_context=False)
        stats('random_cavity', P)
        sc.render.resolution_x = 1920; sc.render.resolution_y = 1080   # > one canvas strip (682 rows)
        with bpy.context.temp_override(window=w, screen=w.screen, area=a, region=[r for r in a.regions if r.type == 'WINDOW'][0]):
            bpy.ops.render.opengl(write_still=True, view_context=False)
        stats('big', P)
    except Exception as e:
        out('OPS vpr ERR', str(e)[:200])
    out('OPS_DONE')
    if not WEB: bpy.ops.wm.quit_blender()
bpy.app.timers.register(go, first_interval=6.0 if WEB else 3.0)
