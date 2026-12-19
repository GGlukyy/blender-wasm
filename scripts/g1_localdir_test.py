# G1: save into a picked local folder (localdir wasmfs backend) must land on the REAL disk folder:
# save_as (new file) → edit → save again (overwrite + .blend1 backup) → reopen. g1_localdir_test.mjs mounts an
# OPFS folder at /mnt/proj after "OPS g1 ready" and checks the folder itself after "OPS g1 saved".
import bpy, os, sys
def out(*a): print(*a); sys.stdout.flush()
P = '/mnt/proj/scene.blend'; st = {'n': 0, 'phase': 0}
def ls(tag): out('OPS g1 ls', tag, sorted(os.listdir('/mnt/proj')))
def tick():
    st['n'] += 1
    if st['phase'] == 0:
        out('OPS g1 ready'); st['phase'] = 1; return 0.5
    if st['phase'] == 1:
        if not os.path.isdir('/mnt/proj'):
            return 0.5 if st['n'] < 200 else (out('OPS g1 ERR no mount'), out('OPS_DONE'))[1]
        try:
            ls('mounted')
            with open('/mnt/proj/keep.txt', 'w') as f: f.write('hello')  # O_TRUNC of an existing file (setSize)
            with open('/mnt/proj/gone.txt', 'w') as f: f.write('bye')
            os.remove('/mnt/proj/gone.txt'); ls('files')
            bpy.ops.wm.save_as_mainfile(filepath=P); ls('save1')
            bpy.ops.mesh.primitive_monkey_add(location=(0, 0, 2)); bpy.context.view_layer.objects.active.name = 'Second'
            bpy.ops.wm.save_mainfile(filepath=P); ls('save2')
            bpy.ops.mesh.primitive_uv_sphere_add(location=(0, 0, -2)); bpy.context.view_layer.objects.active.name = 'Third'
            bpy.ops.wm.save_mainfile(filepath=P); ls('save3')
        except Exception as e: out('OPS g1 ERR', str(e).strip()[:160])
        out('OPS g1 saved'); st['phase'] = 2; return 3.0
    if st['phase'] == 2:
        try:
            bpy.ops.wm.open_mainfile(filepath=P); out('OPS g1 reopen', sorted(o.name for o in bpy.data.objects))
        except Exception as e: out('OPS g1 ERR reopen', str(e).strip()[:160])
        out('OPS_DONE')
    return None
bpy.app.timers.register(tick, first_interval=1.0)
