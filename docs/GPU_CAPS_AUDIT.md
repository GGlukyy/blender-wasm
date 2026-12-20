# GPU Backend Type & `GCaps` Audit (`wasm32` / WebGPU / Blender 5.3.1)

Read-only source audit of `GGlukyy/blender` @ `a7504de90fee104fe531f34e7bb1ada509252db5` (Blender 5.3.1 fork with WebGPU backend) and `GGlukyy/blender-wasm` @ `master`.
Related prior trace: `docs/H87_ANALYSIS.md`.

---

## Executive Summary & Blast-Radius Risk Flags

Three root defects silently disable, degrade, or misroute features across the web build:

1. **`GPU_backend_get_type()` omits `WITH_WEBGPU_BACKEND`** (`source/blender/gpu/intern/gpu_context.cc:633-655`) → unconditionally returns `GPU_BACKEND_NONE` (and `GPU_backend_get_name()` returns `"None"`).
2. **`WebGPUBackend::init_resources()` hardcodes static `GCaps`** (`source/blender/gpu/webgpu/webgpu_backend.hh:134-184`) instead of querying `Module["preinitializedWebGPUDevice"].limits` (already copied in `source/creator/creator.cc:421-449`), and leaves Blender 5.3's `GCaps.multi_viewport_support` at default `false`. Several caps are **2×–8× too low** (disabling GPU subdiv, breaking 8K safe texture checks, capping Hair/EEVEE SSBOs); two caps (`max_textures=32`, `max_images=16`) are **too high** vs real per-stage limits (`16` samplers / `8` storage textures).
3. **`WebGPUBackend()` calls `GPG.init(GPU_DEVICE_ANY, GPU_OS_ANY, GPU_DRIVER_ANY, ...)`** (`webgpu_backend.hh:117-125`). Because `GPU_DEVICE_ANY=0xff`, `GPU_OS_ANY=0xff00`, `GPU_DRIVER_ANY=0xff0000`, the bitmask check `(GPG.device & device) && (GPG.os & os) && (GPG.driver & driver)` in `gpu_platform.cc:180-181` evaluates **`true` for EVERY `GPU_type_matches()` call in Blender** (matching ATI, Intel, Apple, NVIDIA, Win, Mac, Unix simultaneously!).

### DANGER FLAGS — What Can CRASH, Assert, Break Rendering, or Invalidate `wgsl-cache.json`

| Trigger | Site (`file:line`) | Risk if Changed Naively | Safe Guard Required |
|---|---|---|---|
| Returning `GPU_BACKEND_WEBGPU` | `gpu/intern/gpu_shader.cc:168-182` (`standard_defines`) | **ASSERT / CACHE BREAK:** Currently hits `default: BLI_assert_msg(false, ...)` (assert-crashes debug builds). If you emit `#define GPU_WEBGPU\n` here, it **invalidates all 231+ pre-seeded WGSL hashes** in `demo/public/wgsl-cache.json` (`webgpu_shader.cc:417` already emits `#define GPU_WEBGPU`). | Add `case GPU_BACKEND_WEBGPU: break;` (zero new bytes emitted). |
| Returning `GPU_BACKEND_WEBGPU` | `python/gpu/gpu_py_platform.cc:291` | **WRONG API RESULT:** Switch has no `GPU_BACKEND_WEBGPU` case → falls through to `"UNKNOWN"` (and `-Wswitch` warning). | Add `case GPU_BACKEND_WEBGPU: backend = "WEBGPU"; break;`. |
| Returning `GPU_BACKEND_WEBGPU` | `intern/cycles/blender/display_driver.cpp:615,642` (PC build `WITH_CYCLES=ON`) | **`-Wswitch` warning** (falls through safely to `GraphicsInteropDevice::NONE`; no crash). | Add `case blender::GPU_BACKEND_WEBGPU:` next to `GPU_BACKEND_NONE`. |
| Returning `GPU_BACKEND_WEBGPU` | `blenkernel/intern/subdiv_modifier.cc:93` + `wm_files.cc:559` | **BROKEN MESH RENDERING** if enabled before H87 blockers B1 (`intern/opensubdiv` patch basis) + B2 (`WebGPUIndexBuf::ensure_buffer` with `data_==nullptr`) are fixed (`H87_ANALYSIS.md:85-89`). | Land H87 P1–P5 together; keep `wm_files.cc:559` until B1+B2 land. |
| Fixing `GPG.init(GPU_DEVICE_ANY, GPU_OS_ANY, ...)` | `draw/engines/eevee/eevee_film.cc:633-637` | **RENDER FAILURE / UNTESTED PATH ON SAFARI:** Today `GPU_type_matches(INTEL, MAC, ANY)` accidentally returns `true`, forcing `use_compute_ = true` (`FILM_COMP` + `FILM_COPY`). Fixing `GPG.init` flips viewport EEVEE to `FILM_FRAG`, which binds **7–8 storage images (3 `read_write`) in the FRAGMENT stage** (risks `maxStorageTexturesInFragmentStage` validation failure) and misses `wgsl-cache.json`. | Explicitly keep `GPU_backend_get_type() == GPU_BACKEND_WEBGPU` in `use_compute_` unless `FILM_FRAG` is verified on Chrome + iPad Safari and re-seeded. |
| Fixing `GPG.init(GPU_DEVICE_ANY, GPU_OS_ANY, ...)` | `gpu/intern/gpu_shader.cc:145-166` | **WGSL CACHE INVALIDATION:** Today `GPG.init` accidentally injects `#define GPU_ATI\n` + `#define OS_WIN\n` into every shader. Changing `GPG.device`/`GPG.os` changes `standard_defines()` text → **invalidates all hashes in `demo/public/wgsl-cache.json`**. | Re-run full WGSL seed union (`wgsl_seed` + `tour` + `journey`) in same release, or guard `standard_defines()` during transition. |
| Enabling `GCaps.multi_viewport_support = true` | `draw/engines/eevee/shaders/eevee_geom_gsplat.bsl.hh:40,56` | **WRONG SHADOWS FOR GSPLAT + CACHE SHIFT:** `eevee_geom_{mesh,curves,pointcloud}.bsl.hh` have `#ifdef GPU_WEBGPU` NDC viewport scaling, but `eevee_geom_gsplat.bsl.hh` does not. Also flips compilation constant `use_multi_viewport` in `eevee_shader.cc:756` → shadow shaders need re-seeding. | Add `#ifdef GPU_WEBGPU` NDC scale to `eevee_geom_gsplat.bsl.hh` + re-seed `wgsl-cache.json`. |
| Raising `GCaps.max_storage_buffer_size` to `1 GiB` | `draw/engines/eevee/eevee_lightprobe_volume.cc:1202-1215` | **iPAD JETSAM OOM:** Because `GCaps.mem_stats_support == false`, `IrradianceBake` relies solely on `GPU_max_storage_buffer_size()` to cap surfel allocation (1 GiB single buffer kills iPad Safari tab). | Query real `maxStorageBufferBindingSize`, clamp on iPad/web (e.g. `<= 256 MiB` or `512 MiB` budget). |

---

## Ranked Findings (20 Findings, Highest User Impact First)

### F1 — GPU Subdivision Silently Disabled (`GPU_BACKEND_NONE` + `max_compute_shader_storage_blocks = 8 < 12`)
- **Impact:** Performance (3.4×–7× slower Pose drag: 17 fps PC / 8 fps iPad vs 58 fps; H87) + Missing Feature
- **Confidence:** High
- **Locations:** `source/blender/gpu/intern/gpu_context.cc:633-655`, `source/blender/gpu/webgpu/webgpu_backend.hh:172`, `source/blender/blenkernel/intern/subdiv_modifier.cc:91-102`, `source/blender/windowmanager/intern/wm_files.cc:556-560`
- **Code:**
  ```cpp
  // source/blender/blenkernel/intern/subdiv_modifier.cc:91-100
  static bool is_subdivision_evaluation_possible_on_gpu() {
    if (GPU_backend_get_type() == GPU_BACKEND_NONE) { return false; }
    if (GPU_max_compute_shader_storage_blocks() < MAX_GPU_SUBDIV_SSBOS) { return false; } // 8 < 12
    return true;
  }
  ```
- **Today vs After Fix:** Both gates fail (plus `wm_files.cc:559` clears `USER_GPU_FLAG_SUBDIVISION_EVALUATION`). Every interactive Subsurf evaluation runs CPU OpenSubdiv (`MOD_subsurf.cc:243`, 42–84 ms/frame). Real devices expose `maxStorageBuffersPerShaderStage = 16` (Chrome) / `44` (iPad Air M1 Safari), `>= 12`.
- **Minimal Fix:** Add `#ifdef WITH_WEBGPU_BACKEND` branch in `GPU_backend_get_type()`, populate `GCaps.max_compute_shader_storage_blocks` from `Module["preinitializedWebGPUDevice"].limits.maxStorageBuffersPerShaderStage` (clamped to `WEBGPU_MAX_SSBO = 32`), plus H87 patches P2/P3/P5 (`docs/H87_ANALYSIS.md:357-453`).

