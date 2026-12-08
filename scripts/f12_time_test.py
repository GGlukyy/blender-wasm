# F12 EEVEE time (default cube + area light, 960x540, 16 samples), 3 renders. Prints OPS f12t <sec>. H58 cost check (?env=WGPU_SHADOW_PASSES=1/2).
import bpy, sys, time, os
def out(*a): print(*a); sys.stdout.flush()
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = 960; sc.render.resolution_y = 540; sc.eevee.taa_render_samples = 16
sc.eevee.use_shadows = True
bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 0, -1))
bpy.ops.object.light_add(type='AREA', location=(1, -1, 3)); bpy.context.object.data.energy = 500; bpy.context.object.data.size = 1
st = {'n': 0}
def go():
    t = time.time(); bpy.ops.render.render(); dt = time.time() - t
    out('OPS f12t %.2f' % dt); st['n'] += 1
    if st['n'] < 4: return 1.0
    out('OPS_DONE'); return None
bpy.app.timers.register(go, first_interval=6.0)
