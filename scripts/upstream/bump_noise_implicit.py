# UPSTREAM #5: Bump + Noise Texture with NO linked Vector (implicit generated coords) — flat normal?
# Run: blender -b --factory-startup --python bump_noise_implicit.py   (desktop) — prints BUMP <variant> std of red = normal.x (flat normal -> std ~0)
import bpy, math, os, tempfile
sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.mesh.primitive_plane_add(size=2); ob = bpy.context.object
bpy.ops.object.camera_add(location=(0, 0, 3)); sc.camera = bpy.context.object
bpy.ops.object.light_add(type='SUN', rotation=(1.2, 0, 0)); bpy.context.object.data.energy = 3
sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = sc.render.resolution_y = 256
ob.scale = (2, 2, 1)  # plane fills the frame (no black border in the stats)
sc.world = sc.world or bpy.data.worlds.new('W'); sc.world.color = (0, 0, 0)
def build(variant):
    # Emission colour = Bump Normal output (visualises the normal directly, no lighting involved)
    m = bpy.data.materials.new(variant); nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(em.outputs[0], out.inputs['Surface'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = 1.0
    nt.links.new(bp.outputs['Normal'], em.inputs['Color'])
    if variant != 'none':
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 20
        nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
        if variant == 'explicit':
            tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Generated'], nz.inputs['Vector'])
    ob.data.materials.clear(); ob.data.materials.append(m)
for v in ('none', 'implicit', 'explicit'):
    build(v)
    p = os.path.join(tempfile.gettempdir(), 'bump_%s.png' % v); sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(p, check_existing=False); im.reload(); px = list(im.pixels); n = len(px) // 4
    L = [px[4 * i] for i in range(n)]  # red = normal.x
    mu = sum(L) / n; sd = math.sqrt(sum((x - mu) ** 2 for x in L) / n)
    print('BUMP %s red(normal.x) mean=%.4f std=%.4f' % (v, mu, sd))
