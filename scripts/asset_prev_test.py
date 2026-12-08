# Asset previews web vs desktop 5.3.0: object 'Mark as Asset' preview (render_preview.cc object_preview_render ->
# ED_view3d_draw_offscreen_imbuf_simple), material preview, and texture paint 'Image from View' (paint.image_from_view).
# Output: OPS aprev <id> size WxH mean r g b a nonzero <frac>. Desktop: blender.exe --factory-startup --python (GUI, jobs need a window).
import bpy, sys
def out(*a): print(*a); sys.stdout.flush()
WEB = sys.platform == 'emscripten'
st = {'n': 0}
def stats(vid, w, h, px):
    if not w or not px: out('OPS aprev', vid, 'EMPTY size=%dx%d' % (w, h)); return
    n = w * h; m = [sum(px[c::4]) / n for c in range(4)]
    nz = sum(1 for i in range(0, len(px), 4) if px[i] + px[i + 1] + px[i + 2] > 0.02) / n
    out('OPS aprev', vid, 'size %dx%d mean %.3f %.3f %.3f %.3f nonzero %.3f' % (w, h, *m, nz))
def step():
    try:
        n = st['n']; st['n'] += 1
        if n == 0:
            ob = bpy.data.objects['Cube']; ob.asset_mark()
            ob.data.materials[0].diffuse_color = (0.8, 0.2, 0.1, 1); ob.active_material.asset_mark()
            ob.active_material.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.8, 0.2, 0.1, 1)
            for idb in (ob, ob.active_material):
                with bpy.context.temp_override(id=idb): bpy.ops.ed.lib_id_generate_preview()
            return 1.0
        if n < 40:
            ob = bpy.data.objects['Cube']; ok = all(i.preview and i.preview.image_size[0] and any(i.preview.image_pixels_float[3::4]) for i in (ob, ob.active_material))
            if not ok: return 1.0
        ob = bpy.data.objects['Cube']; out('OPS aprev waited', n)
        for vid, idb in (('object', ob), ('material', ob.active_material)):
            p = idb.preview; w, h = (p.image_size[:] if p else (0, 0)); stats(vid, w, h, list(p.image_pixels_float) if w else [])
        # texture paint 'Image from View' (offscreen viewport read)
        w = bpy.context.window_manager.windows[0]; a = [x for x in w.screen.areas if x.type == 'VIEW_3D'][0]
        r = [x for x in a.regions if x.type == 'WINDOW'][0]
        try:
            before = set(bpy.data.images.keys())
            with bpy.context.temp_override(window=w, area=a, region=r):
                bpy.ops.object.mode_set(mode='TEXTURE_PAINT'); bpy.ops.paint.image_from_view(filepath='')
            new = [i for i in bpy.data.images if i.name not in before]
            im = new[-1] if new else None
            if im: stats('fromview', im.size[0], im.size[1], list(im.pixels))
            else: out('OPS aprev fromview NOIMG', [i.name for i in bpy.data.images])
        except Exception as e: out('OPS aprev fromview ERR', str(e)[:160])
    except Exception as e:
        import traceback; out('OPS aprev ERR', traceback.format_exc()[-300:])
    out('OPS_DONE')
    if not WEB: bpy.ops.wm.quit_blender()
bpy.app.timers.register(step, first_interval=6.0 if WEB else 3.0)
