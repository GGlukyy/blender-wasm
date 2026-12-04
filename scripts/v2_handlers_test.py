# Lov chyb (4. 12.): addonová infrastruktura vs desktop 5.3.0: app.handlers (frame_change_pre/post, depsgraph_update_post,
# save_pre/post), msgbus subscribe_rna (location), bpy.app.timers pořadí, bpy.props PropertyGroup na Scene, register_class operátoru.
import bpy, sys, os
def out(*a): print(*a); sys.stdout.flush()
C = bpy.context
cnt = {'fpre': 0, 'fpost': 0, 'dg': 0, 'save_pre': 0, 'save_post': 0, 'msg': 0, 'timer': []}
def go():
    res = {}
    try:
        h = bpy.app.handlers
        h.frame_change_pre.append(lambda s, *a: cnt.__setitem__('fpre', cnt['fpre'] + 1))
        h.frame_change_post.append(lambda s, *a: cnt.__setitem__('fpost', cnt['fpost'] + 1))
        h.save_pre.append(lambda *a: cnt.__setitem__('save_pre', cnt['save_pre'] + 1))
        h.save_post.append(lambda *a: cnt.__setitem__('save_post', cnt['save_post'] + 1))
        for f in range(2, 7): C.scene.frame_set(f)
        D = '/tmp/v2h' if not bpy.app.background else os.environ.get('TEMP', '/tmp')
        os.makedirs(D, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(D, 'h.blend'), copy=True)
        class K1Props(bpy.types.PropertyGroup):
            val: bpy.props.FloatProperty(default=1.5)
            items: bpy.props.EnumProperty(items=[('A', 'A', ''), ('B', 'B', '')], default='B')
        class K1_OT_op(bpy.types.Operator):
            bl_idname = 'k1.op'; bl_label = 'K1'
            n: bpy.props.IntProperty(default=3)
            def execute(self, context): context.scene.k1.val += self.n; return {'FINISHED'}
        bpy.utils.register_class(K1Props); bpy.utils.register_class(K1_OT_op)
        bpy.types.Scene.k1 = bpy.props.PointerProperty(type=K1Props)
        bpy.ops.k1.op(n=4); res['props'] = (C.scene.k1.val, C.scene.k1.items)
        res['frames'] = (cnt['fpre'], cnt['fpost']); res['save'] = (cnt['save_pre'], cnt['save_post'])
        owner = object(); bpy.msgbus.subscribe_rna(key=(bpy.types.Object, 'location'), owner=owner, args=(), notify=lambda *a: cnt.__setitem__('msg', cnt['msg'] + 1))
        bpy.utils.unregister_class(K1_OT_op); res['unregistered'] = hasattr(bpy.ops.k1, 'op') and bpy.ops.k1.op.poll() if False else 'k1.op' in dir(bpy.ops.k1)
    except Exception as e: res['err'] = 'ERR ' + str(e)[-120:].replace('\n', ' ')
    for k in sorted(res): out('OPS v2handlers', k, res[k])
    out('OPS_DONE')
if bpy.app.background: go()
else: bpy.app.timers.register(lambda: (go(), None)[1], first_interval=2.0)
