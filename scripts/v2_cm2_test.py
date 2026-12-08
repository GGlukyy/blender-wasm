# Lov chyb (8. 12.): compositor nodes (image input 16x16 gradient → node default/perturbed → Composite) result pixel stats = desktop 5.3.0.
import bpy, sys, math
def out(*a): print(*a); sys.stdout.flush()
def r3(v): return tuple(round(x, 3) + 0.0 for x in v)
def wipe():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for d in list(bpy.data.meshes): bpy.data.meshes.remove(d)
sc = bpy.context.scene
def stat(o, uv=False, nor=False):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh()
    vs = [v.co for v in me.vertices]; n = len(vs)
    r = [n, len(me.polygons)]
    if n:
        r += [r3(tuple(sum(v[i] for v in vs) / n for i in range(3))), r3(tuple(max(v[i] for v in vs) for i in range(3)))]
    if uv and me.uv_layers.active:
        u = [l.uv for l in me.uv_layers.active.data]; r.append(r3((sum(x[0] for x in u) / len(u), sum(x[1] for x in u) / len(u))))
    if nor:
        cn = me.corner_normals; r.append(r3(tuple(sum(c.vector[i] for c in cn) / len(cn) for i in range(3))))
    e.to_mesh_clear(); return r
def grid(n=10, **k):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=n, y_subdivisions=n, size=2, **k); return bpy.context.object
def case(name, fn):
    try: wipe(); sc.frame_set(1); out('OPS v2cm2', name, fn())
    except Exception as e: out('OPS v2cm2', name, 'ERR', type(e).__name__, str(e)[:60])

import os
SKIP = ('Group', 'CustomGroup', 'Viewer', 'Output', 'Cryptomatte', 'MovieClip', 'Mask', 'Track', 'Stabilize', 'PlaneTrack', 'Denoise', 'RenderLayers', 'Switch', 'Composite', 'SceneTime', 'Sun', 'Despeckle', 'RLayers', 'MovieDistortion', 'Relative')
KEEP = ('Defocus', 'BokehBlur', 'Glare', 'Convolve', 'Kuwahara', 'Keying', 'Levels', 'Inpaint')
names = sorted(n for n in dir(bpy.types) if n.startswith('CompositorNode') and n != 'CompositorNode' and not any(k in n for k in SKIP) and any(k in n for k in KEEP))
if os.environ.get('DESKCPU'): sc.render.compositor_device = 'CPU'  # baseline: desktop GPU compositor has the morphological_distance x<end.y typo (docs/UPSTREAM.md)
sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x = 16; sc.render.resolution_y = 16; sc.render.resolution_percentage = 100; sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'
img = bpy.data.images.new('g', 16, 16, float_buffer=True); img.pixels = [v for y in range(16) for x in range(16) for v in (x / 15, y / 15, ((x + y) % 5) / 4, 1.0)]; img.pack() if False else None
def run(name, pert):
    sc.use_nodes = True; nt = sc.node_tree if hasattr(sc, 'node_tree') and sc.node_tree else None
    if nt is None: nt = bpy.data.node_groups.new('c', 'CompositorNodeTree'); sc.compositing_node_group = nt
    nt.nodes.clear(); im = nt.nodes.new('CompositorNodeImage'); im.image = img
    n = nt.nodes.new(name)
    if pert:
        for sk in n.inputs:
            if sk.is_linked or not sk.enabled: continue
            try:
                if sk.type == 'VALUE': sk.default_value = sk.default_value * 0.6 + 0.2
                elif sk.type == 'INT': sk.default_value = sk.default_value + 1
            except Exception: pass
    ins = [s for s in n.inputs if s.enabled and s.type == 'RGBA']
    src = [s for s in im.outputs if s.type == 'RGBA'][0]
    if ins: nt.links.new(src, ins[0])
    elif n.inputs and n.inputs[0].type != 'SHADER':
        v = [s for s in n.inputs if s.enabled and s.type == 'VECTOR']
        if v: nt.links.new(src, v[0])
    o = [s for s in n.outputs if s.enabled and s.type == 'RGBA'] or [s for s in n.outputs if s.enabled]
    if hasattr(nt, 'interface') and not [i for i in nt.interface.items_tree if i.in_out == 'OUTPUT']: nt.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    go = nt.nodes.new('NodeGroupOutput') if hasattr(nt, 'interface') else nt.nodes.new('CompositorNodeComposite')
    if o and go.inputs: nt.links.new(o[0], go.inputs[0])
    p = '/tmp/cmp_out.exr'
    if os.path.exists(p): os.remove(p)
    sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    r = bpy.data.images.load(p, check_existing=False); px = list(r.pixels); n_ = len(px) // 4; bpy.data.images.remove(r)
    return [round(sum(px[c::4]) / n_, 3) + 0.0 for c in range(4)] + [round(max(px), 3), round(min(px), 3)]
for nm in names:
    for pert in (False, True):
        try: out('OPS v2cm2', nm, pert, run(nm, pert))
        except Exception as e: out('OPS v2cm2', nm, pert, 'ERR', type(e).__name__, str(e)[:60])
out('OPS_DONE')
