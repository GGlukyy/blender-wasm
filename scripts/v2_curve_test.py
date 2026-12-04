# Lov chyb (4. 12.): křivky (Bezier) edit operátory vs desktop 5.3.0: subdivide, switch_direction, cyclic_toggle, handle_type_set,
# spline_type_set (POLY/NURBS), bevel depth → convert to mesh, smooth, extrude.
import bpy, sys
def out(*a): print(*a); sys.stdout.flush()
C = bpy.context
def csig(o):
    s = 0.0; n = 0
    for sp in o.data.splines:
        for p in (sp.bezier_points if sp.type == 'BEZIER' else sp.points):
            s += p.co[0] + 2 * p.co[1] + 3 * p.co[2]; n += 1
    return (len(o.data.splines), n, round(s, 3) + 0.0, [sp.type for sp in o.data.splines], [sp.use_cyclic_u for sp in o.data.splines])
def ed(fn):
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.curve.select_all(action='SELECT'); fn(); bpy.ops.object.mode_set(mode='OBJECT')
def fresh():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.curve.primitive_bezier_curve_add(); return C.object
T = [('subdivide', lambda: bpy.ops.curve.subdivide(number_cuts=3)), ('switch', lambda: bpy.ops.curve.switch_direction()),
     ('cyclic', lambda: bpy.ops.curve.cyclic_toggle()), ('handles_vector', lambda: bpy.ops.curve.handle_type_set(type='VECTOR')),
     ('to_poly', lambda: bpy.ops.curve.spline_type_set(type='POLY')), ('to_nurbs', lambda: bpy.ops.curve.spline_type_set(type='NURBS')),
     ('smooth', lambda: (bpy.ops.curve.subdivide(number_cuts=2), bpy.ops.curve.smooth())),
     ('extrude', lambda: (bpy.ops.curve.de_select_last(), bpy.ops.curve.extrude(mode='TRANSLATION')))]
def go():
    res = {}
    for tag, fn in T:
        o = fresh()
        try: ed(fn); res[tag] = csig(o)
        except Exception as e: res[tag] = 'ERR ' + str(e)[-120:].replace('\n', ' ')
    o = fresh(); o.data.bevel_depth = 0.1; o.data.bevel_resolution = 2
    try:
        bpy.ops.object.convert(target='MESH'); m = C.object.data
        res['to_mesh'] = (len(m.vertices), len(m.polygons), round(sum(v.co.x + v.co.y + v.co.z for v in m.vertices), 2) + 0.0)
    except Exception as e: res['to_mesh'] = 'ERR ' + str(e)[-120:]
    for k in sorted(res): out('OPS v2curve', k, res[k])
    out('OPS_DONE')
if bpy.app.background: go()
else: bpy.app.timers.register(lambda: (go(), None)[1], first_interval=2.0)
