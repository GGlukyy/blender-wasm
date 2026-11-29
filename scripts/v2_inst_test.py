# Lov chyb (29. 11.): F12 EEVEE instancing vs desktop 5.3.0 — GN Instance on Points (stovky instancí), collection instance, particle instancing, vertex instancing. Průměr RGB(A) ve 3 oknech; DESK=1 = desktop.
# Porovnání s tolerancí dělá v2_eevee2_win.sh (GPU/šum se liší v setinách).
import bpy, os, sys, shutil
def out(*a): print(*a); sys.stdout.flush()
DESK = os.environ.get('DESK') == '1'
D = 'C:/Users/lukil/p2win/out/v2in' if DESK else '/tmp/v2in'
sc = bpy.context.scene
shutil.rmtree(D, ignore_errors=True); os.makedirs(D)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = 160; sc.render.resolution_y = 90; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.eevee.taa_render_samples = 16
sc.world = sc.world or bpy.data.worlds.new('W'); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.05, 0.08, 0.12, 1); bg.inputs[1].default_value = 1.0
bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 0, -1)); floor = bpy.context.object
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=(0, 0, 0)); ob = bpy.context.object; bpy.ops.object.shade_smooth()
bpy.ops.object.light_add(type='SUN', location=(2, -2, 4), rotation=(0.6, 0.3, 0.4)); sun = bpy.context.object; sun.data.energy = 3
bpy.ops.object.camera_add(location=(0, -6, 1.5), rotation=(1.35, 0, 0)); cam = bpy.context.object; sc.camera = cam
mat = bpy.data.materials.new('M'); mat.use_nodes = True; ob.data.materials.append(mat)
P = mat.node_tree.nodes['Principled BSDF']; P.inputs['Base Color'].default_value = (0.8, 0.3, 0.2, 1)
ob.scale = (0.3, 0.3, 0.3)
def reset():
    ob.parent = None
    for c in list(bpy.data.collections):
        if c.name.startswith('INST'): bpy.data.collections.remove(c)
    for o in [o for o in bpy.data.objects if o.name.startswith('INST')]: bpy.data.objects.remove(o, do_unlink=True)
    for ng in list(bpy.data.node_groups): bpy.data.node_groups.remove(ng)
    ob.hide_render = False; sc.eevee.use_shadows = True
def gn_points(n):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=n, y_subdivisions=n, size=4, location=(0, 0, -0.5)); g = bpy.context.object; g.name = 'INST_grid'
    m = g.modifiers.new('GN', 'NODES'); ng = bpy.data.node_groups.new('G', 'GeometryNodeTree'); m.node_group = ng
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    i = ng.nodes.new('NodeGroupInput'); o = ng.nodes.new('NodeGroupOutput'); ip = ng.nodes.new('GeometryNodeInstanceOnPoints'); oi = ng.nodes.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = ob
    sc_ = ng.nodes.new('GeometryNodeMeshToPoints')
    ng.links.new(i.outputs[0], sc_.inputs[0]); ng.links.new(sc_.outputs[0], ip.inputs['Points']); ng.links.new(oi.outputs['Geometry'], ip.inputs['Instance'])
    ip.inputs['Scale'].default_value = (0.4, 0.4, 0.4); ng.links.new(ip.outputs[0], o.inputs[0]); return g
def v_gn100(): gn_points(10); ob.hide_render = True
def v_gn900(): gn_points(30); ob.hide_render = True
def v_coll():
    c = bpy.data.collections.new('INSTC'); c.objects.link(ob) if ob.name not in c.objects else None
    for k in range(3):
        bpy.ops.object.collection_instance_add(collection='INSTC', location=(-1.5 + 1.5 * k, 0, 0)); bpy.context.object.name = 'INST_c%d' % k
    ob.hide_render = True
def v_vert():
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.5); v = bpy.context.object; v.name = 'INST_v'; v.instance_type = 'VERTS'
    ob.parent = v; bpy.context.view_layer.update()
def v_particles():
    bpy.ops.mesh.primitive_plane_add(size=3, location=(0, 0, -0.5)); p = bpy.context.object; p.name = 'INST_p'
    bpy.ops.object.particle_system_add(); s = p.particle_systems[0].settings; s.type = 'HAIR'; s.count = 60; s.render_type = 'OBJECT'; s.instance_object = ob
    s.particle_size = 0.5; p.particle_systems[0].seed = 2; ob.hide_render = True
V = [('base', lambda: None), ('gn100', v_gn100), ('gn900', v_gn900), ('coll', v_coll), ('vert', v_vert), ('particles', v_particles)]
WIN = {'obj': (65, 30, 95, 60), 'floor': (10, 5, 50, 20), 'sky': (10, 75, 150, 88)}
def stat(p):
    im = bpy.data.images.load(p); px = im.pixels[:]; w, h = im.size; r = {}
    for k, (x0, y0, x1, y1) in WIN.items():
        acc = [0.0] * 4; n = 0
        for y in range(y0, y1):
            for x in range(x0, x1):
                i = (y * w + x) * 4; n += 1
                for c in range(4): acc[c] += px[i + c]
        r[k] = tuple(round(a / n, 3) for a in acc)
    bpy.data.images.remove(im); return r
res = {}
def report():
    for tag, _ in V: out('OPS v2in', tag, res.get(tag))
    out('OPS_DONE')
if DESK:
    for tag, fn in V:
        reset(); fn(); sc.render.filepath = '%s/%s' % (D, tag); bpy.ops.render.render(write_still=True); res[tag] = stat(sc.render.filepath + '.png')
    report()
else:
    st = {'i': 0, 'go': True, 'w': 0}
    def tick():
        i = st['i']
        if i >= len(V): report(); return None
        tag, fn = V[i]; p = '%s/%s.png' % (D, tag)
        if st['go']:
            reset(); fn(); sc.render.filepath = '%s/%s' % (D, tag); bpy.ops.render.render(write_still=True); st['go'] = False; st['w'] = 0; return 1.0
        if not os.path.exists(p) and st['w'] < 60: st['w'] += 1; return 1.0
        res[tag] = stat(p) if os.path.exists(p) else 'NO_FILE'; st['i'] += 1; st['go'] = True; return 0.5
    bpy.app.timers.register(tick, first_interval=1.0)
