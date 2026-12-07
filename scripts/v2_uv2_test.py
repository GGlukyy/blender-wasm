# Lov chyb (4. 12.): UV operátory mimo uv_ops vs desktop 5.3.0: follow_active_quads, average_islands_scale, minimize_stretch,
# mark_seam + unwrap (ANGLE_BASED / CONFORMAL / MINIMUM_STRETCH), seams_from_islands, project_from_view (bez oblasti = chyba), randomize.
import bpy, sys
def out(*a): print(*a); sys.stdout.flush()
C = bpy.context
def uvsig(o):
    uv = o.data.uv_layers.active.data; s = sum(d.uv.x + 2 * d.uv.y for d in uv)
    return (len(uv), round(s, 2) + 0.0)
# 7. 12. (H64/H65): inputs must be well-conditioned, else official desktops disagree among themselves (UPSTREAM #7, #8):
# cylinder vertices jittered (no equal-area faces → Smart UV qsort tie order irrelevant), seam = side edge + top cap loop
# (a single side-edge seam gives a 2-vertex boundary → SLIM degenerate, zero UVs or not depending on FP luck).
def fresh(kind='cyl'):
    if C.object and C.object.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    if kind == 'cyl':
        bpy.ops.mesh.primitive_cylinder_add(vertices=12)
        for i, v in enumerate(C.object.data.vertices):
            v.co.z += 0.01 * ((i * 7919) % 13 - 6) / 6.0; v.co.x += 0.01 * ((i * 104729) % 11 - 5) / 5.0
    else: bpy.ops.mesh.primitive_grid_add(x_subdivisions=6, y_subdivisions=6)
    o = C.object; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); return o
def fin(o): bpy.ops.object.mode_set(mode='OBJECT'); return uvsig(o)
def unwrap(m):
    def f():
        o = fresh(); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
        for e in o.data.edges:
            a, b = o.data.vertices[e.vertices[0]].co, o.data.vertices[e.vertices[1]].co
            e.select = (abs(a.y - b.y) < 1e-4 and a.x > 0.9 and b.x > 0.9) or (a.z > 0.9 and b.z > 0.9)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.mark_seam(clear=False); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.unwrap(method=m, margin=0.01); return fin(o)
    return f
def t_follow():
    o = fresh('grid'); bpy.ops.uv.reset(); bpy.ops.object.mode_set(mode='OBJECT'); o.data.polygons.active = 0
    for v in o.data.vertices: v.co.z = 0.2 * v.co.x * v.co.y
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.follow_active_quads(mode='LENGTH_AVERAGE'); return fin(o)
def t_avg(): o = fresh(); bpy.ops.uv.smart_project(angle_limit=0.6); bpy.ops.uv.average_islands_scale(); return fin(o)
def t_min(): o = fresh(); bpy.ops.uv.smart_project(angle_limit=0.6); bpy.ops.uv.minimize_stretch(iterations=20); return fin(o)
def t_seams(): o = fresh(); bpy.ops.uv.smart_project(angle_limit=0.6); bpy.ops.uv.seams_from_islands(); bpy.ops.object.mode_set(mode='OBJECT'); return sum(e.use_seam for e in o.data.edges)
def t_rand(): o = fresh(); bpy.ops.uv.smart_project(angle_limit=0.6); bpy.ops.uv.randomize_uv_transform(random_seed=3, use_loc=True, loc=(0.1, 0.1), use_rot=True, rot=0.3); return fin(o)
V = [('unwrap_angle', unwrap('ANGLE_BASED')), ('unwrap_conformal', unwrap('CONFORMAL')), ('unwrap_minstretch', unwrap('MINIMUM_STRETCH')),
     ('follow_quads', t_follow), ('avg_scale', t_avg), ('min_stretch', t_min), ('seams_islands', t_seams), ('randomize', t_rand)]
def go():
    res = {}
    for tag, fn in V:
        try: res[tag] = fn()
        except Exception as e: res[tag] = 'ERR ' + str(e)[-120:].replace('\n', ' ')
    if C.object and C.object.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
    for k, _ in V: out('OPS v2uv2', k, res[k])
    out('OPS_DONE')
if bpy.app.background: go()
else: bpy.app.timers.register(lambda: (go(), None)[1], first_interval=2.0)
