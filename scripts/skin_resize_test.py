# 13. 12. (5.3.1 fix 66ea4cf8a2e "out of bounds write when resizing skin vertex radius"): Skin modifier, Edit Mode, Ctrl+A
# (transform.skin_resize) on all / some vertices, then subdivide + resize again. Prints radii sums; web must = desktop 5.3.1.
import bpy, bmesh

def run():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    bpy.ops.mesh.primitive_cube_add()
    ob = bpy.context.view_layer.objects.active
    ob.modifiers.new("skin", 'SKIN')
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.transform.skin_resize(value=(2.0, 1.5, 1.0))
    bpy.ops.mesh.subdivide(number_cuts=2)
    bpy.ops.mesh.select_all(action='DESELECT')
    bm = bmesh.from_edit_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    for v in list(bm.verts)[::3]:
        v.select = True
    bmesh.update_edit_mesh(ob.data)
    bpy.ops.transform.skin_resize(value=(0.5, 0.5, 0.5))
    bpy.ops.object.mode_set(mode='OBJECT')
    r = [tuple(d.radius) for d in ob.data.skin_vertices[0].data]
    sx = round(sum(a for a, b in r), 4); sy = round(sum(b for a, b in r), 4)
    dg = bpy.context.evaluated_depsgraph_get(); me = ob.evaluated_get(dg).to_mesh()
    print("OPS SKIN n=%d sumx=%s sumy=%s eval_verts=%d" % (len(r), sx, sy, len(me.vertices)), flush=True)

def ctx_run():
    w = bpy.context.window_manager.windows[0] if bpy.context.window_manager.windows else None
    area = next((a for a in w.screen.areas if a.type == 'VIEW_3D'), None) if w else None
    if area is None:
        return run()  # desktop -b: no UI, operators work without it
    reg = next(r for r in area.regions if r.type == 'WINDOW')
    with bpy.context.temp_override(window=w, area=area, region=reg):
        run()

try:
    ctx_run()
except Exception as e:
    print("OPS SKIN error", repr(e), flush=True)
print("OPS_DONE", flush=True)
