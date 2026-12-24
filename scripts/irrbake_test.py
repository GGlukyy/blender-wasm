#VCLIB
# H71: light probe volume baked in the web build (viewcmp_win.sh irrbake, VC_LIM=1.5): red wall lights floor + cube, then the same with a light and a finer grid.
import time
def scene(light):
    def f():
        clean(sun=0, dist=13, q=(.82, .5, .1, .17)); bpy.context.scene.world.node_tree.nodes['Background'].inputs[1].default_value = .3
        add(M.primitive_plane_add, mat('w', (.8, .8, .8)), size=12); add(M.primitive_cube_add, mat('c', (.7, .7, .7)), size=2, location=(0, 0, 1)); m = mat('e', (0, 0, 0)); m.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1, .05, 0, 1); m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0 if light else 20
        if light: m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.9, .05, .02, 1); O.object.light_add(type='POINT', location=(-1.6, 0, 3)); bpy.context.object.data.energy = 600
        add(M.primitive_plane_add, m, size=6, location=(-2.5, 0, 2), rotation=(0, 1.5708, 0))
        O.object.lightprobe_add(type='VOLUME', location=(0, 0, 1.5)); v = bpy.context.object; v.name = 'V'; v.scale = (4, 4, 2); v.data.resolution_x = v.data.resolution_y = 8 if light else 4; v.data.bake_samples = 256 if light else 512
    return f
def bake(call='EXEC_DEFAULT'):
    v = bpy.data.objects['V']; O.object.select_all(action='DESELECT'); v.select_set(True); bpy.context.view_layer.objects.active = v; t = time.time(); r = O.object.lightprobe_cache_bake(call, subset='ALL'); out('bake', r, '%.1f s' % (time.time() - t))
    if call[0] == 'E': O.object.select_all(action='DESELECT')
run([('warm', scene(False)), ('nobake', scene(False)), ('bake_emit', bake), ('bake_light', (scene(True), bake)), ('bake_button', (scene(False), lambda: bake('INVOKE_DEFAULT')))], desk=5, web=12)
