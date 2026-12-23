# Stage 6.1: views for the comparison web / desktop. Shared part: rf_set(mode) after a load without the file's own windows (= same 3D view
# size on both sides). On desktop (RF_BLEND, RF_SHOTS) it also runs the whole walk: as opened, Solid, Material Preview, Rendered + redraw time.
import bpy, sys, os, time
def rf_v3d():
    w = bpy.context.window_manager.windows[0]; a = max((a for a in w.screen.areas if a.type == 'VIEW_3D'), key=lambda a: a.width * a.height, default=None)
    return a and dict(window=w, screen=w.screen, area=a, region=next(r for r in a.regions if r.type == 'WINDOW'))
def rf_set(mode):
    c = rf_v3d()
    if not c: return 'no 3D view'
    s = c['area'].spaces[0]; r = s.region_3d
    if mode == 'SOLID':
        with bpy.context.temp_override(**c):
            if bpy.context.scene.camera: r.view_perspective = 'CAMERA'; bpy.ops.view3d.view_center_camera()
            else: bpy.ops.view3d.view_all()
    s.shading.type = mode; c['area'].tag_redraw(); return bpy.context.scene.render.engine
def rf_mem(): # Blender's own count (guarded alloc), the same number exists on both sides
    return bpy.context.scene.statistics(bpy.context.view_layer).split('Memory: ')[-1].split(' |')[0]
if os.environ.get('RF_BLEND'):
    D = os.environ['RF_SHOTS']; W = float(os.environ.get('RF_WAIT', '1')); t0 = time.time()
    def out(*a): print('RFD', *a, flush=True)
    def shot(n):
        w = bpy.context.window_manager.windows[0]
        with bpy.context.temp_override(window=w, area=w.screen.areas[0]): bpy.ops.screen.screenshot(filepath=os.path.join(D, n + '.png'))
        out('shot', n); out('blender_mem', n, rf_mem())
    def perf(n):
        from mathutils import Quaternion
        c = rf_v3d(); r = c['area'].spaces[0].region_3d; q = r.view_rotation.copy()
        if r.view_perspective == 'CAMERA': r.view_perspective = 'PERSP'
        t = time.time()
        with bpy.context.temp_override(**c):
            for i in range(20): r.view_rotation = q @ Quaternion((0, 1, 0), .05 * i); bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP', iterations=1)
        out('redraw_ms', n, round((time.time() - t) / 20 * 1000, 1)); r.view_rotation = q; rf_set('SOLID')
    def o1(): t = time.time(); bpy.ops.wm.open_mainfile(filepath=os.environ['RF_BLEND']); out('open_s', round(time.time() - t, 1))
    def o2(): bpy.ops.wm.open_mainfile(filepath=os.environ['RF_BLEND'], load_ui=False)
    P = [(o1, 2), (lambda: None, 8), (lambda: shot('open'), .5), (o2, 3), (lambda: out('engine', rf_set('SOLID')), 6), (lambda: shot('solid'), .5), (lambda: perf('solid'), .5),
         (lambda: rf_set('MATERIAL'), 25 * W), (lambda: shot('material'), .5), (lambda: perf('material'), .5), (lambda: rf_set('RENDERED'), 40 * W), (lambda: shot('rendered'), .5), (lambda: bpy.ops.wm.quit_blender(), 1)]
    def tick():
        f, w = P.pop(0)
        try: f()
        except Exception as e: out('ERR', repr(e)[:300])
        return w if P else None
    bpy.app.timers.register(tick, first_interval=2.0, persistent=True)
    bpy.app.timers.register(lambda: out('alive', round(time.time() - t0)) or 10.0, first_interval=10.0, persistent=True)
