# G18 (docs/WEBGPU_BACKEND_AUDIT.md), measured against desktop (viewcmp_win.sh g18): #2 one-channel images as colour / roughness / bump, in EEVEE and
# in Solid > Texture, #10 a material with 20 image textures, #4 Alt+B clipping region (Solid, Wireframe, Edit Mode), #6 .dds, #1 vertices + face dots in Edit Mode, #12 hidden parts of a big mesh.
import bpy, sys, os, struct
from mathutils import Vector, Quaternion
DESK = sys.platform != 'emscripten'; D = os.environ.get('RT_DIR', '')
if DESK: bpy.context.preferences.view.show_splash = False
TMP = os.path.join(D or '.', 'tmp') if DESK else '/tmp/g18'; os.makedirs(TMP, exist_ok=True)
def out(*a): print('OPS', *a, flush=True)
def ctx():
    w = bpy.context.window_manager.windows[0]; a = next(a for a in w.screen.areas if a.type == 'VIEW_3D'); return dict(window=w, area=a, region=next(r for r in a.regions if r.type == 'WINDOW'))
def clean(dist=6, q=(.78, .48, .21, .33), shade='RENDERED', overlays=False):
    if bpy.context.object and bpy.context.object.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    s = ctx()['area'].spaces[0]; s.overlay.show_overlays = overlays; s.overlay.show_floor = s.overlay.show_axis_x = s.overlay.show_axis_y = False; s.show_gizmo = False; s.shading.type = shade; s.shading.color_type = 'MATERIAL'; r = s.region_3d; r.use_clip_planes = False; r.view_perspective = 'PERSP'; r.view_rotation = Quaternion(q).normalized(); r.view_location = (0, 0, 0); r.view_distance = dist
    bpy.ops.object.light_add(type='SUN', rotation=(.6, .4, 0)); bpy.context.object.data.energy = 3
def grey(name, float_=False):
    p = os.path.join(TMP, name + '.png'); n = 128; i = bpy.data.images.new(name + '_src', n, n); px = []
    for y in range(n):
        for x in range(n): v = ((x // 16 + y // 16) % 2) * .7 + .3 * x / n; px += [v, v, v, 1]
    i.pixels = px; s = bpy.context.scene.render.image_settings; s.file_format = 'PNG'; s.color_mode = 'BW'; s.color_depth = '16' if float_ else '8'; bpy.context.scene.view_settings.view_transform = 'Raw' if 'Raw' in [e.identifier for e in type(bpy.context.scene.view_settings).bl_rna.properties['view_transform'].enum_items] else 'Standard'
    i.save_render(p); bpy.context.scene.view_settings.view_transform = 'AgX'; bpy.data.images.remove(i); return bpy.data.images.load(p)
def obj(mat, x=0):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(x, 0, 0)); bpy.ops.object.shade_smooth(); bpy.context.object.data.materials.append(mat); return bpy.context.object
def mat(name): m = bpy.data.materials.new(name); return m, m.node_tree, m.node_tree.nodes['Principled BSDF']
def tex(t, im, noncolor): n = t.nodes.new('ShaderNodeTexImage'); n.image = im; im.colorspace_settings.name = 'Non-Color' if noncolor else 'sRGB'; return n
def grey_eevee():
    clean(9); a = grey('g'); b = a.copy(); c = a.copy()
    m, t, p = mat('col'); t.links.new(tex(t, a, False).outputs[0], p.inputs['Base Color']); obj(m, -2.3)
    m, t, p = mat('rough'); t.links.new(tex(t, b, True).outputs[0], p.inputs['Roughness']); p.inputs['Metallic'].default_value = 1; obj(m, 0)
    m, t, p = mat('bump'); u = t.nodes.new('ShaderNodeBump'); u.inputs['Distance'].default_value = .2; t.links.new(tex(t, c, True).outputs[0], u.inputs['Height']); t.links.new(u.outputs[0], p.inputs['Normal']); obj(m, 2.3)
def grey_noncolor(): clean(); m, t, p = mat('nc'); t.links.new(tex(t, grey('n'), True).outputs[0], p.inputs['Base Color']); obj(m)
def grey16(): clean(); m, t, p = mat('g16'); t.links.new(tex(t, grey('d', True), True).outputs[0], p.inputs['Base Color']); obj(m)
def grey_solid(): grey_noncolor(); s = ctx()['area'].spaces[0]; s.shading.type = 'SOLID'; s.shading.color_type = 'TEXTURE'; n = bpy.data.materials['nc' if 'nc' in bpy.data.materials else bpy.data.materials[-1].name].node_tree; [setattr(x, 'select', x.type == 'TEX_IMAGE') for x in n.nodes]; n.nodes.active = next(x for x in n.nodes if x.type == 'TEX_IMAGE')
def many():
    clean(); m, t, p = mat('many'); last = None
    for i in range(20):
        im = bpy.data.images.new('t%d' % i, 32, 32); im.generated_color = ((i % 3) / 2, (i % 5) / 4, (i % 7) / 6, 1); n = tex(t, im, False); n.extension = ('REPEAT', 'EXTEND', 'MIRROR')[i % 3]; n.interpolation = ('Linear', 'Closest')[i % 2]
        if last is None: last = n.outputs[0]
        else: x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs[0].default_value = .5; t.links.new(last, x.inputs[6]); t.links.new(n.outputs[0], x.inputs[7]); last = x.outputs[2]
    t.links.new(last, p.inputs['Base Color']); obj(m)
def clip(shade):
    def f():
        clean(shade=shade); bpy.ops.mesh.primitive_monkey_add(size=3); k = ctx(); W, H = k['region'].width, k['region'].height
        with bpy.context.temp_override(**k): bpy.ops.view3d.clip_border(xmin=W // 2 - 60, xmax=W // 2 + 200, ymin=H // 2 - 150, ymax=H // 2 + 60)
    return f
def clip_edit():
    clip('SOLID')(); s = ctx()['area'].spaces[0]; s.overlay.show_overlays = True; bpy.ops.object.mode_set(mode='EDIT')
def edit(mode):
    def f():
        clean(shade='SOLID', overlays=True); bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1.6); ctx()['area'].spaces[0].overlay.show_face_center = True; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type=mode); bpy.ops.mesh.select_all(action='DESELECT')
    return f
