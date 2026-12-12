# Lov chyb (8. 12.): shader nodes (default+perturbed) → Emission on plane, EEVEE F12 8x8 pixel stats = desktop 5.3.0.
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
    try: wipe(); sc.frame_set(1); out('OPS v2tr', name, fn())
    except Exception as e: out('OPS v2tr', name, 'ERR', type(e).__name__, str(e)[:60])

import os
names = ['ShaderNodeSubsurfaceScattering']
VAR = os.environ.get('VAR', '')
sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = 8; sc.render.resolution_y = 8; sc.render.resolution_percentage = 100; sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'
sc.eevee.taa_render_samples = 1; sc.view_settings.view_transform = 'Standard'; sc.render.film_transparent = False
def run(name, pert):
    wipe()
    for m in list(bpy.data.materials): bpy.data.materials.remove(m)
    bpy.ops.mesh.primitive_plane_add(size=4, location=(0, 0, 0)); o = bpy.context.object
    # uv + simple camera facing plane
    bpy.ops.object.camera_add(location=(0, 0, 3), rotation=(0, 0, 0)); sc.camera = bpy.context.object; bpy.context.object.data.type = 'ORTHO'; bpy.context.object.data.ortho_scale = 2.0
    m = bpy.data.materials.new('m'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o.data.materials.append(m)
    if 'sun' in VAR:
        bpy.ops.object.light_add(type='SUN', location=(0, 0, -2), rotation=(math.pi - 0.3, 0, 0)); bpy.context.object.data.energy = 5.0
    elif 'spot' in VAR:
        bpy.ops.object.light_add(type='SPOT', location=(0, 0, -2), rotation=(math.pi, 0, 0)); bpy.context.object.data.energy = 300
    else:
        bpy.ops.object.light_add(type='POINT', location=(1, 1, 2) if 'back' not in VAR else (1, 1, -2)); bpy.context.object.data.energy = 300 if 'nolight' not in VAR else 0.0
    bpy.context.object.data.use_shadow = 'noshadow' not in VAR
    n = nt.nodes.new(name); out_ = nt.nodes.new('ShaderNodeOutputMaterial'); e = None
    if pert:
        for sk in n.inputs:
            if sk.is_linked or not sk.enabled: continue
            try:
                if sk.type == 'VALUE': sk.default_value = sk.default_value * 0.6 + 0.2
                elif sk.type == 'VECTOR' and sk.name not in ('Normal',): sk.default_value = (0.3, 0.6, 0.9)
                elif sk.type == 'RGBA': sk.default_value = (0.2, 0.5, 0.7, 1)
            except Exception: pass
    so = [x for x in n.outputs if x.type == 'SHADER']
    if not so: raise RuntimeError('no shader out')
    nt.links.new(so[0], out_.inputs['Volume' if 'Volume' in name else 'Surface'])
    if 'th0' in VAR or 'th1' in VAR:
        v = nt.nodes.new('ShaderNodeValue'); v.outputs[0].default_value = 0.0 if 'th0' in VAR else 1.0
        nt.links.new(v.outputs[0], out_.inputs['Thickness'])
    p = '/tmp/sh2_out.exr'
    if os.path.exists(p): os.remove(p)
    sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    r = bpy.data.images.load(p, check_existing=False); px = list(r.pixels); n_ = len(px) // 4; bpy.data.images.remove(r)
    return [round(sum(px[c::4]) / n_, 2) + 0.0 for c in range(3)] + [round(max(px), 2), round(min(px), 2)]
for VAR in ('back', 'backsun', 'backspot', ''):
    for nm in names:
        try: out('OPS v2tr', repr(VAR), nm, run(nm, False))
        except Exception as e: out('OPS v2tr', repr(VAR), nm, 'ERR', str(e)[:60])
out('OPS_DONE')