### F2 — EEVEE Multi-Viewport Shadow Emulation Silently Disabled (`GCaps.multi_viewport_support == false`)
- **Impact:** Performance (up to **256×** shadow fragment overdraw on every EEVEE shadow update)
- **Confidence:** High
- **Locations:** `source/blender/gpu/intern/gpu_capabilities_private.hh:48`, `source/blender/gpu/webgpu/webgpu_backend.hh:134-184`, `source/blender/draw/engines/eevee/eevee_shadow.cc:1094,1417-1430`, `source/blender/draw/engines/eevee/shaders/eevee_shadow_tilemap_finalize.bsl.hh:112-114`, `source/blender/gpu/webgpu/webgpu_batch.cc:304-313`, `source/blender/draw/engines/eevee/shaders/eevee_geom_{mesh,curves,pointcloud}.bsl.hh`, `eevee_surf_shadow.bsl.hh:110-120`
- **Code:**
  ```cpp
  // source/blender/draw/engines/eevee/eevee_shadow.cc:1094 & 1417-1425
  sub.push_constant("use_multi_viewport", GPU_multi_viewport_support());
  ...
  if (GPU_multi_viewport_support()) {
    GPU_framebuffer_multi_viewports_set(render_fb_, reinterpret_cast<int (*)[4]>(multi_viewports_.data()));
  } else {
    /* Fallback for GPU's that do not support multiViewport. Always render to the largest viewport.
     * This spawns a lot more fragment shaders... */
    GPU_framebuffer_viewport_set(render_fb_, largest_viewport.x, largest_viewport.y, largest_viewport.z, largest_viewport.w);
  }
  ```
  ```glsl
  // source/blender/draw/engines/eevee/shaders/eevee_shadow_tilemap_finalize.bsl.hh:112-114
  int viewport_index = viewport_select(rect_max - rect_min);
  viewport_index = srt.use_multi_viewport ? viewport_index : SHADOW_TILEMAP_LOD;
  ```
- **Today vs After Fix:** The WebGPU backend already implements full software `gl_ViewportIndex` emulation (`webgpu_batch.cc:304` `if (fb->multi_viewport())`, `webgpu_framebuffer.hh:114`, `webgpu_shader.cc:432`, `#ifdef GPU_WEBGPU` NDC scale in `eevee_geom_{mesh,curves,pointcloud}.bsl.hh` + fragment clip in `eevee_surf_shadow.bsl.hh:116`). Because Blender 5.3 added `GCaps.multi_viewport_support` (default `false`) and `webgpu_backend.hh` never sets it `true`, `eevee_shadow_tilemap_finalize` always forces `viewport_index = SHADOW_TILEMAP_LOD` (16×16 tiles = 4096×4096), `fb->multi_viewport()` is dead code, and `vp_scale` in `eevee_geom_*.bsl.hh` is permanently `1.0f`. Enabling it restores tight 1×1/2×2/4×4 tile viewports (256×256–1024×1024).
- **Minimal Fix:** Set `GCaps.multi_viewport_support = true;` in `webgpu_backend.hh:init_resources()`, port the 6-line `#ifdef GPU_WEBGPU` NDC scale block from `eevee_geom_mesh.bsl.hh:107-119` into `eevee_geom_gsplat.bsl.hh`, and re-seed `wgsl-cache.json`.

### F3 — `GPG.init(GPU_DEVICE_ANY, GPU_OS_ANY, GPU_DRIVER_ANY)` Makes Every `GPU_type_matches()` Return `true`
- **Impact:** Visual bug (Planar Probe stale radiance) + Performance (extra GBuffer clear pass, extra EEVEE Film pass, extra `GPU_finish` in light bake) + Wrong shader macros + Wrong Python device type + **HIGH RISK if fixed naively**
- **Confidence:** High
- **Locations:** `source/blender/gpu/webgpu/webgpu_backend.hh:117-125`, `source/blender/gpu/intern/gpu_platform.cc:169-182`, `source/blender/gpu/GPU_platform.hh:25-51`
- **Code:**
  ```cpp
  // source/blender/gpu/webgpu/webgpu_backend.hh:117-125
  GPG.init(GPU_DEVICE_ANY, GPU_OS_ANY, GPU_DRIVER_ANY, GPU_SUPPORT_LEVEL_SUPPORTED,
           GPU_BACKEND_WEBGPU, "WebGPU", "", "", GPU_ARCHITECTURE_IMR);
  // source/blender/gpu/intern/gpu_platform.cc:180-181
  return (GPG.device & device) && (GPG.os & os) && (GPG.driver & driver) && (GPG.backend & backend);
  ```
- **Exact Downstream Effects Today (all verified):**
  - **F3a — `draw/engines/eevee/eevee_gbuffer.hh:195-201` (Visual + Perf):** Matches `GPU_type_matches(ATI | INTEL | INTEL_UHD, MAC, ANY)` → runs Metal ATI/Intel workaround (`header_tx.clear(uint4(0)); GPU_framebuffer_bind(gbuffer_fb); return;`). Consequences: (1) extra standalone clear render pass for `header_tx` on every deferred pass; (2) returns before `GPU_framebuffer_bind_ex` so `clear_combined = true` in `PlanarProbePipeline::render` (`eevee_pipeline.cc:1724`) is **silently ignored** (planar reflection probe radiance never cleared); (3) skips `GPU_framebuffer_clear_stencil` (`eevee_gbuffer.hh:203-208`). Note: `WebGPUFrameBuffer::attachment_set_loadstore_op` (`webgpu_framebuffer.cc:164-175`) already supports `GPU_LOADACTION_CLEAR` cleanly.
  - **F3b — `draw/engines/eevee/eevee_film.cc:633-637` (Perf + DANGER):** Matches `GPU_type_matches(INTEL, MAC, ANY)` → forces `use_compute_ = true` in EEVEE viewport, running 2 passes (`FILM_COMP` + `FILM_COPY`) instead of 1 (`FILM_FRAG`). **DANGER:** `FILM_FRAG` (`eevee_film.bsl.hh:166-178,1331`) binds 7–8 storage textures (3 `read_write`) in the fragment stage and is untested/unseeded on WebGPU. Keep `use_compute_` `true` for `GPU_BACKEND_WEBGPU` when fixing `GPG.init` until `FILM_FRAG` is explicitly validated on Chrome + iPad.
  - **F3c — `draw/engines/eevee/eevee_lightprobe_volume.cc:1288-1293` (Perf):** Matches `GPU_type_matches(ANY, MAC, ANY)` → executes `GPU_finish()` after shadow render during Irradiance Volume baking.
  - **F3d — `gpu/intern/gpu_shader.cc:145-166` (Shader Macros + Cache Risk):** Emits `#define GPU_ATI\n` and `#define OS_WIN\n` into every WebGPU shader. No shader triggers a broken branch today (`OS_WIN` is only combined with `GPU_INTEL` in `eevee_ray_tile.bsl.hh:133`, skipped because `else if` stops at `GPU_ATI`), **but changing `GPG.init` removes both lines and invalidates all `wgsl-cache.json` hashes**.
  - **F3e — `python/gpu/gpu_py_platform.cc:252` & `windowmanager/intern/wm_platform_support.cc:85`:** `gpu.platform.device_type_get()` always returns `"APPLE"` (even on Windows NVIDIA/AMD/Intel PCs); platform support doc URL hardcodes `intel.html`.
- **Minimal Fix:** Change `GPG.init` in `webgpu_backend.hh:117-119` to `GPU_DEVICE_UNKNOWN, GPU_OS_UNIX, GPU_DRIVER_OFFICIAL` (or detect actual vendor from `adapter.info.vendor`), add `|| GPU_backend_get_type() == GPU_BACKEND_WEBGPU` to `eevee_film.cc:633` (`use_compute_`), and re-seed `wgsl-cache.json`.

### F4 — `GCaps.max_texture_size = 8192` Is 2× Lower Than Chrome/iPad (`16384`), Breaking 8K Textures & 8K HDRIs
- **Impact:** Visual quality (downscaling) + Performance (Image Editor slow path) + Missing Feature (>8K F12 render rejected)
- **Confidence:** High
- **Locations:** `source/blender/gpu/webgpu/webgpu_backend.hh:151`, `source/blender/gpu/intern/gpu_capabilities.cc:49-60`, `source/blender/blenkernel/intern/image_gpu.cc:146,151,638-640`, `source/blender/draw/engines/image/image_instance.hh:106-117`, `source/blender/imbuf/intern/util_gpu.cc:463-489`, `source/blender/draw/engines/eevee/eevee_film.cc:397-409`, `source/blender/editors/sculpt_paint/mesh/paint_image_proj.cc:6601`, `source/blender/blenfont/intern/blf_glyph.cc:1528`, `source/blender/compositor/cached_resources/intern/ocio_color_space_conversion_shader.cc:78`
- **Code:**
  ```cpp
  // source/blender/gpu/intern/gpu_capabilities.cc:56-60
  bool GPU_is_safe_texture_size(int width, int height) {
    const int max_texture_size = GPU_max_texture_size();
    return size_t(width) * height <= size_t(max_texture_size) * max_texture_size / 4;
  }
  ```
