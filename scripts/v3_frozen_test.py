#VCLIB
# 26. 12.: settings that made WebGPU reject the frame (validation error = old picture stays) = desktop now. Also fails on any GPU error (ops_test.mjs).
def cube(shade='RENDERED', **kw):
    s = clean(shade, **kw); add(M.primitive_cube_add, mat('c', (.8, .3, .1))); return s
def pool(size):
    # Light Probes pool: the atlas was higher than the 2048 limit of 3D textures.
    def f():
        bpy.context.scene.eevee.gi_irradiance_pool_size = size; cube(); O.object.lightprobe_add(type='VOLUME'); bpy.context.object.scale = (3, 3, 3)
        O.object.select_all(action='DESELECT')
    return f
# Shader to RGB in the World: crashes desktop 5.3.1 (docs/UPSTREAM.md), covered by world_sweep on the web.
def xray(shade, solid_alpha=None):
    # Edit Mode with the X-Ray flag on: the selection never showed.
    def a():
        s = cube(shade, overlays=True); s.shading.show_xray = True; s.overlay.show_floor = s.overlay.show_axis_x = s.overlay.show_axis_y = s.overlay.show_cursor = s.overlay.show_text = False
        if solid_alpha is not None: s.shading.xray_alpha = solid_alpha
        O.object.mode_set(mode='EDIT'); M.select_mode(type='FACE'); M.select_all(action='DESELECT')
    def b(): M.select_all(action='SELECT')
    return (a, b)
run([('warm', cube), ('pool16', pool('16')), ('pool128', pool('128')), ('pool512', pool('512')),
     ('xray_material', xray('MATERIAL')), ('xray_rendered', xray('RENDERED')), ('xray_solid1', xray('SOLID', 1.0)), ('xray_solid5', xray('SOLID', .5))])
