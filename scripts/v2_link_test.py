# F11: knihovna .blend → Append, Link, Library Override, Make Local, Reload; relativní cesta knihovny = desktop 5.3.0.
import bpy, os, sys, shutil
def out(*a): print(*a); sys.stdout.flush()
D = 'C:/Users/lukil/p2win/out/v2ln' if os.environ.get('DESK') == '1' else '/tmp/v2ln'
def clear():
    for c in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.collections): [c.remove(x) for x in list(c)]
    for l in list(bpy.data.libraries): bpy.data.libraries.remove(l)
def run():
    try:
        shutil.rmtree(D, ignore_errors=True); os.makedirs(D); clear()
        col = bpy.data.collections.new('Kol'); bpy.context.scene.collection.children.link(col)
        me = bpy.data.meshes.new('KM'); me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
        o = bpy.data.objects.new('Lib_Obj', me); col.objects.link(o)
        bpy.data.libraries.write(D + '/lib.blend', {o, col, me}, compress=True); clear()
        bpy.ops.wm.save_as_mainfile(filepath=D + '/main.blend')
        with bpy.data.libraries.load(D + '/lib.blend', link=False) as (a, b): b.objects = ['Lib_Obj']
        for x in b.objects: bpy.context.scene.collection.objects.link(x)
        out('OPS v2ln append', sorted(x.name for x in bpy.data.objects), [x.library for x in bpy.data.objects].count(None))
        clear()
        with bpy.data.libraries.load('//lib.blend', link=True, relative=True) as (a, b): b.collections = ['Kol']
        inst = bpy.data.objects.new('Inst', None); inst.instance_type = 'COLLECTION'; inst.instance_collection = b.collections[0]; bpy.context.scene.collection.objects.link(inst)
        lib = bpy.data.libraries[0]; out('OPS v2ln link', lib.filepath, len(lib.users_id), sorted(x.name for x in bpy.data.objects))
        ov = b.collections[0].override_hierarchy_create(bpy.context.scene, bpy.context.view_layer)
        out('OPS v2ln override', ov is not None, sorted((x.name, x.override_library is not None) for x in bpy.data.objects))
        lib.reload(); out('OPS v2ln reload', len(bpy.data.libraries), sorted(x.name for x in bpy.data.objects))
        bpy.data.libraries[0].make_local() if hasattr(bpy.data.libraries[0], 'make_local') else None
        for x in list(bpy.data.objects):
            if x.library or x.override_library: x.make_local()
        out('OPS v2ln local', sorted((x.name, x.library is None) for x in bpy.data.objects))
    except Exception as e: out('OPS v2ln ERR', str(e).strip()[:120])
    out('OPS_DONE')
if os.environ.get('DESK') == '1': run()
else: bpy.app.timers.register(lambda: run(), first_interval=1.0)
