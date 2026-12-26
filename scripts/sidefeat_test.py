#VCLIB
# docs/side/01 + 02 as pictures, web = desktop (OPS_BARGS=--enable-event-simulate VC_LIM=.5 viewcmp_win.sh sidefeat): Gaussian splats, brush texture overlays.
import struct, random
def splat():
    random.seed(3); N = 6000; P = ['x', 'y', 'z', 'nx', 'ny', 'nz', 'f_dc_0', 'f_dc_1', 'f_dc_2'] + ['f_rest_%d' % i for i in range(45)] + ['opacity', 'scale_0', 'scale_1', 'scale_2', 'rot_0', 'rot_1', 'rot_2', 'rot_3']
    B = bytearray(('ply\nformat binary_little_endian 1.0\nelement vertex %d\n' % N + ''.join('property float %s\n' % p for p in P) + 'end_header\n').encode())
    for i in range(N):
        u, v = random.random() * 2 * math.pi, math.acos(2 * random.random() - 1); x, y, z = math.sin(v) * math.cos(u), math.sin(v) * math.sin(u), math.cos(v)
        q = Vector((0, 0, 1)).rotation_difference(Vector((x, y, z))); B += struct.pack('<%df' % len(P), x * 1.5, y * 1.5, z * 1.5, 0, 0, 0, x / .564, y / .564, z / .564, *([0.0] * 45), 3.0, math.log(.05), math.log(.03), math.log(.004), *q)
    f = os.path.join(TMP, 'gs.ply'); open(f, 'wb').write(bytes(B)); return f
def gs(shade, **kw):
    def f():
        s = clean(shade, dist=6, overlays=kw.get('ov', False), sun=2); at(O.wm.ply_import, filepath=splat()); o = bpy.context.object; out('gsplat', o.type, len(o.data.points), str(getattr(o.data, 'type', '')), [a.name for a in o.data.attributes][:9])
        if kw.get('edit'): O.object.mode_set(mode='EDIT')
    return f
def cursor(x=.5, y=.5):
    r = ctx()['region']; w = bpy.context.window_manager.windows[0]; [w.event_simulate(type='MOUSEMOVE', value='NOTHING', x=int(r.x + r.width * x) + i, y=int(r.y + r.height * y)) for i in (-3, -2, -1, 0)]
def tex(mode, mapping, mask=False):
    def f():
        s = clean('SOLID', overlays=True, sun=0, dist=6); add(M.primitive_grid_add, size=3, x_subdivisions=20, y_subdivisions=20); O.object.mode_set(mode=mode); t = bpy.data.textures.new('T', 'CHECKER') if 0 else bpy.data.textures.new('T', 'IMAGE'); i = bpy.data.images.new('I', 128, 128); i.generated_type = 'COLOR_GRID'; t.image = i
        at(lambda: O.brush.asset_save_as(name='X' + mode[0], asset_library_reference='LOCAL', catalog_path=''))
        ts = bpy.context.scene.tool_settings; b = {'SCULPT': ts.sculpt, 'VERTEX_PAINT': ts.vertex_paint, 'TEXTURE_PAINT': ts.image_paint}[mode].brush
        if mask: b.mask_texture = t; b.mask_texture_slot.mask_map_mode = mapping; b.use_secondary_overlay = True; b.mask_overlay_alpha = 80
        else: b.texture = t; b.texture_slot.map_mode = mapping; b.use_primary_overlay = True; b.texture_overlay_alpha = 80
        for k in ('stencil_pos', 'mask_stencil_pos'): setattr(b, k, (500, 300))
        for k in ('stencil_dimension', 'mask_stencil_dimension'): setattr(b, k, (150, 150))
        if hasattr(b, 'size'): b.size = 120
        out('tex', b.name, b.texture, b.texture_slot.map_mode, tuple(b.stencil_pos), tuple(b.stencil_dimension), b.use_primary_overlay, b.library)
    return f
run([('warm', gs('SOLID')), ('gs_solid', gs('SOLID')), ('gs_mat', gs('MATERIAL')), ('gs_rend', gs('RENDERED')), ('gs_edit', gs('SOLID', ov=True, edit=True)), ('st_sculpt', (tex('SCULPT', 'STENCIL'), cursor)), ('st_view', (tex('SCULPT', 'VIEW_PLANE'), cursor)), ('st_tiled', (tex('SCULPT', 'TILED'), cursor)), ('st_vpaint', (tex('VERTEX_PAINT', 'STENCIL'), cursor)), ('st_mask', (tex('VERTEX_PAINT', 'STENCIL', True), cursor))], web=2.5)
