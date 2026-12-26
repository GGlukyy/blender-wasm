# Tail of the script fuzzcmp_win.sh puts together: vclib.py + gpufuzz_test.py + this.
DEF = {}
def defaults(o, only=None):
    for p in o.bl_rna.properties:
        if p.is_readonly or p.type not in {'BOOLEAN', 'ENUM', 'INT', 'FLOAT'} or (only and p.identifier not in only): continue
        k = (o.bl_rna.identifier, p.identifier)
        try:
            if k not in DEF: v = getattr(o, p.identifier); DEF[k] = list(v) if getattr(p, 'is_array', False) else v
            setattr(o, p.identifier, DEF[k])
        except Exception: pass
RENDER = ('film_transparent', 'use_simplify', 'preview_pixel_size', 'use_motion_blur', 'filter_size', 'use_freestyle', 'use_high_quality_normals', 'hair_type', 'hair_subdiv', 'use_multiview', 'views_format', 'use_border', 'resolution_x', 'pixel_aspect_x')
NOT = {'quad', 'local'}
def fresh():
    a = area(); s = a.spaces[0]
    if s.type == 'VIEW_3D':
        if s.region_3d.use_clip_planes: s.region_3d.use_clip_planes = False
        s.use_render_border = False
    s = clean('SOLID', overlays=True); e = S().eevee; defaults(s.overlay); defaults(S().render, RENDER); defaults(S().view_settings); defaults(e); defaults(e.ray_tracing_options)
    s.overlay.show_stats = False; s.overlay.show_text = False; s.shading.use_compositor = 'DISABLED'
def scene_of(k):
    R = random.Random(SEED * 1000 + k); T = []
    def do(f):
        def g():
            try:
                with ov(): t = f()
            except Exception as e: t = 'EXC ' + repr(e)[:120].replace('\n', ' ')
            out('at s%03d.%d %s' % (k, len(T), t)); T.append(t)
        return g
    def setup(): fresh(); t = new_scene(R); S().eevee.taa_samples = 16; A().spaces[0].shading.type = R.choice(('SOLID', 'MATERIAL', 'RENDERED', 'RENDERED', 'WIREFRAME')); return t + ' ' + A().spaces[0].shading.type
    def rest():
        t = []
        for _ in range(NST):
            f = R.choice([a for a in ACT if a is not frame])
            try: t.append(f(R))
            except Exception as e: t.append('EXC ' + repr(e)[:100].replace('\n', ' '))
        s = A().spaces[0]; s.shading.use_compositor = 'DISABLED'; s.overlay.show_stats = False; s.overlay.show_text = False; S().eevee.taa_samples = 16; r = S().render; r.use_multiview = False
        return ' | '.join(t)
    return (do(setup), do(rest))
# Random hair is not the same even on desktop Windows and Linux (sort of equal keys, order of evaluation of rng arguments): fixed strands instead.
def curves():
    O.mesh.primitive_monkey_add(); O.object.curves_random_add(); c = bpy.context.object.data; P = []
    for i in range(500):
        z = 1 - (2 * i + 1) / 500; a = i * 2.39996; r = math.sqrt(1 - z * z); n = Vector((r * math.cos(a), r * math.sin(a), z)); P += [x for k in range(8) for x in n * (1 + .1 * k) + Vector((0, 0, -.006 * k * k))]
    c.attributes['position'].data.foreach_set('vector', P); c.update_tag()
OBS['curves'] = OBS['hair'] = curves
_view = view
def view(R):   # layouts with several regions or another window setup are not compared
    st = R.getstate(); k = R.choice(('persp', 'ortho', 'camera', 'quad', 'rot', 'zoom', 'border', 'local', 'clip', 'lens', 'bgimg')); R.setstate(st)
    if k in NOT: R.random(); return 'view (skipped %s)' % k
    return _view(R)
ACT = [view if a is _view else a for a in ACT]
run([('warm', clean)] + [('s%03d' % k, scene_of(k)) for k in range(1, NSC + 1)])
