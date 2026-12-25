#VCLIB
# Every shader node in the EEVEE viewport on a sphere + cube with UVs, vertex color and a point light (viewcmp_win.sh nodefeat, VC_LIM=1), web = desktop.
SKIP = {'ShaderNodeTree', 'ShaderNode', 'ShaderNodeGroup', 'ShaderNodeCustomGroup', 'ShaderNodeOutputAOV', 'ShaderNodeOutputLight', 'ShaderNodeOutputWorld', 'ShaderNodeOutputLineStyle', 'ShaderNodeOutputMaterial', 'ShaderNodeUVAlongStroke', 'ShaderNodeScript', 'ShaderNodeTexIES', 'ShaderNodeCustom', 'ShaderNodeClosure', 'ShaderNodeBackground', 'ShaderNodeLightFalloff', 'ShaderNodeHoldout'}
SET = {'ShaderNodeTexVoronoi': dict(feature='SMOOTH_F1'), 'ShaderNodeTexGradient': dict(gradient_type='SPHERICAL'), 'ShaderNodeTexWave': dict(wave_type='RINGS'), 'ShaderNodeTexSky': dict(), 'ShaderNodeBsdfPrincipled': dict(), 'ShaderNodeVertexColor': dict(layer_name='C'), 'ShaderNodeUVMap': dict(uv_map='UVMap'), 'ShaderNodeAttribute': dict(attribute_name='C')}
def build(name):
    def f():
        clean(sun=2, dist=6); m = mat('m'); t, n, l, p = nodes(m); x = n(name); [setattr(x, k, v) for k, v in SET.get(name, {}).items()]
        im = bpy.data.images.get('g') or bpy.data.images.new('g', 256, 256); im.generated_type = 'COLOR_GRID'
        if hasattr(x, 'image'): x.image = im
        no = n('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 3; uv = n('ShaderNodeTexCoord')
        for i in x.inputs: # give the inputs something that varies
            if not i.enabled or i.hide_value and i.type != 'VECTOR': continue
            if i.type == 'RGBA': l(no.outputs['Color'], i); 
            elif i.type == 'VECTOR' and name.startswith(('ShaderNodeVect', 'ShaderNodeSep', 'ShaderNodeMapping')): l(uv.outputs['Object'], i)
            elif i.type == 'VALUE' and name in ('ShaderNodeMath', 'ShaderNodeClamp', 'ShaderNodeMapRange', 'ShaderNodeValToRGB', 'ShaderNodeFloatCurve', 'ShaderNodeCombineXYZ', 'ShaderNodeCombineColor', 'ShaderNodeBlackbody', 'ShaderNodeWavelength', 'ShaderNodeGamma'): (l(no.outputs[0], i) if i.name not in ('Temperature', 'Wavelength') else None)
        outs = [o for o in x.outputs if o.enabled]; sh = next((o for o in outs if o.type == 'SHADER'), None); out_ = t.nodes['Material Output']
        if sh: l(sh, out_.inputs['Volume' if 'Volume' in name else 'Surface'])
        elif name in ('ShaderNodeDisplacement', 'ShaderNodeVectorDisplacement'): l(outs[0], out_.inputs['Displacement'])
        elif name in ('ShaderNodeBump', 'ShaderNodeNormalMap', 'ShaderNodeBevel', 'ShaderNodeNormal'): l(outs[0], p.inputs['Normal'])
        else: e = n('ShaderNodeEmission'); l(outs[0], e.inputs[0]); l(e.outputs[0], out_.inputs[0])
        for fn, kw in ((M.primitive_uv_sphere_add, dict(radius=1.1, location=(-1.3, 0, 0))), (M.primitive_cube_add, dict(size=1.8, location=(1.3, 0, 0)))):
            o = add(fn, m, fn is M.primitive_uv_sphere_add, **kw); c = o.data.color_attributes.new('C', 'BYTE_COLOR', 'CORNER'); c.data.foreach_set('color', [v for i in range(len(c.data)) for v in ((i % 7) / 6, (i % 5) / 4, (i % 3) / 2, 1)])
    return f
names = sorted(k for k in dir(bpy.types) if k.startswith('ShaderNode') and k not in SKIP and issubclass(getattr(bpy.types, k), bpy.types.Node))
run([('warm', build('ShaderNodeBsdfDiffuse'))] + [(k[10:], build(k)) for k in names], desk=2.5, web=1.5)
