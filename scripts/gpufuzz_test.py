# Random walk over materials x lights x probes x world x EEVEE x shading x overlays x view x modes: no WebGPU error (dropped frame), no crash. Fixed seed = same walk.
# FUZZ = "<seed> <scenes> <steps per scene>" is put in front by gpufuzz_win.sh. "OPS at <scene>.<step> <what changed>".
import bpy, random, math, os
from mathutils import Quaternion, Vector, Matrix
SEED, NSC, NST = (int(x) for x in FUZZ.split()); O = bpy.ops; D = bpy.data
def out(*a): print('OPS', *a, flush=True)
W = lambda: bpy.context.window_manager.windows[0]
def A(): return max((a for a in W().screen.areas), key=lambda a: a.width * a.height)
def ov(): a = A(); return bpy.context.temp_override(window=W(), screen=W().screen, area=a, region=next(r for r in a.regions if r.type == 'WINDOW'))
S = lambda: bpy.context.scene
def rset(R, o, skip=(), only=None, n=1):
    # n random writable properties of a struct to random legal values
    P = [p for p in o.bl_rna.properties if not p.is_readonly and p.type in {'BOOLEAN', 'ENUM', 'INT', 'FLOAT'} and p.identifier not in skip and (not only or p.identifier in only)]
    t = []
    for p in R.sample(P, min(n, len(P))):
        k = p.identifier
        try:
            if getattr(p, 'is_array', False):
                if p.type == 'BOOLEAN': v = [R.random() < .5 for _ in range(p.array_length)]
                else: v = [R.uniform(max(p.soft_min, 0), min(p.soft_max, 1)) for _ in range(p.array_length)]
            elif p.type == 'BOOLEAN': v = R.random() < .5
            elif p.type == 'ENUM':
                e = [i.identifier for i in p.enum_items]; v = set(R.sample(e, R.randint(0, len(e)))) if p.is_enum_flag else R.choice(e)
            elif p.type == 'INT': v = R.randint(max(p.soft_min, -100), min(p.soft_max, 64))
            else: v = R.uniform(max(p.soft_min, -10), min(p.soft_max, 10))
            setattr(o, k, v); t.append('%s=%s' % (k, round(v, 3) if isinstance(v, float) else v))
        except Exception: pass
    return ' '.join(t)
def img():
    i = D.images.get('fz') or D.images.new('fz', 64, 64, alpha=True); i.generated_type = 'COLOR_GRID'; return i
