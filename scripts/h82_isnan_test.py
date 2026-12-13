# H82 (13. 12.): the WebGPU GLSL preamble emulates isnan/isinf (Tint has no OpIsNan). Check them on the GPU with runtime
# NaN / +-inf / finite values, scalar and vector forms. Run via ops_test.mjs (OPS_PY=h82_isnan_test.py).
# Expected (desktop GL/Vulkan too): every channel of every pixel = 1.0. Output: "OPS H82ISNAN ok|bad <values>", OPS_DONE.
import bpy, gpu
from gpu_extras.batch import batch_for_shader


def run():
    info = gpu.types.GPUShaderCreateInfo()
    info.push_constant('FLOAT', "zero")
    info.vertex_in(0, 'VEC2', "pos")
    info.fragment_out(0, 'VEC4', "FragColor")
    info.vertex_source("void main() { gl_Position = vec4(pos, 0.0, 1.0); }")
    info.fragment_source(
        "void main() {\n"
        "  float n = zero / zero;\n"           # NaN at runtime
        "  float pinf = 1.0 / zero;\n"         # +inf
        "  float ninf = -1.0 / zero;\n"        # -inf
        "  float f = 1.5 + zero;\n"            # finite
        "  float big = 3.0e38 + zero;\n"       # finite, near FLT_MAX
        "  bool a = isnan(n) && !isnan(f) && !isnan(pinf) && !isnan(big);\n"
        "  bool b = isinf(pinf) && isinf(ninf) && !isinf(f) && !isinf(n) && !isinf(big);\n"
        "  bool c = any(isnan(vec3(f, n, f))) && !any(isnan(vec4(f, big, pinf, ninf)))\n"
        "        && all(equal(isnan(vec2(n, f)), bvec2(true, false)));\n"
        "  bool d = all(isinf(vec2(pinf, ninf))) && !any(isinf(vec3(f, n, big)))\n"
        "        && all(equal(isinf(vec4(f, pinf, n, ninf)), bvec4(false, true, false, true)));\n"
        "  FragColor = vec4(a ? 1.0 : 0.0, b ? 1.0 : 0.0, c ? 1.0 : 0.0, d ? 1.0 : 0.0);\n"
        "}\n")
    sh = gpu.shader.create_from_info(info)
    batch = batch_for_shader(sh, 'TRI_FAN', {"pos": ((-1, -1), (1, -1), (1, 1), (-1, 1))})
    off = gpu.types.GPUOffScreen(4, 4, format='RGBA8')
    with off.bind():
        fb = gpu.state.active_framebuffer_get()
        fb.clear(color=(0.5, 0.5, 0.5, 0.5))
        sh.bind()
        sh.uniform_float("zero", 0.0)
        batch.draw(sh)
        px = fb.read_color(0, 0, 4, 4, 4, 0, 'UBYTE')
    px.dimensions = 4 * 4 * 4
    vals = list(px)
    off.free()
    ok = len(vals) == 64 and all(v == 255 for v in vals)
    print("OPS H82ISNAN", "ok" if ok else "bad", vals[:8], "min", min(vals) if vals else None, flush=True)


try:
    run()
except Exception as e:
    import traceback
    print("OPS H82ISNAN bad exception", repr(e), traceback.format_exc().replace("\n", " | ")[:600], flush=True)
print("OPS_DONE", flush=True)
