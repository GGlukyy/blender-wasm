# UPSTREAM #9: QuadriFlow remesh result depends on OS (monkey, target 300, seed 1, no symmetry). Windows 221 faces, Linux 258, web 271.
import bpy, sys
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.mesh.primitive_monkey_add(); o = bpy.context.object
r = bpy.ops.object.quadriflow_remesh(target_faces=300, seed=1, use_mesh_symmetry=False)
print('QF', r, len(o.data.polygons), len(o.data.vertices)); sys.stdout.flush()
