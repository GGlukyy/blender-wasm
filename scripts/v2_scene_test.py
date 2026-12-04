# Lov chyb (4. 12.): scény a view layers vs desktop 5.3.0: scene.new (EMPTY, LINK_COPY, FULL_COPY), scene.delete, view_layer add/remove.
import bpy, sys
def out(*a): print(*a); sys.stdout.flush()
C = bpy.context
def go():
    res = {}
    try:
        base = C.scene.name
        for t in ('EMPTY', 'LINK_COPY', 'FULL_COPY'):
            bpy.ops.scene.new(type=t); s = C.window.scene if C.window else C.scene
            res[t.lower()] = (len(s.objects), len(bpy.data.objects), len(bpy.data.meshes), len(bpy.data.scenes))
        bpy.ops.scene.delete(); res['delete'] = len(bpy.data.scenes)
        bpy.ops.scene.view_layer_add(type='COPY'); res['vl_add'] = len((C.window.scene if C.window else C.scene).view_layers)
        bpy.ops.scene.view_layer_remove(); res['vl_remove'] = len((C.window.scene if C.window else C.scene).view_layers)
    except Exception as e: res['err'] = 'ERR ' + str(e)[-120:].replace('\n', ' ')
    for k in sorted(res): out('OPS v2scene', k, res[k])
    out('OPS_DONE')
    if DESK: bpy.ops.wm.quit_blender()
import os
DESK = os.environ.get('DESK') == '1'
if DESK:
    _o = out
    def out(*a):
        _o(*a); open('C:/Users/lukil/p2win/out/v2scene_desk.txt', 'a').write(' '.join(str(x) for x in a) + '\n')
    if os.path.exists('C:/Users/lukil/p2win/out/v2scene_desk.txt'): os.remove('C:/Users/lukil/p2win/out/v2scene_desk.txt')
bpy.app.timers.register(lambda: (go(), None)[1], first_interval=3.0)