- **Today vs After Fix:** With `max_texture_size = 8192`, `GPU_is_safe_texture_size` caps safe area at `8192² / 4 = 16,777,216 px` (`4096×4096`). Any **8K texture (8192×8192)** or **8K HDRI (8192×4096 = 33.5M px)** fails `GPU_is_safe_texture_size()`:
  1. Image Editor (`image_instance.hh:106`) falls back from `ImageSpaceDrawingMode` to slower CPU-tiled `ScreenSpaceDrawingMode`.
  2. `image_gpu_texture_fits_full_resolution()` (`image_gpu.cc:638`) returns `false`.
  3. Any texture >8192 px (16K HDRIs, large UDIMs) is silently downscaled (`util_gpu.cc:463`) and skips compressed DDS upload (`util_gpu.cc:486`).
  4. EEVEE F12 render >8192 px fails with `"Required render size ... is larger than reported texture size limit (8192px)"` and collapses output to `4×4` (`eevee_film.cc:405`).
  Both Chrome desktop and iPad Air M1 Safari expose `maxTextureDimension2D = 16384` (copied in `creator.cc:429`).
- **Minimal Fix:** Query `Module["preinitializedWebGPUDevice"].limits.maxTextureDimension2D` in `webgpu_backend.hh:init_resources()` (fallback `8192`). *(Note: `webgpu_context.cc:3125` already caps canvas presentation strips to `min(maxTextureDimension2D, 1024)` separately for iPad RAM.)*

### F5 — `GCaps.max_textures = 32` Exceeds Real `maxSamplersPerShaderStage` (`16`) → Silent Pipeline Failure on Texture-Heavy Materials
- **Impact:** Visual / Missing Feature (black/invisible material with `WGPU_UNCAPTURED` error instead of graceful EEVEE limit error)
- **Confidence:** High
- **Locations:** `source/blender/gpu/webgpu/webgpu_backend.hh:157`, `source/blender/gpu/webgpu/webgpu_shader.cc:1109-1117`, `source/blender/draw/engines/eevee/eevee_shader.cc:703-715,1501-1510`, `source/blender/gpu/intern/gpu_pass.cc:337-348`
- **Code:**
  ```cpp
  // source/blender/gpu/webgpu/webgpu_backend.hh:157
  GCaps.max_textures = 32; /* Blender slot space (bind tables are 32-wide) */
  // source/blender/draw/engines/eevee/eevee_shader.cc:708 & gpu_pass.cc:347
  if (next_sampler >= GPU_max_textures()) { sampler_overflow_ = true; return -1; }
  return samplers_len <= GPU_max_textures();
  ```
- **Today vs After Fix:** `webgpu_shader.cc:1109-1117` emits **one `sampler` binding per GLSL `sampler2D`**. Both Chrome desktop (Dawn D3D12/Metal/Vulkan) and iPad Safari (Apple Metal) cap `maxSamplersPerShaderStage` at **`16`** (WebGPU baseline `maxSampledTexturesPerShaderStage` is also `16`; iPad Safari exposes `44` sampled textures but only `16` samplers). Because `GCaps.max_textures = 32` is hardcoded above `16`, materials whose engine + Image Texture samplers exceed 16 pass `eevee_shader.cc:708` and `gpu_pass.cc:347`, then fail `wgpuDeviceCreateRenderPipeline` with an uncaptured WebGPU validation error.
- **Minimal Fix:** Query `min(limits.maxSampledTexturesPerShaderStage, limits.maxSamplersPerShaderStage, WEBGPU_MAX_TEX)` in `init_resources()` for `GCaps.max_textures` (keep `WEBGPU_MAX_TEX = 32` for internal sparse slot indexing; `reserve_sampler_slot` at `eevee_shader.cc:682` does not clamp against `GPU_max_textures()`, only `get_next_sampler` / `gpu_pass_validate` do — verify max EEVEE internal+material count fits `16` on standard PBR materials before clamping, or share samplers in `webgpu_shader.cc` to unlock all 32/44 sampled textures).

### F6 — `RE_PreviewRender` Skips `GPU_render_begin()` / `GPU_render_end()` (No `ctx->submit()`)
- **Impact:** Visual / Stale or Delayed Material, World, Texture & Shader-Node Previews
- **Confidence:** High
- **Locations:** `source/blender/render/intern/pipeline.cc:2960-2993`, `source/blender/gpu/webgpu/webgpu_backend.hh:722-730`, `source/blender/editors/render/render_preview.cc:1305`, `source/blender/editors/space_node/node_shader_preview.cc:639`
- **Code:**
  ```cpp
  // source/blender/render/intern/pipeline.cc:2960-2966, 2989-2992
  void RE_PreviewRender(Render *re, Main *bmain, Scene *sce) {
    const bool use_gpu = GPU_backend_get_type() != GPU_BACKEND_NONE;
    if (use_gpu) { GPU_render_begin(); }
    ...
    if (use_gpu) { GPU_render_end(); }
  }
  ```
- **Today vs After Fix:** Because `GPU_backend_get_type()` returns `GPU_BACKEND_NONE`, `use_gpu` is `false`. `GPU_render_end()` (`WebGPUBackend::render_end()` at `webgpu_backend.hh:723-730`) calls `ctx->submit()`. Skipping it leaves preview render commands unsubmitted in the encoder until some unrelated redraw flushes it. Returning `GPU_BACKEND_WEBGPU` automatically enables the GPU render boundary (safe — `render_begin` is a no-op, `render_end` calls `ctx->submit()`).
- **Minimal Fix:** Fixed automatically by adding `GPU_BACKEND_WEBGPU` to `GPU_backend_get_type()`.

### F7 — `GCaps.max_storage_buffer_size = 128 MiB` Is 8× Lower Than Chrome/iPad (`1 GiB`)
- **Impact:** Missing Feature on large scenes (Irradiance Volume bake refused; per-vertex Motion Blur disabled >8.38M verts)
- **Confidence:** High
- **Locations:** `source/blender/gpu/webgpu/webgpu_backend.hh:174`, `source/creator/creator.cc:427,438`, `source/blender/draw/engines/eevee/eevee_lightprobe_volume.cc:1202-1228`, `source/blender/draw/engines/eevee/eevee_velocity.cc:254-264`
- **Code:**
  ```cpp
  // source/blender/draw/engines/eevee/eevee_velocity.cc:254-257
  if (GPU_max_storage_buffer_size() < dst_ofs * sizeof(float) * 4) {
    inst_.info_append_i18n("Error: Could not allocate velocity geometry buffer. Only object and camera velocities will be used.");
  // source/blender/draw/engines/eevee/eevee_lightprobe_volume.cc:1202,1216
  size_t max_size = GPU_max_storage_buffer_size();
  if (required_mem > max_size) { inst_.info_append_i18n("Cannot allocate enough video memory to bake..."); }
  ```
- **Today vs After Fix:** Real Chrome desktop and iPad Air M1 Safari (`STATUS.md:2673`, `main.js:2813`) report `maxStorageBufferBindingSize = 1 GiB` (`1073741824`). Hardcoding `128 MiB` blocks surfel bakes >128 MiB and disables deforming-mesh motion blur above 8.38M vertices. **iPad OOM Caveat:** Because `GCaps.mem_stats_support == false`, `eevee_lightprobe_volume.cc:1203` has no free-VRAM guard — exposing raw 1 GiB on iPad risks Jetsam tab kill on huge surfel bakes.
- **Minimal Fix:** Read `limits.maxStorageBufferBindingSize` from `Module["preinitializedWebGPUDevice"]` (honoring `WGPU_CAP_MAX_SSBO`), clamped to e.g. `min(limit, 512 MiB)` (or `256 MiB` on mobile/iPad).

### F8 — `GCaps.max_buffer_texture_size = 1 << 23` (8.38M Texels) Is 8× Lower Than Chrome/iPad (`67.1M`)
- **Impact:** Visual / Missing Feature (Hair & Curves silently truncated at 8.38M segments)
- **Confidence:** High
- **Locations:** `source/blender/gpu/webgpu/webgpu_backend.hh:156`, `source/blender/draw/intern/draw_cache_impl_curves.cc:931-938`
- **Code:**
  ```cpp
  // source/blender/draw/intern/draw_cache_impl_curves.cc:931-938
  uint32_t texel_buffer_limit = GPU_max_buffer_texture_size();
  int64_t segment_limit = std::min(int64_t(texel_buffer_limit), int64_t(INT_MAX));
  if (segment_count > segment_limit) { segment_count = segment_limit; r_over_limit = true; }
  r_over_limit = false; // (upstream bug: suppresses viewport overflow warning!)
  ```
- **Today vs After Fix:** Texel buffers are emulated via SSBOs (max 16 B/texel for `float4`, `webgpu_shader.cc:1090`). Hardcoded `1 << 23` assumes `128 MiB / 16 B`, 8× smaller than real `1 GiB / 16 B = 67,108,864` texels on Chrome/iPad.
- **Minimal Fix:** Derive dynamically: `GCaps.max_buffer_texture_size = uint32_t(std::min<uint64_t>(GCaps.max_storage_buffer_size / 16, UINT32_MAX));`.

