# H50h: desktop phases for RAM measurement. Writes phase name to C:\Users\<u>\p2win\h50h_phase.txt; quits at the end.
import bpy, os
P = os.path.join(os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else os.getcwd(), 'h50h_phase.txt')
steps = [('solid', None), ('mp', 'MATERIAL'), ('rendered', 'RENDERED'), ('quit', None)]
i = [0]
def tick():
    name, shading = steps[i[0]]
    if name == 'quit':
        open(P, 'w').write('quit'); bpy.ops.wm.quit_blender(); return None
    if shading:
        for w in bpy.context.window_manager.windows:
            for a in w.screen.areas:
                if a.type == 'VIEW_3D': a.spaces[0].shading.type = shading
    open(P, 'w').write(name); i[0] += 1
    return 60.0
bpy.app.timers.register(tick, first_interval=20.0)
