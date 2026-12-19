# G3 step 0: which CPU shadows are alive per stage (WGPU_SHADOW lines need OPS_ALL=1). Stages 8 s apart.
import bpy, sys
def out(*a): print(*a); sys.stdout.flush()
def v3d():
    w = bpy.context.window_manager.windows[0]; a = max(w.screen.areas, key=lambda a: a.width * a.height)
    return w, a, [r for r in a.regions if r.type == 'WINDOW'][0]
def shading(t):
    w, a, r = v3d(); a.spaces.active.shading.type = t
def s_big():
    shading('SOLID')
    bpy.ops.mesh.primitive_monkey_add(); o = bpy.context.view_layer.objects.active
    o.modifiers.new('s', 'SUBSURF').levels = 5
    with bpy.context.temp_override(active_object=o, object=o): bpy.ops.object.modifier_apply(modifier='s')
def s_edit():
    w, a, r = v3d()
    with bpy.context.temp_override(window=w, area=a, region=r): bpy.ops.object.mode_set(mode='EDIT')
S = [('solid', lambda: shading('SOLID')), ('mp', lambda: shading('MATERIAL')), ('solid2', lambda: shading('SOLID')), ('big', s_big), ('edit', s_edit)]
st = {'i': 0}
def tick():
    if st['i'] >= len(S): out('OPS g3k stage end'); out('OPS_DONE'); return None
    n, f = S[st['i']]
    try: f()
    except Exception as e: out('OPS g3k ERR', n, str(e)[:120])
    out('OPS g3k stage', n); st['i'] += 1
    return 10.0
bpy.app.timers.register(tick, first_interval=4.0)
