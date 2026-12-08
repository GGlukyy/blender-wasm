# Lov chyb (8. 12.): curve edit ops (subdivide/extrude/separate/split/spin/smooth/radius/tilt/switch dir/decimate/make_segment/dissolve/select_*) = desktop 5.3.0.
import bpy, sys, math
def out(*a): print(*a); sys.stdout.flush()
def r3(v): return tuple(round(x, 3) + 0.0 for x in v)
def wipe():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for d in list(bpy.data.meshes): bpy.data.meshes.remove(d)
sc = bpy.context.scene
def stat(o, uv=False, nor=False):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh()
    vs = [v.co for v in me.vertices]; n = len(vs)
    r = [n, len(me.polygons)]
    if n:
        r += [r3(tuple(sum(v[i] for v in vs) / n for i in range(3))), r3(tuple(max(v[i] for v in vs) for i in range(3)))]
    if uv and me.uv_layers.active:
        u = [l.uv for l in me.uv_layers.active.data]; r.append(r3((sum(x[0] for x in u) / len(u), sum(x[1] for x in u) / len(u))))
    if nor:
        cn = me.corner_normals; r.append(r3(tuple(sum(c.vector[i] for c in cn) / len(cn) for i in range(3))))
    e.to_mesh_clear(); return r
def grid(n=10, **k):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=n, y_subdivisions=n, size=2, **k); return bpy.context.object
def case(name, fn):
    try: wipe(); sc.frame_set(1); out('OPS v2ops7', name, fn())
    except Exception as e: out('OPS v2ops7', name, 'ERR', type(e).__name__, str(e)[:60])

def csig(o):
    bpy.ops.object.mode_set(mode='OBJECT'); r = []
    for sp in o.data.splines:
        pts = sp.bezier_points if sp.type == 'BEZIER' else sp.points
        r.append([sp.type, len(pts), sp.use_cyclic_u, round(sum(p.co.x + 2 * p.co.y + 3 * p.co.z for p in pts) if sp.type != 'BEZIER' else sum(p.co.x + 2 * p.co.y + 3 * p.co.z for p in pts), 3) + 0.0, round(sum(p.radius for p in pts), 3), round(sum(p.tilt for p in pts), 3)])
    return r
def cedit(o, sel=True):
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.curve.select_all(action='SELECT' if sel else 'DESELECT')
def bez():
    bpy.ops.curve.primitive_bezier_curve_add(); return bpy.context.object
def nurbs():
    bpy.ops.curve.primitive_nurbs_curve_add(); return bpy.context.object
