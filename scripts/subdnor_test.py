#VCLIB
# Normals overlay of a cage with subdivision (viewcmp_win.sh subdnor, VC_LIM=.3), web = desktop.
def ed(kind, mods, sel=False):
    def f():
        s = clean('SOLID', overlays=True, sun=0, dist=5); s.overlay.show_floor = False; add(M.primitive_cube_add, size=2); o = bpy.context.object
        for t in mods:
            m = o.modifiers.new(t, t); m.show_on_cage = True
            if t == 'MIRROR': m.use_axis = (True, False, False); o.data.transform(Matrix.Translation((.6, 0, 0)))
        O.object.mode_set(mode='EDIT'); M.select_all(action='SELECT' if sel else 'DESELECT'); v = s.overlay
        for k in ('face', 'vertex', 'split'): setattr(v, 'show_%s_normals' % k, k in kind)
        v.normals_length = .3
    return f
S = [('warm', ed('face', []))] + [('%s_%s' % (k, n), ed(k, m)) for k in ('face', 'vertex', 'split') for n, m in (('sub', ['SUBSURF']), ('mir', ['MIRROR', 'SUBSURF']), ('plain', []))]
run(S, web=2)
