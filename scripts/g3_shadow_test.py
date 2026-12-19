# G3 (measure only): wasm heap cost of a 1M-triangle mesh's draw batches. Hidden object = no GPU batch; unhide =
# batches built (GPU buffers + the WebGPU backend's CPU shadow copies). g3_shadow_win.sh samples heap_used_mb per stage.
import bpy, sys
def out(*a): print(*a); sys.stdout.flush()
st = {'i': 0}
def ctx():
    w = bpy.context.window_manager.windows[0]; a = max(w.screen.areas, key=lambda a: a.width * a.height)
    return bpy.context.temp_override(window=w, area=a, region=[r for r in a.regions if r.type == 'WINDOW'][0])
def s_base(): pass
def s_hidden():
    bpy.ops.mesh.primitive_monkey_add(); o = bpy.context.view_layer.objects.active; o.name = 'Big'
    o.modifiers.new('s', 'SUBSURF').levels = 5
    with bpy.context.temp_override(active_object=o, object=o): bpy.ops.object.modifier_apply(modifier='s')
    o.hide_set(True)
    m = o.data; out('OPS g3 mesh v=%d e=%d f=%d tris=%d' % (len(m.vertices), len(m.edges), len(m.polygons), sum(len(p.vertices) - 2 for p in m.polygons)))
def s_shown(): bpy.data.objects['Big'].hide_set(False)
def s_edit():
    o = bpy.data.objects['Big']; bpy.context.view_layer.objects.active = o; o.select_set(True)
    with ctx(): bpy.ops.object.mode_set(mode='EDIT')
def s_object():
    with ctx(): bpy.ops.object.mode_set(mode='OBJECT')
def s_deleted():
    o = bpy.data.objects['Big']; m = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(m)
S = [('base', s_base), ('hidden', s_hidden), ('shown', s_shown), ('edit', s_edit), ('object', s_object), ('deleted', s_deleted)]
def tick():
    if st['i'] >= len(S): out('OPS_DONE'); return None
    n, f = S[st['i']]
    try: f()
    except Exception as e: out('OPS g3 ERR', n, str(e)[:120])
    out('OPS g3 stage', n); st['i'] += 1
    return 8.0
bpy.app.timers.register(tick, first_interval=3.0)
