# Hunt (6. 12.): texture paint Sample Color (paint.sample_color, merged=False) reads window pixels (H72 path). Sample the
# 3D viewport background at its centre-top -> brush colour must equal the viewport gradient (not black). OPS samplecol PASS/FAIL.
import bpy, sys
def out(*a): print(*a); sys.stdout.flush()
def go():
    try:
        w = bpy.context.window_manager.windows[0]
        a = next(a for a in w.screen.areas if a.type == 'VIEW_3D'); rg = [r for r in a.regions if r.type == 'WINDOW'][0]
        with bpy.context.temp_override(window=w, screen=w.screen, area=a, region=rg):
            bpy.ops.object.mode_set(mode='TEXTURE_PAINT')
            ts = bpy.context.tool_settings; br = ts.image_paint.brush
            ups = getattr(ts.image_paint, 'unified_paint_settings', None)
            if ups is not None: ups.use_unified_color = False; ups.color = (0.9, 0.1, 0.9)
            br.color = (0.9, 0.1, 0.9)
            r = bpy.ops.paint.sample_color(location=(rg.width // 2, rg.height - 20), merged=False, palette=False)
            ups = getattr(ts.image_paint, 'unified_paint_settings', None)
            uc = tuple(ups.color) if ups is not None and hasattr(ups, 'color') else None
            out('OPS samplecol dbg brush=%s unified=%s use_unified=%s' % (tuple(round(x, 3) for x in br.color), uc, getattr(ups, 'use_unified_color', None)))
            c = tuple(br.color) if abs(br.color[1] - 0.1) > 0.01 else uc  # 5.3 writes the sample to the unified colour here
        ok = max(abs(c[0] - 0.9), abs(c[1] - 0.1)) > 0.05 and max(c) > 0.02 and abs(c[0] - c[2]) < 0.1
        out('OPS samplecol %s color=%.3f,%.3f,%.3f ret=%s' % ('PASS' if ok else 'FAIL', c[0], c[1], c[2], r))
    except Exception as e:
        out('OPS samplecol FAIL', str(e)[:200])
    out('OPS_DONE')
bpy.app.timers.register(go, first_interval=6.0)
