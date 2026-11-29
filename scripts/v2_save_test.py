# F10: .blend uložit ve variantách (komprese, Save Copy, zabalený obrázek, relativní cesty) → otevřít → objekty/obrázky/data = desktop 5.3.0.
import bpy, os, sys, shutil
def out(*a): print(*a); sys.stdout.flush()
D = 'C:/Users/lukil/p2win/out/v2sv' if os.environ.get('DESK') == '1' else '/tmp/v2sv'
def scene():
    # read_homefile v timeru shodí kontext (LESSONS) → mazat ručně
    for c in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.curves): [c.remove(x) for x in list(c)]
    bpy.ops.mesh.primitive_monkey_add(); o = bpy.context.view_layer.objects.active; o.name = 'Opice'; o.modifiers.new('s', 'SUBSURF').levels = 1
    im = bpy.data.images.new('Tex', 32, 32); im.pixels = [0.2, 0.4, 0.6, 1.0] * 1024
    im.filepath_raw = D + '/tex.png'; im.file_format = 'PNG'; im.save()
    mat = bpy.data.materials.new('M'); mat.use_nodes = True; n = mat.node_tree.nodes.new('ShaderNodeTexImage'); n.image = im; o.data.materials.append(mat)
    bpy.ops.object.text_add(); bpy.context.view_layer.objects.active.data.body = 'žluťoučký kůň'
    return im
def report(tag):
    ob = sorted(o.name for o in bpy.data.objects); im = bpy.data.images.get('Tex')
    px = [round(x, 2) for x in im.pixels[:4]] if im and im.has_data else None
    t = [o.data.body for o in bpy.data.objects if o.type == 'FONT']
    out('OPS v2sv', tag, ob, 'packed=%s' % (im.packed_file is not None if im else None), 'px=%s' % px, 'rel=%s' % (im.filepath.startswith('//') if im else None), t)
def run():
    shutil.rmtree(D, ignore_errors=True); os.makedirs(D)
    V = [('plain', dict(compress=False)), ('compress', dict(compress=True)), ('copy', dict(copy=True)), ('pack', None), ('relative', dict(relative_remap=True))]
    for tag, kw in V:
        try:
            im = scene(); p = '%s/%s.blend' % (D, tag)
            if tag == 'pack': im.pack(); kw = {}
            if tag == 'relative': bpy.ops.wm.save_as_mainfile(filepath=p); bpy.ops.file.make_paths_relative()
            bpy.ops.wm.save_as_mainfile(filepath=p, **kw)
            if tag == 'pack': os.remove(D + '/tex.png')
            bpy.ops.wm.open_mainfile(filepath=p); report(tag)
        except Exception as e: out('OPS v2sv', tag, 'ERR', str(e).strip()[:90])
    out('OPS_DONE')
if os.environ.get('DESK') == '1': run()
else: bpy.app.timers.register(lambda: run(), first_interval=1.0)
