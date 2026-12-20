# Performance Audit — Blender 5.3.1 wasm32 + WebGPU (`docs/PERF_AUDIT.md`)

Read-only source audit of:
- `GGlukyy/blender-wasm` @ `master` (`BLENDER_REF = a7504de90fe`)
- `GGlukyy/blender` @ `a7504de90fee104fe531f34e7bb1ada509252db5` (`ipad-5.3.1`, Blender 5.3.1 + WebGPU backend)

Targets: **iPad Air M1 Safari** (60 Hz, `-t 4`, `POOL_N=8`, `WGPU_BP=1`) and **Desktop Chrome**.
Related prior audits: `docs/H87_ANALYSIS.md`, `docs/GPU_CAPS_AUDIT.md`, `docs/BACKLOG.md` (G2, G3, H87, P-OPS, T9a, H78).

---

## Executive Summary — Ranked Findings (22 Findings)

| Rank | Area | Finding | Est. Gain (Estimate) | Confidence |
|---|---|---|---|---|
| **P1** | WebGPU / Pose | GPU Subdivision disabled (`GPU_BACKEND_NONE` + `max_compute_shader_storage_blocks=8`) | 3.4×–7× Pose FPS (17→~58 PC, 8→~30–60 iPad) | High |
| **P2** | Threading / Malloc | Global `dlmalloc` lock (2.2× negative scaling) + missing `mallinfo` broke `-sMALLOC=mimalloc` | 2.5×–4× Exact Boolean; 10–25% parallel ops | High |
| **P3** | WebGPU / Edit Mode | CPU 4× point-sprite expand (`PointExpand`) + forced CPU corner gather (`use_cpu_corner_path`) | 2×–4× heavy-mesh Edit Mode drag; −50–100 MB RAM | High |
| **P4** | Build Flags | Legacy JS `-fexceptions` (`invoke_*` trampolines) + Blender built without `-msimd128` + GMP 32-bit `-O2` | 10–25% Blender CPU (`-msimd128`); 1.5×–2.5× OpenVDB (`-fwasm-exceptions`); 15–35% GMP (`-O3`/64b) | High / Med |
| **P5** | Input Latency | Touch drag hardcoded 140 ms wait (80 ms gizmo + 60 ms `PRESS_SETTLE_MS`) + 30 fps modal cap | First-drag latency 175→~45–60 ms (3×); modal 30→60 fps | High |
| **P6** | WebGPU / Submits | Every compute dispatch, `copy_to`, mip level, snapshot calls `flush_encoder()` + `wm_web_skip_draw` miscounts submits | 30–60% lower submit overhead (20–50→1–3 submits/frame) + stops false iPad frame drops | High |
| **P7** | WebGPU / JS Worker | Always-on `creator.cc` GPU monkey-patches (`onSubmittedWorkDone()`/submit, `FinalizationRegistry`/buf+tex) | 10–25% lower GPU CPU/GC overhead on Safari/iPad | High |
| **P8** | WebGPU Hot Path | `build_bind_group`: unconditional `GetBindGroupLayout` on cache hit, per-draw string lookups, O(N²) loops, heap vectors | 25–45% lower `api_ms` (−2–6 ms/frame on complex scenes) | High |
| **P9** | WebGPU Hot Path | Per-draw `wgpuQueueWriteBuffer` for push constants & immediate mode instead of coalesced staging upload | 15–30% lower `api_ms` (300–1500→~2–5 `writeBuffer`/submit) | High |
| **P10** | Input / Idle Wake | `wm_window_events_process()` blocks worker 5 ms (`BLI_time_sleep_precise_us(5000)`) on every idle rAF tick | −5–21 ms wake/input latency; −30% idle worker time | High |
| **P11** | WebGPU Hot Path | `record_draw`: 5–8 heap vectors/draw, 14 uncached `getenv()` scans, redundant `SetViewport/Pipeline/BG/VB`, imm hash padding | 15–30% lower `api_ms`; eliminates ~5k–8k `getenv` scans/frame | High |
| **P12** | WebGPU / EEVEE | `GCaps.multi_viewport_support=false` (256× shadow overdraw) + `GPG.init(ANY)` extra GBuffer clear & `GPU_finish` | 4×–16× EEVEE shadow raster; −1 render pass/frame | High |
| **P13** | JS / Compile | `ovrPatch` runs on Chrome too: regex WGSL rewrite, duplicate `GPUShaderModule`, 20 MB `specCache`, `pushErrorScope` | 20–40% faster cold Chrome pipeline compile; −15–25 MB JS RAM | High |
| **P14** | WebGPU + JS | `WGPU_PERF="1"` always on: per-draw `WebGPUApiTimer` (~4%), `mallinfo()` heap walk, slow-frame `WGPU_STATS` DOM reflow | 4–8% CPU/frame; kills main-thread reflow spikes <40 fps | High |
| **P15** | WebGPU / TBDR | `WebGPUFrameBuffer::clear()` empty pass + `bind()` ends pass even on same FB + per-present BG alloc | 10–25% fewer render passes / tile reloads on iPad M1 | Med-High |
| **P16** | WebGPU / Memory | `WebGPUStorageBuf` allocates zeroed CPU shadow & uploads zeros on create/`clear()`; `WebGPUTexture::clear` CPU alloc | 5–15% faster buffer/clear ops; eliminates GPU-only SSBO shadow RAM | High |
| **P17** | JS + Python | 12+ polling timers (0.25–1 s), incl. `_export_watch` recursive OPFS `scandir` every 0.5 s & `getBoundingClientRect` on mousemove | Removes periodic 2–15 ms GIL/OPFS hitches & idle battery drain | High |
| **P18** | Threading | `Manifold` built `-DMANIFOLD_PAR=OFF`, `OpenSubdiv` `-DNO_TBB=1`, all `WM_jobs` sync on main thread | 2×–3× Manifold PC (79→~25–35 ms); removes 1.6 s Sculpt switch freeze | High / Med |
| **P19** | Editing / Select | Circle Select (`do_mesh_circle_select`) rebuilds & frees full `BMBVHTree` (`WebOccl`) on every mouse move | 5×–20× faster Solid Edit Mode Circle Select on heavy meshes | High |
| **P20** | Threading / RAM | `POOL_N=32` pre-spawns 32 workers on desktop/Mac Safari; iPad `POOL_N=8` undersized for 9+ concurrent thread consumers | −0.5–1.5 s desktop startup & −300 MB RAM; avoids iPad mid-op worker spawn stalls | High |
| **P21** | Build Flags | Link `-O1` (unminified `blender.js`), `link_blender_release.sh` lacks `wasm-opt`, no ThinLTO, `-sALLOW_MEMORY_GROWTH=1` overhead | 5–15% CPU (ThinLTO + `-O3`); 3–8% JS/mem (fixed heap option) | Medium |
| **P22** | Input / Pencil | Uncoalesced Apple Pencil `pointermove` + `PROXY_TO_PTHREAD` mousemove flood + uncached `getenv` in `handleKey` | 1.5×–2× smoother heavy-frame Pencil sculpt/paint; stops queue buildup | High |

---

## Detailed Findings

### P1 — GPU Subdivision Silently Disabled (`GPU_BACKEND_NONE` + Hardcoded `max_compute_shader_storage_blocks = 8`)
- **Area:** WebGPU / Pose Mode (H87)
- **Confidence:** High
- **Evidence:**
  ```cpp
  // blender/source/blender/gpu/intern/gpu_context.cc:633-655
  GPUBackendType GPU_backend_get_type() {
  #ifdef WITH_OPENGL_BACKEND ... #endif
  #ifdef WITH_METAL_BACKEND ... #endif
  #ifdef WITH_VULKAN_BACKEND ... #endif
    return GPU_BACKEND_NONE; // WITH_WEBGPU_BACKEND omitted
  }
  ```
  ```cpp
  // blender/source/blender/gpu/webgpu/webgpu_backend.hh:172
  GCaps.max_compute_shader_storage_blocks = 8; /* < MAX_GPU_SUBDIV_SSBOS (12) */
  // blender/source/blender/windowmanager/intern/wm_files.cc:556-560
  #ifdef __EMSCRIPTEN__
    U.gpu_flag &= ~USER_GPU_FLAG_SUBDIVISION_EVALUATION;
  #endif
  ```
- **Why it's slow:** All three gates force `has_gpu_subdiv = false` in `MOD_subsurf.cc:230-244`, executing synchronous CPU OpenSubdiv (`BKE_mesh_wrapper_ensure_subdivision`) every pose/armature drag frame (measured 42 ms PC / 84 ms 1-thread vs ~3–5 ms depsgraph + <1 ms GPU compute).
- **Expected gain (estimate):** 3.4×–7× Pose Mode FPS on subdivided characters (measured 17→58 fps PC with Simplify workaround; ~8→30–60 fps iPad).
- **How to measure:** `scripts/h87_drag_win.sh` (real mouse drag FPS, depsgraph eval ms, `WGPU_STATS dt=`).
- **Minimal fix:** Land H87 P1–P5 from `docs/H87_ANALYSIS.md` (`GPU_backend_get_type` WebGPU case + safe `gpu_shader.cc:179` break, OpenSubdiv `WITH_WEBGPU_BACKEND` patch basis, `WebGPUIndexBuf::ensure_buffer` allowing `data_==nullptr`, query real `maxStorageBuffersPerShaderStage` in `init_resources()`, remove `wm_files.cc:559`, fix `select_instance.hh:214`).
- **Risk:** Medium — requires reseeding ~15–18 subdiv compute shaders into `demo/public/wgsl-cache.json` and guarding Edit Mode `On Cage` + 256 MiB corner buffer cap on iPad (`docs/H87_ANALYSIS.md` §5).

---

