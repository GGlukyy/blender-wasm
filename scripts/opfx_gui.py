# opfx on desktop Blender WITH windows (hidden Windows desktop, desk_gui.sh): the real reference for operators that need a view, GPU or sculpt
# data. Run by opfx_gui.sh; one process does tasks from OPFX_START on, a crash ends it.
import bpy, os, json, time, sys
D = os.path.join(os.getcwd(), 'opfx').replace('\\', '/'); mode = os.environ['OPFX_MODE']
g = {'__name__': 'opfx', 'OPFX_ENV': {'OPFX_DIR': D}}; exec(compile(open('opfx_test.py', encoding='utf8').read(), 'opfx_test.py', 'exec'), g)
T = json.load(open(D + '/tasks.json'))['tasks']; ids = json.load(open(D + '/detail.json')) if mode == 'detail' else range(len(T)); g['PASS1'] = mode != 'detail'
st = [int(os.environ.get('OPFX_START', 0))]; out = 'out/opfx_gui_detail' if mode == 'detail' else None
if out: os.makedirs(out, exist_ok=True)
bpy.context.preferences.view.show_splash = False
def tick():
    t0 = time.time()
    while time.time() - t0 < 1.0 and st[0] < len(ids):
        i = ids[st[0]]; st[0] += 1
        try: g['step'](T, i, out)
        except Exception as e: print('OPFX %d\tHARNESS %s\t-\t0' % (i, e), flush=True)
    if st[0] >= len(ids): print('OPFX_END', flush=True); os._exit(0)
    return 0.01
bpy.app.timers.register(tick, first_interval=2.0, persistent=True)
