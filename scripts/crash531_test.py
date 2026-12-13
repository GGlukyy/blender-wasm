# 13. 12.: 5.3.1 crash fixes on the web (a crash = the whole web session is gone):
#  (1) 001e3726368 Convert Rotation Mode with an empty Action (no slot) assigned → must not crash;
#  (2) a4c52f58e08 Edit Mode, remove the last UV map, click-select with extend (UI only, skipped in desktop -b).
# Output: "OPS CRASH531 rot=<mode> uvsel=<n|skip>"; web = desktop 5.3.1 for rot.
import bpy

def run():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    bpy.ops.mesh.primitive_cube_add()
    ob = bpy.context.view_layer.objects.active
    ob.select_set(True)
    ob.animation_data_create().action = bpy.data.actions.new("empty")
    bpy.ops.anim.rotation_mode_convert(mode='QUATERNION')
    rot = ob.rotation_mode
    uv = "skip"
    if bpy.context.area is not None and not bpy.app.background:  # view3d.select crashes in -b (no GPU select), not a bug
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_mode(type='EDGE')
        while ob.data.uv_layers:
            bpy.ops.mesh.uv_texture_remove()
        reg = bpy.context.region
        for dx in (0, 30, -30):
            bpy.ops.view3d.select(extend=True, location=(reg.width // 2 + dx, reg.height // 2))
        bpy.ops.object.mode_set(mode='OBJECT')
        uv = sum(e.select for e in ob.data.edges)
    print("OPS CRASH531 rot=%s uvsel=%s" % (rot, "ok" if uv != "skip" else uv), flush=True)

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
    print("OPS CRASH531 error", repr(e), flush=True)
print("OPS_DONE", flush=True)
