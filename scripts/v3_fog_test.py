#VCLIB
# 26. 12.: F12 with a volume in the World = desktop: the first sample of every render had no fog (few samples = visibly weaker fog). Mean brightness, VC_NUM=.004.
def shot(n, spp, world, cubev=False):
    def f():
        s = clean('SOLID', sun=0); sc = bpy.context.scene; O.object.light_add(type='POINT', location=(4, 1, 6)); bpy.context.object.data.energy = 1000; add(M.primitive_cube_add, mat('c', (.8, .3, .1))); camera(); t = sc.world.node_tree
        if cubev:
            add(M.primitive_cube_add, mat('v'), size=6); t2 = bpy.context.object.data.materials[0].node_tree; v = t2.nodes.new('ShaderNodeVolumeScatter'); v.inputs['Density'].default_value = .1; o = t2.nodes['Material Output']
            t2.links.new(v.outputs[0], o.inputs['Volume']); t2.links.remove(o.inputs[0].links[0])
        if world: v = t.nodes.new('ShaderNodeVolumeScatter'); v.inputs['Density'].default_value = .15; t.links.new(v.outputs[0], next(x for x in t.nodes if x.type == 'OUTPUT_WORLD').inputs['Volume'])
        r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = 160, 90, 100; sc.eevee.taa_render_samples = spp; r.image_settings.file_format = 'PNG'
        for k in (1, 2):
            r.filepath = os.path.join(TMP, 'fog%d.png' % k); O.render.render(write_still=True); i = bpy.data.images.load(r.filepath, check_existing=False); p = list(i.pixels); bpy.data.images.remove(i)
            out('num %s_%d n 1 moved 0 sum %.4f max %.4f' % (n, k, sum(p[0::4]) / (len(p) / 4), sum(p[2::4]) / (len(p) / 4)))
    return f
run([('warm', clean), ('nofog', shot('nofog', 4, False)), ('fog1', shot('fog1', 1, True)), ('fog4', shot('fog4', 4, True)), ('fog16', shot('fog16', 16, True)), ('both4', shot('both4', 4, True, True)), ('object4', shot('object4', 4, False, True))])
