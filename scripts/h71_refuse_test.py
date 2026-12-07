# H71: Bake Light Probe Volume on web must refuse with a hint (not silently do nothing / lose the GPU device).
import bpy, sys
def out(*a): print(*a); sys.stdout.flush()
def go():
    try:
        bpy.ops.object.lightprobe_add(type='VOLUME', location=(0, 0, 0)); p = bpy.context.object
        msg = ''
        try: r = bpy.ops.object.lightprobe_cache_bake(subset='ALL')
        except Exception as e: r = 'EXC'; msg = str(e)
        ok = r == 'EXC' and 'not supported in the web build' in msg and 'desktop' in msg
        out('OPS h71 %s ret=%s msg=%r' % ('PASS' if ok else 'FAIL', r, msg[:120]))
        bpy.ops.render.render(); out('OPS h71 render_after PASS')   # GPU still alive
    except Exception as e:
        out('OPS h71 FAIL', str(e)[:150])
    out('OPS_DONE')
bpy.app.timers.register(go, first_interval=6.0)
