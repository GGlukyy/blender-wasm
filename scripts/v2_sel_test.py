# Lov chyb (4. 12.): výběrové operátory v edit módu vs desktop 5.3.0: select_similar, edges_select_sharp, select_linked, select_loose,
# select_non_manifold, select_more/less, select_random (seed), select_face_by_sides, select_nth (checker). Podpis = počet vybraných vrcholů.
import bpy, sys
def out(*a): print(*a); sys.stdout.flush()
C = bpy.context
def setup():
    if C.object and C.object.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.mesh.primitive_monkey_add(); o = C.object
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type='VERT'); bpy.ops.mesh.select_all(action='DESELECT')
    bpy.ops.object.mode_set(mode='OBJECT'); o.data.vertices[10].select = True; bpy.ops.object.mode_set(mode='EDIT'); return o
def count(o):
    bpy.ops.object.mode_set(mode='OBJECT'); n = sum(v.select for v in o.data.vertices); bpy.ops.object.mode_set(mode='EDIT'); return n
T = [('linked', lambda: bpy.ops.mesh.select_linked()), ('more2', lambda: (bpy.ops.mesh.select_more(), bpy.ops.mesh.select_more())),
     ('more_less', lambda: (bpy.ops.mesh.select_more(), bpy.ops.mesh.select_more(), bpy.ops.mesh.select_less())),
     ('sharp', lambda: (bpy.ops.mesh.select_all(action='DESELECT'), bpy.ops.mesh.edges_select_sharp(sharpness=0.6))),
     ('non_manifold', lambda: (bpy.ops.mesh.select_all(action='DESELECT'), bpy.ops.mesh.select_non_manifold())),
     ('loose', lambda: (bpy.ops.mesh.select_all(action='DESELECT'), bpy.ops.mesh.select_loose())),
     ('random', lambda: (bpy.ops.mesh.select_all(action='DESELECT'), bpy.ops.mesh.select_random(ratio=0.3, seed=5))),
     ('similar_normal', lambda: (bpy.ops.mesh.select_mode(type='FACE'), bpy.ops.mesh.select_similar(type='FACE_NORMAL', threshold=0.2))),
     ('by_sides', lambda: (bpy.ops.mesh.select_all(action='DESELECT'), bpy.ops.mesh.select_face_by_sides(number=3, type='EQUAL'))),
     ('nth', lambda: (bpy.ops.mesh.select_all(action='SELECT'), bpy.ops.mesh.select_nth(skip=2)))]
def go():
    res = {}
    for tag, fn in T:
        o = setup()
        try: fn(); res[tag] = count(o)
        except Exception as e: res[tag] = 'ERR ' + str(e)[-120:].replace('\n', ' ')
    bpy.ops.object.mode_set(mode='OBJECT')
    for k, _ in T: out('OPS v2sel', k, res[k])
    out('OPS_DONE')
if bpy.app.background: go()
else: bpy.app.timers.register(lambda: (go(), None)[1], first_interval=2.0)
