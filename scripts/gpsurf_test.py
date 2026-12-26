#VCLIB
# Grease Pencil strokes on surfaces (docs/side/01 #1): Stroke Placement = Surface, 2 strokes, web = desktop (OPS_BARGS=--enable-event-simulate viewcmp_win.sh gpsurf).
from bpy_extras.view3d_utils import location_3d_to_region_2d as l2r
def setup(place='SURFACE', brush='Pencil'):
    def f():
        s = clean('SOLID', overlays=True, sun=0, dist=8); add(M.primitive_cube_add, size=2); O.object.grease_pencil_add(type='EMPTY'); O.object.mode_set(mode='PAINT_GREASE_PENCIL'); t = bpy.context.scene.tool_settings; t.gpencil_stroke_placement_view3d = place; t.gpencil_surface_offset = 0
    return f
def drag(a, b, n=25):
    def f():
        r = ctx()['region']; rv = area().spaces[0].region_3d; w = bpy.context.window_manager.windows[0]; p, q = l2r(r, rv, Vector(a)), l2r(r, rv, Vector(b)); L = [(int(r.x + p.x + (q.x - p.x) * i / n), int(r.y + p.y + (q.y - p.y) * i / n)) for i in range(n + 1)]
        E = [('MOUSEMOVE', 'NOTHING', L[0])] * 2 + [('LEFTMOUSE', 'PRESS', L[0])] + [('MOUSEMOVE', 'NOTHING', x) for x in L[1:]] + [('LEFTMOUSE', 'RELEASE', L[-1])]
        def t(): k, v, (x, y) = E.pop(0); w.event_simulate(type=k, value=v, x=x, y=y); return .02 if E else None
        bpy.app.timers.register(t)
    return f
def fin():
    o = bpy.context.object; d = o.data.layers[0].frames[0].drawing if o.data.layers else None
    for i, s in enumerate(d.strokes if d else ()):
        c = [max(abs(x) for x in o.matrix_world @ p.position) for p in s.points]; out('surf', i, len(c), 'max %.3f min %.3f' % (max(c), min(c)))
D2 = [drag((-.5, -1, .5), (.6, -1, -.5)), drag((-.6, .5, 1), (.6, -.5, 1))]
run([('warm', setup()), ('surf', (setup(), *D2, fin)), ('surf2', (setup(), *D2, fin)), ('origin', (setup('ORIGIN'), *D2, fin)), ('cursor', (setup('CURSOR'), *D2, fin))], desk=1.5, web=2)
