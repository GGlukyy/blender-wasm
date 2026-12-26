# Every mode of every object type x shading x X-Ray x overlay options, no pictures: only the errors WebGPU reports. An error drops the whole frame,
# the user keeps looking at the old one (26. 12.: Edit Mode + X-Ray in Material Preview). Output "OPS at <combination>" before each step.
import bpy, sys, math, itertools
from mathutils import Quaternion
O = bpy.ops; D = bpy.data
def out(*a): print('OPS', *a, flush=True)
W = lambda: bpy.context.window_manager.windows[0]
def A(): return max((a for a in W().screen.areas), key=lambda a: a.width * a.height)
def ov(): a = A(); return bpy.context.temp_override(window=W(), screen=W().screen, area=a, region=next(r for r in a.regions if r.type == 'WINDOW'))
def clean():
    if bpy.context.object and bpy.context.object.mode != 'OBJECT': O.object.mode_set(mode='OBJECT')
    for o in list(D.objects): D.objects.remove(o)
def light(): O.object.light_add(type='SUN', rotation=(.7, .4, 0)); O.object.camera_add(location=(0, -9, 3), rotation=(1.3, 0, 0)); bpy.context.scene.camera = bpy.context.object
def mesh(): O.mesh.primitive_monkey_add(); o = bpy.context.object; o.vertex_groups.new(name='G').add(range(100), .7, 'REPLACE'); o.data.uv_layers or O.mesh.uv_texture_add(); D.materials.new('M'); o.data.materials.append(D.materials['M']); return o
def meshmod(): o = mesh(); o.modifiers.new('s', 'SUBSURF').show_on_cage = True; o.modifiers.new('k', 'MIRROR'); return o
def skin(): O.mesh.primitive_plane_add(); bpy.context.object.modifiers.new('S', 'SKIN'); return bpy.context.object
def arm():
    O.object.armature_add(); o = bpy.context.object; O.object.mode_set(mode='EDIT'); O.armature.extrude_move(TRANSFORM_OT_translate={'value': (0, 0, 1)}); O.object.mode_set(mode='OBJECT'); return o
def hair():
    o = mesh(); O.object.particle_system_add(); s = o.particle_systems[0].settings; s.type = 'HAIR'; s.count = 50; return o
def gp(): O.object.grease_pencil_add(type='STROKE'); return bpy.context.object
def curves(): mesh(); O.object.curves_empty_hair_add(); return bpy.context.object
def lat(): O.object.add(type='LATTICE'); bpy.context.object.data.points_u = 3; return bpy.context.object
ob = lambda f, **k: lambda: (f(**k), bpy.context.object)[1]
T = {'mesh': (mesh, ('OBJECT', 'EDIT', 'SCULPT', 'VERTEX_PAINT', 'WEIGHT_PAINT', 'TEXTURE_PAINT')), 'meshmod': (meshmod, ('OBJECT', 'EDIT')), 'skin': (skin, ('EDIT',)), 'arm': (arm, ('OBJECT', 'EDIT', 'POSE')), 'hair': (hair, ('OBJECT', 'PARTICLE_EDIT')),
     'curve': (ob(O.curve.primitive_bezier_circle_add), ('OBJECT', 'EDIT')), 'surf': (ob(O.surface.primitive_nurbs_surface_sphere_add), ('OBJECT', 'EDIT')), 'text': (ob(O.object.text_add), ('OBJECT', 'EDIT')), 'meta': (ob(O.object.metaball_add), ('OBJECT', 'EDIT')),
     'lattice': (lat, ('OBJECT', 'EDIT')), 'gp': (gp, ('OBJECT', 'EDIT', 'PAINT_GREASE_PENCIL', 'SCULPT_GREASE_PENCIL', 'WEIGHT_GREASE_PENCIL', 'VERTEX_GREASE_PENCIL')), 'curves': (curves, ('OBJECT', 'EDIT', 'SCULPT_CURVES')),
     'empty': (ob(O.object.empty_add), ('OBJECT',)), 'light': (ob(O.object.light_add, type='SPOT'), ('OBJECT',)), 'probe': (ob(O.object.lightprobe_add, type='VOLUME'), ('OBJECT',)), 'probes': (ob(O.object.lightprobe_add, type='SPHERE'), ('OBJECT',)), 'speaker': (ob(O.object.speaker_add), ('OBJECT',))}
OV0 = {}
def reset():
    s = A().spaces[0]
    for o, n in ((s.overlay, 'o'), (s.shading, 's')):
        for p in o.bl_rna.properties:
            if p.is_readonly or p.type not in {'BOOLEAN', 'ENUM', 'FLOAT', 'INT'} or getattr(p, 'is_array', False): continue
            k = n + p.identifier
            if k not in OV0: OV0[k] = getattr(o, p.identifier)
            try: setattr(o, p.identifier, OV0[k])
            except Exception: pass
def allov(on):   # everything the overlay popover can show at once
    s = A().spaces[0]; o = s.overlay
    for p in o.bl_rna.properties:
        if p.type == 'BOOLEAN' and not p.is_readonly and p.identifier.startswith(('show_', 'use_')) and p.identifier not in {'show_overlays', 'use_gpencil_fade_layers'}:
            try: setattr(o, p.identifier, on)
            except Exception: pass
SH = [(t, x) for t in ('SOLID', 'MATERIAL', 'RENDERED', 'WIREFRAME') for x in (0, 1, 2)]   # X-Ray off, on, on with full opacity
def look(sh, x, o):
    reset(); s = A().spaces[0]; h = s.shading; h.type = sh
    if sh == 'WIREFRAME': h.show_xray_wireframe = x > 0; h.xray_alpha_wireframe = 1 if x == 2 else 0 if x == 1 else .5
    else: h.show_xray = x > 0; h.xray_alpha = 1 if x == 2 else .5
    if o: allov(True)
    s.region_3d.view_perspective = 'CAMERA' if o == 2 else 'PERSP'
Q = []
for n, (mk, modes) in T.items():
    Q.append((n, lambda mk=mk: (clean(), light(), setattr(bpy.context.view_layer.objects, 'active', mk()), setattr(A().spaces[0].region_3d, 'view_distance', 7)), .3))
    for m in modes:
        def mode(m=m, n=n):
            if bpy.context.object.mode != m: O.object.mode_set(mode=m)
            if m == 'EDIT' and n.startswith('mesh'): O.mesh.select_mode(type='FACE'); O.mesh.select_random(ratio=.3)
        Q.append(('%s %s' % (n, m), mode, .3))
        for (sh, x), o in itertools.product(SH, (0, 1)): Q.append(('%s %s %s xray=%d overlays=%d' % (n, m, sh, x, o), lambda sh=sh, x=x, o=o: look(sh, x, o), .12))
        Q.append(('%s %s camera' % (n, m), lambda: look('SOLID', 1, 2), .15)); Q.append(('%s %s camera MATERIAL' % (n, m), lambda: look('MATERIAL', 1, 2), .15))
def tick():
    if not Q: out('OPS_DONE'); return None
    n, f, w = Q.pop(0); out('at', n)
    try:
        with ov(): f()
        A().tag_redraw()
    except Exception as e: out('ERR', n, repr(e)[:200].replace('\n', ' '))
    return w
bpy.app.timers.register(tick, first_interval=8, persistent=True)
