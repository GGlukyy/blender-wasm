#VCLIB
# Alpha edges at Resolution Divider 2 (iPad default): blended, dithered, texture alpha (viewcmp_win.sh ipix). PX=1 = full resolution.
def scene(kind, px=2):
    def f():
        clean(sun=3, dist=7); bpy.context.scene.render.preview_pixel_size = str(px); m = mat('w', (.8, .2, .05)); t, n, l, p = nodes(m); m.surface_render_method = 'BLENDED' if kind in ('blend', 'wire') else 'DITHERED'
        x = n('ShaderNodeTexChecker'); x.inputs['Scale'].default_value = 9; g = n('ShaderNodeTexCoord'); l(g.outputs['Object'], x.inputs[0])
        l(x.outputs['Fac'], p.inputs['Base Color' if kind[:2] in ('op', 'wi') else 'Alpha'])
        if kind.startswith('wire'): w = n('ShaderNodeWireframe'); w.inputs[0].default_value = .06; l(w.outputs[0], p.inputs['Alpha' if kind == 'wire' else 'Base Color'])
        add(M.primitive_monkey_add, m, size=3)
    return f
run([('warm', scene('blend'))] + [('%s%d' % (k, q), scene(k, q)) for q in (2, 1) for k in ('dither', 'blend', 'wire', 'wireop', 'opaque')], web=3)
