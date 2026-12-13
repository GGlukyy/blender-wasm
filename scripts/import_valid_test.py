# 13. 12. (5.3.1 fix c7d073fd025 "Mesh validation warnings when importing FBX/PLY"): Suzanne with UVs + sharp edges,
# export PLY + FBX, re-import, count verts/faces/loops of the imported meshes. Web = desktop 5.3.1.
import bpy, os, tempfile

def run():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    bpy.ops.mesh.primitive_monkey_add()
    ob = bpy.context.view_layer.objects.active
    bpy.ops.object.shade_auto_smooth()
    d = tempfile.gettempdir(); out = []
    for ext, exp, imp in (("ply", bpy.ops.wm.ply_export, bpy.ops.wm.ply_import), ("fbx", bpy.ops.export_scene.fbx, bpy.ops.import_scene.fbx)):
        p = os.path.join(d, "iv." + ext)
        for o in bpy.context.scene.objects:
            o.select_set(o == ob)
        exp(filepath=p) if ext == "ply" else exp(filepath=p, use_selection=True)
        before = set(bpy.data.objects)
        imp(filepath=p)
        new = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']
        m = new[0].data if new else None
        out.append("%s=%s" % (ext, "%d/%d/%d" % (len(m.vertices), len(m.polygons), len(m.loops)) if m else "none"))
    print("OPS IMPV " + " ".join(out), flush=True)

def ctx_run():
    w = bpy.context.window_manager.windows[0] if bpy.context.window_manager.windows else None
    area = next((a for a in w.screen.areas if a.type == 'VIEW_3D'), None) if w else None
    if area is None or bpy.app.background:
        return run()
    reg = next(r for r in area.regions if r.type == 'WINDOW')
    with bpy.context.temp_override(window=w, area=area, region=reg):
        run()

try:
    ctx_run()
except Exception as e:
    print("OPS IMPV error", repr(e), flush=True)
print("OPS_DONE", flush=True)