### F9 — `gpu_shader.cc:168-182` (`standard_defines`) Hits Debug Assert & Risks `wgsl-cache.json` Hash Break
- **Impact:** Crash (debug builds assert) + Perf risk (full cold Tint recompile on iPad if define text changes)
- **Confidence:** High
- **Locations:** `source/blender/gpu/intern/gpu_shader.cc:168-182`, `source/blender/gpu/webgpu/webgpu_shader.cc:417`
- **Code:**
  ```cpp
  // source/blender/gpu/intern/gpu_shader.cc:168-182
  GPUBackendType backend = GPU_backend_get_type();
  switch (backend) {
    case GPU_BACKEND_OPENGL: sources.append("#define GPU_OPENGL\n"); break;
    case GPU_BACKEND_METAL:  sources.append("#define GPU_METAL\n");  break;
    case GPU_BACKEND_VULKAN: sources.append("#define GPU_VULKAN\n"); break;
    default: BLI_assert_msg(false, "Invalid GPU Backend Type"); break;
  }
  ```
- **Today vs After Fix:** Hits `default:` on every shader compile (only survives because release links strip `BLI_assert_msg`). Adding `case GPU_BACKEND_WEBGPU: break;` silences the assert without shifting `wgsl-cache.json` keys (`webgpu_glsl_patch()` already injects `#define GPU_WEBGPU\n`).
- **Minimal Fix:** Add `case GPU_BACKEND_WEBGPU: break;` in `gpu_shader.cc:179`.

### F10 — Python `gpu.platform.backend_type_get()` & `GPU_backend_get_name()` Return `"NONE"` / `"UNKNOWN"`
- **Impact:** Broken Python API (`gpu.platform`), System Info export, and add-on backend detection
- **Confidence:** High
- **Locations:** `source/blender/python/gpu/gpu_py_platform.cc:286-312`, `source/blender/gpu/intern/gpu_context.cc:657-660`, `source/blender/windowmanager/intern/wm_platform_support.cc:115,126`, `scripts/modules/_bpy_internal/system_info/text_generate_runtime.py:197`, `url_prefill_runtime.py:43`
- **Code:**
  ```cpp
  // source/blender/python/gpu/gpu_py_platform.cc:290-310
  const char *backend = "UNKNOWN";
  switch (GPU_backend_get_type()) {
    case GPU_BACKEND_VULKAN: backend = "VULKAN"; break;
    case GPU_BACKEND_METAL:  backend = "METAL";  break;
    case GPU_BACKEND_NONE:   backend = "NONE";   break;
    case GPU_BACKEND_OPENGL: backend = "OPENGL"; break;
    case GPU_BACKEND_ANY: break;
  }
  ```
- **Today vs After Fix:** Today `gpu.platform.backend_type_get()` returns `"NONE"`, `GPU_backend_get_name()` returns `"None"`, and `wm_platform_support.cc:126` sets `backend_detected = false`. If `GPU_backend_get_type()` returns `GPU_BACKEND_WEBGPU` without patching `gpu_py_platform.cc`, it falls through to `"UNKNOWN"`.
- **Minimal Fix:** Add `case GPU_BACKEND_WEBGPU: backend = "WEBGPU"; break;` at `gpu_py_platform.cc:308`.

### F11 — Preferences → System → Display Graphics Shows Empty Backend Dropdown & Permanent Restart Warning
- **Impact:** UX / UI bug in Preferences
- **Confidence:** High
- **Locations:** `source/blender/makesdna/DNA_userdef_types.h:211-221`, `source/blender/makesrna/intern/rna_userdef.cc:211-213,1660-1690`, `scripts/startup/bl_ui/space_userpref.py:768-775`, `source/blender/gpu/intern/gpu_context.cc:494-525`, `source/blender/windowmanager/intern/wm_files.cc:525`
- **Code:**
  ```python
  # scripts/startup/bl_ui/space_userpref.py:768-775
  col.prop(system, "gpu_backend", text="Backend")
  if system.gpu_backend != gpu.platform.backend_type_get():
      layout.label(text="A restart of Blender is required", icon='STATUS_INFO')
  ```
- **Today vs After Fix:** `DNA_userdef_types.h:220` defaults `U.gpu_backend = USER_GPU_BACKEND_VULKAN`. Because `WITH_OPENGL_BACKEND`/`WITH_METAL_BACKEND`/`WITH_VULKAN_BACKEND` are all `OFF`, `rna_preference_gpu_backend_itemf` (`rna_userdef.cc:1660-1690`) emits **0 enum items**, `system.gpu_backend` never matches `backend_type_get()`, and `"A restart of Blender is required"` is shown permanently. Also `wm_files.cc:525` overrides detection with `VULKAN` on every boot, setting `G_FLAG_GPU_BACKEND_FALLBACK` (`gpu_context.cc:524`, popup already suppressed at `wm_window.cc:2461`).
- **Minimal Fix:** Add `USER_GPU_BACKEND_WEBGPU = 1 << 4` (`USER_GPU_BACKEND_DEFAULT = USER_GPU_BACKEND_WEBGPU` under `#ifdef __EMSCRIPTEN__` / `WITH_WEBGPU_BACKEND`) + `{GPU_BACKEND_WEBGPU, "WEBGPU", 0, "WebGPU", "Use WebGPU backend"}` in `rna_userdef.cc:214` and `#ifndef WITH_WEBGPU_BACKEND` filter at `1683` (note: do not change `DNA_userdef_types.h` struct size/alignment — enum is `short`, adding an enumerator has zero SDNA layout impact!).

### F12 — `GCaps.max_images = 16` Is 2× Higher Than Chrome/iPad (`8`) and 4× Higher Than WebGPU Baseline (`4`)
- **Impact:** API inaccuracy / WebGPU validation error for Python scripts reading `gpu.capabilities.max_images_get()`
- **Confidence:** High
- **Locations:** `source/blender/gpu/webgpu/webgpu_backend.hh:158`, `source/creator/creator.cc:421`, `source/blender/python/gpu/gpu_py_capabilities.cc:139`
- **Code:**
  ```cpp
  // source/blender/gpu/webgpu/webgpu_backend.hh:158
  GCaps.max_images = 16; /* Blender slot space */
  ```
- **Today vs After Fix:** No C++ engine checks `GPU_max_images()`; only Python `gpu.capabilities.max_images_get()` reads it. Real Chrome desktop & iPad Safari cap `maxStorageTexturesPerShaderStage` at `8` (baseline `4`).
- **Minimal Fix:** Query `std::min(limits.maxStorageTexturesPerShaderStage, WEBGPU_MAX_IMAGE)` in `init_resources()` (fallback `4`).

### F13 — `GCaps.max_texture_layers = 256` Is 8× Lower Than Chrome/iPad (`2048`)
- **Impact:** API inaccuracy (Python `gpu.capabilities.max_texture_layers_get()` reports 256 vs real 2048)
- **Confidence:** High
- **Locations:** `source/blender/gpu/webgpu/webgpu_backend.hh:153`, `source/creator/creator.cc:429`, `source/blender/python/gpu/gpu_py_capabilities.cc:54`
- **Today vs After Fix:** `creator.cc:429` copies `maxTextureArrayLayers` (`2048` on Chrome desktop & iPad Safari), but `webgpu_backend.hh:153` hardcodes `256`. Currently only Python `gpu.capabilities.max_texture_layers_get()` reads it (`webgpu_texture.cc` does not clamp to `GCaps.max_texture_layers`).
- **Minimal Fix:** Query `limits.maxTextureArrayLayers` in `init_resources()` (fallback `256`).

### F14 — `GCaps.use_main_context_workaround = true` & `max_parallel_compilations = 0` Serialize Shaders, F12 & Lightcache Bakes
- **Impact:** Performance / UX (main-thread stall on unseeded shader compile; UI frozen during Irradiance Volume bake)
- **Confidence:** High
- **Locations:** `source/blender/gpu/webgpu/webgpu_backend.hh:141,176,182-183`, `source/blender/gpu/intern/gpu_shader.cc:1061`, `source/blender/draw/intern/draw_gpu_context.cc:296,318`, `source/blender/draw/engines/eevee/eevee_lightcache.cc:99,206,233,268`
- **Code:**
  ```cpp
  // source/blender/gpu/webgpu/webgpu_backend.hh:141,176
  GCaps.use_main_context_workaround = true;
  GCaps.max_parallel_compilations = 0; /* synchronous main-thread compilation */
  ```
- **Today vs After Fix:** Intentional while WebGPU device handles aren't shared across worker pthreads (`webgpu_backend.hh:136-140`). Disables `ShaderCompiler::compilation_worker_` (`gpu_shader.cc:1061`), forces F12/preview draws onto `GPU_context_main_lock()` (`draw_gpu_context.cc:296`), and runs `eevee_lightcache.cc` synchronously on the main thread. Do **not** flip to `false` without cross-thread WebGPU device/queue synchronization.
- **Minimal Fix:** Keep `true` for now; mitigate shader hitches via WGSL seed cache (`demo/public/wgsl-cache.json`).

