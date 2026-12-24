#VCLIB
# EEVEE + Solid features in the 3D view that no other test looked at (viewcmp_win.sh vpfeat, VC_LIM=1), web = desktop.
def balls(m, n=3):
    for i in range(n): add(M.primitive_uv_sphere_add, m, True, radius=.9, location=((i - (n - 1) / 2) * 2, 0, 0))
def floor(m=None, z=-1, size=12): return add(M.primitive_plane_add, m or mat('f', (.5, .5, .5)), size=size, location=(0, 0, z))
def checker(name='c'):
    m = mat(name); t, n, l, p = nodes(m); c = n('ShaderNodeTexChecker'); c.inputs['Scale'].default_value = 8; c.inputs[1].default_value = (.8, .1, .05, 1); c.inputs[2].default_value = (.05, .2, .8, 1); g = n('ShaderNodeNewGeometry'); l(g.outputs['Position'], c.inputs[0]); c.inputs['Scale'].default_value = 1.5; l(c.outputs[0], p.inputs['Base Color']); return m
def glass(): clean(); bpy.context.scene.eevee.use_raytracing = True; floor(checker()); m = mat('g', (.9, 1, .95), rough=.05, Transmission_Weight=1.0, IOR=1.4); m.use_raytrace_refraction = True; balls(m, 2)
def glass_blend(): clean(); floor(checker()); m = mat('g', (.4, .8, .9), rough=.2, Alpha=.4); m.surface_render_method = 'BLENDED'; balls(m)
def blend_back(): clean(); floor(checker()); m = mat('g', (.9, .4, .1), Alpha=.5); m.surface_render_method = 'BLENDED'; m.use_transparency_overlap = False; add(M.primitive_monkey_add, m, True, size=3)
def dither(): clean(); floor(checker()); m = mat('g', (.9, .4, .1), Alpha=.5); m.surface_render_method = 'DITHERED'; add(M.primitive_monkey_add, m, True, size=3)
def sss(): clean(); m = mat('s', (.9, .5, .4), rough=.4, Subsurface_Weight=1.0, Subsurface_Scale=.3); add(M.primitive_monkey_add, m, True, size=3.5)
def coat(): clean(); balls(mat('c', (.6, .05, .05), 0, .6, Coat_Weight=1.0, Coat_Roughness=.05, Sheen_Weight=.6))
def aniso(): clean(); balls(mat('a', (.8, .7, .4), 1, .35, Anisotropic=.9, Anisotropic_Rotation=.25))
def thinfilm(): clean(); balls(mat('t', (.8, .8, .8), 1, .15, Thin_Film_Thickness=400, Thin_Film_IOR=1.4))
def displace():
    clean(); m = mat('d', (.6, .6, .7)); m.displacement_method = 'BOTH'; t, n, l, p = nodes(m); x = n('ShaderNodeTexNoise'); x.inputs['Scale'].default_value = 3; d = n('ShaderNodeDisplacement'); d.inputs['Scale'].default_value = .6; l(x.outputs[0], d.inputs[0]); l(d.outputs[0], t.nodes['Material Output'].inputs['Displacement']); add(M.primitive_ico_sphere_add, m, subdivisions=5, radius=1.6)
def bump(): clean(); m = mat('b', (.6, .6, .7)); t, n, l, p = nodes(m); x = n('ShaderNodeTexVoronoi'); x.inputs['Scale'].default_value = 5; b = n('ShaderNodeBump'); l(x.outputs[0], b.inputs['Height']); l(b.outputs[0], p.inputs['Normal']); balls(m, 2)
def lights():
    clean(sun=0); floor(z=0)
    for i, (t, kw) in enumerate([('POINT', dict(energy=150)), ('SPOT', dict(energy=400, spot_size=.8, spot_blend=.4)), ('AREA', dict(energy=120, size=1.5)), ('AREA', dict(energy=120, shape='ELLIPSE', size=2, size_y=.5))]):
        O.object.light_add(type=t, location=((i - 1.5) * 2.2, 0, 1.6)); [setattr(bpy.context.object.data, k, v) for k, v in kw.items()]; bpy.context.object.data.color = [(1, .3, .2), (.2, 1, .3), (.3, .4, 1), (1, 1, .3)][i]
