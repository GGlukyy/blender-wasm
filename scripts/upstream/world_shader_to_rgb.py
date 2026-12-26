# blender --factory-startup --python world_shader_to_rgb.py
# EEVEE, Shader to RGB node in the World, Rendered viewport: Blender crashes (Windows, 5.3.1).
import bpy
t = bpy.context.scene.world.node_tree; n = t.nodes.new
emission, to_rgb, background = n('ShaderNodeEmission'), n('ShaderNodeShaderToRGB'), t.nodes['Background']
t.links.new(emission.outputs[0], to_rgb.inputs[0]); t.links.new(to_rgb.outputs[0], background.inputs[0])
def rendered():
    for area in bpy.context.window_manager.windows[0].screen.areas:
        if area.type == 'VIEW_3D': area.spaces[0].shading.type = 'RENDERED'
if bpy.app.background: bpy.ops.render.render(); print('RENDERED OK')
else: bpy.app.timers.register(rendered, first_interval=2.0); bpy.app.timers.register(lambda: print('STILL ALIVE', flush=True), first_interval=12.0)
