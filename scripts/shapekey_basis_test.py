# 13. 12. (5.3.1 fix 87a46a9a99f "Crash when using Shapekey Apply to Basis"): cube, Basis + Key1 (moved, with a driver on
# Key2's value) + Key2 relative to Key1, Apply Key1 to Basis, then evaluate. Prints key names + coordinate sums; web = desktop 5.3.1.
import bpy

def run():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    bpy.ops.mesh.primitive_cube_add()
    ob = bpy.context.view_layer.objects.active
    ob.shape_key_add(name="Basis")
    k1 = ob.shape_key_add(name="Key1", from_mix=False)
    for i, p in enumerate(k1.data):
        p.co.z += 0.1 * (i + 1)
    k2 = ob.shape_key_add(name="Key2", from_mix=False)
    k2.relative_key = k1
    for p in k2.data:
        p.co.x *= 1.5
    k2.value = 0.5
    d = k2.driver_add("value").driver
    d.expression = "0.25"
    ob.active_shape_key_index = 1
    bpy.ops.object.shape_key_apply_to_basis()
    dg = bpy.context.evaluated_depsgraph_get()
    me = ob.evaluated_get(dg).to_mesh()
    keys = [k.name for k in ob.data.shape_keys.key_blocks]
    sb = round(sum(p.co.z for p in ob.data.shape_keys.key_blocks[0].data), 4)
    se = round(sum(v.co.x + v.co.z for v in me.vertices), 4)
    print("OPS SHAPEKEY keys=%s basis_z=%s eval=%s" % (",".join(keys), sb, se), flush=True)

def ctx_run():
    w = bpy.context.window_manager.windows[0] if bpy.context.window_manager.windows else None
    area = next((a for a in w.screen.areas if a.type == 'VIEW_3D'), None) if w else None
    if area is None:
        return run()
    reg = next(r for r in area.regions if r.type == 'WINDOW')
    with bpy.context.temp_override(window=w, area=area, region=reg):
        run()

try:
    ctx_run()
except Exception as e:
    print("OPS SHAPEKEY error", repr(e), flush=True)
print("OPS_DONE", flush=True)
