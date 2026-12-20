# A1: undo/redo right after re-opening a saved .blend (object + edit mode steps), web vs expectation (desktop semantics).
# Prints "OPS a1u <step> <state>" and "OPS a1u PASS|FAIL".
import bpy, sys
def out(*a): print(*a); sys.stdout.flush()
import tempfile, os
P = os.path.join(tempfile.gettempdir(), 'a1u', 'x.blend')
def ctx():
    w = bpy.context.window_manager.windows[0]; a = max(w.screen.areas, key=lambda a: a.width * a.height)
    return bpy.context.temp_override(window=w, area=a, region=[r for r in a.regions if r.type == 'WINDOW'][0])
def state():
    o = bpy.data.objects.get('Cube'); return (round(o.location.x, 2), len(o.data.vertices), o.mode) if o else None
st = {'i': 0, 'log': []}
def step():
    i = st['i']; st['i'] += 1
    with ctx():
        if i == 0:
            os.makedirs(os.path.dirname(P), exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=P)
        elif i == 1: bpy.ops.wm.open_mainfile(filepath=P)
        elif i == 2:
            bpy.context.view_layer.objects.active = bpy.data.objects['Cube']; bpy.ops.transform.translate(value=(2, 0, 0)); bpy.ops.ed.undo_push(message='move')
        elif i == 3: bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.subdivide(); bpy.ops.object.mode_set(mode='OBJECT')
        elif i in (4, 5, 6): bpy.ops.ed.undo()
        elif i in (7, 8): bpy.ops.ed.redo()
        else:
            L = st['log']; out('OPS a1u log', L)
            moved, sub = L[0], L[1]
            ok = moved[0] == 2.0 and sub[1] > 8 and L[3][0] == 0.0 and L[3][1] == 8 and L[5][0] == 2.0 and L[5][1] == 8 and L[6][1] == sub[1]
            out('OPS a1u', 'PASS' if ok else 'FAIL'); out('OPS_DONE')
            if sys.platform != 'emscripten': bpy.ops.wm.quit_blender()
            return None
    if i >= 2: st['log'].append(state()); out('OPS a1u', i, state())
    return 0.6
bpy.app.timers.register(step, first_interval=1.0, persistent=True)   # survives open_mainfile