def light_tex(): clean(sun=0); floor(z=0); O.object.light_add(type='SPOT', location=(0, 0, 3)); d = bpy.context.object.data; d.energy = 800; d.spot_size = 1.4; d.use_custom_distance = True; d.cutoff_distance = 3.6
def light_link(): clean(); m = mat('l', (.7, .7, .7)); balls(m, 2); a, b = [o for o in bpy.data.objects if o.type == 'MESH']; c = bpy.data.collections.new('rc'); c.objects.link(a); next(o for o in bpy.data.objects if o.type == 'LIGHT').light_linking.receiver_collection = c
def world_sky(): clean(sun=0); w = bpy.context.scene.world.node_tree; s = w.nodes.new('ShaderNodeTexSky'); w.links.new(s.outputs[0], w.nodes['Background'].inputs[0]); w.nodes['Background'].inputs[1].default_value = .1; balls(mat('m', (.8, .8, .8), 1, .1))
def world_vol(): clean(); w = bpy.context.scene.world.node_tree; s = w.nodes.new('ShaderNodeVolumePrincipled'); s.inputs['Density'].default_value = .05; w.links.new(s.outputs[0], w.nodes['World Output'].inputs['Volume']); floor(checker()); balls(mat('m', (.8, .8, .8)))
def mesh_vol(): clean(); m = bpy.data.materials.new('v'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o = t.nodes.new('ShaderNodeOutputMaterial'); s = t.nodes.new('ShaderNodeVolumePrincipled'); x = t.nodes.new('ShaderNodeTexNoise'); x.inputs['Scale'].default_value = 2; s.inputs['Color'].default_value = (.9, .5, .2, 1); t.links.new(x.outputs[0], s.inputs['Density']); t.links.new(s.outputs[0], o.inputs['Volume']); floor(checker()); add(M.primitive_uv_sphere_add, m, radius=1.6)
def ssr(): clean(); bpy.context.scene.eevee.use_raytracing = True; floor(mat('r', (.8, .8, .8), 1, .1)); add(M.primitive_monkey_add, mat('o', (.9, .2, .05)), True, size=2.2, location=(0, 0, .4))
def gi(): clean(); e = bpy.context.scene.eevee; e.use_raytracing = True; e.fast_gi_method = 'GLOBAL_ILLUMINATION'; floor(mat('r', (.9, .9, .9))); add(M.primitive_cube_add, mat('o', (.9, .05, .02)), size=2)
def dof(): clean(); floor(checker()); balls(mat('m', (.8, .3, .1))); c = camera((5, -5, 3)); c.data.dof.use_dof = True; c.data.dof.focus_distance = 7; c.data.dof.aperture_fstop = .2
def ortho(): clean(); floor(checker()); balls(mat('m', (.8, .3, .1))); c = camera((5, -5, 3), type='ORTHO', ortho_scale=7)
def pano(): clean(); floor(checker()); balls(mat('m', (.8, .3, .1))); c = camera((2.5, -2.5, 1.5), type='PANO'); c.data.panorama_type = 'FISHEYE_EQUIDISTANT'; c.data.fisheye_fov = 3
def shift(): clean(); floor(checker()); balls(mat('m', (.8, .3, .1))); camera((5, -5, 3), shift_x=.2, shift_y=-.1, lens=35)
def sphere_probe(): clean(); floor(checker()); balls(mat('m', (.9, .9, .9), 1, .05), 1); O.object.lightprobe_add(type='SPHERE', location=(0, 0, 0)); bpy.context.object.data.influence_distance = 3; O.object.select_all(action='DESELECT')
def holdout():
    clean(); floor(checker()); m = bpy.data.materials.new('h'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); t.links.new(t.nodes.new('ShaderNodeHoldout').outputs[0], t.nodes.new('ShaderNodeOutputMaterial').inputs[0]); bpy.context.scene.render.film_transparent = True; balls(m, 2)
def hair():
    clean(); import numpy as np
    c = bpy.data.hair_curves.new('h'); n = 200; c.add_curves([8] * n); P = np.zeros((n * 8, 3), 'f')
    for i in range(n):
        a = i * 2.39996; r = .1 * math.sqrt(i); base = np.array([r * math.cos(a), r * math.sin(a), 0])
        for j in range(8): P[i * 8 + j] = base * (1 + j * .08) + [0, 0, j * .22]
    c.position_data.foreach_set('vector', P.ravel()); c.attributes.new('radius', 'FLOAT', 'POINT').data.foreach_set('value', np.tile(np.linspace(.03, .004, 8, dtype='f'), n)); o = bpy.data.objects.new('h', c); bpy.context.scene.collection.objects.link(o)
    m = bpy.data.materials.new('hm'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); t.links.new(t.nodes.new('ShaderNodeBsdfHairPrincipled').outputs[0], t.nodes.new('ShaderNodeOutputMaterial').inputs[0]); c.materials.append(m)
def points():
    clean(); g = bpy.data.node_groups.new('g', 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); n = g.nodes.new; k = n('GeometryNodeMeshUVSphere'); k.inputs['Radius'].default_value = 1.6; p = n('GeometryNodeMeshToPoints'); p.inputs['Radius'].default_value = .12; s = n('GeometryNodeSetMaterial'); s.inputs['Material'].default_value = mat('p', (.2, .7, .9)); u = n('NodeGroupOutput'); g.links.new(k.outputs[0], p.inputs[0]); g.links.new(p.outputs[0], s.inputs[0]); g.links.new(s.outputs[0], u.inputs[0])
    o = bpy.data.objects.new('p', bpy.data.meshes.new('p')); bpy.context.scene.collection.objects.link(o); o.modifiers.new('g', 'NODES').node_group = g
def inst(): clean(); M.primitive_grid_add(x_subdivisions=12, y_subdivisions=12, size=5); a = bpy.context.object; b = add(M.primitive_monkey_add, mat('i', (.9, .6, .1)), size=.35); b.parent = a; a.instance_type = 'VERTS'
def random_color():
    clean(); m = mat('r'); t, n, l, p = nodes(m); i = n('ShaderNodeObjectInfo'); r = n('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (1, 0, 0, 1); r.color_ramp.elements[1].color = (0, 0, 1, 1); l(i.outputs['Random'], r.inputs[0]); l(r.outputs[0], p.inputs['Base Color'])
    for x in range(5): add(M.primitive_cube_add, m, size=.9, location=((x - 2) * 1.2, 0, 0))
def vcol(): clean(); m = mat('v'); t, n, l, p = nodes(m); a = n('ShaderNodeVertexColor'); a.layer_name = 'C'; l(a.outputs[0], p.inputs['Base Color']); o = add(M.primitive_monkey_add, m, size=3); c = o.data.color_attributes.new('C', 'BYTE_COLOR', 'CORNER'); [setattr(d, 'color', ((i % 7) / 6, (i % 5) / 4, (i % 3) / 2, 1)) for i, d in enumerate(c.data)]
def toon(): clean(); m = mat('t'); t, n, l, p = nodes(m); d = n('ShaderNodeBsdfDiffuse'); s = n('ShaderNodeShaderToRGB'); r = n('ShaderNodeValToRGB'); r.color_ramp.interpolation = 'CONSTANT'; r.color_ramp.elements[1].position = .3; r.color_ramp.elements[0].color = (.1, .02, .2, 1); r.color_ramp.elements[1].color = (1, .7, .5, 1); e = n('ShaderNodeEmission'); l(d.outputs[0], s.inputs[0]); l(s.outputs[0], r.inputs[0]); l(r.outputs[0], e.inputs[0]); l(e.outputs[0], t.nodes['Material Output'].inputs[0]); add(M.primitive_monkey_add, m, True, size=3)
def ao_bevel(): clean(); m = mat('ao'); t, n, l, p = nodes(m); a = n('ShaderNodeAmbientOcclusion'); b = n('ShaderNodeBevel'); l(a.outputs[0], p.inputs['Base Color']); l(b.outputs[0], p.inputs['Normal']); add(M.primitive_monkey_add, m, size=3); floor(m)
def solid(shade='SOLID', ov=False, **kw):
    def f():
        s = clean(shade, overlays=ov); add(M.primitive_monkey_add, mat('s', (.8, .3, .1)), True, size=3); add(M.primitive_cube_add, mat('k', (.1, .5, .8)), size=1.5, location=(-1.8, .8, 0))
        for k, v in kw.items(): setattr(s.shading, k, v)
    return f
def solid_dof(): s = clean('SOLID'); floor(mat('f', (.5, .5, .5))); balls(mat('s', (.8, .3, .1))); c = camera((5, -5, 3)); c.data.dof.use_dof = True; c.data.dof.focus_distance = 7; c.data.dof.aperture_fstop = .2; s.shading.show_object_outline = True; s.shading.use_dof = True
S = [('warm', glass)] + [(f.__name__, f) for f in (glass, glass_blend, blend_back, dither, sss, coat, aniso, thinfilm, displace, bump, lights, light_tex, light_link, world_sky, world_vol, mesh_vol, ssr, gi, dof, ortho, pano, shift, sphere_probe, holdout, hair, points, inst, random_color, vcol, toon, ao_bevel, solid_dof)] + [
    ('s_matcap', solid(light='MATCAP')), ('s_flat', solid(light='FLAT', color_type='RANDOM')), ('s_cavity', solid(show_cavity=True, cavity_type='BOTH')), ('s_xray', solid(show_xray=True, xray_alpha=.4)), ('s_spec', solid(show_specular_highlight=True, color_type='MATERIAL')), ('s_backface', solid(show_backface_culling=True)), ('s_wire', solid(shade='WIREFRAME')), ('s_wire_x', solid(shade='WIREFRAME', show_xray_wireframe=False)), ('s_object', solid(color_type='OBJECT', show_object_outline=True)), ('s_attr', solid(color_type='VERTEX'))]
run(S)
