# G6: Solid (X-ray off) box select in Edit Mode must not select vertices hidden behind the front faces, also on THIN
# parts in ortho (web CPU occlusion offset bug: 1e-4 × distance to the clip start ≈ 5–10 cm in ortho). Box 2×2×T m,
# top view, select all in a rectangle → expected = 4 top vertices (desktop X-ray-off semantics: back verts hidden).
import bpy, bmesh, sys
from mathutils import Quaternion
def out(*a): print(*a); sys.stdout.flush()
def area():
    w = bpy.context.window_manager.windows[0]
    a = max(w.screen.areas, key=lambda a: a.width * a.height); a.type = 'VIEW_3D'
    return w, a, [r for r in a.regions if r.type == 'WINDOW'][0]
def case(tag, thick, persp, tilt=0.0, sphere=False):
    w, a, r = area()
    with bpy.context.temp_override(window=w, area=a, region=r):
        if bpy.context.object and bpy.context.object.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        if sphere: bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1.5)
        else: bpy.ops.mesh.primitive_cube_add(size=2.0)
        o = bpy.context.view_layer.objects.active
        o.scale = (1, 1, thick / 2.0); bpy.ops.object.transform_apply(scale=True)
        sp = a.spaces[0]; sp.shading.type = 'SOLID'; sp.shading.show_xray = False
        rv = sp.region_3d; rv.view_perspective = 'PERSP' if persp else 'ORTHO'
        rv.view_rotation = Quaternion((1, 0, 0), tilt); rv.view_location = (0, 0, 0); rv.view_distance = 6.0
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type='VERT'); bpy.ops.mesh.select_all(action='DESELECT')
    def go():
        with bpy.context.temp_override(window=w, area=a, region=r):
            bpy.ops.view3d.select_box(xmin=5, xmax=r.width - 5, ymin=5, ymax=r.height - 5, mode='SET', wait_for_input=False)
            bm = bmesh.from_edit_mesh(o.data); sel = [v.co.z for v in bm.verts if v.select]
            if sphere:   # facing the eye (persp: eye point, ortho: view direction), with a margin for the silhouette
                rv = a.spaces[0].region_3d; vi = rv.view_matrix.inverted(); eye = vi.translation; vd = vi.to_3x3() @ __import__('mathutils').Vector((0, 0, 1))
                face = lambda v: v.normal.dot(((eye - v.co).normalized()) if rv.is_perspective else vd)
                fr = [v for v in bm.verts if face(v) > 0.1]; bk = [v for v in bm.verts if face(v) < -0.1]
                out('OPS g6', tag, 'front %d/%d back %d/%d' % (sum(v.select for v in fr), len(fr), sum(v.select for v in bk), len(bk)))
                return None
        top = sum(1 for z in sel if z > 0); bot = len(sel) - top
        out('OPS g6', tag, 'thick=%.3f %s sel=%d top=%d bottom=%d' % (thick, 'persp' if persp else 'ortho', len(sel), top, bot))
        return None
    return go
CASES = [('cube_ortho', 2.0, False), ('thin5cm_ortho', 0.05, False), ('thin1cm_ortho', 0.01, False),
         ('thin5cm_persp', 0.05, True), ('cube_persp', 2.0, True),
         ('sphere_front_ortho', 2.0, False, 1.5707963, True), ('sphere_front_persp', 2.0, True, 1.5707963, True)]
st = {'i': 0, 'go': None}
def tick():
    if st['go']: st['go'](); st['go'] = None; st['i'] += 1; return 0.5
    if st['i'] >= len(CASES): out('OPS_DONE'); return None
    st['go'] = case(*CASES[st['i']]); return 1.0   # let the view redraw before selecting
bpy.app.timers.register(tick, first_interval=2.0)
