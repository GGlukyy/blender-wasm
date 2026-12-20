# H86: Edit Mode vertex select parity web vs desktop (Lukáš unsure about selecting "through layers").
# Scene: cube A (subdivided, 56 verts, Edit Mode) + cube B (Object Mode) partly in front of A in the front view.
# Cases: view (front ortho / front persp / 3-4 persp) × X-ray off/on × op (box whole region, circle, click on a
# hidden-back vertex, click on a vertex behind B, click on a visible vertex). Op inputs are projected per run,
# so window size differences don't matter. Prints "OPS h86 <case> n=<count> ids=<sorted>" then OPS_DONE.
# Desktop: blender.exe --factory-startup --window-geometry 0 0 1400 850 --python h86_select_test.py (quits at end).
import bpy, bmesh, sys, math, zlib
from mathutils import Quaternion, Vector
from bpy_extras.view3d_utils import location_3d_to_region_2d
def out(*a): print(*a); sys.stdout.flush()
DESK = sys.platform != 'emscripten'
def area():
    w = bpy.context.window_manager.windows[0]
    a = max(w.screen.areas, key=lambda a: a.width * a.height); a.type = 'VIEW_3D'
    return w, a, [r for r in a.regions if r.type == 'WINDOW'][0]
VIEWS = {'front_ortho': (Quaternion((1, 0, 0), math.pi / 2), 'ORTHO'),
         'front_persp': (Quaternion((1, 0, 0), math.pi / 2), 'PERSP'),
         'tq_persp': (Quaternion((0.78, 0.48, 0.21, 0.33)).normalized(), 'PERSP')}
def setup(view, xray):
    w, a, r = area()
    with bpy.context.temp_override(window=w, area=a, region=r):
        if bpy.context.object and bpy.context.object.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.45, -2.0, 0.45)); b = bpy.context.view_layer.objects.active; b.name = 'B'
        bpy.ops.mesh.primitive_cube_add(size=2.0); o = bpy.context.view_layer.objects.active; o.name = 'A'
        sp = a.spaces[0]; sp.shading.type = 'SOLID'; sp.shading.show_xray = xray
        rv = sp.region_3d; q, p = VIEWS[view]; rv.view_perspective = p; rv.view_rotation = q
        rv.view_location = (0, 0, 0); rv.view_distance = 7.0
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type='VERT')
        bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.subdivide(number_cuts=2)
        bpy.ops.mesh.select_all(action='DESELECT')
    return w, a, r, o
def sel(o):
    bm = bmesh.from_edit_mesh(o.data); return [v.index for v in bm.verts if v.select]
def proj(r, rv, o, co):
    p = location_3d_to_region_2d(r, rv, o.matrix_world @ co); return (int(round(p.x)), int(round(p.y))) if p else None
def run_case(view, xray):
    w, a, r, o = setup(view, xray)
    def go():
        rv = a.spaces[0].region_3d; tag = '%s_%s' % (view, 'xray' if xray else 'solid')
        with bpy.context.temp_override(window=w, area=a, region=r):
            bm = bmesh.from_edit_mesh(o.data); bm.verts.ensure_lookup_table()
            eye = rv.view_matrix.inverted().translation
            vd = rv.view_matrix.inverted().to_3x3() @ Vector((0, 0, 1))
            # back vertex: farthest from the eye with the most-negative facing; visible: nearest to the eye, not under B
            far = max(bm.verts, key=lambda v: (v.co - eye).length if rv.is_perspective else -v.co.dot(vd))
            near = min((v for v in bm.verts if v.co.x < -0.3), key=lambda v: (v.co - eye).length if rv.is_perspective else -v.co.dot(vd))
            behind_b = min((v for v in bm.verts if v.co.x > 0.4 and v.co.z > 0.4), key=lambda v: (v.co - eye).length if rv.is_perspective else -v.co.dot(vd))
            fx = (far.index, near.index, behind_b.index)
            res = []
            bpy.ops.mesh.select_all(action='DESELECT')
            bpy.ops.view3d.select_box(xmin=3, xmax=r.width - 3, ymin=3, ymax=r.height - 3, mode='SET', wait_for_input=False)
            res.append(('box', sel(o)))
            c = proj(r, rv, o, Vector((0, 0, 0))); e = proj(r, rv, o, Vector((0.7, 0, 0)))
            rad = max(8, int(math.hypot(e[0] - c[0], e[1] - c[1])))
            bpy.ops.mesh.select_all(action='DESELECT')
            bpy.ops.view3d.select_circle(x=c[0], y=c[1], radius=rad, mode='SET', wait_for_input=False)
            res.append(('circle', sel(o)))
            for nm, v in (('click_back', far), ('click_behindB', behind_b), ('click_near', near)):
                bpy.ops.mesh.select_all(action='DESELECT'); p = proj(r, rv, o, v.co)
                if p: bpy.ops.view3d.select(location=p, deselect_all=True)
                res.append((nm, sel(o)))
        for nm, s in res:
            out('OPS h86 %s %s n=%d ids=%s' % (tag, nm, len(s), ','.join(map(str, s)) if len(s) <= 24 else 'c%08x' % zlib.crc32(','.join(map(str, s)).encode())))
        out('OPS h86 %s refs far=%d near=%d behindB=%d' % (tag, *fx))
    return go
CASES = [(v, x) for v in VIEWS for x in (False, True)]
st = {'i': 0, 'go': None}
def tick():
    if st['go']: st['go'](); st['go'] = None; st['i'] += 1; return 0.5
    if st['i'] >= len(CASES):
        out('OPS_DONE')
        if DESK: bpy.ops.wm.quit_blender()
        return None
    st['go'] = run_case(*CASES[st['i']]); return 1.5   # let the view redraw before selecting
bpy.app.timers.register(tick, first_interval=3.0)
