# G7: redraw cost with a big heap (1M-tri mesh in Edit Mode): wm.redraw_timer DRAW_WIN_SWAP ms per redraw, 3 runs.
import bpy, sys, time
def out(*a): print(*a); sys.stdout.flush()
def ctx():
    w = bpy.context.window_manager.windows[0]; a = max(w.screen.areas, key=lambda a: a.width * a.height)
    return bpy.context.temp_override(window=w, area=a, region=[r for r in a.regions if r.type == 'WINDOW'][0])
st = {'i': 0}
def tick():
    st['i'] += 1
    if st['i'] == 1:
        bpy.ops.mesh.primitive_monkey_add(); o = bpy.context.view_layer.objects.active
        o.modifiers.new('s', 'SUBSURF').levels = 5
        with bpy.context.temp_override(active_object=o, object=o): bpy.ops.object.modifier_apply(modifier='s')
        with ctx(): bpy.ops.object.mode_set(mode='EDIT')
        return 6.0
    if st['i'] <= 4:
        with ctx():
            t = time.perf_counter(); bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP', iterations=20); ms = (time.perf_counter() - t) * 1000 / 20
        out('OPS g7 redraw_ms %.1f' % ms); return 2.0
    out('OPS_DONE'); return None
bpy.app.timers.register(tick, first_interval=3.0)
