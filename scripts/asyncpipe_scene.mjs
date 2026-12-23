// 24 spheres with 24 different materials (asyncpipe_test, asyncrisk_test).
export const SCENE = `import random
random.seed(3); bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
for i in range(24):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.45, location=(i % 6 - 2.5, 0, i // 6 - 1.5)); m = bpy.data.materials.new('T%d' % i); t = m.node_tree; b = t.nodes['Principled BSDF']; last = None
    for k in range(i % 5 + 1):
        n = t.nodes.new(['ShaderNodeTexNoise', 'ShaderNodeTexVoronoi', 'ShaderNodeTexWave', 'ShaderNodeTexMagic', 'ShaderNodeTexBrick'][(i + k) % 5]); n.inputs['Scale'].default_value = 3 + k
        if last: t.links.new(last.outputs[0], n.inputs[0])
        last = n
    r_ = t.nodes.new('ShaderNodeValToRGB'); r_.color_ramp.elements[0].color = (random.random(), random.random(), random.random(), 1); t.links.new(last.outputs['Factor'] if 'Factor' in last.outputs else last.outputs[0], r_.inputs[0]); t.links.new(r_.outputs[0], b.inputs['Base Color']); b.inputs['Metallic'].default_value = i % 2; b.inputs['Roughness'].default_value = .2 + .03 * i
    if i % 6 == 5: b.inputs['Subsurface Weight'].default_value = .5
    if i % 6 == 4: b.inputs['Alpha'].default_value = .6; m.surface_render_method = 'BLENDED'
    bpy.context.object.data.materials.append(m)
bpy.ops.object.light_add(type='SUN', rotation=(.8, .3, 0)); bpy.context.object.data.energy = 3
c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); bpy.context.collection.objects.link(o); o.location = (0, -9, 0); o.rotation_euler = (1.5708, 0, 0); bpy.context.scene.camera = o; r = 1`;
