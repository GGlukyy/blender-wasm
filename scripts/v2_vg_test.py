# Lov chyb (4. 12.): vertex group operátory vs desktop 5.3.0: normalize_all, limit_total, clean, smooth, mirror, quantize, levels, invert.
import bpy, sys, math
def out(*a): print(*a); sys.stdout.flush()
C = bpy.context
def setup():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=8, y_subdivisions=8, size=2); o = C.object
    for k, f in (('A', lambda v: max(0, v.co.x)), ('B', lambda v: max(0, v.co.y) * 0.7), ('C', lambda v: 0.3 + 0.2 * math.sin(v.co.x * 3)), ('D', lambda v: 0.05)):
        g = o.vertex_groups.new(name=k)
        for v in o.data.vertices: g.add([v.index], f(v), 'REPLACE')
    o.vertex_groups.active_index = 0; return o
def sig(o): return tuple(round(sum(g.weight for v in o.data.vertices for g in v.groups if g.group == i), 3) for i in range(len(o.vertex_groups)))
OPS = [('normalize_all', lambda: bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)),
       ('limit_total', lambda: bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=2)),
       ('clean', lambda: bpy.ops.object.vertex_group_clean(group_select_mode='ALL', limit=0.1)),
       ('smooth', lambda: bpy.ops.object.vertex_group_smooth(group_select_mode='ALL', factor=0.5, repeat=3)),
       ('mirror', lambda: bpy.ops.object.vertex_group_mirror(use_topology=False)),
       ('quantize', lambda: bpy.ops.object.vertex_group_quantize(group_select_mode='ALL', steps=4)),
       ('levels', lambda: bpy.ops.object.vertex_group_levels(group_select_mode='ALL', offset=0.1, gain=1.5)),
       ('invert', lambda: bpy.ops.object.vertex_group_invert(group_select_mode='ALL'))]
def go():
    res = {}
    for tag, fn in OPS:
        o = setup()
        try: fn(); res[tag] = sig(o)
        except Exception as e: res[tag] = 'ERR ' + str(e)[-120:].replace('\n', ' ')
    for k, _ in OPS: out('OPS v2vg', k, res[k])
    out('OPS_DONE')
if bpy.app.background: go()
else: bpy.app.timers.register(lambda: (go(), None)[1], first_interval=2.0)
