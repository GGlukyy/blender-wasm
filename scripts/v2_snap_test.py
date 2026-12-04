# Lov chyb (4. 12.): snap/align/randomize vs desktop 5.3.0: snap_cursor_to_selected/center, snap_selected_to_cursor, object.align,
# randomize_transform (seed), duplicate linked, mesh snap verts to cursor (edit). View3D operátory potřebují oblast 3D pohledu.
import bpy, sys
def out(*a): print(*a); sys.stdout.flush()
C = bpy.context
def clean():
    if C.object and C.object.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    C.scene.cursor.location = (0, 0, 0)
def v3d(fn):
    for w in C.window_manager.windows:
        for a in w.screen.areas:
            if a.type == 'VIEW_3D':
                r = [r for r in a.regions if r.type == 'WINDOW'][0]
                with C.temp_override(window=w, area=a, region=r): return fn()
    return fn()
def three():
    for loc in ((1, 2, 0), (-3, 0.5, 1), (2, -1, 4)): bpy.ops.mesh.primitive_cube_add(location=loc, size=0.5)
    bpy.ops.object.select_all(action='SELECT')
def r3(v): return tuple(round(x, 3) for x in v)
def t_cursor_sel(): three(); v3d(lambda: bpy.ops.view3d.snap_cursor_to_selected()); return r3(C.scene.cursor.location)
def t_sel_cursor():
    three(); C.scene.cursor.location = (5, 5, 5); v3d(lambda: bpy.ops.view3d.snap_selected_to_cursor(use_offset=True))
    return r3(sum((o.location for o in bpy.data.objects), C.scene.cursor.location * 0))
def t_align():
    three(); bpy.ops.object.align(align_mode='OPT_1', relative_to='OPT_4', align_axis={'X', 'Z'})
    return tuple(r3(o.location) for o in sorted(bpy.data.objects, key=lambda o: o.name))
def t_random():
    three(); bpy.ops.object.randomize_transform(random_seed=7, loc=(1, 1, 1), rot=(0.5, 0.5, 0.5), scale_even=True, scale=(1.5, 1.5, 1.5))
    return r3([sum(o.location[i] + o.rotation_euler[i] + o.scale[i] for o in bpy.data.objects) for i in range(3)])
def t_dup_linked():
    bpy.ops.mesh.primitive_monkey_add(); a = C.object; bpy.ops.object.duplicate_move_linked(TRANSFORM_OT_translate={'value': (2, 0, 0)})
    b = C.object; return (b.data == a.data, r3(b.location))
def t_edit_snap():
    bpy.ops.mesh.primitive_cube_add(); o = C.object; C.scene.cursor.location = (0.5, 0.5, 0.5)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT')
    bpy.ops.object.mode_set(mode='OBJECT'); o.data.vertices[0].select = True; bpy.ops.object.mode_set(mode='EDIT')
    v3d(lambda: bpy.ops.view3d.snap_selected_to_cursor()); bpy.ops.object.mode_set(mode='OBJECT'); return r3(o.data.vertices[0].co)
V = [('cursor_to_sel', t_cursor_sel), ('sel_to_cursor', t_sel_cursor), ('align', t_align), ('randomize', t_random),
     ('dup_linked', t_dup_linked), ('edit_snap', t_edit_snap)]
def go():
    res = {}
    for tag, fn in V:
        clean()
        try: res[tag] = fn()
        except Exception as e: res[tag] = 'ERR ' + str(e)[-120:].replace('\n', ' ')
    clean()
    for tag, _ in V: out('OPS v2snap', tag, res[tag])
    out('OPS_DONE')
    if DESK: bpy.ops.wm.quit_blender()
import os
DESK = os.environ.get('DESK') == '1'
if DESK:
    _o = out
    def out(*a):
        _o(*a); open('C:/Users/lukil/p2win/out/v2snap_desk.txt', 'a').write(' '.join(str(x) for x in a) + '\n')
    if os.path.exists('C:/Users/lukil/p2win/out/v2snap_desk.txt'): os.remove('C:/Users/lukil/p2win/out/v2snap_desk.txt')
bpy.app.timers.register(lambda: (go(), None)[1], first_interval=3.0)
