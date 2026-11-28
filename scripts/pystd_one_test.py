# F9 diagnostika: import jednoho modulu (jméno v env PYSTD_ONE, předat ?env=PYSTD_ONE=x) s časem.
import sys, os, time, bpy
def out(*a): print(*a); sys.stdout.flush()
def t():
    m = os.environ.get('PYSTD_ONE', '_sqlite3'); out('OPS one start', m, sys.meta_path, sys.path_hooks)
    t0 = time.time()
    try: __import__(m); out('OPS one ok', m, round(time.time() - t0, 2))
    except BaseException as e: out('OPS one ERR', m, type(e).__name__, str(e)[:80], round(time.time() - t0, 2))
    out('OPS_DONE')
bpy.app.timers.register(t, first_interval=1.0)
