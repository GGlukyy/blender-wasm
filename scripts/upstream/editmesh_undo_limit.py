# Upstream candidate: Edit Mode undo steps report size 0 -> Preferences "Undo Memory Limit" is ignored in Edit Mode.
# Run (desktop, Windows): blender -b --factory-startup --python editmesh_undo_limit.py -- <limit_mb>
# Prints process private memory after each of 30 topology edits + undo pushes. With a working limit (e.g. 50 MB)
# memory should plateau; Object Mode comparison: same edits via object-mode modifier apply.
import bpy, sys, ctypes, ctypes.wintypes as wt
def out(*a): print(*a); sys.stdout.flush()
class PMC(ctypes.Structure):
    _fields_ = [("cb", wt.DWORD), ("PageFaultCount", wt.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t), ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t), ("PrivateUsage", ctypes.c_size_t)]
def priv():
    c = PMC(); c.cb = ctypes.sizeof(PMC)
    k = ctypes.windll.kernel32; k.GetCurrentProcess.restype = wt.HANDLE
    k.K32GetProcessMemoryInfo.argtypes = [wt.HANDLE, ctypes.POINTER(PMC), wt.DWORD]
    k.K32GetProcessMemoryInfo(k.GetCurrentProcess(), ctypes.byref(c), c.cb)
    return c.PrivateUsage // 1048576
limit = int(sys.argv[-1]) if sys.argv[-1].isdigit() else 50
p = bpy.context.preferences.edit; p.undo_memory_limit = limit; p.undo_steps = 256
bpy.ops.mesh.primitive_uv_sphere_add(segments=1024, ring_count=512)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.ed.undo_push(message='start')
out('limit', limit, 'start priv', priv())
for i in range(12):
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.inset(thickness=0.001 + i * 1e-5)  # topology change, ~same size each step
    bpy.ops.ed.undo_push(message='edit %d' % i)
    out('step', i + 1, 'priv', priv())
out('undo steps possible', sum(1 for _ in range(5) if bpy.ops.ed.undo() == {'FINISHED'}))