### F15 — `GCaps.use_hq_normals_workaround = true` Doubles Mesh/Curve/Volume Normal VBO Memory
- **Impact:** Memory (iPad shared-RAM pressure: 8 B `Snorm16x4` vs 4 B `I10` per corner)
- **Confidence:** High
- **Locations:** `source/blender/gpu/webgpu/webgpu_backend.hh:144`, `source/blender/gpu/webgpu/webgpu_batch.cc:95-99`, `source/blender/draw/intern/draw_cache_extract_mesh.cc:223`, `source/blender/draw/engines/overlay/overlay_mesh.hh:155`, `overlay_curve.hh:113`, `draw_cache_impl_curve.cc:540`, `draw_cache_impl_volume.cc:149`
- **Today vs After Fix:** Mandatory today because WebGPU has no `Snorm10_10_10_2` vertex format (`webgpu_batch.cc:95-99`). Removing it without shader-side `uint32` bitfield unpacking corrupts all normals.
- **Minimal Fix:** Keep `true` (status quo); only revisit if iPad RAM profiling (G3) requires halving normal VBO bytes via shader unpacking.

### F16 — `GCaps.max_work_group_size = {256, 256, 64}` & `max_shader_storage_buffer_bindings = 8` & `max_batch_* = 1<<24` Hardcoded Low
- **Impact:** Low-Medium (Python API accuracy + future-proofing)
- **Confidence:** High
- **Locations:** `source/blender/gpu/webgpu/webgpu_backend.hh:162-164,167-168,171`, `source/creator/creator.cc:422,424-425`, `source/blender/python/gpu/gpu_py_capabilities.cc:189,205,385`
- **Today vs After Fix:** Real Chrome desktop & iPad Safari report `maxComputeWorkgroupSizeX/Y/Z = {1024, 1024, 64}` (4× higher in X/Y), `maxStorageBuffersPerShaderStage = 16 / 44`, and `INT_MAX` batch counts (Metal/Vulkan set `1<<31` / `INT_MAX`). None of these 3 currently gate C++ engine paths (`GPU_max_shader_storage_buffer_bindings()` has 0 C++ callers; `GPU_max_work_group_size` and `GPU_max_batch_*` are Python-only), but they misreport hardware limits to Python add-ons.
- **Minimal Fix:** Query `maxComputeWorkgroupSizeX/Y/Z` and `maxStorageBuffersPerShaderStage` from `device.limits` in `init_resources()`; raise `max_batch_indices`/`max_batch_vertices` to `INT_MAX` (or `1 << 30`).

### F17 — `GCaps.max_uniform_buffer_size`, `max_texture_3d_size`, `max_work_group_count` Hardcoded Instead of Queried
- **Impact:** Low (correct on baseline adapters; inaccurate on adapters with higher UBO/3D limits or lower non-standard limits)
- **Confidence:** High
- **Locations:** `source/blender/gpu/webgpu/webgpu_backend.hh:152,159-161,173`, `source/creator/creator.cc:426-429`, `source/blender/gpu/intern/gpu_uniform_buffer.cc:331`, `source/blender/draw/engines/eevee/eevee_volume.cc:44`, `source/blender/gpu/intern/gpu_index_buffer.cc:245`, `source/blender/draw/intern/draw_cache_impl_subdivision.cc:954,977`
- **Today vs After Fix:** `creator.cc:426-429` already requests `maxUniformBufferBindingSize`, `maxTextureDimension3D`, `maxComputeWorkgroupsPerDimension`, yet `init_resources()` ignores them. Notably, if a complex node graph UBO exceeds `65536 B`, `gpu_uniform_buffer.cc:331` returns `nullptr` even on adapters exposing a larger `maxUniformBufferBindingSize`. Also note `creator.cc:421-430` does **not** request `maxVertexAttributes`, `maxInterStageShaderVariables`, or `minStorageBufferOffsetAlignment`, leaving the device at WebGPU defaults (`16`, `16` vars = 64 floats, `256` B).
- **Minimal Fix:** Read all copied limits from `Module["preinitializedWebGPUDevice"].limits` in a single `EM_ASM` helper in `init_resources()`.

### F18 — `workbench_engine.cc:594` & `render_opengl.cc:410` Omit `GPU_BACKEND_WEBGPU` from Per-Sample `GPU_flush()` (Mitigated by `render_step`)
- **Impact:** Low (currently mitigated — verified safe)
- **Confidence:** High
- **Locations:** `source/blender/draw/engines/workbench/workbench_engine.cc:594-597`, `source/blender/editors/render/render_opengl.cc:410-413`, `source/blender/gpu/webgpu/webgpu_backend.hh:731-740`
- **Code:**
  ```cpp
  // workbench_engine.cc:594-597 (identical pattern in render_opengl.cc:410-413)
  if (ELEM(GPU_backend_get_type(), GPU_BACKEND_METAL, GPU_BACKEND_VULKAN)) { GPU_flush(); }
  GPU_render_step();
  ```
- **Today vs After Fix:** Both skip `GPU_flush()` for `NONE` and `WEBGPU`, **but** the very next line calls `GPU_render_step()`, and `WebGPUBackend::render_step()` (`webgpu_backend.hh:731-740`) already calls `ctx->submit()`. Adding `GPU_BACKEND_WEBGPU` to `ELEM(...)` would issue a redundant double-submit per sample — **leave unchanged**.
- **Minimal Fix:** None needed (keep `render_step()` doing the single per-sample submit).

### F19 — Missing `case GPU_BACKEND_WEBGPU:` in Exhaustive Switches (`Cycles`, `Hydra`, `creator_args.cc`)
- **Impact:** Low (`-Wswitch` compiler warnings; `--gpu-backend webgpu` CLI option unsupported)
- **Confidence:** High
- **Locations:** `intern/cycles/blender/display_driver.cpp:615-629,642-655`, `source/blender/render/hydra/engine.cc:42-57`, `source/creator/creator_args.cc:1695-1716`
- **Today vs After Fix:** `display_driver.cpp` (compiled in PC full build with `WITH_CYCLES=ON`) switches on `GPU_backend_get_type()` without `GPU_BACKEND_WEBGPU` (falls through safely to `GraphicsInteropDevice::NONE` — Cycles web uploads on main thread via `#ifdef __EMSCRIPTEN__` at line 540). `hydra/engine.cc` is disabled (`WITH_HYDRA=OFF`). `creator_args.cc` rejects `--gpu-backend webgpu`.
- **Minimal Fix:** Add `case blender::GPU_BACKEND_WEBGPU:` alongside `GPU_BACKEND_NONE` in `display_driver.cpp:625,652` (and `hydra/engine.cc:52`).