def mat(R):
    m = D.materials.new('m'); m.use_nodes = True; t = m.node_tree; n = t.nodes.new; l = t.links.new; p = t.nodes['Principled BSDF']; o = t.nodes['Material Output']; k = R.choice(MATS)
    p.inputs['Base Color'].default_value = (R.random(), R.random(), R.random(), 1); p.inputs['Roughness'].default_value = R.random()
    if k == 'glass': p.inputs['Transmission Weight'].default_value = 1; m.use_raytrace_refraction = R.random() < .6; m.thickness_mode = R.choice(('SPHERE', 'SLAB'))
    elif k == 'metal': p.inputs['Metallic'].default_value = 1
    elif k == 'alpha': p.inputs['Alpha'].default_value = .4; m.surface_render_method = R.choice(('DITHERED', 'BLENDED')); m.use_transparent_shadow = R.random() < .5; m.use_backface_culling = R.random() < .5; m.use_transparency_overlap = R.random() < .5
    elif k == 'sss': p.inputs['Subsurface Weight'].default_value = 1
    elif k == 'coat': p.inputs['Coat Weight'].default_value = 1; p.inputs['Sheen Weight'].default_value = .5; p.inputs['Subsurface Weight'].default_value = .3; p.inputs['Transmission Weight'].default_value = .3
    elif k == 'emit': p.inputs['Emission Strength'].default_value = 3
    elif k == 'image': x = n('ShaderNodeTexImage'); x.image = img(); x.projection = R.choice(('FLAT', 'BOX', 'SPHERE')); l(x.outputs[0], p.inputs[0]); l(x.outputs[1], p.inputs['Alpha'])
    elif k == 'disp': x = n('ShaderNodeTexNoise'); y = n('ShaderNodeDisplacement'); l(x.outputs[0], y.inputs[0]); l(y.outputs[0], o.inputs['Displacement']); m.displacement_method = R.choice(('BUMP', 'DISPLACEMENT', 'BOTH'))
    elif k == 'bump': x = n('ShaderNodeTexVoronoi'); y = n('ShaderNodeBump'); l(x.outputs[0], y.inputs['Height']); l(y.outputs[0], p.inputs['Normal'])
    elif k == 's2r': x = n('ShaderNodeShaderToRGB'); y = n('ShaderNodeEmission'); l(p.outputs[0], x.inputs[0]); l(x.outputs[0], y.inputs[0]); l(y.outputs[0], o.inputs[0])
    elif k == 'ao': x = n('ShaderNodeAmbientOcclusion'); l(x.outputs[0], p.inputs[0])
    elif k == 'geo': x = n(R.choice(('ShaderNodeNewGeometry', 'ShaderNodeObjectInfo', 'ShaderNodeWireframe', 'ShaderNodeLayerWeight', 'ShaderNodeCameraData', 'ShaderNodeHairInfo', 'ShaderNodeTangent', 'ShaderNodeLightPath'))); l(R.choice(x.outputs), p.inputs[0])
    elif k == 'volume': x = n('ShaderNodeVolumePrincipled'); x.inputs['Density'].default_value = R.uniform(.1, 2); l(x.outputs[0], o.inputs['Volume']); [t.links.remove(z) for z in list(o.inputs[0].links)]
    elif k == 'volsurf': x = n('ShaderNodeVolumeScatter'); l(x.outputs[0], o.inputs['Volume'])
    elif k == 'bsdf':
        x = n(R.choice(('ShaderNodeBsdfToon', 'ShaderNodeBsdfHair', 'ShaderNodeBsdfHairPrincipled', 'ShaderNodeBsdfVelvet', 'ShaderNodeBsdfSheen', 'ShaderNodeBsdfRefraction', 'ShaderNodeBsdfTranslucent', 'ShaderNodeEeveeSpecular', 'ShaderNodeHoldout', 'ShaderNodeBsdfMetallic', 'ShaderNodeBsdfRayPortal') if 0 else ('ShaderNodeBsdfHair', 'ShaderNodeBsdfRefraction', 'ShaderNodeBsdfTranslucent', 'ShaderNodeEeveeSpecular', 'ShaderNodeHoldout', 'ShaderNodeBsdfToon', 'ShaderNodeBsdfMetallic')))
        y = n('ShaderNodeMixShader'); l(p.outputs[0], y.inputs[1]); l(x.outputs[0], y.inputs[2]); l(y.outputs[0], o.inputs[0])
    elif k == 'aov': x = n('ShaderNodeOutputAOV'); x.aov_name = 'fz'; l(n('ShaderNodeTexNoise').outputs[0], x.inputs[0])
    if R.random() < .15: m.show_transparent_back = False
    if R.random() < .15: m.use_backface_culling_shadow = True
    return k, m