def big_hidden():
    import bmesh
    clean(shade='SOLID', overlays=True); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=8, radius=2); o = bpy.context.object; bpy.ops.object.mode_set(mode='EDIT'); b = bmesh.from_edit_mesh(o.data)
    for f in b.faces: f.select_set(f.calc_center_median().z > .8)
    bmesh.update_edit_mesh(o.data); bpy.ops.mesh.hide()
def sculpt_hidden(): big_hidden(); bpy.ops.object.mode_set(mode='SCULPT')
S = [('warm', grey_eevee), ('grey_eevee', grey_eevee), ('grey_noncolor', grey_noncolor), ('grey16', grey16), ('grey_solid', grey_solid), ('many20', many), ('clip_solid', clip('SOLID')), ('clip_wire', clip('WIREFRAME')), ('clip_edit', clip_edit), ('edit_vert', edit('VERT')), ('edit_face', edit('FACE')), ('hidden_edit', big_hidden), ('hidden_sculpt', sculpt_hidden)]
Q = [('warm', 2.0)] + [x for n, f in S for x in ((f, 3.0 if DESK else 25.0 if n in ('warm', 'many20') else 10.0), (n, .8))]
def tick():
    x, w = Q.pop(0)
    try:
        if callable(x):
            with bpy.context.temp_override(**ctx()): x()
            ctx()['area'].tag_redraw()
        elif DESK:
            with bpy.context.temp_override(**ctx()): bpy.ops.screen.screenshot(filepath=os.path.join(D, x + '.png'))
            out('shot', x)
        else: out('shot', x)
    except Exception as e: out('ERR', x if isinstance(x, str) else getattr(x, '__name__', ''), repr(e)[:300])
    if Q: return w
    out('OPS_DONE'); print('OPS_DONE', flush=True)
    if DESK: bpy.ops.wm.quit_blender()
bpy.app.timers.register(tick, first_interval=7.0)
