#VCLIB
# 26. 12.: Render Region (Ctrl+B) in the viewport with every Pixel Size (the iPad has 2x by default): the upper part was not drawn (fuzzcmp s039).
def b(px, shade='RENDERED', cam=False):
    def f():
        s = clean(shade); add(M.primitive_monkey_add, mat('c', (.8, .3, .1)), size=3); bpy.context.scene.render.preview_pixel_size = px
        if cam: camera(); r = bpy.context.scene.render; r.use_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = .2, .7, .3, .9
        s.use_render_border = not cam; s.render_border_min_x, s.render_border_max_x, s.render_border_min_y, s.render_border_max_y = .2, .7, .3, .8
    return f
def off(): bpy.context.scene.render.preview_pixel_size = 'AUTO'; area().spaces[0].use_render_border = False; bpy.context.scene.render.use_border = False
run([('warm', clean)] + [('b%s' % p, b(p)) for p in ('1', '2', '4', '8')] + [('m2', b('2', 'MATERIAL')), ('cam1', b('1', cam=True)), ('cam2', b('2', cam=True)), ('off', off)])