def c_sub(): o = bez(); cedit(o); bpy.ops.curve.subdivide(number_cuts=2); return csig(o)
def c_ext(): o = nurbs(); cedit(o); bpy.ops.curve.extrude_move(TRANSFORM_OT_translate={'value': (0, 1, 0)}); return csig(o)
def c_spin(): o = nurbs(); cedit(o); bpy.ops.curve.spin(center=(0, 0, 0), axis=(0, 0, 1), angle=3.14159); return csig(o)
def c_split(): o = bez(); cedit(o); bpy.ops.curve.subdivide(number_cuts=2); bpy.ops.curve.select_all(action='DESELECT'); o.data.splines[0].bezier_points[1].select_control_point = True; bpy.ops.curve.split(); return csig(o)
def c_sep(): o = bez(); cedit(o); bpy.ops.curve.subdivide(number_cuts=2); bpy.ops.curve.select_all(action='DESELECT'); o.data.splines[0].bezier_points[0].select_control_point = True; o.data.splines[0].bezier_points[1].select_control_point = True; bpy.ops.curve.separate(); bpy.ops.object.mode_set(mode='OBJECT'); return [len([x for x in bpy.data.objects if x.type == 'CURVE'])] + csig(o)
def c_smooth(): o = bez(); cedit(o); bpy.ops.curve.subdivide(number_cuts=3); bpy.ops.transform.translate(value=(0, 0.5, 0)); bpy.ops.curve.smooth(); return csig(o)
def c_rad(): o = bez(); cedit(o); bpy.ops.curve.radius_set(radius=2.5); bpy.ops.curve.smooth_radius(); return csig(o)
def c_tilt(): o = bez(); cedit(o); bpy.ops.transform.tilt(value=0.5); bpy.ops.curve.smooth_tilt(); a = csig(o); cedit(o); bpy.ops.curve.tilt_clear(); return a + csig(o)
def c_switch(): o = bez(); cedit(o); bpy.ops.curve.switch_direction(); return csig(o)
def c_cyc(): o = bez(); cedit(o); bpy.ops.curve.cyclic_toggle(); return csig(o)
def c_handle(): o = bez(); cedit(o); bpy.ops.curve.handle_type_set(type='VECTOR'); return [[p.handle_left_type, p.handle_right_type] for p in o.data.splines[0].bezier_points] + csig(o)
def c_dec(): o = bez(); cedit(o); bpy.ops.curve.subdivide(number_cuts=8); bpy.ops.curve.decimate(ratio=0.5); return csig(o)
def c_dis(): o = bez(); cedit(o); bpy.ops.curve.subdivide(number_cuts=3); bpy.ops.curve.select_all(action='DESELECT'); o.data.splines[0].bezier_points[2].select_control_point = True; bpy.ops.curve.dissolve_verts(); return csig(o)
def c_del(): o = bez(); cedit(o); bpy.ops.curve.subdivide(number_cuts=3); bpy.ops.curve.select_all(action='DESELECT'); o.data.splines[0].bezier_points[1].select_control_point = True; bpy.ops.curve.delete(type='VERT'); return csig(o)
def c_seg():
    bpy.ops.curve.primitive_bezier_curve_add(location=(0, 0, 0)); o = bpy.context.object; bpy.ops.curve.primitive_bezier_curve_add(location=(0, 3, 0)); o2 = bpy.context.object
    bpy.ops.object.select_all(action='SELECT'); bpy.context.view_layer.objects.active = o; bpy.ops.object.join(); cedit(o, False)
    sp = o.data.splines; sp[0].bezier_points[1].select_control_point = True; sp[1].bezier_points[0].select_control_point = True; bpy.ops.curve.make_segment(); return csig(o)
def c_sel():
    o = bez(); cedit(o); bpy.ops.curve.subdivide(number_cuts=5); bpy.ops.curve.select_all(action='DESELECT'); o.data.splines[0].bezier_points[0].select_control_point = True
    bpy.ops.curve.select_more(); bpy.ops.curve.select_more(); a = sum(p.select_control_point for p in o.data.splines[0].bezier_points)
    bpy.ops.curve.select_less(); b = sum(p.select_control_point for p in o.data.splines[0].bezier_points)
    bpy.ops.curve.select_nth(skip=1, nth=1, offset=0); c = sum(p.select_control_point for p in o.data.splines[0].bezier_points)
    bpy.ops.curve.select_next(); d = sum(p.select_control_point for p in o.data.splines[0].bezier_points); return [a, b, c, d]
def c_shade(): o = bez(); cedit(o); bpy.ops.curve.shade_smooth(); a = [s.use_smooth for s in o.data.splines]; bpy.ops.curve.shade_flat(); return a + [s.use_smooth for s in o.data.splines]
def c_normals(): o = nurbs(); cedit(o); bpy.ops.curve.normals_make_consistent(); return csig(o)
def c_nurbsw(): o = nurbs(); cedit(o); bpy.ops.curve.spline_weight_set(weight=0.5); bpy.ops.curve.smooth_weight(); return [round(p.co.w, 3) for p in o.data.splines[0].points]
def c_conv():
    o = bez(); bpy.ops.object.convert(target='MESH'); me = o.data; return [len(me.vertices), len(me.edges)]
def c_geo():
    o = bez(); o.data.bevel_depth = 0.1; o.data.bevel_resolution = 2; o.data.extrude = 0.2; o.data.resolution_u = 6
    dg = bpy.context.evaluated_depsgraph_get(); me = o.evaluated_get(dg).to_mesh(); return [len(me.vertices), len(me.polygons)]
CASES = [(k, v) for k, v in list(globals().items()) if callable(v) and k.startswith('c_')]
for n, f in CASES: case(n, f)
out('OPS_DONE')