MATS = ('plain', 'glass', 'metal', 'alpha', 'sss', 'coat', 'emit', 'image', 'disp', 'bump', 's2r', 'ao', 'geo', 'volume', 'volsurf', 'bsdf', 'aov')
def hair(): O.mesh.primitive_uv_sphere_add(segments=16, ring_count=8); O.object.particle_system_add(); s = bpy.context.object.particle_systems[0].settings; s.type = 'HAIR'; s.count = 60; s.child_type = 'INTERPOLATED'; s.rendered_child_count = 5
def pts():
    O.mesh.primitive_monkey_add(); o = bpy.context.object; g = D.node_groups.new('g', 'GeometryNodeTree'); g.interface.new_socket('G', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('G', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    a, b, c = g.nodes.new('NodeGroupInput'), g.nodes.new('GeometryNodeMeshToPoints'), g.nodes.new('NodeGroupOutput'); g.links.new(a.outputs[0], b.inputs[0]); g.links.new(b.outputs[0], c.inputs[0]); o.modifiers.new('n', 'NODES').node_group = g
def inst():
    c = D.collections.new('C'); m = D.objects.new('i', D.meshes[0]) if len(D.meshes) else None
    if m: c.objects.link(m)
    e = D.objects.new('e', None); e.instance_type = 'COLLECTION'; e.instance_collection = c; S().collection.objects.link(e); bpy.context.view_layer.objects.active = e
def curves(): O.mesh.primitive_monkey_add(); O.object.curves_random_add()
def beveled(): O.curve.primitive_bezier_circle_add(); bpy.context.object.data.bevel_depth = .1
def smoke(): O.object.volume_add()
OBS = {'cube': O.mesh.primitive_cube_add, 'monkey': O.mesh.primitive_monkey_add, 'plane': lambda: O.mesh.primitive_plane_add(size=6), 'sphere': O.mesh.primitive_uv_sphere_add, 'text': O.object.text_add, 'curve': beveled, 'meta': O.object.metaball_add, 'surf': O.surface.primitive_nurbs_surface_torus_add,
       'gp': lambda: O.object.grease_pencil_add(type='MONKEY'), 'gpline': lambda: O.object.grease_pencil_add(type='LINEART_SCENE') if 0 else O.object.grease_pencil_add(type='STROKE'), 'hair': hair, 'points': pts, 'curves': curves, 'inst': inst, 'arm': O.object.armature_add, 'lattice': lambda: O.object.add(type='LATTICE'), 'empty': lambda: O.object.empty_add(type='SPHERE'), 'volume': smoke}
LIGHTS = ('POINT', 'SUN', 'SPOT', 'AREA')
def new_scene(R):
    if bpy.context.object and bpy.context.object.mode != 'OBJECT': O.object.mode_set(mode='OBJECT')
    if A().spaces[0].local_view: O.view3d.localview()
    for o in list(D.objects): D.objects.remove(o)
    for c in (D.materials, D.meshes, D.curves, D.collections, D.node_groups): [c.remove(x) for x in list(c)]
    s = S(); L = []; vl = bpy.context.view_layer
    if not vl.aovs: a = vl.aovs.add(); a.name = 'fz'
    for i in range(R.randint(2, 5)):
        k = R.choice(list(OBS)); OBS[k](); o = bpy.context.object
        if not o: continue
        o.location = (R.uniform(-2, 2), R.uniform(-2, 2), R.uniform(-1, 1)); t = k
        if hasattr(o.data, 'materials') and k not in ('gp', 'gpline'):
            mk, m = mat(R); o.data.materials.append(m); t += ':' + mk
            for z in o.particle_systems: z.settings.material = 1
        if o.type == 'MESH' and R.random() < .3: q = R.choice(('SUBSURF', 'ARRAY', 'BEVEL', 'WIREFRAME', 'SOLIDIFY', 'BUILD', 'WAVE')); o.modifiers.new('q', q); t += '+' + q
        L.append(t)
    for i in range(R.randint(0, 3)): k = R.choice(LIGHTS); O.object.light_add(type=k, location=(R.uniform(-3, 3), R.uniform(-3, 3), 3)); bpy.context.object.data.energy = 3 if k == 'SUN' else 300; L.append(k)
    if R.random() < .4: k = R.choice(('SPHERE', 'PLANE', 'VOLUME')); O.object.lightprobe_add(type=k, location=(0, 0, -1)); L.append('probe ' + k)
    O.object.camera_add(location=(0, -9, 3), rotation=(1.3, 0, 0)); s.camera = bpy.context.object
    M = [o for o in D.objects if o.type in ('MESH', 'CURVE', 'GREASEPENCIL', 'CURVES', 'LATTICE', 'ARMATURE', 'META', 'FONT')]
    if M: vl.objects.active = R.choice(M); [o.select_set(o == vl.objects.active) for o in D.objects]
    w = s.world; w.use_nodes = True; t = w.node_tree; t.nodes.clear(); b = t.nodes.new('ShaderNodeBackground'); o = t.nodes.new('ShaderNodeOutputWorld'); t.links.new(b.outputs[0], o.inputs[0]); k = R.choice(('color', 'sky', 'env', 'volume', 'noise')); L.append('world ' + k)
    if k == 'sky': t.links.new(t.nodes.new('ShaderNodeTexSky').outputs[0], b.inputs[0])
    elif k == 'env': e = t.nodes.new('ShaderNodeTexEnvironment'); e.image = img(); t.links.new(e.outputs[0], b.inputs[0])
    elif k == 'noise': t.links.new(t.nodes.new('ShaderNodeTexNoise').outputs[1], b.inputs[0])
    elif k == 'volume': v = t.nodes.new('ShaderNodeVolumeScatter'); v.inputs['Density'].default_value = .05; t.links.new(v.outputs[0], o.inputs['Volume'])
    A().spaces[0].region_3d.view_distance = 10
    return 'scene ' + ', '.join(L)
def mode(R):
    o = bpy.context.object
    if not o: return 'no object'
    M = {'MESH': ('OBJECT', 'EDIT', 'SCULPT', 'VERTEX_PAINT', 'WEIGHT_PAINT', 'TEXTURE_PAINT'), 'GREASEPENCIL': ('OBJECT', 'EDIT', 'PAINT_GREASE_PENCIL', 'SCULPT_GREASE_PENCIL'), 'CURVES': ('OBJECT', 'EDIT', 'SCULPT_CURVES'), 'ARMATURE': ('OBJECT', 'EDIT', 'POSE')}.get(o.type, ('OBJECT', 'EDIT'))
    m = R.choice(M); O.object.mode_set(mode=m)
    if m == 'EDIT' and o.type == 'MESH': O.mesh.select_mode(type=R.choice(('VERT', 'EDGE', 'FACE'))); O.mesh.select_random(ratio=.4)
    return 'mode %s %s' % (o.type, m)
def view(R):
    s = A().spaces[0]; r = s.region_3d; k = R.choice(('persp', 'ortho', 'camera', 'quad', 'rot', 'zoom', 'border', 'local', 'clip', 'lens', 'bgimg'))
    if k == 'persp': r.view_perspective = 'PERSP'
    elif k == 'ortho': r.view_perspective = 'ORTHO'
    elif k == 'camera': r.view_perspective = 'CAMERA'; c = S().camera.data; return 'view camera ' + rset(R, c, n=3, only=('type', 'lens', 'shift_x', 'shift_y', 'ortho_scale', 'show_passepartout', 'show_limits', 'show_mist', 'show_sensor', 'show_safe_areas', 'show_name', 'show_composition_center')) + ' dof ' + str(setattr(c.dof, 'use_dof', R.random() < .5)) + rset(R, c.dof, n=2)
    elif k == 'quad': O.screen.region_quadview()
    elif k == 'rot': r.view_rotation = Quaternion([R.uniform(-1, 1) for _ in range(4)]).normalized()
    elif k == 'zoom': r.view_distance = R.choice((.5, 3, 10, 60, 900))
    elif k == 'border':
        s.use_render_border = R.random() < .6; s.render_border_min_x, s.render_border_max_x, s.render_border_min_y, s.render_border_max_y = .2, .7, .3, .8
    elif k == 'local': O.view3d.localview()
    elif k == 'clip': O.view3d.clip_border(xmin=100, xmax=500, ymin=100, ymax=400)
    elif k == 'lens': s.lens = R.choice((10, 35, 200)); s.clip_start = R.choice((.001, .1, 1)); s.clip_end = R.choice((20, 1000, 1e5))
    elif k == 'bgimg': c = S().camera.data; c.show_background_images = True; b = c.background_images.new(); b.image = img(); b.display_depth = R.choice(('BACK', 'FRONT'))
    return 'view ' + k
def obj(R):
    o = R.choice(list(D.objects)); return 'object %s ' % o.type + rset(R, o, n=2, only=('display_type', 'show_in_front', 'show_wire', 'show_bounds', 'show_axis', 'show_name', 'show_texture_space', 'show_all_edges', 'is_holdout', 'is_shadow_catcher', 'visible_shadow', 'visible_camera', 'show_transparent', 'hide_probe_volume', 'hide_probe_sphere', 'hide_probe_plane', 'color', 'display_bounds_type'))
def light(R):
    L = [o for o in D.objects if o.type in ('LIGHT', 'LIGHT_PROBE')]
    return 'light ' + rset(R, R.choice(L).data, n=3, skip=('type', 'energy', 'exposure', 'grid_resolution_x', 'grid_resolution_y', 'grid_resolution_z', 'grid_bake_samples', 'use_nodes')) if L else 'no light'
def shading(R):
    s = A().spaces[0].shading
    if R.random() < .4: s.type = R.choice(('SOLID', 'MATERIAL', 'RENDERED', 'RENDERED', 'WIREFRAME')); return 'shading ' + s.type
    return 'shading ' + rset(R, s, n=3, skip=('type',))
def reset_eevee(R):
    e = S().eevee
    for p in e.bl_rna.properties:
        if not p.is_readonly and p.type in {'BOOLEAN', 'ENUM', 'INT', 'FLOAT'} and not getattr(p, 'is_array', False):
            try: setattr(e, p.identifier, p.default)
            except Exception: pass
    return 'eevee reset'
def eevee(R):
    e = S().eevee
    if R.random() < .15: return reset_eevee(R)
    if R.random() < .3: return 'raytrace ' + rset(R, e.ray_tracing_options, n=2) + ' ' + rset(R, e, n=1, only=('use_raytracing', 'ray_tracing_method', 'use_fast_gi'))
    return 'eevee ' + rset(R, e, n=2, skip=('taa_render_samples', 'gi_irradiance_pool_size', 'shadow_pool_size') if R.random() < .8 else ('taa_render_samples',))
def scene(R):
    s = S(); r = s.render; return 'scene ' + rset(R, r, n=2, only=('film_transparent', 'use_simplify', 'preview_pixel_size', 'use_motion_blur', 'filter_size', 'use_freestyle', 'use_high_quality_normals', 'hair_type', 'hair_subdiv', 'use_multiview', 'views_format', 'use_border', 'resolution_x', 'pixel_aspect_x')) + ' ' + rset(R, s.view_settings, n=1, only=('view_transform', 'look', 'exposure', 'gamma', 'use_curve_mapping', 'use_white_balance'))
def material(R):
    o = R.choice([o for o in D.objects if getattr(o.data, 'materials', None)] or [None])
    if not o: return 'no material'
    if R.random() < .5: k, m = mat(R); o.data.materials[0] = m; return 'material ' + k
    return 'material ' + rset(R, o.data.materials[0], n=2, skip=('use_nodes', 'metallic', 'roughness')) if o.data.materials[0] else 'empty slot'
def overlay(R): return 'overlay ' + rset(R, A().spaces[0].overlay, n=3)
def move(R):
    o = R.choice(list(D.objects)); o.location = (R.uniform(-3, 3), R.uniform(-3, 3), R.uniform(-1, 2)); o.scale = [R.choice((1, 1, 1, .2, 3, -1))] * 3; return 'move'
def frame(R): S().frame_set(R.randint(1, 30)); return 'frame'
def undo(R): O.ed.undo(); return 'undo'
ACT = [mode, view, view, obj, light, shading, shading, shading, eevee, eevee, scene, material, material, overlay, overlay, move, frame]
st = {'sc': 0, 'n': NST, 'R': random.Random(SEED)}
def tick():
    R = st['R']; w = .15
    try:
        with ov():
            if st['n'] >= NST:
                if st['sc'] >= NSC: out('OPS_DONE'); return None
                st['sc'] += 1; st['n'] = 0; st['R'] = R = random.Random(SEED * 1000 + st['sc']); out('try', st['sc']); t = new_scene(R); w = .6
                A().spaces[0].shading.type = R.choice(('SOLID', 'MATERIAL', 'RENDERED')); t += ' ' + reset_eevee(R)
            else: f = R.choice(ACT); out('try %d.%d' % (st['sc'], st['n'] + 1), f.__name__); st['n'] += 1; t = f(R)
        out('at %d.%d' % (st['sc'], st['n']), t)
        for a in W().screen.areas: a.tag_redraw()
    except Exception as e: out('EXC %d.%d' % (st['sc'], st['n']), repr(e)[:160].replace('\n', ' '))
    return w
bpy.context.preferences.view.show_splash = False
bpy.app.timers.register(tick, first_interval=8, persistent=True)
