# uv.select_circle called from Python (EXEC) dereferences a null gesture: crash. Run with a window (blender --factory-startup --python …).
import bpy
def f():
    bpy.ops.object.mode_set(mode='EDIT'); w = bpy.context.window_manager.windows[0]; a = max(w.screen.areas, key=lambda a: a.width * a.height); a.ui_type = 'UV'
    with bpy.context.temp_override(window=w, area=a, region=[r for r in a.regions if r.type == 'WINDOW'][0]): print('RESULT', bpy.ops.uv.select_circle(x=100, y=100, radius=25), flush=True)
bpy.app.timers.register(f, first_interval=1)