### P2 — Global `dlmalloc` Lock Contention + Missing `mallinfo()` Breaking `-sMALLOC=mimalloc`
- **Area:** Threading / Memory Allocator (P-OPS)
- **Confidence:** High
- **Evidence:**
  ```bash
  # scripts/.link53.sh:156-169 (no -sMALLOC= flag → Emscripten defaults to dlmalloc)
  WEB_FLAGS="-pthread \
    ...
    -sENVIRONMENT=web,worker -sASSERTIONS=${ASSERT:-0} -sERROR_ON_UNDEFINED_SYMBOLS=0 ${EXTRA_LINK:-}"
  ```
  ```cmake
  # cmake/blender-wasm-cache.cmake:53 (desktop CMakeLists.txt:807 defaults ON)
  set(WITH_TBB_MALLOC_PROXY    OFF CACHE BOOL "")
  ```
  ```cpp
  // blender/source/blender/gpu/webgpu/webgpu_context.cc:1722, 1887
  g_wgpu_hb[4].store(uint32_t(mallinfo().uordblks), std::memory_order_relaxed);
  ...
  [] { const struct mallinfo mi = mallinfo(); return double(mi.uordblks + mi.hblkhd) / 1048576.0; }()
  // demo/web_stubs.cpp:7-12
  extern "C" __attribute__((weak)) void malloc_stats(void) {
    const struct mallinfo mi = mallinfo();
  ```
  ```cpp
  // blender/source/blender/blenlib/intern/mesh_boolean.cc:231, 731, 900-902, 1362
  threading::parallel_for(tris.index_range(), 2048, [&](IndexRange range) { ... });
  // inner loops allocate/free thousands of temporary GMP mpq_class limbs via libc malloc()
  ```
