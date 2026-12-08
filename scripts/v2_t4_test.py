# H75 experiment: Translucent BSDF lit by lights; plane default thickness vs explicit Thickness value vs cube. EEVEE F12 8x8 = desktop 5.3.0.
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
    try: wipe(); sc.frame_set(1); out('OPS v2t4', name, fn())
    except Exception as e: out('OPS v2t4', name, 'ERR', type(e).__name__, str(e)[:60])

import os
names = ['ShaderNodeBsdfTranslucent']
VAR = os.environ.get('VAR', '')
sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = 8; sc.render.resolution_y = 8; sc.render.resolution_percentage = 100; sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'
sc.eevee.taa_render_samples = 1; sc.view_settings.view_transform = 'Standard'; sc.render.film_transparent = False
def run(name, pert):
    wipe()
    for m in list(bpy.data.materials): bpy.data.materials.remove(m)
    if 'cube' in VAR:
        bpy.ops.mesh.primitive_cube_add(size=4, location=(0, 0, -2)); o = bpy.context.object
    else:
        bpy.ops.mesh.primitive_plane_add(size=4, location=(0, 0, 0)); o = bpy.context.object
    # uv + simple camera facing plane
    bpy.ops.object.camera_add(location=(0, 0, 3), rotation=((0.3, 0, 0) if 'tilt' in VAR else (0, 0, 0))); sc.camera = bpy.context.object; bpy.context.object.data.type = 'PERSP' if 'persp' in VAR else 'ORTHO'; bpy.context.object.data.ortho_scale = 2.0
    m = bpy.data.materials.new('m'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o.data.materials.append(m)
    LT = 'SUN' if 'sun' in VAR else ('AREA' if 'area' in VAR else 'POINT'); bpy.ops.object.light_add(type=LT, location=(1, 1, -2) if 'back' in VAR else (1, 1, 2)); L = bpy.context.object.data; L.energy = 3.0 if LT == 'SUN' else 300; L.use_shadow = 'sh' in VAR
    if LT == 'POINT': L.shadow_soft_size = 0.5 if 'big' in VAR else 0.0
    if LT == 'AREA': L.size = 1.0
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
    if 'thk' in VAR:
        v = nt.nodes.new('ShaderNodeValue'); v.outputs[0].default_value = float(VAR.split('thk')[1].split('_')[0] or 0.5); nt.links.new(v.outputs[0], out_.inputs['Thickness'])
    sc.eevee.taa_render_samples = 8 if 's8' in VAR else 1
    sc.render.resolution_x = sc.render.resolution_y = 64 if 'r64' in VAR else 8
    p = '/tmp/sh2_out.exr'
    if os.path.exists(p): os.remove(p)
    sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    r = bpy.data.images.load(p, check_existing=False); px = list(r.pixels); n_ = len(px) // 4; bpy.data.images.remove(r)
    return [round(sum(px[c::4]) / n_, 2) + 0.0 for c in range(3)] + [round(max(px), 2), round(min(px), 2)]
for VAR in ('point0', 'point0_thk0.5', 'point0_cube', 'point0_sh', 'sun_cube_sh', 'area', 'point0_persp', 'point0_tilt', 'point0_back_sh'):
    for nm in names:
        try: out('OPS v2t4', repr(VAR), nm, run(nm, False))
        except Exception as e: out('OPS v2t4', repr(VAR), nm, 'ERR', str(e)[:80])
out('OPS_DONE')
