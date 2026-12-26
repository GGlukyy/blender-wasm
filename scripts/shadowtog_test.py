#VCLIB
# Material shadow shaders are only made while shadows are on (iPad default = off): switching them on later gives the shadow of the real material (cut-out, displacement), web = desktop (VC_LIM=.6 viewcmp_win.sh shadowtog).
def scene(kind, on):
    def f():
        clean(sun=3, dist=9, shadows=on); m = mat('w', (.8, .3, .1)); t, n, l, p = nodes(m); add(M.primitive_plane_add, size=12, location=(0, 0, -1.6))
        if kind == 'cut': x = n('ShaderNodeTexChecker'); x.inputs['Scale'].default_value = 5; g = n('ShaderNodeTexCoord'); l(g.outputs['Object'], x.inputs[0]); l(x.outputs['Fac'], p.inputs['Alpha'])
        if kind == 'disp':
            m.displacement_method = 'DISPLACEMENT'; d = n('ShaderNodeDisplacement'); d.inputs['Scale'].default_value = 1.2; x = n('ShaderNodeTexWave'); x.inputs['Scale'].default_value = 1; l(x.outputs['Fac'], d.inputs['Height']); l(d.outputs[0], next(o for o in t.nodes if o.type == 'OUTPUT_MATERIAL').inputs['Displacement'])
        if kind == 'cut': add(M.primitive_cube_add, m, size=2)
        else: add(M.primitive_uv_sphere_add, m, radius=1.2, segments=64, ring_count=32)
        bpy.data.objects['Sun'].rotation_euler = (.9, .2, .3) if 'Sun' in bpy.data.objects else None
    return f
def toggle(v): return lambda: setattr(bpy.context.scene.eevee, 'use_shadows', v)
run([('warm', scene('cut', False))] + [x for k in ('cut', 'disp') for x in ((k + '_off', scene(k, False)), (k + '_on', toggle(True)), (k + '_off2', toggle(False)), (k + '_on2', toggle(True)))], web=3)
