# P0: lean (iPad) build je bez Mantaflow → Physics ▸ Fluid a Quick Liquid/Smoke ukážou „jen v plné verzi“. PC build má Fluid.
import bpy, sys
def out(*a):
    print(*a); sys.stdout.flush()
fl = bpy.app.build_options.fluid
out('OPS fluidmsg build_fluid', fl)
bpy.ops.mesh.primitive_cube_add()
ob = bpy.context.active_object
if not fl:
    out('OPS fluidmsg panel', bpy.types.PHYSICS_PT_fluid.draw.__name__)
    msgs = []
    class _L:
        def column(self, **k): return self
        def label(self, text='', **k): msgs.append(text)
    bpy.types.PHYSICS_PT_fluid.draw(type('P', (), {'layout': _L()})(), bpy.context)
    out('OPS fluidmsg panel_text', 'plné verzi' in ' '.join(msgs))
    for op in ('quick_liquid', 'quick_smoke'):
        try: r = getattr(bpy.ops.object, op)()
        except RuntimeError as e: r = 'ERR ' + str(e).strip()[:80]
        out('OPS fluidmsg', op, r)
    ok = (bpy.types.PHYSICS_PT_fluid.draw.__name__ == '_fluid_draw' and 'plné verzi' in ' '.join(msgs))
else:
    ok = bpy.types.PHYSICS_PT_fluid.draw.__name__ == 'draw'
out('OPS fluidmsg', 'PASS' if ok else 'FAIL')
out('OPS_DONE')