- **Why it's slow:** Emscripten's pthreads `dlmalloc` protects the entire heap with a **single global lock**. Multi-threaded workloads with fine-grained allocations (Exact Boolean's parallel `mpq_class` limb allocs, BMesh/depsgraph/OpenVDB tasks) serialize on that lock and suffer severe futex thrashing — already proven by P-OPS negative scaling (`--threads 1`: 2491 ms, `2`: 2790 ms, `4`: 4142 ms, `8`: 5382 ms, `32`: 5527 ms vs desktop `1`: 1298 ms, `4`: 824 ms). Furthermore, the prior `-sMALLOC=mimalloc` test (`?wasm=blender-mi`, `BACKLOG.md:114`) failed to boot because Emscripten's `mimalloc` does **not** export `mallinfo()` — with `-sERROR_ON_UNDEFINED_SYMBOLS=0`, the link succeeded with an abort stub that kills the render pthread on the very first `present_backbuffer()` call (`webgpu_context.cc:1722`).
- **Expected gain (estimate):** 2.5×–4× speedup on Exact Boolean (5.5 s → ~1.4–2.0 s PC; 4.3 s → ~1.5 s iPad) and 10–25% speedup on parallel BMesh, OpenVDB, and depsgraph workloads.
- **How to measure:** Exact Boolean Suzanne vs UV sphere 64×32 with `--threads 1/2/4/8` (`docs/BACKLOG.md` P-OPS script) + `scripts/g2_bench_test.py` + `scripts/b3j_win.sh` (RSS/PrivateMemorySize check).
- **Minimal fix:** Replace `mallinfo()` in `webgpu_context.cc:1722, 1887` with `MEM_get_memory_in_use()` (lock-free atomic counter already maintained in `guardedalloc`), add a weak `mallinfo()` stub returning zeros in `demo/web_stubs.cpp` for `malloc_stats()`, link with `-sMALLOC=mimalloc` (inspect `grep "warning: undefined symbol"` diff per `LESSONS.md:89`), and check RSS overhead vs dlmalloc on iPad.
- **Risk:** Medium — `mimalloc` reserves per-thread segments (higher baseline RAM on 32-worker desktop unless paired with P20 pool cap; verify iPad 8-worker Jetsam footprint with `ram_top_test.mjs`).

---

### P3 — Edit Mode CPU 4× Point-Sprite Expansion (`PointExpand`) + Forced CPU Corner Gather (`use_cpu_corner_path`)
- **Area:** WebGPU / Heavy Mesh Editing
- **Confidence:** High
- **Evidence:**
  ```cpp
  // blender/source/blender/gpu/webgpu/webgpu_batch.cc:962-986
  for (size_t i = 0; i < vb_src.size() && pe.points > 0; i++) {
    const WebGPUVertexBuffer *vs = vb_src[i];
    const size_t stride = vs->format.stride;
    std::vector<uint8_t> dst(size_t(pe.points) * 4 * stride);
    const uint8_t *src = vs->cpu_data();
    for (uint32_t p = 0; p < pe.points; p++) {
      const uint8_t *s = src + size_t(verts[p] == UINT32_MAX ? 0 : verts[p]) * stride;
      for (uint32_t c = 0; c < 4; c++) {
        std::memcpy(&dst[(size_t(p) * 4 + c) * stride], s, stride);
      }
    }
    ...
    pe.bufs[i] = wgpu_buffer_acquire(ctx->device(), &bd);
    wgpu_counted_write(ctx->queue(), pe.bufs[i], 0, dst.data(), dst.size());
  }
  ```
  ```cpp
  // blender/source/blender/draw/intern/mesh_extractors/extract_mesh_corner_gpu.cc:116-141
  static bool use_cpu_corner_path(gpu::VertBuf &src, gpu::VertBuf &dst) {
  #ifdef __EMSCRIPTEN__
    return src.data<uint8_t>().data() != nullptr && GPU_vertbuf_get_vertex_len(&dst) > 0;
  #endif
  }
  static void gather_to_corner_cpu(...) {
    Array<uint8_t> tmp(size_t(GPU_vertbuf_get_vertex_len(&dst)) * size, 0);
    ...
    GPU_vertbuf_update_sub(&dst, 0, tmp.size(), tmp.data()); // allocates 2nd CPU shadow in webgpu_vertex_buffer.cc:146 + full upload
  }
  ```
- **Why it's slow:** Directly explains *"navigation is OK, editing heavy meshes is slow"*:
  1. During camera orbit, `vs->gen()` is unchanged so `PointExpand` hits cache. During Edit Mode vertex drag (`G`/`R`/`S`), every frame updates `pos`/`data` VBOs, invalidating `PointExpand`. On a 100k–250k vert mesh, `webgpu_batch.cc:911-986` allocates a `4×` CPU vector (6–16 MB/VBO), runs `4 * points` `memcpy` calls, creates a brand-new **unpooled** `WGPUBuffer` (exceeds `g_buf_pool` 4 MB cap at `webgpu_context.cc:254` → `createBuffer` + `destroy` every frame!), and uploads `4×` bytes via `writeBuffer`.
  2. Solely to keep `cpu_data()` alive for `PointExpand`, `extract_mesh_corner_gpu.cc:118` forces **every** vertex/face-to-corner extraction (`pos`, `nor`, `uv`, `face_nor`, etc.) in Object, Pose, and Edit Mode onto the CPU: zero-allocating `tmp`, scattering on CPU, copying AGAIN into a persistent CPU shadow `data_` (`webgpu_vertex_buffer.cc:146`), and uploading the 3×–4× expanded corner array over `writeBuffer` instead of dispatching Blender's existing GPU compute corner gather (`dispatch_batched` at `extract_mesh_corner_gpu.cc:91`).
- **Expected gain (estimate):** 2×–4× faster heavy-mesh Edit Mode drag (−15–40 ms/frame on 100k–250k verts), −50–100 MB peak RAM (eliminates G3 VBO CPU shadows + 4× expanded buffers).
- **How to measure:** Edit Mode vertex `G` drag on 100k-vert mesh: `WGPU_STATS dt=`, `writes=`, `big=`, `WGPU_SHADOW vbo=`, `gst.hist` for `point_expand_vbo`.
- **Minimal fix:** Replace CPU `PointExpand` with GPU vertex-shader SSBO pull or a 20-line WebGPU compute shader expanding indexed points directly from GPU VBO+IBO (or instanced draw reading IBO as SSBO `idx = ibo[instance_index]`), then disable `use_cpu_corner_path` (`extract_mesh_corner_gpu.cc:118`) and stop retaining `data_` on `GPU_USAGE_DEVICE_ONLY` VBOs (`webgpu_vertex_buffer.cc:143-148`).
- **Risk:** Medium — must preserve restart index (`0xFFFF`/`0xFFFFFFFF`) handling and indirect point draws (`point_indirect_convert`); needs testing on Edit Mode verts, facedots, UV verts, and lattices (`editmode`, `h86_select`, `g3_shadow`).

---

### P4 — Build Flags: Legacy JS `-fexceptions` (`invoke_*`), Missing `-msimd128` on Blender, and GMP 32-bit `-O2`
- **Area:** Build Flags (OpenVDB, GMP, Blender)
- **Confidence:** High (flag presence & JS EH mechanism) / Medium (exact `-fwasm-exceptions` gain)
- **Evidence:**
  ```makefile
  # Makefile:113-116, 151-152
  # NOT -msimd128: it makes OpenImageIO's simd.h take an x86 SSE-intrinsic path ...
  WASM_COMPAT := -pthread -fexceptions -include $(ROOT)/cmake/wasm_compat.h
  ...
  configure-blender: ...
      -DCMAKE_C_FLAGS="-pthread -fexceptions $(WASM_COMPAT)" \
      -DCMAKE_CXX_FLAGS="-pthread -fexceptions $(WASM_COMPAT)"
  ```
  ```bash
  # scripts/dep_common.sh:25
  WASM_CFLAGS="${WASM_CFLAGS:--O2 -pthread -msimd128 -fexceptions}"
  # scripts/build_gmp.sh:15
  CFLAGS="-O2 $WASM_CFLAGS" CXXFLAGS="-O2 $WASM_CXXFLAGS" emconfigure "$src/configure" --host=none --prefix="$SYSROOT" --disable-assembly --enable-cxx
  ```
- **Why it's slow:**
  1. **Blender itself has NO `-msimd128`:** `Makefile:116,151-152` omits `-msimd128` due to an outdated comment confusing `-msimd128` with `-msse4.2` (`__SSE2__` — note `dep_common.sh:25` already builds OIIO itself with `-msimd128` cleanly!). Every hot loop in Blender (`armature_deform.cc`, mesh normals, BMesh, math, compositor, Cycles) loses LLVM 128-bit SIMD auto-vectorization.
  2. **Legacy JS `-fexceptions` across all deps + Blender:** Every potentially-throwing C++ call (OpenVDB deep templates, `std::vector`, `gmpxx`, TBB) compiles into an Emscripten JS `invoke_*` trampoline (`Wasm → JS try/catch → Wasm`). This directly explains why single-thread OpenVDB Voxel Remesh is **5.6× slower** than single-thread desktop (`BACKLOG.md:114`).
  3. **GMP (`scripts/build_gmp.sh:15`) & OpenVDB (`scripts/build_openvdb.sh`):** Both compile at `-O2` (Emscripten Release default) rather than `-O3`; GMP `--host=none --disable-assembly` defaults to 32-bit limbs (`unsigned long`) on wasm32 (~4× more multiply-accumulate instructions than 64-bit limbs on wasm32 where `i64.mul` is native!).
- **Expected gain (estimate):** Adding `-msimd128` to Blender: 10–25% on armature deform, mesh extraction, normals, and math loops; `-O3` + 64-bit limbs (`--enable-longlong` / `mp_limb_t = uint64_t` test) on GMP + `-O3` on OpenVDB: 15–35% on Boolean/Remesh; replacing JS `-fexceptions` with `-fwasm-exceptions` (requires removing Tint's `longjmp` ICE recovery noted in `dep_common.sh:22`): 1.5×–2.5× on OpenVDB and C++-heavy modeling ops.
- **How to measure:** Single-thread (`--threads 1`) timings of Voxel Remesh (`0.02`), Exact Boolean, Armature deform (63k verts), Subsurf apply (`g2_bench_test.py` + P-OPS script).
- **Minimal fix:** (a) Low-risk immediate win: add `-msimd128` to `WASM_COMPAT` in `Makefile:116`, rebuild GMP & OpenVDB with `-O3` (test GMP 64-bit limb build). (b) Follow-up: replace Tint's `setjmp`/`longjmp` with return-status error propagation and switch deps + Blender from `-fexceptions` to `-fwasm-exceptions` (Safari 15.2+ & Chrome 95+ native support).
- **Risk:** Low for `-msimd128` (verify OIIO headers don't trigger `__SSE2__`) and `-O3` on GMP/OpenVDB; High for `-fwasm-exceptions` (requires rebuilding all deps + verifying Tint ICE recovery & Python/C++ exceptions across `regress_all`).

---

### P5 — Touch Drag Hardcoded 140 ms Artificial Delay (80 ms Gizmo Wait + 60 ms `PRESS_SETTLE_MS`) & 30 fps Modal Cap
- **Area:** Event & Input Latency (T9a / iPad Touch)
- **Confidence:** High
- **Evidence:**
  ```javascript
  // demo/src/touch.js:30, 140, 324-328, 376-386
  const PRESS_SETTLE_MS = 60;
  const MOVE_CAP_MS = qs.has("movecap") ? +qs.get("movecap") : 33; // ~30 fps cap for modal pad!
  ...
  if (area === "view") {
    mouse("mousemove", e.clientX, e.clientY, 0, 0);
    setTimeout(() => { if (mode === "pending") mouse("mousemove", e.clientX, e.clientY, 0, 0); }, 35);
  }
  ...
  if (mode === "pending") {
    if (Math.hypot(p.x - p.x0, p.y - p.y0) > MOVE_START_PX && (area !== "view" || performance.now() - p.t0 >= 80)) {
      ...
      mouse("mousemove", p.x0, p.y0, 0, 0);
      mouse("mousedown", p.x0, p.y0, left ? 0 : 1, left ? 1 : 4);
      heldTimer = setTimeout(flushHeld, PRESS_SETTLE_MS);
      mouse("mousemove", p.x, p.y, 0, left ? 1 : 4);
    }
  }
  ```
- **Why it's slow:** Even when Blender is hot at 60 Hz, every 1-finger viewport drag pays: (1) an unconditional **80 ms** wait after `pointerdown` to check `_blender_web_gizmo_hot()` (firing a 2nd synthetic move at +35 ms), PLUS (2) **60 ms** (`PRESS_SETTLE_MS`) holding all subsequent `mousemove`s after `mousedown`. That's **140 ms of hardcoded JS sleep** on every touch drag (explaining the measured ~175 ms baseline in `t9a_wake_win.sh`). Separately, tap clicks (`touch.js:199-203`) hardcode `20 ms` + `90 ms` `setTimeout` delays, and modal drags (`padMove`, `touch.js:140-152`) throttle via `setTimeout(33 ms)` (30 fps + timer jitter) instead of rAF!
- **Expected gain (estimate):** Cuts 1-finger orbit/drag start latency from ~175 ms → ~45–60 ms (~3× faster response); raises modal touch drags (`G`/`R`/`S`) from 30 fps → 60 fps.
- **How to measure:** `scripts/t9a_wake_win.sh` (touchStart → first pixel rotation ms) and `scripts/nav_perf_win.sh` (FPS during modal `G` touch drag).
- **Minimal fix:** (1) Check `gizmoHot` via a lightweight C++ hit-test or only wait the 80 ms when the active workspace/tool actually has visible gizmos (or when `_blender_web_gizmo_hot()` transitions, bounded by `blender_web_main_steps()` advancing 2 steps instead of a blind 80 ms wall clock!). (2) Replace `PRESS_SETTLE_MS = 60` with waiting for `blender_web_main_steps()` to advance by 1 step (~16 ms vs 60 ms) — or fix `GHOST_SystemWeb::handleMouse` so `mousedown` carries `(e->targetX, e->targetY)` explicitly before `GHOST_EventButton`, eliminating `PRESS_SETTLE_MS` completely (0 ms!). (3) Replace `padMove`'s `MOVE_CAP_MS = 33` `setTimeout` with `requestAnimationFrame` (`dragMove`) now that G3 step 1 + buffer pooling eliminated the old K1 buffer leak.
- **Risk:** Medium — must re-verify `touchmisc` (small 2–4 px area borders), `t8_modal`, gizmo drag, and iPad RAM soak (`?movecap=0`).

---

### P6 — Per-Compute-Dispatch `flush_encoder()` (`wgpuQueueSubmit`) + `wm_web_skip_draw` Miscounting Sub-Frame Submits
- **Area:** WebGPU Submits / Frame Pacing (EEVEE, GPU Subdiv, iPad)
- **Confidence:** High
- **Evidence:**
  ```cpp
  // blender/source/blender/gpu/webgpu/webgpu_backend.hh:321-322, 676
  /* Isolate this dispatch in its own command buffer (see flush_encoder). */
  ctx->flush_encoder();
  // blender/source/blender/gpu/webgpu/webgpu_texture.cc:924 (copy_to)
  ctx->flush_encoder();
  // blender/source/blender/gpu/webgpu/webgpu_context.cc:1518, 1588, 2112 (snapshot_buffer, snapshot_for_sampling, generate_mipmaps)
  flush_encoder();
  ```
  ```cpp
  // blender/source/blender/windowmanager/intern/wm.cc:829-853
  EM_JS(int, wm_web_gpu_queue_depth, (), {
    return globalThis.__gst ? globalThis.__gst.submits - globalThis.__gst.completed : 0;
  });
  static bool wm_web_skip_draw() {
    ...
    if (wm_web_gpu_queue_depth() >= 2 && skipped < 120) { return true; }
  ```
- **Why it's slow:**
  1. WebGPU command encoders natively serialize compute passes, render passes, and buffer/texture copies within a **single** `GPUCommandBuffer`. Calling `flush_encoder()` after every `compute_dispatch`, `compute_dispatch_indirect`, `copy_to`, `snapshot_*`, and every single mip level in `generate_mipmaps()` creates 20–50+ separate `wgpuCommandEncoderFinish` + `wgpuQueueSubmit` + `wgpu_flush_buffer_frees()` (mutex + 4 vector allocs) + `onSubmittedWorkDone()` round-trips per EEVEE frame (and will add ~8 submits/frame once GPU Subdivision P1 lands).
  2. Worse, on iPad (`WGPU_BP=1`), `wm_web_skip_draw()` compares `gst.submits - gst.completed >= 2`, where `gst.submits` counts **individual `queue.submit()` calls**, NOT presented frames! A single multi-dispatch frame creates a burst of 10–40 pending submits, tripping `>= 2` and causing `wm_web_skip_draw()` to skip redrawing subsequent frames unnecessarily.
- **Expected gain (estimate):** 30–60% reduction in WebGPU submission overhead in EEVEE & GPU-Subdiv (submits/frame from 20–50 → 1–3) + eliminates false backpressure frame skips on iPad.
- **How to measure:** `WGPU_STATS submits=` and `api_ms` in Material Preview / Rendered / GPU-Subdiv pose drag; count `WGPU_BP skipped draw` on iPad (`?bp=1`).
- **Minimal fix:** Remove `flush_encoder()` from `compute_dispatch` (`webgpu_backend.hh:322`), `compute_dispatch_indirect` (`676`), `copy_to` (`webgpu_texture.cc:924`), `snapshot_buffer` (`webgpu_context.cc:1518`), `snapshot_for_sampling` (`1588`), and hoist `flush_encoder()` outside the mip loop in `generate_mipmaps` (`2112`). Track **frame-present submits** (one `onSubmittedWorkDone` per `present_backbuffer` when `WGPU_BP=1`) for `wm_web_gpu_queue_depth()`.
- **Risk:** Low-Medium — historically each dispatch was isolated so one validation error wouldn't poison sibling passes (`webgpu_context.cc:666`); runtime validation errors are now fixed (`WGPU_UNCAPTURED` = 0 across `regress_all`). Verify `debug_sum_ssbos` still flushes when `WGPU_SUM_SHADER` is set.

---

### P7 — Always-On JS WebGPU Monkey-Patching in `creator.cc` (`onSubmittedWorkDone`/Submit, `FinalizationRegistry`/Resource)
- **Area:** WebGPU / Worker JS Overhead
- **Confidence:** High
- **Evidence:**
  ```javascript
  // blender/source/creator/creator.cc:466-567 (UNCONDITIONALLY active in every build!)
  const greg = new FinalizationRegistry((r) => { ... });
  const gtrack = (k, obj, size) => {
    const r = {k, size, dead: false};
    grecs.set(obj, r); greg.register(obj, r); ...
  };
  qp.submit = function () {
    gst.submits++;
    const r = qsub.apply(this, arguments);
    this.onSubmittedWorkDone().then(() => { gst.completed++; }); // EVERY submit!
    return r;
  };
  setInterval(() => {
    gdev.queue.onSubmittedWorkDone().then(() => { ... gpost(false); });
  }, 2000);
  // inside gpost() every 1 s:
  try { if (typeof WebGPU !== "undefined") gst.wgpu_live = Object.keys(WebGPU.Internals.jsObjects).length; } catch (e) {}
  gmem.postMessage(Object.assign({}, gst, extra || {}));
  ```
- **Why it's slow:** Even when `?tel=1` is OFF (all production sessions!), `creator.cc:466-567` wraps every WebGPU `createBuffer`, `createTexture`, `destroy`, `createBindGroup`, `createView`, `writeBuffer`, `writeTexture`, `submit`, `mapAsync`, and `create*Pipeline`:
  - Calls `this.onSubmittedWorkDone().then(...)` on **every `queue.submit()`** (dozens/frame → GPU-to-CPU IPC + Promise allocations).
  - Registers every `GPUBuffer`/`GPUTexture` in a `FinalizationRegistry` + `WeakMap` + allocates label strings (`d.label + "/" + d.usage.toString(16)`).
  - Every 1 s runs `Object.keys(WebGPU.Internals.jsObjects).length` (allocating an array of thousands of keys) and structured-clones `gst` (including growing `hist`/`hbytes`/`thist` maps!) over `BroadcastChannel("blender-gpumem")` to nobody.
  - Every 2 s wakes the worker + GPU queue with `setInterval` + `onSubmittedWorkDone()`.
- **Expected gain (estimate):** 10–25% reduction in WebGPU JS/GC overhead and worker wakeups, especially on Safari JSC (where `FinalizationRegistry` and `onSubmittedWorkDone` overhead are high).
- **How to measure:** CDP CPU profile (`H78PROF=1`) + frame time (`drawtime_win.sh`) with instrumentation gated behind `ENV.WGPU_TEL_GPU=1` vs always on.
- **Minimal fix:** Gate lines `466-567` in `creator.cc` on `getenv("WGPU_TEL_GPU")` (set by `main.js` only when `telEnabled || memtop`), keeping only the minimal `gdev.lost` + `uncapturederror` listeners and a single frame-present depth counter when `WGPU_BP=1`.
- **Risk:** Low — `telemetry.js` and `ram_top` tests simply set `WGPU_TEL_GPU=1` when `?tel=1` or `?memtop=1`.

---

### P8 — Per-Draw `build_bind_group`: Unconditional `GetBindGroupLayout` on Cache Hits, String Lookups, O(N²) Loops, Heap Vectors
- **Area:** WebGPU Hot Path
- **Confidence:** High
- **Evidence:**
  ```cpp
  // blender/source/blender/gpu/webgpu/webgpu_batch.cc:1258, 1726 (also :2001,2049 & webgpu_backend.hh:282,319,656,675)
  WGPUBindGroupLayout bgl = wgpuRenderPipelineGetBindGroupLayout(pipeline, 0); // JS wrapper alloc EVERY draw!
  WGPUBindGroup bg = ctx->build_bind_group(shader, shader->render_bindings(), bgl, &dyn);
  ...
  wgpuBindGroupLayoutRelease(bgl); // even when build_bind_group hit cache and never touched bgl!
  ```
  ```cpp
  // blender/source/blender/gpu/webgpu/webgpu_context.cc:2276-2675
  std::vector<WGPUBindGroupEntry> entries;                // heap alloc per draw
  struct OwnedViews { std::vector<WGPUTextureView> v; ... } owned_views;
  for (const WgslResourceBinding &b : bindings) {
    ...
    const ShaderInput *in = iface->ubo_get(StringRefNull(b.res_name.c_str())); // string hash per binding per draw!
    // SAMPLER case (:2386-2401): TWO linear scans over bindings + TWO iface->uniform_get()!
  }
  std::vector<bool> view_replaced(entries.size(), false); // heap alloc per draw
  // :2479-2559: TWO O(N^2) nested loops calling iface->uniform_get() & bound_texture_for_binding() again!
  // :2665: getenv("WGPU_LOG_SSBOUSE") called inside per-SSBO loop on EVERY draw!
  ```
- **Why it's slow:** Even on a 99% bind-group cache hit rate:
  1. Every draw and compute dispatch calls `wgpuRenderPipelineGetBindGroupLayout(pipeline, 0)` + `wgpuBindGroupLayoutRelease(bgl)` across the Wasm→JS emdawnwebgpu bridge (comment at `webgpu_context.cc:2681` confirms *"GetBindGroupLayout returns a fresh wrapper each call"*), even though `bgl` is ONLY needed on cache miss!
  2. Every draw heap-allocates `entries`, `view_replaced` (hitting dlmalloc), performs repeated string hash lookups (`iface->ubo_get`/`ssbo_get`/`uniform_get`) for binding names that are constant for the lifetime of the shader, runs multiple O(N²) loops over `bindings`, and calls `getenv("WGPU_LOG_SSBOUSE")` inside the SSBO loop.
- **Expected gain (estimate):** 25–45% reduction in `api_ms` CPU draw overhead (−2–6 ms/frame in dense UI / multi-object scenes / EEVEE).
- **How to measure:** `WGPU_STATS` `api_ms` (`?perf=1`) and `drawtime_win.sh` on dense scene / UI.
- **Minimal fix:** (1) Pre-resolve `int slot` and `int paired_tex_slot` + `bool has_storage_tex` once on `WgslResourceBinding` when building the shader (`webgpu_shader.cc`), skipping texture-vs-storage O(N²) loops entirely when `has_storage_tex == false` (99% of UI/Workbench draws!). (2) Replace heap `std::vector`s with stack-allocated fixed arrays (`WGPUBindGroupEntry entries[64]`, `uint64_t replaced_mask = 0`). (3) Pass `pipeline` (or lazy callback / cached `bgl`) into `build_bind_group` so `GetBindGroupLayout` is ONLY called on cache miss. (4) Cache `getenv("WGPU_LOG_SSBOUSE")` as `static const bool`.
- **Risk:** Low — purely internal to `webgpu_context.{hh,cc}`, `webgpu_shader.{hh,cc}`, `webgpu_batch.cc`; zero behavioral change.

---

### P9 — Per-Draw `wgpuQueueWriteBuffer` for Push Constants & Immediate Mode Instead of Coalesced Staging
- **Area:** WebGPU Hot Path (`writeBuffer` count)
- **Confidence:** High
- **Evidence:**
  ```cpp
  // blender/source/blender/gpu/webgpu/webgpu_shader.cc:1569-1572
  if (!ctx->uniform_arena_alloc(push_const_size_, buf, off)) { return false; }
  wgpu_counted_write(ctx->queue(), buf, off, push_const_data_, push_const_size_); // 1 JS call per draw!
  ```
  ```cpp
  // blender/source/blender/gpu/webgpu/webgpu_immediate.cc:59, 119
  std::vector<uchar> fan(3 * size_t(tri_count) * stride); // heap alloc per TRI_FAN
  ...
  wgpu_counted_write(ctx->queue(), buf, off, data_.data(), buf_size); // 1 JS call per immEnd()!
  ```
- **Why it's slow:** Both `uni_arena_buf_` (push constants) and `WebGPUImmediate::ring_` are linear bump-allocated GPU buffers that never overwrite previously recorded slices before submit. Calling `wgpuQueueWriteBuffer` on every draw crosses Wasm→JS emdawnwebgpu hundreds to 1,500+ times per frame for tiny 16–256 B chunks (each crossing checks growable heap views, creates a `Uint8Array` view, and enters WebGPU queue validation).
- **Expected gain (estimate):** 15–30% reduction in `api_ms` on UI-heavy and multi-object scenes (`WGPU_STATS writes=` drops from 300–1500/frame → ~5–20/frame).
- **How to measure:** `WGPU_STATS writes=` and `api_ms` (`?perf=1`) on Layout / Shading / heavy UI redraws.
- **Minimal fix:** Keep a matching CPU staging `std::vector<uint8_t>` for `uni_arena_buf_` and `WebGPUImmediate::ring_`, `memcpy` into `[off .. off + size)` on draw, and flush the dirty range `[flushed_off .. cur_off)` in a single `wgpuQueueWriteBuffer` inside `WebGPUContext::flush_encoder()` (just before `wgpuCommandEncoderFinish` / `wgpuQueueSubmit`). Also reuse a member `fan_scratch_` vector in `WebGPUImmediate` instead of allocating per `TRI_FAN`.
- **Risk:** Low — queue writes issued right before `wgpuQueueSubmit` execute strictly before the submitted command buffer by WebGPU spec. Must flush before retiring/growing an arena chunk.

---

### P10 — `wm_window_events_process()` Blocks Worker 5 ms (`BLI_time_sleep_precise_us(5000)`) on Every Idle rAF Tick
- **Area:** Event & Input Latency / Idle Wake & Power (T9a)
- **Confidence:** High
- **Evidence:**
  ```cpp
  // blender/source/blender/windowmanager/intern/wm.cc:896
  emscripten_set_main_loop_arg(wm_main_step, C, 0, true); // already rAF-paced!
  ```
  ```cpp
  // blender/source/blender/windowmanager/intern/wm_window.cc:2264-2279
  const int sleep_us_default = 5000;
  int sleep_us = has_event ? 0 : sleep_us_default;
  has_event |= wm_window_timers_process(C, &sleep_us);
  ...
  if ((has_event == false) && (sleep_us != 0) && !(G.f & G_FLAG_EVENT_SIMULATE)) {
    BLI_time_sleep_precise_us(sleep_us); // time.cc:103 -> std::this_thread::sleep_for(5ms) -> Atomics.wait!
  }
  ```
- **Why it's slow:** On desktop, `WM_main()` is a `while(true)` loop so 5 ms sleep prevents 100% idle CPU spin. On web, `wm_main_step` is already invoked once per `requestAnimationFrame` (~16.67 ms). Blocking the worker pthread for **5 ms inside `Atomics.wait`** on every idle rAF tick:
  1. Prevents the worker from draining proxied Emscripten `html5` input callbacks (`mousedown`/`mousemove`/`keydown`) during those 5 ms (30% of every frame window), frequently causing the first input after idle to miss the current frame (+16.7 ms latency).
  2. Keeps the worker thread busy/blocked for 5 ms every 16.67 ms indefinitely on iPad Safari (battery/thermal load + delays rAF completion).
- **Expected gain (estimate):** −5 to −21 ms first-event-after-idle latency; ~30% reduction in idle worker active time / timer wakeups.
- **How to measure:** `window.__WAKE__` (`step_ms`, `step3_ms` in `touch.js:47`) and Chrome/Safari Performance timeline worker thread activity while idle.
- **Minimal fix:** Wrap `BLI_time_sleep_precise_us(sleep_us)` at `wm_window.cc:2277` in `#ifndef __EMSCRIPTEN__`.
- **Risk:** Very low — rAF already paces idle ticks to display refresh; zero spin risk.

---

### P11 — Per-Draw `record_draw` Heap Allocations, 14 Uncached `getenv()` Scans, Redundant Pass State & Imm Padding Hash
- **Area:** WebGPU Hot Path
- **Confidence:** High
- **Evidence:**
  ```cpp
  // blender/source/blender/gpu/webgpu/webgpu_batch.cc:678-796
  std::vector<WGPUVertexBufferLayout> vb_layouts;
  std::vector<std::vector<WGPUVertexAttribute>> vb_attrs; // N+1 heap allocs per draw!
  std::vector<WGPUBuffer> vb_buffers;
  std::vector<const WebGPUVertexBuffer *> vb_src;
  // Uncached getenv() calls on EVERY draw:
  // webgpu_batch.cc:696 (WGPU_LOG_ATTRS), :765 (WGPU_LOG_ATTRS), :823 (WGPU_LOG_POINTS),
  // :1028 (WGPU_TRANSP_NODEPTH), :1032 (WGPU_GP_NODEPTH), :1040 (WGPU_LOG_DRAW),
  // :1058 (WGPU_LOG_STENCIL), :1293 (WGPU_CAP_TEX_SHADER), :1335 (WGPU_CAP_STENCIL),
  // :1357 (WGPU_CAP_SSBO_SHADER), :1403 (WGPU_LOG_RP), :1422 (WGPU_LOG_STENCIL),
  // webgpu_backend.hh:277 (WGPU_LOG_RP), :410 (WGPU_SUM_SHADER)
  // Redundant state on EVERY draw (:1419, :1483-1528, :2022-2038):
  apply_viewport_scissor(pass, fb);                  // SetViewport + SetScissorRect every draw!
  wgpuRenderPassEncoderSetPipeline(pass, pipeline);  // even if unchanged
  wgpuRenderPassEncoderSetBindGroup(pass, 0, bg, ...);
  wgpuRenderPassEncoderSetVertexBuffer(pass, ...);
  // webgpu_batch.cc:1876 (webgpu_immediate_draw still hashes raw struct with padding, unlike :1099 hash_vattr!):
  hash_append(key, &layouts[li].attributes[a], sizeof(WGPUVertexAttribute));
  ```
- **Why it's slow:**
  1. Every draw performs 5–8 `malloc`/`free` calls (`vector<vector<...>>`) hitting `dlmalloc`, plus `iface->attr_get(name)` string hash lookups for every VBO attribute alias.
  2. 14 uncached `getenv()` calls per draw/dispatch linearly scan `environ` (~5,000–8,000 `strncmp` scans/frame at 500 draws — violating `docs/LESSONS.md:62` *"Nikdy nenechávat `getenv` v horkých cestách"*!).
  3. Unconditionally calling `SetViewport`, `SetScissorRect`, `SetPipeline`, `SetBindGroup`, `SetVertexBuffer` on every draw generates 5–10 redundant Wasm→JS emdawnwebgpu calls per draw.
  4. `webgpu_batch.cc:1876` hashes raw `sizeof(WGPUVertexAttribute)` (which has 8 bytes of padding) instead of `hash_vattr`, risking spurious immediate-mode pipeline cache misses (D6).
- **Expected gain (estimate):** 15–30% reduction in `api_ms` per frame.
- **How to measure:** `WGPU_STATS api_ms` (`?perf=1`) and `drawtime_win.sh` + `gst.pipelines_created` (verify zero duplicate imm pipelines).
- **Minimal fix:** (1) Hoist all 14 `getenv()` calls to `static const` flags. (2) Replace heap vectors with stack arrays (`WGPUVertexBufferLayout vb_layouts[17]`, flat `WGPUVertexAttribute vb_attrs[64]`, `WGPUBuffer vb_buffers[17]`). (3) Track `last_pipeline_`, `last_bg_`, `last_dyn_`, `last_vp_`, `last_scissor_`, `last_vb_[]` per active render pass in `WebGPUContext` (reset in `render_pass_ensure`) and skip unchanged WebGPU calls. (4) Use `hash_vattr()` at `webgpu_batch.cc:1876`.
- **Risk:** Low — state tracking resets cleanly on every `render_pass_ensure()`; test with full `regress_all` + `tour`.

---

### P12 — EEVEE Multi-Viewport Shadow Emulation Disabled + `GPG.init(ANY)` Extra GBuffer Clear & `GPU_finish`
- **Area:** WebGPU / EEVEE Rendering
- **Confidence:** High
- **Evidence:**
  ```cpp
  // blender/source/blender/gpu/webgpu/webgpu_backend.hh:117-125, 134-184
  GPG.init(GPU_DEVICE_ANY, GPU_OS_ANY, GPU_DRIVER_ANY, ...); // makes EVERY GPU_type_matches() return true!
  // GCaps.multi_viewport_support never set (defaults false in gpu_capabilities_private.hh:48)
  ```
  ```cpp
  // blender/source/blender/draw/engines/eevee/eevee_shadow.cc:1417-1425
  if (GPU_multi_viewport_support()) { ... }
  else { /* Always render to the largest viewport (4096x4096 = up to 256x overdraw) */ }
  // blender/source/blender/draw/engines/eevee/eevee_gbuffer.hh:195-201
  if (GPU_type_matches(GPU_DEVICE_ATI | GPU_DEVICE_INTEL | GPU_DEVICE_INTEL_UHD, GPU_OS_MAC, GPU_DRIVER_ANY)) {
    header_tx.clear(uint4(0)); // extra standalone clear render pass every deferred pass!
  }
  ```
- **Why it's slow:** Full analysis in `docs/GPU_CAPS_AUDIT.md` (F2, F3): EEVEE shadow rasterization is stuck on the 4096×4096 fallback viewport (up to 256× fragment overdraw) even though WebGPU software `gl_ViewportIndex` emulation is already implemented; and `GPG.init(ANY, ANY, ANY)` accidentally activates Metal ATI/Intel workarounds (extra `header_tx.clear()` pass per deferred pass + `GPU_finish()` in lightprobe baking).
- **Expected gain (estimate):** 4×–16× faster EEVEE shadow updates (PC Rendered/MP with shadows); −1 render pass per deferred frame.
- **How to measure:** `drawtime_win.sh` in EEVEE Rendered with shadows enabled + `WGPU_STATS passes=`.
- **Minimal fix:** Follow `docs/GPU_CAPS_AUDIT.md` P1 plan: set `GCaps.multi_viewport_support = true` (+ add `#ifdef GPU_WEBGPU` NDC scale in `eevee_geom_gsplat.bsl.hh`), fix `GPG.init(GPU_DEVICE_UNKNOWN, GPU_OS_UNIX, GPU_DRIVER_OFFICIAL, ...)`, keep `|| GPU_backend_get_type() == GPU_BACKEND_WEBGPU` in `eevee_film.cc:633` (`use_compute_`), and re-seed `wgsl-cache.json`.
- **Risk:** Medium — invalidates `wgsl-cache.json` hashes (must run full 4-script reseed in both PC & iPad modes, per `GPU_CAPS_AUDIT.md` DANGER table).

---

### P13 — `ovrPatch` (`demo/src/main.js`) Runs Unconditionally on Desktop Chrome Too
- **Area:** JS Side / Shader & Pipeline Compile (H78)
- **Confidence:** High
- **Evidence:**
  ```javascript
  // demo/src/main.js:2838-2888, 2997-3038
  const specCache = new Map();
  P.createShaderModule = function (desc) {
    ...
    if (desc && typeof desc.code === "string") {
      for (const x of desc.code.matchAll(/(\w+)\s*:\s*texture_storage_\w+<(\w+),\s*read_write>/g)) { ... }
    }
  };
  const specialize = (dev, stage) => {
    const key = desc.code + "\0" + JSON.stringify(consts); // retains full WGSL string as Map key!
    if (!mod) {
      const code = desc.code.replace(/(?:@id\((\d+)\)\s*)?override\s+.../, ...);
      mod = origCSM.call(dev, { ...desc, code }); // brand new GPUShaderModule per permutation!
      specCache.set(key, mod);
    }
  };
  // :3016-3021: on EVERY createRenderPipeline:
  dev.pushErrorScope("validation"); const pl = origRP.call(this, d); dev.popErrorScope().then(...);
  // :3038: runs on ALL browsers, not gated on _isWebKit!
  if (!new URLSearchParams(location.search).has("overrides")) { ovrPatch(); ... }
  ```
- **Why it's slow:** Built for Safari's `override` bug (`H14`), yet active on **desktop Chrome** too:
  1. Every pipeline with specialization constants copies and regex-rewrites 50–600 KB WGSL strings and creates a brand-new `GPUShaderModule` per override permutation (forcing Dawn to re-parse/validate the entire module instead of reusing one `GPUShaderModule` with native `constants`).
  2. `specCache` keys on the raw concatenated `desc.code + "\0" + JSON.stringify(consts)`, retaining ~15–25 MB of full WGSL strings forever in worker JS memory (also on iPad!).
  3. Scans every WGSL module with a global regex `matchAll` (test-only check) and wraps every `createRenderPipeline` in `pushErrorScope`/`popErrorScope` Promise allocations.
- **Expected gain (estimate):** 20–40% faster cold Shading/Material Preview pipeline creation on desktop Chrome (`H78` 5–8 s cold stall); −15–25 MB worker JS RAM on both Chrome and iPad (if `specCache` keys by module ID + `consts` instead of raw `desc.code`).
- **How to measure:** `scripts/h78_ws_win.sh` (cold Shading/MP stall ms) and `memtop` (`specCache`, `wgsl_mb`) with `?overrides=1` vs default on Chrome.
- **Minimal fix:** Gate `specialize()` on `isWebKit || sim` (keep only the sparse-target `undefined → null` guard on all browsers); key `specCache` by `(moduleId + "\0" + JSON.stringify(consts))` instead of raw `desc.code`; gate `matchAll` check + `pushErrorScope` on `telEnabled || navigator.webdriver`.
- **Risk:** Low — Chrome Dawn natively supports WGSL `override` constants (`?overrides=1` already exists); verify with `regress_all` on Chrome and `?webkit_sim=1`.

---

### P14 — Always-On `WGPU_PERF="1"` Enables Per-Draw `WebGPUApiTimer`, Periodic `mallinfo()`, and Slow-Frame Console DOM Reflows
- **Area:** WebGPU + JS Main Thread (G7)
- **Confidence:** High
- **Evidence:**
  ```javascript
  // demo/src/main.js:2689
  ENV.WGPU_PERF = "1"; /* cheap; also feeds the memory guard */
  // demo/src/main.js:220-236
  function appendConsoleLine(level, args) {
    ...
    consoleOutput.appendChild(line);
    while (consoleOutput.childElementCount > MAX_CONSOLE_LINES) { consoleOutput.firstElementChild?.remove(); }
    consoleOutput.scrollTop = consoleOutput.scrollHeight; // FORCED SYNCHRONOUS LAYOUT on every log!
  }
  ```
  ```cpp
  // blender/source/blender/gpu/webgpu/webgpu_context.hh:76-92
  /** True when the page was opened with ?perf=1 (ENV.WGPU_PERF); timers cost ~4% otherwise. */
  extern bool g_perf_enabled;
  // blender/source/blender/gpu/webgpu/webgpu_context.cc:1720-1722, 1887, 1893-1914
  if (emscripten_get_now() - s_hb_mallinfo_ms > 500.0) { ... mallinfo().uordblks ... }
  ...
  if (s_frame <= 8 || (s_frame % (g_perf_enabled ? 20 : 60)) == 0 || frame_ms > 25.0) {
    fprintf(stderr, "WGPU_STATS ...");
    webgpu_stat_flush_dump(); // stderr -> main thread -> appendConsoleLine() + 25 regexes in scan()!
  }
  ```
- **Why it's slow:**
  1. Setting `ENV.WGPU_PERF = "1"` unconditionally turns on `WebGPUApiTimer` (`emscripten_get_now()` ×2 per draw/pass/flush — header comment itself notes **~4% overhead**!) and runs `mallinfo()` (linear walk of every dlmalloc chunk) every 30 frames / 1 s on top of the 500 ms `mallinfo()` at line 1722.
  2. Whenever `frame_ms > 25.0` (<40 fps — i.e., **every single frame** during heavy editing/posing on iPad!), C++ prints `WGPU_STATS` + `WGPU_FLUSH_WHY` to `stderr`, proxying 2 strings to the main thread → `appendConsoleLine()` mutates DOM and reads `consoleOutput.scrollHeight` (forced layout reflow even while hidden/offscreen!) → `scan()` runs ~25 regexes per line!
- **Expected gain (estimate):** 4–8% steady-state frame time savings + removes main-thread DOM reflow spikes during <40 fps interaction.
- **How to measure:** `drawtime_win.sh` & `h87_drag_win.sh` with `WGPU_PERF` off vs on; Chrome DevTools Performance "Recalculate Style / Layout" trace during slow frames.
- **Minimal fix:** Decouple memory-guard reporting (`heap_mb` / `MEM_get_memory_in_use()`) from `g_perf_enabled` so `WebGPUApiTimer` only runs with `?perf=1`; gate `WGPU_STATS` per-frame `frame_ms > 25.0` spam to every ≥60 frames (or `?perf=1` / `webdriver`, preserving the 13 tests that parse `WGPU_STATS`); skip `appendConsoleLine()` DOM mutations/scroll when `window.__BGUI__.window` is true (splash hidden).
- **Risk:** Low — verify the 13 tests parsing `WGPU_STATS` still pass (`regress_all`).

---

### P15 — `WebGPUFrameBuffer::clear()` Empty Render Pass & Unconditional `render_pass_end()` on Same-FB Re-Bind
- **Area:** WebGPU / iPad M1 Tile-Based GPU (TBDR)
- **Confidence:** Medium-High
- **Evidence:**
  ```cpp
  // blender/source/blender/gpu/webgpu/webgpu_framebuffer.cc:40-45
  if (ctx) {
    WebGPUContext::get()->render_pass_end(); // ends open pass EVEN IF ctx->active_fb == this!
    ctx->active_fb = this;
  }
  // blender/source/blender/gpu/webgpu/webgpu_framebuffer.cc:94-115, 137
  void WebGPUFrameBuffer::execute_pending_clears() {
    ...
    ctx->render_pass_end();
    ctx->render_pass_ensure(*this); // opens pass with LoadOp_Clear
    ctx->render_pass_end();         // closes EMPTY pass immediately (StoreOp_Store)!
  }
  // blender/source/blender/gpu/webgpu/webgpu_context.cc:1815-1848 (present_backbuffer)
  WGPUBindGroupLayout bgl = wgpuRenderPipelineGetBindGroupLayout(flip_pipe, 0);
  WGPUBindGroup bg = wgpuDeviceCreateBindGroup(device_, &bgd); // recreated every frame!
  ```
- **Why it's slow:** On Apple M1's tile-based deferred renderer (TBDR), ending a render pass flushes tile memory to RAM (`StoreOp_Store`), and opening the next pass reloads all tiles from RAM (`LoadOp_Load`). `clear()` immediately opens+closes an empty pass (forcing a full tile write + reload on the very next draw instead of merging `LoadOp_Clear` into the draw pass), and redundant `GPU_framebuffer_bind(same_fb)` calls split one pass into two. Also `present_backbuffer` allocates/releases a fresh `bgl` + `WGPUBindGroup` every frame despite `backbuffer_color_` only changing on resize.
- **Expected gain (estimate):** 10–25% fewer render passes & reduced tile-memory bandwidth on iPad Air M1.
- **How to measure:** `WGPU_STATS passes=` and `fb_switches=` on Solid / UI / Material Preview (`WGPU_PASSLOG=1`).
- **Minimal fix:** (1) In `WebGPUFrameBuffer::bind()`, skip `render_pass_end()` if `ctx->active_fb == this && !dirty_attachments_ && enabled_srgb_ == enabled_srgb`. (2) Defer `clear()` loadOps until the next draw on `this` OR until a *different* FB binds / `blit_to` / `read` / `submit` runs (flushing pending clears on any texture-aliasing FB before ending). (3) Cache `flip_bg_` in `WebGPUContext` keyed on `backbuffer_color_` view.
- **Risk:** Medium for deferred clears (must flush clear-only alias FBs like Workbench `clear_fb` before another FB binds its texture, per comment at `webgpu_framebuffer.cc:98`); Very low for same-FB guard & `flip_bg_` cache.

---

### P16 — `WebGPUStorageBuf` Zeroed CPU Shadow + Full Upload on Create/`clear()`, Plus `WebGPUTexture::clear` CPU Alloc
- **Area:** WebGPU / Bandwidth & Memory (G3 step 2)
- **Confidence:** High
- **Evidence:**
  ```cpp
  // blender/source/blender/gpu/webgpu/webgpu_storage_buffer.cc:56-79
  if (data_ == nullptr) {
    data_ = MEM_new_zeroed(alloc_size_, "WebGPUStorageBuf"); // even for GPU-only SSBOs!
  }
  ...
  buffer_ = wgpuDeviceCreateBuffer(ctx->device(), &desc);
  if (buffer_) {
    wgpu_counted_write(ctx->queue(), buffer_, 0, data_, alloc_size_); // uploads all zeros!
  }
  // :161-177 clear(uint32_t clear_value): CPU loop filling entire data_ + cow_if_pass_open + writeBuffer!
  ```
  ```cpp
  // blender/source/blender/gpu/webgpu/webgpu_texture.cc:1059-1080
  std::vector<uint8_t> zeros(row * size_t(std::max(h_, 1)) * size_t(depth_or_layers), 0);
  wgpuQueueWriteTexture(ctx->queue(), &dst, zeros.data(), zeros.size(), &layout, &ext);
  ```
- **Why it's slow:** WebGPU guarantees newly created `GPUBuffer`s are zero-initialized by spec, yet `WebGPUStorageBuf::ensure_buffer()` allocates a full zeroed CPU shadow and uploads it over `writeBuffer`. `clear(0)` loops on CPU, triggers COW buffer allocation, and uploads the entire buffer instead of `wgpuCommandEncoderClearBuffer(enc, buffer_, 0, alloc_size_)`. Similarly, `WebGPUTexture::clear()` for 3D / non-renderable textures allocates a full multi-MB `std::vector<uint8_t>` on CPU, fills it, and uploads over `writeTexture` (plus flushes the encoder!).
- **Expected gain (estimate):** 5–15% faster EEVEE/subdiv buffer creation & clears + eliminates `ssbo_gpuonly` CPU RAM duplication on iPad (G3 step 2).
- **How to measure:** `WGPU_SHADOW ssbo_gpuonly=` and `WGPU_STATS writes=` / `write_bytes` in EEVEE & GPU-Subdiv.
- **Minimal fix:** Allocate `WebGPUStorageBuf::data_` lazily ONLY in `update()` (when CPU writes), skip initial `writeBuffer` when `data_ == nullptr`, use `wgpuCommandEncoderClearBuffer` when `clear_value == 0` (outside pass), and for non-zero `clear()` upload via a 64 KB chunk loop or tiny compute fill. For `WebGPUTexture::clear` on 3D/storage textures, reuse a small zero staging buffer or compute fill.
- **Risk:** Low — already outlined as G3 step 2 in `docs/BACKLOG.md:36`. Verify `WebGPUStorageBuf::read()` fallback returns `last_clear_` when `data_ == nullptr`.

---

### P17 — Python & JS Background Polling Storm (12+ Timers Every 0.25–1 s, Recursive OPFS `scandir`, Layout Reads)
- **Area:** JS + Python Main Thread (G7)
- **Confidence:** High
- **Evidence:**
  - `demo/src/main.js:2304-2336`: `_export_watch` every **0.5 s** recursively `os.scandir()` + `stat()` over **5 trees** `('/uploads', 3), ('/tmp', 1), ('/opfs/home', 2), ('/home', 2), (os.getcwd(), 1)` — `/opfs/home` proxies synchronously to the WasmFS OPFS worker (`Atomics.wait` blocking Blender's main thread!).
  - `demo/src/main.js:2551-2571`: `_open_tick` every **0.3 s** scans all `bpy.data.images` (`_pack_uploads`) + checks `is_dirty` + 2× `os.path.exists`.
  - `demo/src/main.js:2295`: `_import_assist` every **0.4 s** walks all windows/areas.
  - `demo/src/main.js:2157-2158, 2486, 2504, 2609`: `_mp_guard` (0.5 s), `_upd_tick` (1 s), `_cjk_tick` (1 s, runs forever for non-CJK!), `_autosave_req` (2 s).
  - `demo/src/main.js:883-898`: stall watcher `setInterval(..., 250)` (4×/sec).
  - `demo/src/mcp.js:198-207`: `setInterval(..., 500)` calling `FS.analyzePath('/tmp/mcp_ctl.json')` even when MCP is disabled!
  - `demo/src/touch.js:49-60, 590-601, 616`: `installWakeProbe` (2 ms `setTimeout` loop on every input after 3 s idle, always on even when `!telEnabled`), `watchTextEdit` (40 ms loop ×24 iterations on EVERY touch tap even in 3D View!), 500 ms keyboard check.
  - `demo/src/touch.js:105-115`: `placeSoft()` calls `canvas.getBoundingClientRect()` on **every `mousemove`** while pointer-locked!
- **Why it's slow:** Every Python timer acquires the Python GIL on Blender's render thread; `_export_watch` blocks that thread waiting on OPFS I/O twice per second; 12+ staggered timers constantly wake both main and worker threads while idle (preventing low-power sleep on iPad and competing with first touch wake).
- **Expected gain (estimate):** Eliminates periodic 2–15 ms main-thread/OPFS/GIL hitches during interaction and substantially lowers idle CPU/battery usage on iPad.
- **How to measure:** Python timer duration logging (`time.perf_counter()` around `_ew_scan` & `_open_tick` with files in `/opfs/home` & `/uploads`) + Chrome DevTools CPU idle wakeup count/sec.
- **Minimal fix:** (1) Trigger export detection from a `bpy.app.handlers.save_post` / explicit operator hook or widen `_export_watch` to 2–3 s and exclude `/opfs/home` unless a file op ran recently. (2) Consolidate `_open_tick` / `_upd_tick` / `_autosave_req` / `_cjk_tick` into one 1 s dispatcher (only polling `/tmp` when a shared atomic flag written by JS is non-zero — zero `os.path.exists` syscalls when idle!). (3) Gate `installWakeProbe` on `telEnabled`, only start `mcp.js` polling after MCP is enabled, skip `watchTextEdit` on viewport drags, and cache `canvasRect` in `touch.js` on `resize` instead of calling `getBoundingClientRect()` per `mousemove`.
- **Risk:** Low — ensure tests driving `/tmp/open_req.txt`, `u4_direct`, `h78_ws`, and `t9a_wake` trigger the shared flag or keep fast polling under `navigator.webdriver`.

---

### P18 — `Manifold` Built Single-Threaded (`-DMANIFOLD_PAR=OFF`), `OpenSubdiv` `-DNO_TBB=1`, and Synchronous `WM_jobs`
- **Area:** Threading / Serial-on-Web Tasks (P-OPS, H78)
- **Confidence:** High (`Manifold`) / Medium (CPU-only `WM_jobs`)
- **Evidence:**
  ```bash
  # scripts/build_manifold.sh:10
  -DMANIFOLD_PAR=OFF # desktop builds Manifold with TBB parallelism!
  # scripts/build_opensubdiv.sh:16
  -DNO_TBB=1
  ```
  ```cpp
  // blender/source/blender/windowmanager/intern/wm_jobs.cc:531-543
  #ifdef __EMSCRIPTEN__
    /* Run the job SYNCHRONOUSLY on the main thread: worker pthreads cannot touch WebGPU... */
    do_job_thread(wm_job);
  #endif
  ```
- **Why it's slow:**
  1. `Manifold` Boolean (`BACKLOG.md:112-113`) runs in 15 ms on 16-core desktop (38 ms on 1 thread) vs **79 ms on web PC** because `-DMANIFOLD_PAR=OFF` compiles out TBB parallelism completely (leaving web 5.3× slower than desktop).
  2. `wm_jobs.cc:531` forces **ALL** `WM_jobs` onto the main thread synchronously — even pure-CPU jobs like `WM_JOB_TYPE_ASSET_LIBRARY_LOAD` / `IMB_thumb_manage` brush thumbnails (1.6 s UI freeze on first Sculpting switch, `H78`), physics baking, and file loading — when only GPU-touching jobs (`RENDER`, `RENDER_PREVIEW`, `COMPOSITE`, `OBJECT_BAKE`, `SHADER_COMPILATION`) actually need the WebGPU thread.
- **Expected gain (estimate):** Enabling `-DMANIFOLD_PAR=ON` (TBB): 2×–3× faster Manifold Boolean on PC (79→~25–35 ms), ~1.5× on iPad (4 threads); allowing CPU-only `WM_jobs` on a worker pthread removes the 1.6 s Sculpting switch UI freeze (`H78`).
- **How to measure:** P-OPS Manifold benchmark (Suzanne vs UV sphere 64×32, ms) + `scripts/h78_sculpt_win.sh` (max main-thread stall ms).
- **Minimal fix:** Build `scripts/build_manifold.sh` with `-DMANIFOLD_PAR=ON` (linking `libtbb.a`, already in `wasm-sysroot`; test with P2 `mimalloc` so TBB threads don't contend on dlmalloc). For `wm_jobs.cc:531`, whitelist pure-CPU `wm_job->job_type` values to use `BLI_threadpool_insert` while keeping GPU job types synchronous.
- **Risk:** Low for `MANIFOLD_PAR=ON` (check `oneTBB` header compatibility in Manifold 3.4.1); Medium for threaded `WM_jobs` (must audit that no whitelisted job calls any `GPU_*` API or WasmFS main-thread-only hook).

---

### P19 — Edit Mode Circle Select Rebuilds Full `BMBVHTree` (`WebOccl`) on Every Pointer Move
- **Area:** Editing Heavy Meshes (G6)
- **Confidence:** High
- **Evidence:**
  ```cpp
  // blender/source/blender/editors/space_view3d/view3d_select.cc:4980-4986 (do_mesh_circle_select)
  #ifdef __EMSCRIPTEN__
    std::optional<WebOccl> web_occ;
    if (!XRAY_FLAG_ENABLED(vc->v3d)) {
      Object *web_ob = vc->obedit;
      web_occ.emplace(vc, Span<Object *>(&web_ob, 1)); // builds + frees full BMBVHTree EVERY move!
      data.occ = &*web_occ;
    }
  #endif
  ```
  ```cpp
  // blender/source/blender/editors/include/ED_mesh_web_occl.hh:65-75
  t.bvh = em ? BKE_bmbvh_new_from_editmesh(em, ..., BMBVH_RESPECT_HIDDEN, nullptr, false) : nullptr;
  ```
- **Why it's slow:** During Circle Select (`C` + drag) in Solid Edit Mode, Blender calls `do_mesh_circle_select` on every pointer move. While the mesh geometry is completely unchanged during the gesture, `WebOccl` constructs and frees a full `BMBVHTree` over every face of the edit mesh 30–60×/sec!
- **Expected gain (estimate):** 5×–20× faster Solid Edit Mode Circle Select drag on 20k–200k-tri meshes.
- **How to measure:** Time `do_mesh_circle_select` across a 30-move drag on a 50k-tri mesh in Solid Edit Mode.
- **Minimal fix:** Cache the `BMBVHTree` for the duration of the modal `VIEW3D_OT_select_circle` gesture (stored in `wmGesture` / `CircleSelect` customdata and freed on modal exit/cancel) or reuse `em->looptris` + key cache by `(em, bm->totface, bm->totvert, depsgraph_update_tag)`.
- **Risk:** Very low — mesh topology/positions cannot change during Circle Select modal execution.

---

### P20 — Pthread Pool Sizing Mismatch (`POOL_N=32` on Desktop/Mac Safari; `POOL_N=8` vs 9+ Consumers on iPad)
- **Area:** Threading / Startup & RAM (G8)
- **Confidence:** High
- **Evidence:**
  ```bash
  # scripts/.link53.sh:160-161
  -sSTACK_SIZE=16777216 -sDEFAULT_PTHREAD_STACK_SIZE=4194304 \
  -sPTHREAD_POOL_SIZE=${POOL:-Module.poolSize??32} -sPTHREAD_POOL_SIZE_STRICT=0
  ```
  ```javascript
  // demo/src/main.js:2509-2513, 2664, 2692
  const _isIpadUA = navigator.maxTouchPoints > 1 && /Macintosh|iPad/.test(navigator.userAgent);
  const POOL_N = parseInt(_qp.get("pool") || (_isIpadUA || _qp.get("ipad") === "1" ? "8" : "32"), 10) || 32;
  const THREADS_N = _qp.has("threads") ? (parseInt(_qp.get("threads"), 10) || 0) : (_isIpadUA || _qp.get("ipad") === "1" ? 4 : 0);
  if (THREADS_N > 0) ENV.OPENIMAGEIO_THREADS = String(THREADS_N);
  ```
- **Why it's slow:**
  1. On desktop and **Mac Safari** (`maxTouchPoints == 0`), `POOL_N` is hardcoded to **32** Web Workers regardless of `navigator.hardwareConcurrency` (e.g., 4× oversubscription on an 8-core laptop!). Pre-spawning 32 workers adds startup latency (instantiating the 125 MB Wasm module across 32 JS realms), reserves `32 × 4 MB = 128 MB` of Wasm stacks, and consumes ~300–500 MB of browser JS VM RAM (and because `THREADS_N = 0`, TBB spawns `hardwareConcurrency - 1` workers while OIIO spawns another `hardwareConcurrency - 1`, never releasing them per `LESSONS.md:67`).
  2. On **iPad** (`POOL_N = 8`, `THREADS_N = 4`), live threads = `1` (PROXY_TO_PTHREAD main) + `1` (WasmFS OPFS) + `3` (TBB workers) + up to `4` (OIIO `OPENIMAGEIO_THREADS=4`) = **9 workers > `POOL_N = 8`**, forcing dynamic worker spawning mid-operation (which requires a main-thread round-trip and stalls if the main thread is busy).
- **Expected gain (estimate):** −0.5–1.5 s desktop/Mac startup time and −250–400 MB browser RAM; eliminates mid-operation worker-spawn hitches on iPad.
- **How to measure:** Startup time (`launch → WGPU_FIRST_CONTENT`) + Chrome Task Manager / `b3j_win.sh` PrivateMemorySize + count `new Worker` calls after boot.
- **Minimal fix:** Cap `THREADS_N` on desktop to `Math.min(navigator.hardwareConcurrency || 8, 12)` (keep `4` on iPad), set `ENV.OPENIMAGEIO_THREADS = String(Math.min(THREADS_N || 4, 2))` (OIIO image I/O rarely needs >2 threads in browser), and set `POOL_N = Math.min((THREADS_N || 8) + 4, 16)` (on iPad: `THREADS_N=4`, `OIIO=2`, `POOL_N=8` leaves 1–2 spare workers with zero dynamic spawns; on desktop 8–12 cores: 12–16 workers instead of 32).
- **Risk:** Low — verify `PTHREAD_POOL_SIZE_STRICT=0` remains as safety net and test Cycles/OpenVDB scaling on 16-core PC (`?threads=` override preserved).

---

### P21 — Link-Time `-O1`, Missing `wasm-opt` in `link_blender_release.sh`, No ThinLTO, and `-sALLOW_MEMORY_GROWTH=1` Cost
- **Area:** Build Flags
- **Confidence:** Medium
- **Evidence:**
  ```bash
  # scripts/.link53.sh:157-159, 186
  -sEXIT_RUNTIME=0 -g2 -O1 \
  -sALLOW_MEMORY_GROWTH=1 -sINITIAL_MEMORY=${INITMEM:-1073741824} -sMAXIMUM_MEMORY=4294967296
  # post-link runs wasm-opt -O2 (line 186), whereas scripts/link_blender_release.sh:143 NEVER runs wasm-opt or strips names!
  ```
- **Why it's slow:**
  1. **Link-time `-O1`:** Emscripten's `-O1` leaves `blender.js` glue unminified (larger parse/eval at startup) and omits `-Wl,-O2` lld optimizations; meanwhile `scripts/link_blender_release.sh` omits `wasm-opt -O2` and `wasm_strip_names.py` altogether (151 MB vs 125 MB wasm).
  2. **No ThinLTO (`-flto=thin`):** Neither Blender nor hot static libs (`libgmp`, `libopenvdb`, `libosdCPU`, `libmanifold`) use ThinLTO, preventing cross-TU inlining of tiny math/mesh/limb helpers across `.a` boundaries.
  3. **`-sALLOW_MEMORY_GROWTH=1` with `-pthread`:** Emits `GROWABLE_HEAP_U8()` / `updateMemoryViews()` checks on every JS↔Wasm memory access (`wgpuQueueWriteBuffer`, `UTF8ToString`, WasmFS) and forces explicit bounds checks in Wasm engines that cannot use fixed-size guard-page trap elision on growable `SharedArrayBuffer`s.
- **Expected gain (estimate):** ThinLTO + `-O3` on hot libs (`bf_blenlib`, `bf_bmesh`, `bf_blenkernel`, `libgmp`, `libopenvdb`): 5–15% CPU throughput; linking JS glue with `-O2` (keeping `wasm-opt` controlled): faster startup parse; fixed-memory build (e.g., 1.5 GB fixed on iPad where Safari Jetsam kills before 2 GB anyway): 3–8% on memory-intensive Wasm/JS ops (estimate; trade-off vs desktop 4 GB growth).
- **How to measure:** `scripts/g2_bench_test.py` + P-OPS benchmark + `blender.js` size & parse ms + `blender.wasm.zst` size.
- **Minimal fix:** (a) Pass `--closure 0 -O2` (or `-Wl,-O2`) at link time and keep `scripts/link_blender_release.sh` synced with `.link53.sh` (`wasm-opt -O2` + name strip). (b) A/B test `-flto=thin` on GMP + OpenVDB + `bf_blenlib`/`bf_bmesh` first (low link RAM vs full LTO). (c) A/B test `-sALLOW_MEMORY_GROWTH=0 -sINITIAL_MEMORY=1610612736` on lean iPad build only (keep growth on desktop PC build).
- **Risk:** Medium — ThinLTO increases link time/RAM; disabling `ALLOW_MEMORY_GROWTH` on iPad hard-caps heap at `INITIAL_MEMORY` (verify OOM tests & large `.blend` opens).

---

### P22 — Uncoalesced Apple Pencil `pointermove` + `PROXY_TO_PTHREAD` Mouse-Event Flood + Uncached `getenv` in `handleKey`
- **Area:** Event & Input Latency
- **Confidence:** High
- **Evidence:**
  ```javascript
  // demo/src/touch.js:360-366
  if (e.pointerType === "pen") {
    ...
    penData(mode === "pen" || mode === "penmodal", e);
    mouse("mousemove", e.clientX, e.clientY, 0, mode === "pen" ? 1 : 0); // NOT coalesced via dragMove()!
    return;
  }
  ```
  ```cpp
  // blender/intern/ghost/intern/GHOST_SystemWeb.cc:280-288, 431-434, 505
  emscripten_set_mousemove_callback(WEB_CANVAS, this, false, web_mouse_cb); // every DOM move proxies main->worker!
  ...
  case EMSCRIPTEN_EVENT_MOUSEMOVE:
    pushEvent(std::unique_ptr<const GHOST_IEvent>(new GHOST_EventCursor(...))); // 1 heap alloc + event per move
  ...
  if (getenv("GHOST_LOG_KEYS")) { // uncached getenv() on every key event!
  ```
- **Why it's slow:** Finger drags were fixed to rAF-coalesce via `dragMove()` (`touch.js:162-173`, fixing 28→56 fps in `nav_perf_win.sh`), **but Apple Pencil `pointermove` (`touch.js:364`) bypasses `dragMove()`** and dispatches a synthetic DOM `MouseEvent` on every raw 120–240 Hz Pencil event! Each `MouseEvent` triggers an Emscripten `html5` main-thread→worker proxy postMessage + `new GHOST_EventCursor`. During heavy Sculpt/Edit/Texture Paint frames (30–60 ms), queued Pencil events pile up and trigger cascading back-to-back redraws with growing lag. Also `GHOST_SystemWeb::handleMouse` pushes consecutive `GHOST_kEventCursorMove` events without coalescing in `GHOST_SystemWeb` (while `penData` atomics are overwritten by the newest sample before older proxied events even run — decoupling pressure/tilt from position!).
- **Expected gain (estimate):** 1.5×–2× smoother Apple Pencil sculpt/paint & heavy-mesh drag (eliminates input-lag backlog); fixes pressure/position skew on Pencil strokes.
- **How to measure:** `scripts/vpaint_pen_win.sh` & Sculpt drag on 100k-tri mesh at 120 Hz synthetic `pointermove` stream (measure FPS + last-move-to-frame-finish tail latency).
- **Minimal fix:** (1) For `pen` hover (`mode !== "pen"`), coalesce via `dragMove()` (1/rAF). For active `pen` strokes (`mode === "pen"`), either bypass DOM `MouseEvent` entirely via a ring buffer in shared Wasm memory (`blender_web_pen_sample(x, y, pressure, xtilt, ytilt)`) drained once per `processEvents()` (like `blender_web_touch_nav`, zero `PROXY_TO_PTHREAD` hops and exact per-sample pressure/tilt!) or coalesce duplicate move positions per rAF. (2) Cache `getenv("GHOST_LOG_KEYS")` as `static const bool`.
- **Risk:** Low — active sculpt/paint strokes should keep intermediate sub-frame samples in the ring buffer (for smooth curves) while skipping redundant `EventCursor`s when `mode !== "pen"` or when `(x,y)` unchanged.

---

## Appendix A — Build Flag Matrix (Verified from Source)

| Component | Build Script / File | `-O` Level | `-msimd128` | Exceptions | Threading | Asserts / Debug |
|---|---|---|---|---|---|---|
| **Deps common** | `scripts/dep_common.sh:25,53` | `-O2` (`Release`) | **YES** | JS `-fexceptions` | `-pthread` | `-DNDEBUG` |
| **OpenVDB 13.0** | `scripts/build_openvdb.sh` | `-O2` | **YES** | JS `-fexceptions` | TBB (`-pthread`) | `-DNDEBUG` |
| **GMP 6.3.0** | `scripts/build_gmp.sh:15` | `-O2` (`--host=none`, 32-bit limbs, `--disable-assembly`) | **YES** | JS `-fexceptions` | `-pthread` | no explicit `-DNDEBUG` |
| **OpenSubdiv 3.7** | `scripts/build_opensubdiv.sh:15-19` | `-O2` | **YES** | JS `-fexceptions` | **`-DNO_TBB=1`** (`-DNO_OMP=1`) | `-DNDEBUG` |
| **Manifold 3.4.1** | `scripts/build_manifold.sh:9-11` | `-O2` | **YES** | JS `-fexceptions` | **`-DMANIFOLD_PAR=OFF`** | `-DNDEBUG` |
| **oneTBB 2022.3** | `scripts/build_tbb.sh:9-15` | `-O2` | **YES** | JS `-fexceptions` | pthreads (`TBBMALLOC_BUILD=ON`, proxy `OFF`) | `-DNDEBUG` |
| **Blender 5.3.1** | `Makefile:116,149-156` + `cmake/blender-wasm-cache.cmake` | `-O2` (Emscripten `Release`) | **NO** | JS `-fexceptions` | TBB (`WITH_TBB=ON`, `WITH_TBB_MALLOC_PROXY=OFF`) | `WITH_ASSERT_RELEASE=OFF` (`NDEBUG` set) |
| **Final link (`.link53.sh`)** | `scripts/.link53.sh:156-187` | Link `-O1 -g2`, post-link `wasm-opt -O2` + name strip | n/a | JS `-fexceptions` | `dlmalloc` (default), `POOL_N=8/32`, `ALLOW_MEMORY_GROWTH=1` | `-sASSERTIONS=0` (G2 done) |
| **Final link (`link_blender_release.sh`)** | `scripts/link_blender_release.sh:141-161` | Link `-O1 -g2`, **NO `wasm-opt`**, **NO name strip** | n/a | JS `-fexceptions` | `dlmalloc` (default), `POOL_N=8/32`, `ALLOW_MEMORY_GROWTH=1` | `-sASSERTIONS=0` |

## Appendix B — Verified Non-Issues (Do Not Re-Investigate)
- **G2 `-sASSERTIONS` & Blender `BLI_assert`:** Already disabled in release builds (`.link53.sh:169` defaults `ASSERT=0`; `CMakeLists.txt:786` defaults `WITH_ASSERT_RELEASE=OFF` → `-DNDEBUG` active).
- **G3 Step 1 VBO re-upload bug:** Already fixed in `webgpu_vertex_buffer.cc:134-137` (`flag &= ~GPU_VERTBUF_DATA_DIRTY`), cutting Object/Edit redraw from 140–253 MB/frame → ~1 MB/frame.
- **`GHOST_WindowWeb::getState()` sync `MAIN_THREAD_EM_ASM_INT`:** Verified NOT in per-frame draw loop (`wm_draw.cc:2038` is `#ifdef WIN32`; callers in `wm_window.cc` are only window create/resize/fullscreen/raise).
- **OpenVDB threading:** Already proven parallel on web (`--threads 1`: 3836 ms vs default: 560 ms = 6.8× speedup, `BACKLOG.md:114`). Its 5.6× single-thread gap vs desktop is codegen (`-fexceptions` JS `invoke_*` + `-O2`, P4), not serialization.
- **`WebGPUContext::read_small_sync` / `map_read_sync`:** Guarded off by default (`WGPU_SYNC_READ` unset) and latches `s_dead = true` after first failure (`webgpu_context.cc:2882-2928`); no per-frame blocking readbacks occur during normal viewport rendering.
