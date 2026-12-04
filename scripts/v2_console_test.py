# Lov chyb (4. 12.): Python konzole (execute, autocomplete), Text editor (new, run_script, save/open), script.reload (F8)
# vs desktop 5.3.0 GUI. DESK=1: výsledek do souboru, quit.
import bpy, sys, os
DESK = os.environ.get('DESK') == '1'
OUTF = 'C:/Users/lukil/p2win/out/v2console_desk.txt'
D = 'C:/Users/lukil/p2win/out/v2console' if DESK else '/tmp/v2console'
os.makedirs(D, exist_ok=True)
if DESK and os.path.exists(OUTF): os.remove(OUTF)
def out(*a):
    print(*a); sys.stdout.flush()
    if DESK: open(OUTF, 'a').write(' '.join(str(x) for x in a) + '\n')
C = bpy.context
def area_as(kind, fn):
    w = C.window_manager.windows[0]; a = max(w.screen.areas, key=lambda a: a.width * a.height); old = a.type; a.type = kind
    r = [r for r in a.regions if r.type == 'WINDOW'][0]
    try:
        with C.temp_override(window=w, area=a, region=r): return fn(a)
    finally: a.type = old
res = {}
def con_exec(a):
    sc = a.spaces[0]
    bpy.ops.console.clear_line(); bpy.ops.console.insert(text='k1_val = 6 * 7'); bpy.ops.console.execute()
    bpy.ops.console.insert(text='print(k1_val + 1)'); bpy.ops.console.execute()
    return [l.body for l in sc.scrollback][-3:]
def con_auto(a):
    sc = a.spaces[0]; bpy.ops.console.clear_line(); bpy.ops.console.insert(text='bpy.data.mes'); bpy.ops.console.autocomplete()
    return sc.history[-1].body
def text_run(a):
    t = bpy.data.texts.new('k1.py'); t.write("import bpy\nbpy.context.scene['k1_ran'] = 123\n"); a.spaces[0].text = t
    bpy.ops.text.run_script(); return C.scene.get('k1_ran')
def text_save_open(a):
    t = bpy.data.texts['k1.py']; a.spaces[0].text = t; p = D + '/k1_saved.py'
    bpy.ops.text.save_as(filepath=p); bpy.data.texts.remove(t)
    bpy.ops.text.open(filepath=p); t2 = bpy.data.texts[os.path.basename(p)]; return (os.path.exists(p), t2.as_string().count('\n'))
def reload_scripts():
    n0 = len(bpy.types.Operator.__subclasses__()); bpy.ops.script.reload(); return n0 > 0 and len(bpy.types.Operator.__subclasses__()) > 0
V = [('con_exec', lambda: area_as('CONSOLE', con_exec)), ('con_auto', lambda: area_as('CONSOLE', con_auto)),
     ('text_run', lambda: area_as('TEXT_EDITOR', text_run)), ('text_save_open', lambda: area_as('TEXT_EDITOR', text_save_open)),
     ('script_reload', reload_scripts)]
def go():
    for tag, fn in V:
        try: res[tag] = fn()
        except Exception as e: res[tag] = 'ERR ' + str(e)[-150:].replace('\n', ' ')
    for tag, _ in V: out('OPS v2console', tag, res.get(tag))
    out('OPS_DONE')
    if DESK: bpy.app.timers.register(lambda: bpy.ops.wm.quit_blender() and None, first_interval=1.0)
bpy.app.timers.register(lambda: (go(), None)[1], first_interval=4.0)
