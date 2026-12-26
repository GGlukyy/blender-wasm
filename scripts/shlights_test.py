#VCLIB
# F12 with many lights (viewcmp_win.sh shlights, VC_LIM=1), web = desktop: every shadow is there although the web reads the number of shadow views back and stops early (eevee_shadow.cc).
import random
def show(name):
    def g(): a = area(); a.type = 'IMAGE_EDITOR'; a.spaces[0].image = bpy.data.images.load(os.path.join(TMP, name + '.png'))
    return g
def scene(kind, n, size=.1, energy=60, dense=False):
    def f():
        clean('SOLID'); add(M.primitive_plane_add, mat('f', (.6, .6, .6)), size=20); r = bpy.context.scene.render; sc = bpy.context.scene; rnd = random.Random(3)
        for i in range(9): add(M.primitive_cube_add, mat('c%d' % i, (.3 + .07 * i, .5, .9 - .08 * i)), size=1, location=(-3 + 3 * (i % 3), -3 + 3 * (i // 3), .5))
        if dense:
            for i in range(60): add(M.primitive_cylinder_add, None, radius=.06, depth=2, location=(rnd.uniform(-6, 6), rnd.uniform(-6, 6), 1))
        O.object.camera_add(location=(0, -12, 9), rotation=(.9, 0, 0)); sc.camera = bpy.context.object
        for i in range(n):
            O.object.light_add(type=kind, location=(-6 + 12 * (i % 5) / 4, -6 + 3 * (i // 5), 2.5)); d = bpy.context.object.data; d.energy = energy * (.02 if kind == 'SUN' else 1)
            if kind == 'AREA': d.size = 1.5
            elif kind == 'SUN': d.angle = size; bpy.context.object.rotation_euler = (.3 + .3 * i, .2 * i, 0)
            else: d.shadow_soft_size = size
        r.resolution_x = 700; r.resolution_y = 440; r.resolution_percentage = 100; sc.eevee.taa_render_samples = 32; r.image_settings.file_format = 'PNG'
    return f
def render(name): bpy.context.scene.render.filepath = os.path.join(TMP, name); O.render.render(write_still=True)
T = [('pt1', scene('POINT', 1)), ('pt5', scene('POINT', 5)), ('pt25', scene('POINT', 25)), ('pt25soft', scene('POINT', 25, 1)), ('pt25hard', scene('POINT', 25, 0)), ('spot25', scene('SPOT', 25)), ('area12', scene('AREA', 12)), ('sun4', scene('SUN', 4)), ('dense25', scene('POINT', 25, .1, 60, True))]
run([('warm', scene('POINT', 1))] + [(n, (p, (lambda n=n: render(n)), show(n))) for n, p in T], desk=3, web=3)