### F20 — Latent / Already-Mitigated Caps & Checks (`minimum_per_vertex_stride`, `srgb_write_view_support`, `result.cc` TexturePool, UBO vec3 packing)
- **Impact:** Low (no current failure; documented to prevent future regressions)
- **Confidence:** High
- **Details:**
  - `GCaps.minimum_per_vertex_stride` defaults to `1` (`gpu_capabilities_private.hh:73`), whereas WebGPU requires 4-byte `arrayStride` alignment (like Metal's `4`). Currently **0 callers** read `GPU_minimum_per_vertex_stride()` in C++, so harmless today; set to `4` for accuracy.
  - `GCaps.srgb_write_direct_support` & `srgb_write_view_support` are both `false`. Bypassed by `#ifdef __EMSCRIPTEN__` forcing `use_compute_shaders = false` in `gpu_texture_mipmap.cc:341-348` (uses WebGPU render-pass downsampler). If compute mipmaps are ever enabled, set `srgb_write_view_support = true` (WebGPU supports `rgba8unorm` views on `rgba8unorm-srgb`, not direct sRGB storage writes).
  - `compositor/intern/result.cc:877,982` bypasses `TexturePool` only for `GPU_BACKEND_VULKAN`; WebGPU uses `WebGPUTexturePool` (`webgpu_backend.hh:690`), which works.
  - `gpu/intern/gpu_uniform_buffer.cc:81,231` disables scalar-after-vec3 packing only for `GPU_BACKEND_METAL`; WebGPU uses GLSL std140 → SPIR-V → WGSL where `vec3<f32>` (`size=12, align=16`) + `f32` (`offset=12`) packs validly, so `WEBGPU` stays on the fast packed path.
  - `draw/intern/mesh_extractors/extract_mesh_corner_gpu.cc:118`: `#ifdef __EMSCRIPTEN__` comment explicitly notes `GPU_backend_get_type()` doesn't know WebGPU; forces CPU corner gather for point-sprite CPU shadow (unrelated to `GPU_backend_get_type()` flip).

---

## Appendix A — Exhaustive Backend-Type & `GPU_type_matches*` Caller Inventory

Excludes `source/blender/gpu/tests/` unit tests and `opengl/` / `vulkan/` / `metal/` backend-internal files (not compiled on web).

### A.1 Every Caller of `GPU_backend_get_type()` and `GPU_backend_get_name()`

| File:Line | What It Decides | Web Today (`NONE`) | If Returns `WEBGPU` | WebGPU Support / Action |
|---|---|---|---|---|
| `blenkernel/intern/subdiv_modifier.cc:93` | Gate for GPU subdivision (`!= NONE`) | Returns `false` → CPU subdiv | Passes to SSBO cap check (`>= 12`) | **YES** (with H87 P1–P5) |
| `render/intern/pipeline.cc:2963` | `RE_PreviewRender` GPU render boundary (`!= NONE`) | `false` → skips `GPU_render_begin/end` (no `ctx->submit()`) | `true` → calls `render_begin/end` (`submit()`) | **YES** (fixes F6) |
| `gpu/intern/gpu_shader.cc:168` | `standard_defines()` backend macro switch | Hits `default:` (`BLI_assert_msg(false)`) | Hits `default:` unless case added | **MUST ADD** `case GPU_BACKEND_WEBGPU: break;` (F9) |
| `python/gpu/gpu_py_platform.cc:291` | `gpu.platform.backend_type_get()` string | Returns `"NONE"` | Returns `"UNKNOWN"` unless case added | **MUST ADD** `case GPU_BACKEND_WEBGPU: backend = "WEBGPU";` (F10) |
| `gpu/intern/gpu_context.cc:659` | `GPU_backend_get_name()` | Returns `"None"` | Returns `"WebGPU"` (`gpu_context.cc:466` already handles it!) | **YES** |
| `windowmanager/intern/wm_platform_support.cc:115,126` | Log backend name & `backend_detected = != NONE` | Logs `"None"`, `backend_detected = false` | Logs `"WebGPU"`, `backend_detected = true` | **YES** |
| `draw/engines/workbench/workbench_engine.cc:594` | Per-sample `GPU_flush()` for Metal/Vulkan | Skips `GPU_flush()`; calls `GPU_render_step()` | Same (still skips `GPU_flush()`) | **Leave as-is** (`render_step()` already submits, F18) |
| `editors/render/render_opengl.cc:410` | Per-frame `GPU_flush()` for Metal/Vulkan | Skips `GPU_flush()`; calls `GPU_render_step(true)` | Same | **Leave as-is** (`render_step()` already submits, F18) |
| `draw/engines/compositor/compositor_engine.cc:389,409` | `#if defined(__APPLE__)` Metal `GPU_flush`/`GPU_finish` | Not compiled on wasm (`__APPLE__` undef) | Unchanged | N/A |
| `draw/engines/eevee/eevee_instance.cc:789` | OpenGL subprocess shader compile hint (`== OPENGL`) | `false` (no hint) | `false` (unchanged) | N/A (OpenGL-only) |
| `draw/intern/draw_context.cc:2223` | `DRW_custom_pipeline_end` `GPU_finish()` (`== OPENGL`) | `false` | `false` (unchanged) | N/A (OpenGL thread-race workaround) |
| `windowmanager/intern/wm_playanim.cc:867` | Metal `GPU_flush()` before swap (`== METAL`) | `false` (playanim subprocess unused on web) | `false` (unchanged) | N/A |
| `windowmanager/xr/intern/wm_xr.cc:75` | OpenXR graphics binding switch | `WITH_XR_OPENXR=OFF` | Unchanged | N/A |
| `intern/cycles/blender/display_driver.cpp:615,642` | Cycles GPU interop device type switch | `NONE` → `GraphicsInteropDevice::NONE` | Falls through to `NONE` (`-Wswitch`) | **Add** `case GPU_BACKEND_WEBGPU:` next to `NONE` (F19) |
| `intern/opensubdiv/internal/evaluator/gpu_vertex_buffer_wrapper.hh:66` | `use_update_sub = != VULKAN` | `true` (`GPU_vertbuf_update_sub`) | `true` (unchanged) | **YES** (`WebGPUVertBuf::update_sub` works) |
| `gpu/intern/gpu_shader_builtin.cc:275,281` | Skip builtin warm-up on OpenGL debug/subprocess | `false` (runs warm-up) | `false` (unchanged) | **YES** |
| `gpu/intern/gpu_pass.cc:173` | Material shader optimization pass (`== METAL`) | `false` | `false` (unchanged) | N/A (Metal-only heuristic) |
| `gpu/intern/gpu_uniform_buffer.cc:81,231` | Disable scalar-after-vec3 UBO packing (`== METAL`) | `false` (packs std140) | `false` (unchanged) | **YES** (WGSL supports std140 vec3+scalar) |
| `gpu/intern/gpu_shader_create_info.cc:873` | Skip `metal_backend_only_` shaders (`!= METAL`) | Skips Metal-only shaders | Same | **YES** |
| `imbuf/opencolorio/intern/gpu_shader_binder.cc:502` | `#define in ""` workaround (`== METAL`) | `false` | `false` (unchanged) | N/A (`WITH_OPENCOLORIO=OFF`, Metal-only) |
| `compositor/intern/result.cc:877,982` | Bypass `TexturePool` for 1×1 textures (`== VULKAN`) | `false` (uses `WebGPUTexturePool`) | `false` (unchanged) | **YES** (`WebGPUTexturePool` works) |
| `render/hydra/engine.cc:42,80` & `render_task_delegate.cc:316` | Hydra Hgi / OpenGL VAO | `WITH_HYDRA=OFF` | Unchanged | N/A (add case for `-Wswitch` hygiene) |

### A.2 Every Caller of `GPU_backend_type_selection_get()` & `GPU_BACKEND_*` Config

| File:Line | What It Decides | Web Today | WebGPU Support / Action |
|---|---|---|---|
| `gpu/intern/gpu_context.cc:489,494-528` | Detects supported backend (`WEBGPU` at line 508) | Succeeds via fallback from `U.gpu_backend=VULKAN` → sets `G_FLAG_GPU_BACKEND_FALLBACK` | Fix `USER_GPU_BACKEND_DEFAULT` (F11) |
| `gpu/intern/gpu_context.cc:677-698` | `ghost_context_type()` for `GPUSecondaryContext` | Returns `GHOST_kDrawingContextTypeNone` (`case GPU_BACKEND_WEBGPU` present) | **YES** |
| `windowmanager/intern/wm_window.cc:1021,2423-2457,3716` | Window/offscreen GHOST context type | `GPU_BACKEND_WEBGPU` → `GHOST_kDrawingContextTypeNone` | **YES** |
| `windowmanager/intern/wm_playanim.cc:1710` | Playanim window context type | Unused on web (`wm_ghost_drawing_context_type`) | **YES** |
| `makesdna/DNA_userdef_types.h:211-221` | `UserDef.gpu_backend` default | `USER_GPU_BACKEND_VULKAN` (no `WEBGPU` enum) | Add `USER_GPU_BACKEND_WEBGPU` (F11) |
| `makesrna/intern/rna_userdef.cc:211-213,1660-1690` | Preferences Backend dropdown items | Empty dropdown (0 items) | Add `WEBGPU` item (F11) |
| `creator/creator_args.cc:1695-1716` | `--gpu-backend <name>` CLI parser | Only accepts `opengl`/`vulkan`/`metal` | Optional: add `webgpu` (F19) |
| `blenloader/intern/versioning_userdef.cc:863-870,1413,1801` | Resets incompatible saved `gpu_backend` to default | Resets to `USER_GPU_BACKEND_DEFAULT` (`VULKAN`) | Fixed once `USER_GPU_BACKEND_DEFAULT` is `WEBGPU` (F11) |

### A.3 Every Caller of `GPU_type_matches()` / `GPU_type_matches_ex()` (Outside GL/VK/MTL Backends)

*Key fact: `webgpu_backend.hh:117-125` initializes `GPG` with `device=GPU_DEVICE_ANY`, `os=GPU_OS_ANY`, `driver=GPU_DRIVER_ANY`, `backend=GPU_BACKEND_WEBGPU`. Therefore:*
- *Every `GPU_type_matches(...)` (which passes `backend=GPU_BACKEND_ANY`) currently returns **`TRUE`**!*
- *Every `GPU_type_matches_ex(..., GPU_BACKEND_OPENGL | METAL | VULKAN)` returns **`FALSE`** (because `GPG.backend` IS `GPU_BACKEND_WEBGPU`).*

| File:Line | Condition | Today (`GPG = ANY/ANY/ANY/WEBGPU`) | If `GPG` Fixed (`UNKNOWN/UNIX/OFFICIAL/WEBGPU`) | Impact / Action |
|---|---|---|---|---|
| `draw/engines/eevee/eevee_gbuffer.hh:195` | `GPU_type_matches(ATI\|INTEL\|INTEL_UHD, MAC, ANY)` | **`TRUE` (BUG!)** — Metal ATI/Intel workaround: extra `header_tx.clear()`, skips `clear_combined=true` (`PlanarProbePipeline`) & stencil clear | `FALSE` → uses normal `GPU_framebuffer_bind_ex` + stencil clear | **FIX** (F3a) |
| `draw/engines/eevee/eevee_film.cc:634` | `GPU_type_matches(INTEL, MAC, ANY)` | **`TRUE` (ACCIDENTAL)** — forces `use_compute_=true` (`FILM_COMP`+`FILM_COPY`) | **`FALSE` (DANGER!)** → switches to untested `FILM_FRAG` (7–8 frag storage images) | **GUARD:** add `\|\| GPU_backend_get_type() == GPU_BACKEND_WEBGPU` to `use_compute_` (F3b) |
| `draw/engines/eevee/eevee_lightprobe_volume.cc:1288` | `GPU_type_matches(ANY, MAC, ANY)` | **`TRUE` (BUG!)** — calls `GPU_finish()` during irradiance bake | `FALSE` (skips Mac sync workaround) | **FIX** (F3c) |
| `gpu/intern/gpu_shader.cc:145-166` | `GPU_type_matches(ATI/NVIDIA/INTEL/APPLE, ...)` & `OS_WIN/MAC/UNIX` | **`TRUE` on first `if`s!** Emits `#define GPU_ATI\n` & `#define OS_WIN\n` into every shader | Emits `#define OS_UNIX\n` (no `GPU_ATI`, no `OS_WIN`) → **shifts all `wgsl-cache.json` hashes** | **RE-SEED CACHE** when fixing `GPG.init` (F3d) |
| `python/gpu/gpu_py_platform.cc:252-270` | `GPU_type_matches(APPLE/NVIDIA/ATI/INTEL/SOFTWARE/QUALCOMM, ...)` | **`TRUE` at line 252!** Always returns `"APPLE"` even on Windows/NVIDIA PC | Returns `"UNKNOWN"` (or real vendor if parsed from `adapter.info.vendor`) | **FIX** (F3e) |
| `windowmanager/intern/wm_platform_support.cc:85-93,183` | Vendor doc URL (`intel.html` / `nvidia.html` / `amd.html`) | **`TRUE` at line 85** (`intel.html`) | Falls through to `unknown.html` | Low impact (F3e) |
| `draw/engines/eevee/eevee_instance.cc:791-793` | Guarded by `GPU_backend_get_type() == GPU_BACKEND_OPENGL` | Short-circuited `FALSE` | `FALSE` | Benign |
| `intern/cycles/blender/display_driver.cpp:545` | `GPU_type_matches_ex(NVIDIA, MAC, ANY, ANY)` | Under `#else` of `#ifdef __EMSCRIPTEN__` (not compiled on web) | Not compiled on web | Benign |
| `windowmanager/xr/intern/wm_xr.cc:115` | Under `#ifdef WIN32` | Not compiled on web | Not compiled on web | Benign |
| `draw/engines/eevee/eevee_view.cc:199` | `GPU_type_matches_ex(..., GPU_BACKEND_OPENGL)` | `FALSE` | `FALSE` | Benign |
| `draw/engines/eevee/eevee_depth_of_field.cc:584,743` | `GPU_type_matches_ex(..., GPU_BACKEND_OPENGL)` | `FALSE` | `FALSE` | Benign |
| `draw/engines/eevee/eevee_film.cc:635` | `GPU_type_matches_ex(..., GPU_BACKEND_VULKAN)` | `FALSE` | `FALSE` | Benign |
| `draw/intern/draw_context.cc:1405` | `GPU_type_matches_ex(..., GPU_BACKEND_OPENGL)` | `FALSE` | `FALSE` | Benign |
| `editors/screen/screen_draw.cc:164` | `GPU_type_matches_ex(..., GPU_BACKEND_OPENGL)` | `FALSE` | `FALSE` | Benign |
| `editors/screen/area.cc:4372` | `GPU_type_matches_ex(..., GPU_BACKEND_OPENGL)` | `FALSE` | `FALSE` | Benign |
| `gpu/intern/gpu_index_buffer.cc:54,344` | `#ifdef __APPLE__` + `GPU_type_matches_ex(..., GPU_BACKEND_METAL)` | Not compiled on web | Not compiled on web | Benign |

### A.4 Python `gpu.platform` Callers (`scripts/`)

| File:Line | Usage | Today | After Fix |
|---|---|---|---|
| `scripts/startup/bl_ui/space_userpref.py:771,774,778` | `backend_type_get() == 'VULKAN'`, restart warning check, Qualcomm warning | Restart warning always shown (`'VULKAN' != 'NONE'`) | Clean once F10+F11 land |
| `scripts/startup/bl_ui/properties_render.py:85` | `backend_type_get() == 'OPENGL'` HDR notice | `False` → `"HDR display not supported"` | Same (accurate) |
| `scripts/startup/bl_operators/screen_play_rendered_anim.py:198` | Passes `--gpu-backend <lower>` to internal player | Skipped (`'NONE'`); external subprocess N/A on web | If `WEBGPU`, passes `--gpu-backend webgpu` (N/A on web) |
| `scripts/modules/_bpy_internal/system_info/text_generate_runtime.py:193-197` | Help → Save System Info | Reports `device_type: 'APPLE'`, `backend_type: 'NONE'` | Accurate `'WEBGPU'` + real/unknown device |
| `scripts/modules/_bpy_internal/system_info/url_prefill_runtime.py:38-43` | Help → Report a Bug prefill | Reports `NONE` | Accurate `'WEBGPU'` |

---

## Appendix B — Exhaustive `GPUCapabilities` (`GCaps`) Matrix vs Real WebGPU Limits

Sources for real limits:
- `source/creator/creator.cc:421-449` (`wantLimits` copied from `adapter.limits` into `Module["preinitializedWebGPUDevice"]`)
- `demo/src/main.js:2811-2833` (measured Safari caps from 234 Mac/iPad telemetry sessions + `InFragmentStage`/`InVertexStage` forwarding)
- `docs/STATUS.md:2673` (real iPad Air M1, iPadOS 26.5 Safari: `maxStorageBuffersPerShaderStage=44`, `maxBufferSize=1 GiB`, `maxStorageBufferBindingSize=1 GiB`, `maxBindGroups=11`)
- WebGPU 1.0 spec baseline defaults (for limits not requested in `creator.cc` or constrained adapters)

| `GCaps` Field (`gpu_capabilities_private.hh`) | Current WebGPU Value (`webgpu_backend.hh`) | `creator.cc` Copies Limit? | WebGPU Spec Min | Chrome Desktop (Dawn) | iPad Air M1 Safari 26.5 | Verdict | Blender Consumers (`file:line`) & Effect |
|---|---|---|---|---|---|---|---|
| `max_texture_size` | `8192` (`:151`) | Yes (`maxTextureDimension2D`) | `8192` | `16384` | `16384` | **TOO LOW (2×)** | `image_gpu.cc:146,151,638`, `image_instance.hh:106,113`, `util_gpu.cc:463`, `eevee_film.cc:397`, `paint_image_proj.cc:6601`, `blf_glyph.cc:1528`, `ocio_color_space_conversion_shader.cc:78`, `gpu_py_texture.cc:199` — **Breaks 8K safe texture check (`4096²`), downscales >8K, rejects >8K EEVEE F12 (F4)** |
| `max_texture_3d_size` | `2048` (`:152`) | Yes (`maxTextureDimension3D`) | `2048` | `2048` (typical) | `2048` | **OK (hardcoded)** | `eevee_volume.cc:44` (reduces froxel resolution if exceeded), `gpu_py_texture.cc:199` (F17) |
| `max_buffer_texture_size` | `1<<23` = `8,388,608` (`:156`) | Via `maxStorageBufferBindingSize / 16` | `8,388,608` (`128M/16`) | `67M–134M` (`1–2G/16`) | `67,108,864` (`1G/16`) | **TOO LOW (8×)** | `draw_cache_impl_curves.cc:931` — Clamps Hair/Curves segments at 8.38M (F8) |
| `max_texture_layers` | `256` (`:153`) | Yes (`maxTextureArrayLayers`) | `256` | `2048` | `2048` | **TOO LOW (8×)** | `gpu_py_capabilities.cc:54` only (F13) |
| `max_textures` | `32` (`:157`) | Yes (`maxSampledTexturesPerShaderStage`, `maxSamplersPerShaderStage`) | `16` tex / `16` samp | `16–1000` tex / `16` samp | `44` tex (`main.js:2813`) / `16` samp | **TOO HIGH vs `maxSamplers` (16)** | `eevee_shader.cc:708,1506`, `gpu_pass.cc:347`, `gpu_py_capabilities.cc:72-123` — Materials >16 samplers pass Blender check then fail WebGPU pipeline (F5) |
| `max_images` | `16` (`:158`) | Yes (`maxStorageTexturesPerShaderStage`) | `4` | `8` | `8` | **TOO HIGH (2×)** | `gpu_py_capabilities.cc:139` only — Over-reports 2× vs real limit `8` (F12) |
| `max_work_group_count[3]` | `{65535,65535,65535}` (`:159-161`) | Yes (`maxComputeWorkgroupsPerDimension`) | `65535` | `65535` | `65535` | **OK (hardcoded)** | `gpu_index_buffer.cc:245`, `gpu_texture_mipmap.cc:162`, `draw_cache_impl_subdivision.cc:954,977`, `draw_curves.cc:96`, `draw_gsplat.cc:51`, `extract_mesh_corner_gpu.cc:93`, `eevee_velocity.cc:295`, `gpu_compute_evaluator.cc:171,189`, `gpu_py_compute.cc:70-89` (F17) |
| `max_work_group_size[3]` | `{256,256,64}` (`:162-164`) | Yes (`maxComputeWorkgroupSizeX/Y/Z`) | `{256,256,64}` | `{1024,1024,64}` | `{1024,1024,64}` | **TOO LOW (4× X/Y)** | `gpu_py_capabilities.cc:385` only (F16) |
| `max_uniforms_vert` / `_frag` | `1024` / `1024` (`:165-166`) | Yes (`maxUniformBuffersPerShaderStage`, `12+`) | `12` UBOs | `12–15+` UBOs | `12–15+` UBOs | **OK (legacy GL float-comp convention, matches Metal)** | `gpu_py_capabilities.cc:156,173` only |
| `max_batch_indices` / `_vertices` | `1<<24` (`16.7M`) (`:167-168`) | N/A | N/A (`u32`) | `INT_MAX` | `INT_MAX` | **TOO LOW (artificially low)** | `gpu_py_capabilities.cc:189,205` only (F16) |
| `max_vertex_attribs` | `16` (`:169`) | **No** (`maxVertexAttributes` not in `wantLimits`) | `16` | `16` (device default) | `16` (device default) | **OK (matches unrequested default)** | `gpu_py_capabilities.cc:222` only |
| `max_varying_floats` | `60` (`:170`) | **No** (`maxInterStageShaderVariables` not in `wantLimits`) | `64` (`16×vec4`) | `64` (device default) | `64` (device default) | **OK (conservative)** | `gpu_py_capabilities.cc:239` only |
| `max_shader_storage_buffer_bindings` | `8` (`:171`) | Yes (`maxStorageBuffersPerShaderStage`) | `8` | `>= 16` | `44` (`STATUS.md:2673`) | **TOO LOW (2×–5.5×)** | 0 callers today (future-proof alongside compute cap, F16) |
| `max_compute_shader_storage_blocks` | `8` (`:172`) | Yes (`maxStorageBuffersPerShaderStage`) | `8` | `>= 16` | `44` (`STATUS.md:2673`) | **TOO LOW (2×–5.5×)** | `subdiv_modifier.cc:97` — **`8 < 12` disables GPU Subdivision (F1 / H87)** |
| `max_uniform_buffer_size` | `65536` (`:173`) | Yes (`maxUniformBufferBindingSize`) | `65536` | `65536+` | `65536` | **OK (hardcoded)** | `gpu_uniform_buffer.cc:331` — Rejects material UBO > limit (F17) |
| `max_storage_buffer_size` | `1<<27` (`128 MiB`) (`:174`) | Yes (`maxStorageBufferBindingSize`) | `128 MiB` | `1–4 GiB` | `1 GiB` (`STATUS.md:2673`) | **TOO LOW (8×)** | `eevee_lightprobe_volume.cc:1202,1217`, `eevee_velocity.cc:254` — Caps surfel bake & deforming motion blur (F7; guard for iPad RAM) |
| `storage_buffer_alignment` | `256` (`:175`) | **No** (`minStorageBufferOffsetAlignment` not requested) | `256` | `256` (default) | `256` (default) | **OK** | Unused outside GL/VK (`webgpu_context.cc:359` uses `align256`) |
| `extensions_len` / `extension_get` | `0` / `nullptr` (default) | N/A | N/A | N/A | N/A | **OK** | `gpu_py_capabilities.cc:255-259` (null-safe) |
| `mem_stats_support` | `false` (`:177`) | N/A (not in WebGPU) | `false` | `false` | `false` | **OK** | `info_stats.cc:803`, `screen_ops.cc:6306`, `rna_userdef.cc:1657`, `eevee_lightprobe_volume.cc:1203` |
| `geometry_shader_support` | `false` (`:178`) | N/A (not in WebGPU) | `false` | `false` | `false` | **OK** | `gpu_shader_create_info.cc:874` |
| `hdr_viewport_support` | `false` (default) | N/A (SDR canvas) | `false` | `false` | `false` | **OK** | `wm_window.cc:3301`, `wm_draw.cc:717`, `colormanagement.cc:748,4248`, `gpu_py_capabilities.cc:329` |
| `multi_viewport_support` | `false` (default) | N/A (**emulated in WebGPU!**) | Emulated | Emulated | Emulated | **MISSING (`false` disables emulation!)** | `eevee_shadow.cc:1094,1417`, `eevee_shader.cc:756`, `eevee_shadow_tilemap_finalize.bsl.hh:113` — **Up to 256× shadow fragment overdraw (F2)** |
| `stencil_export_support` | `false` (default) | N/A (not in WGSL) | `false` | `false` | `false` | **OK** | `eevee_pipeline.cc:873,887`, `eevee_gbuffer.hh:203`, `eevee_shader.cc:122` (multi-pass fallback) |
| `ray_query_support` | `false` (default) | N/A (not in WebGPU) | `false` | `false` | `false` | **OK** | `workbench_state.cc:258`, `gpu_shader_create_info.cc:880`, `gpu_ray_tracing.cc:21,27`, `gpu_py_capabilities.cc:403` |
| `vertex_pipeline_stores_and_atomics_support` | `false` (default) | N/A (forbidden by WebGPU spec) | `false` | `false` | `false` | **OK** | `draw_debug.cc:204,230,296` |
| `srgb_write_direct_support` | `false` (default) | N/A (forbidden by WebGPU spec) | `false` | `false` | `false` | **OK** | `gpu_texture_mipmap.cc:319,363,368` (bypassed by `#ifdef __EMSCRIPTEN__` at `:341`) |
| `srgb_write_view_support` | `false` (default) | N/A (`viewFormats` supported) | `true` | `true` | `true` | **LOW (bypassed)** | `gpu_texture_mipmap.cc:319` (currently bypassed at `:341`, F20) |
| `max_parallel_compilations` | `0` (`:176`) | N/A | `0` | `0` | `0` | **INTENTIONAL** | `gpu_capabilities.cc:134,251` (synchronous main-thread compile, F14) |
| `depth_blitting_workaround` | `false` (default) | N/A (GL-only) | `false` | `false` | `false` | **OK** | Unused outside GL |
| `use_main_context_workaround` | `true` (`:141`) | N/A | `true` | `true` | `true` | **INTENTIONAL** | `gpu_shader.cc:1061`, `draw_gpu_context.cc:296,318`, `eevee_lightcache.cc:99,206,233,268` (F14) |
| `use_hq_normals_workaround` | `true` (`:144`) | N/A (no `Snorm10_10_10_2`) | `true` | `true` | `true` | **INTENTIONAL** | `draw_cache_extract_mesh.cc:223`, `overlay_mesh.hh:155`, `overlay_curve.hh:113`, `draw_cache_impl_{curve,volume}.cc` (F15) |
| `stencil_classify_buffer_workaround` | `false` (default) | N/A (Qualcomm VK bug) | `false` | `false` | `false` | **OK** | `gpu_shader_create_info.cc:728`, `eevee_pipeline.cc:882` |
| `texture_pool_workaround` | `false` (default) | N/A | `false` | `false` | `false` | **OK** | Unused outside GL/VK/MTL |
| `frontbuffer_read_workaround` | `false` (default) | N/A | `false` | `false` | `false` | **OK (bypassed)** | `wm_draw.cc:1571` (bypassed by `#ifdef __EMSCRIPTEN__` at `:1584`) |
| `use_subprocess_shader_compilations` | `false` (default) | N/A (no subprocesses) | `false` | `false` | `false` | **OK** | `gpu_shader_builtin.cc:281`, `eevee_instance.cc:789` |
| `minimum_per_vertex_stride` | `1` (default) | N/A (WebGPU requires 4-byte `arrayStride`) | `4` | `4` | `4` | **TOO LOW (unused)** | 0 C++ callers today (F20) |

---

## Recommended Fix Priority Order

1. **P0 (Zero WGSL cache invalidation):**
   - **F1 + F6 + F9 + F10 + F19:** Add `GPU_BACKEND_WEBGPU` to `GPU_backend_get_type()`, `gpu_shader.cc:179` (`break;`), `gpu_py_platform.cc:291`, `display_driver.cpp:625,652` (+ H87 P2–P5 for GPU subdivision).
   - **F4 + F7 + F8 + F12 + F13 + F16 + F17:** Replace hardcoded `GCaps` numbers in `WebGPUBackend::init_resources()` with a single `#ifdef __EMSCRIPTEN__` `EM_ASM` reader of `Module["preinitializedWebGPUDevice"].limits` (with iPad-safe clamp on `max_storage_buffer_size` and careful validation before lowering `max_textures` to `maxSamplersPerShaderStage`).
   - **F11:** Add `USER_GPU_BACKEND_WEBGPU` / RNA enum item so Preferences → System → Display Graphics works cleanly.
2. **P1 (Requires `demo/public/wgsl-cache.json` re-seed in same release):**
   - **F2:** Enable `GCaps.multi_viewport_support = true` + add `#ifdef GPU_WEBGPU` NDC scale to `eevee_geom_gsplat.bsl.hh` (re-enables WebGPU emulated multi-viewport for EEVEE shadows, cutting shadow overdraw up to 256×).
   - **F3:** Fix `GPG.init(GPU_DEVICE_UNKNOWN, GPU_OS_UNIX, GPU_DRIVER_OFFICIAL, ...)` in `webgpu_backend.hh:117` **together with** adding `|| GPU_backend_get_type() == GPU_BACKEND_WEBGPU` in `eevee_film.cc:633` (`use_compute_`), fixing `eevee_gbuffer.hh` planar-probe clear/extra-pass bug and `eevee_lightprobe_volume.cc` extra `GPU_finish()`.
