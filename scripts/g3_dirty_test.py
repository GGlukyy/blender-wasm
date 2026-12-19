# G3 step 1 (DIRTY): re-upload bytes per frame with a visible 1M-tri mesh (Object Mode Solid + Edit Mode).
# Prints OPS g3d <mode> redraw_ms; WGPU_STATS lines (writes=N/KB) come with OPS_ALL=1.
import bpy, sys, time
def out(*a): print(*a); sys.stdout.flush()
def ctx():
    w = bpy.context.window_manager.windows[0]; a = max(w.screen.areas, key=lambda a: a.width * a.height)
    return bpy.context.temp_override(window=w, area=a, region=[r for r in a.regions if r.type == 'WINDOW'][0])
st = {'i': 0}
def tick():
    st['i'] += 1; i = st['i']
    if i == 1:
        bpy.ops.mesh.primitive_monkey_add(); o = bpy.context.view_layer.objects.active
        o.modifiers.new('s', 'SUBSURF').levels = 5
        with bpy.context.temp_override(active_object=o, object=o): bpy.ops.object.modifier_apply(modifier='s')
        return 6.0
    if i in (2, 3, 5, 6):
        mode = 'object' if i < 4 else 'edit'
        with ctx():
            t = time.perf_counter(); bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP', iterations=20); ms = (time.perf_counter() - t) * 1000 / 20
        out('OPS g3d %s redraw_ms %.1f' % (mode, ms)); return 2.0
    if i == 4:
        with ctx(): bpy.ops.object.mode_set(mode='EDIT')
        return 6.0
    out('OPS_DONE'); return None
bpy.app.timers.register(tick, first_interval=3.0)
