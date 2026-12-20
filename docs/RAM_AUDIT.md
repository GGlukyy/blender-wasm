# RAM Audit — Blender-WASM on iPad Air M1 Safari

Read-only code audit. Target: **iPad Air M1 Safari** (~5 GB per-tab Jetsam limit; current single Blender tab in Material Preview ≈ 1.8–2.2 GB on Mac Safari `footprint`: WASM heap ~150–210 MB dirty, WebKit Malloc ~1.3 GB, GPU ~0.7 GB).
Audited revisions:
- Repo `GGlukyy/blender-wasm` (`HEAD` `08b0ba8`): `demo/src/*`, `demo/*.cpp`, `demo/*.js`, `demo/public/*`, `scripts/*`.
- Fork `GGlukyy/blender` @ `a7504de90fe` (`Makefile:15`): `source/blender/gpu/webgpu/*`, `source/blender/draw/engines/eevee/*`, `source/blender/blenkernel/intern/studiolight.cc`, `source/blender/gpu/intern/gpu_viewport.cc`, `source/blender/editors/screen/screen_edit.cc`, `source/blender/windowmanager/intern/wm_{draw,files}.cc`, `source/creator/creator.cc`, `source/blender/blenfont/intern/blf_glyph.cc`.

All MB figures are **(estimate)** unless marked `(measured)` from prior `PAMET.md`/`BACKLOG.md` runs. Ranked by estimated iPad RAM saved (steady-state + realistic session/action impact).

---

## Ranked Summary (23 Findings)

| # | Area | Finding | Est. iPad MB Saved (estimate) | Confidence | Risk |
|---:|---|---|---:|---|---|
| 1 | JS / WebKit Malloc + WASM | Pthread worker oversubscription (> `POOL_N=8`), 4 MB/16 MB stacks, `ovrPatch` + unrevoked Blob URL in every worker | 60–180 MB (iPad); 600–900 MB (Mac w/o `?ipad=1`) | High | Low–Med |
| 2 | JS / WebKit Malloc + Leak | `ovrPatch` `specCache` + `srcOf` retain full WGSL strings & specialized `GPUShaderModule`s forever (+ resize leak) | 50–150 MB steady; unbounded leak on resize/edits | High | Low–Med |
| 3 | WASM + GPU | `WebGPUVertexBuffer` & `WebGPUStorageBuf` 100% permanent CPU shadows + `PointExpand` 4× GPU VBOs + grow-only `point_quad_ibo` | 40–250 MB (scene/Edit Mode dependent) | High | Med |
| 4 | GPU + WASM + Leak | EEVEE Volume SSBO twins (`volume_prop_buf_`, `occupancy_buf_`, `hit_count_buf_`) + `hit_depth_tx_` never freed on disable (2× w/ CPU shadow) | 60–270 MB (volume scenes; 0 MB w/o volumes) | High | Low |
| 5 | GPU | `fb_dummy_attachment` (8192² = 64 MB `R8Unorm`) static, never freed on WebKit (no `TRANSIENT_ATTACHMENT`) | 64 MB (once shadows enabled; 0 MB shadows off) | High | Low |
| 6 | GPU | `g_buf_pool` retains up to 48 MB idle GPU buffers indefinitely (evict only every 64 flushes after 1000 flushes) | 20–48 MB | High | Low |
| 7 | WASM + Leak | `ProviderFile` (`/assets` & Safari dropped folders) never frees materialized `buffer` on `close()` (defeats `?tardisk=1`) | 25–65 MB (up to full opened asset/folder size) | High | Low–Med |
| 8 | WASM | `WebGPUShader` retains BOTH full GLSL (`*_src_`) and full WGSL (`*_wgsl_`) strings forever | 25–55 MB (MP/Rendered) | High | Low |
| 9 | GPU + WebKit Malloc + Leak | `render_pipelines_` / `compute_pipelines_` never pruned on `~WebGPUShader()`; point-sprite resize explosion; imm hash padding bug | 20–100+ MB over session | High | Low–Med |
| 10 | GPU | `WebGPUTexturePool` has no aliasing & retains released MP/EEVEE textures for 8 redraw cycles (+ `RAYTRACE_RADIANCE_FORMAT` 2×) | 20–60 MB (MP & post-MP→Solid) | High | Med |
| 11 | WASM + JS + Leak | `/uploads` MEMFS files never deleted + `_pack_uploads()` duplicates images + save/download 2–3× copies | 10–150+ MB per user file/import session | High | Low |
| 12 | WASM | Undo limit (256 MB on iPad) + non-shrinking WASM linear memory (`dlmalloc` never returns dirty pages) | 100–256 MB ceiling after edits/sculpting | High | Med |
| 13 | GPU + WASM | `WebGPUImmediate::ring_` grow-only to 32 MB (+ `data_` vector never shrinks) | 15–32 MB after heavy UI/overlay burst | High | Low |
| 14 | WASM | `StudioLight` permanently retains CPU float32 RGBA `equirect_radiance_buffer` / matcap `ImBuf`s after GPU upload | 8–40 MB (per HDRI/matcap used) | High | Low |
| 15 | JS / WebKit Malloc | `globalThis.__WGSL_CACHE__` retains all 231+ seed + unbounded runtime WGSL strings in render worker forever | 12–25 MB steady (+15 MB boot peak) | High | Low |
| 16 | JS / WebKit Malloc + Leak | Conditional fallback: `zstdMain` leaks 2× `ZSTDDecoder` WASM heaps (~230–460 MB); `tarToDisk` fallback clones 64 MB + leaks Blob URL | 230–460 MB if fallback hits (0 MB normal path) | High | Low |
| 17 | JS + WASM | `cjkBytes` Promise + `assetIndex.files` retain 11.4 MB CJK font forever (+ `ProviderFile` WASM copy) | 11–23 MB (when CJK loaded) | High | Low |
| 18 | GPU + Leak | `snapshot_buffers_` unbounded alias SSBO map never GC'd or freed | 5–30 MB (EEVEE/compute alias paths) | High | Low |
| 19 | GPU + WASM | Depth snapshot keeps `w×h×4` CPU float vector + 2 largest `MapRead` GPU buffers (`g_depth_free_bufs`) forever | 7–28 MB | High | Low |
| 20 | GPU + WebKit Malloc + Leak | `WebGPUContext::~WebGPUContext()` leaks bind groups, snapshots, backbuffers, arenas, samplers, dummy storage textures, bound refs | 5–40 MB per destroyed context (offscreen/thumb) | High | Low |
| 21 | JS / WebKit Malloc + Leak | Always-on `creator.cc` GPU telemetry wraps every GPU object, grows `hist`/`hbytes`/`thist` unboundedly, posts every 1 s | 5–20 MB over long sessions | Medium | Low |
| 22 | GPU + WASM | `wgpu_canvas_read_js` leaks un-unconfigured `OffscreenCanvas` pairs per strip + static `g_capture_buf` + `read_color_sync` spike | 10–40 MB on F12 / readback / capture | Medium | Low |
| 23 | WASM + Build | `WebGPUUniformBuf` permanent CPU shadow + `WebGPUTexture::clear()` full-volume CPU vector + `link_blender_release.sh` strip/opt drift | 2–10 MB runtime; +170–249 MB if release script used | High | Low |

---

## Detailed Findings

### 1. Pthread Worker Oversubscription, Large Stacks, and `ovrPatch` Duplicated in Every Worker
- **Category:** JS / WebKit Malloc + WASM stacks
- **Evidence:**
  - `demo/src/main.js:2513`: `const POOL_N = parseInt(_qp.get("pool") || (_isIpadUA || _qp.get("ipad") === "1" ? "8" : "32"), 10) || 32;`
  - `demo/src/main.js:2664, 2692`: `const THREADS_N = _qp.has("threads") ? (parseInt(_qp.get("threads"), 10) || 0) : (_isIpadUA || _qp.get("ipad") === "1" ? 4 : 0);` … `if (THREADS_N > 0) ENV.OPENIMAGEIO_THREADS = String(THREADS_N);`
  - `scripts/.link53.sh:160-161`: `-sSTACK_SIZE=16777216 -sDEFAULT_PTHREAD_STACK_SIZE=4194304 -sPTHREAD_POOL_SIZE=${POOL:-Module.poolSize??32} -sPTHREAD_POOL_SIZE_STRICT=0`
  - `demo/src/main.js:3043-3048`: wraps **every** `em-pthread` worker in `URL.createObjectURL(new Blob(["...(" + ovrPatch + ")();importScripts(" + JSON.stringify(abs) + ");"]))` — Blob URL is never revoked, and `ovrPatch()` patches `GPUDevice.prototype` + allocates closure Maps in all 8–32 workers even though only 1 pthread runs WebGPU.
  - Why oversubscription happens on iPad: `PROXY_TO_PTHREAD` main thread (1) + Blender TBB (`-t 4` → 3 workers) + OIIO (`OPENIMAGEIO_THREADS=4` → up to 4 workers) + WasmFS/OPFS helper(s) = 9+ threads > `POOL_N=8`. Because `PTHREAD_POOL_SIZE_STRICT=0`, Emscripten dynamically spawns extra workers that **never terminate**. Each Safari Web Worker carries its own JSC VM + compiled Wasm module metadata + 4 MB WASM stack (~25–45 MB WebKit Malloc per worker; Mac Safari with `POOL_N=32`/`THREADS_N=0` hit ~48 workers and ~1.3 GB WebKit Malloc in `PAMET.md`).
- **Estimated MB saved on iPad (estimate):** **60–180 MB** (capping to `THREADS_N=2`, `OPENIMAGEIO_THREADS=1`, `POOL_N=5`, `DEFAULT_PTHREAD_STACK_SIZE=2097152` eliminates 3–5 Safari Web Workers @ ~25–40 MB each + ~10–20 MB WASM stack pages).
- **How to measure:** Safari Web Inspector Timeline / `footprint` on Mac Safari with `?ipad=1` (`WebKit Malloc` + count of `Web Worker` threads in `vmmap`/Web Inspector); compare `?ipad=1&pool=8&threads=4` vs `?ipad=1&pool=5&threads=2`. Check `Module.PThread.runningWorkers.length + Module.PThread.unusedWorkers.length`.
- **Minimal fix:**
  1. On iPad: set `THREADS_N=2`, `ENV.OPENIMAGEIO_THREADS="1"` (image loading is rare, doesn't need 4 persistent threads), `POOL_N=5`.
  2. Test reducing `-sDEFAULT_PTHREAD_STACK_SIZE` from 4 MB to 2 MB (keep main thread 16 MB or 8 MB).
  3. Share one Blob URL across `em-pthread` workers (and revoke after pool spawns, or move `ovrPatch` into a tiny static `public/pt-boot.js` script). Gate `ovrPatch()` inside the worker so it installs only when `navigator.gpu` is actually touched (or only on WebKit).
- **Risk:** Low–Medium. Fewer threads slightly slows CPU-bound mesh/modifier/image decode; smaller pthread stack must be tested on deep Cycles/depsgraph/Python recursion.
- **Confidence:** High.

### 2. Unbounded `ovrPatch` `specCache` + `srcOf` Retaining Full WGSL Strings & Specialized `GPUShaderModule`s Forever
- **Category:** JS / WebKit Malloc + Leak
- **Evidence:**
  - `demo/src/main.js:2839-2856`:
    ```js
    const srcOf = new WeakMap(), specCache = new Map();
    P.createShaderModule = function (desc) {
      const m = origCSM.call(this, desc);
      if (desc && typeof desc.code === "string" && /\boverride\b/.test(desc.code)) srcOf.set(m, desc);
    ```
  - `demo/src/main.js:2868-2885`:
    ```js
    const key = desc.code + "\0" + JSON.stringify(consts);
    let mod = specCache.get(key);
    if (!mod) { ... mod = origCSM.call(dev, { ...desc, code }); specCache.set(key, mod); }
    ```
  - `blender/source/blender/gpu/webgpu/webgpu_batch.cc:1104-1106, 1150-1162`: point-sprite pipelines pass viewport width/height as `@id(240)` and `@id(241)` override constants (`e.value = double(vp_rect[2])`, `double(vp_rect[3])`).
  - Impact:
    1. `srcOf` retains the entire `desc` object (`desc.code`: 50–600 KB WGSL string) for every shader module containing `override`.
    2. `specCache` uses the **entire WGSL string** (`desc.code + "\0" + ...`) as a `Map` key — duplicating 50–600 KB per override permutation in JSC heap — and holds strong references to every specialized `GPUShaderModule` (and WebKit's Metal AST/IR/MTLLibrary) **forever**, even after `~WebGPUShader()` releases the original module.
    3. Every viewport splitter drag, sidebar toggle, or orientation change changes `vp_rect[2,3]`, creating brand-new `specCache` entries for every point-sprite shader that are **never evicted**.
    4. Runs on all browsers (not gated on `_isWebKit`), even where native WebGPU overrides work.
- **Estimated MB saved on iPad (estimate):** **50–150 MB steady** in MP/Rendered (200–400 specialized `GPUShaderModule`s + Metal IR + WGSL string keys in JSC), plus **unbounded leak** (+2–10 MB per resize/material-edit cycle).
- **How to measure:** In render worker console: inspect `specCache.size` and sum `k.length * 2` across `specCache.keys()`; compare `footprint` (`WebKit Malloc` + `IOAccelerator`/Metal) before and after 20 viewport resizes or material edits.
- **Minimal fix:**
  1. Key `specCache` by a `WeakMap<GPUShaderModule, Map<string, GPUShaderModule>>` (outer key = original `stage.module`, inner key = `JSON.stringify(consts)` only — **no WGSL string in key**, and when `~WebGPUShader()` releases the base module, GC automatically collects all its specialized modules and `desc.code`).
  2. Cap inner map size (e.g., LRU ≤ 8 per module) and move point-sprite viewport size (`240`/`241`) from specialization constants to a uniform/push-constant (eliminating resize module+pipeline explosion completely).
  3. Skip `ovrPatch` specialization entirely when `!_isWebKit`.
- **Risk:** Low–Medium. `WeakMap` outer key assumes callers keep the base `GPUShaderModule` alive while creating pipelines (true: `WebGPUShader` owns `vertex_module_`/`fragment_module_`/`compute_module_`).
- **Confidence:** High.

### 3. `WebGPUVertexBuffer` & `WebGPUStorageBuf` Permanent 100% CPU Shadows + `PointExpand` 4× GPU Copies
- **Category:** WASM heap + GPU (shared unified RAM on iPad)
- **Evidence:**
  - `blender/source/blender/gpu/webgpu/webgpu_vertex_buffer.cc:41, 121-138`: allocates `data_` (`size_alloc_get()`) and **never frees `data_`** after `upload_data()` completes.
  - `blender/source/blender/gpu/webgpu/webgpu_vertex_buffer.cc:143-148`:
    ```cpp
    if (!data_ && usage_ == GPU_USAGE_DEVICE_ONLY && start == 0 && len >= this->size_used_get() && len > 0) {
      /* ... Keep a CPU shadow of those: the point-sprite expansion (edit-mode vertex dots) de-indexes on the CPU and needs it. */
      data_ = MEM_new_array_uninitialized<uchar>(this->size_alloc_get(), __func__);
    ```
    Forces a permanent 100% CPU shadow even for `GPU_USAGE_DEVICE_ONLY` VBOs solely to support CPU `PointExpand`!
  - `blender/source/blender/gpu/webgpu/webgpu_storage_buffer.cc:56-79`:
    ```cpp
    if (data_ == nullptr) {
      data_ = MEM_new_zeroed(alloc_size_, "WebGPUStorageBuf");
      g_shadow_ssbo += (long long)alloc_size_;
      g_shadow_ssbo_gpuonly += (long long)alloc_size_;
    }
    ...
    wgpu_counted_write(ctx->queue(), buffer_, 0, data_, alloc_size_);
    ```
    Allocates a full zeroed CPU shadow `data_` in WASM heap even for GPU-only compute/EEVEE SSBOs (despite WebGPU spec guaranteeing zero-initialized buffers!) and never frees it.
  - `blender/source/blender/gpu/webgpu/webgpu_batch.cc:968-984`: Edit Mode `PointExpand` allocates a temporary CPU `std::vector<uint8_t> dst(points * 4 * stride)` and a persistent 4× GPU `point_expand_vbo` per vertex attribute VBO.
  - `blender/source/blender/gpu/webgpu/webgpu_batch.cc:423-455`: `point_quad_index_buffer` is a **grow-only static GPU buffer** (`s_cap = max(points, s_cap * 2, 4096)` × 24 B/point) never freed or shrunk after exiting Edit Mode (e.g., 500k verts → 12–24 MB permanent GPU buffer).
  - `blender/source/blender/gpu/webgpu/webgpu_backend.hh:144`: `GCaps.use_hq_normals_workaround = true;` doubles every mesh normal VBO (`Snorm16x4` 8 B vs `Int1010102` 4 B).
- **Estimated MB saved on iPad (estimate):** **40–250 MB** on real scenes (5–15 MB on default Cube; 100–250+ MB on 500k–1M tri meshes / Edit Mode / EEVEE shadows+volumes because both WASM heap and GPU live in the same unified RAM pool).
- **How to measure:** Set `ENV.WGPU_SHADOW = "1"` (already built into `webgpu_vertex_buffer.cc` / `webgpu_storage_buffer.cc` — prints `WGPU_SHADOW vbo=... ssbo=... gpuonly=... ibo=...`); inspect `gst.buf_mb` and `malloc_stats` (`uordblks`).
- **Minimal fix:**
  1. Remove `data_` allocation in `WebGPUStorageBuf::ensure_buffer()` for GPU-only SSBOs (rely on WebGPU spec zero-init; only allocate `data_` lazily in `read()`/`update()` if actually needed, and free after `update()`).
  2. Replace CPU `PointExpand` with instanced rendering (`draw(4, point_count)` or compute/vertex pulling from existing VBO/SSBO with `vertex_index / 4` & `vertex_index % 4`), which simultaneously eliminates `point_expand_vbo` (4×), `point_quad_index_buffer` (24 B/pt), AND the `DEVICE_ONLY` VBO CPU shadow in `update_sub()`.
  3. For `GPU_USAGE_STATIC` VBOs, free `data_` right after `upload_data()` (matching `WebGPUIndexBuf::drop_shadow()`).
- **Risk:** Medium. Check if any Blender code reads `vbo->data` or calls `StorageBuf::read()` expecting the shadow; `StorageBuf::read()` on WebGPU is already documented as stale (`eevee_shadow.cc:1215`).
- **Confidence:** High.

### 4. EEVEE Volume SSBO Twins & Auxiliary Textures Never Freed When Volumes Disable (2× With CPU Shadow)
- **Category:** GPU + WASM heap + Leak
- **Evidence:**
  - `blender/source/blender/draw/engines/eevee/eevee_defines.hh:281`: `#define VOLUME_PROP_BUF_STRIDE 12` (12 uints = 48 B/froxel).
  - `blender/source/blender/draw/engines/eevee/eevee_volume.cc:235-261`:
    ```cpp
    occupancy_buf_.resize(ceil_to_multiple_u(data_.tex_size.x * data_.tex_size.y * occupancy_layers, 4));
    hit_count_buf_.resize(ceil_to_multiple_u(data_.tex_size.x * data_.tex_size.y, 4));
    volume_prop_buf_.resize(ceil_to_multiple_u(
        data_.tex_size.x * data_.tex_size.y * data_.tex_size.z * VOLUME_PROP_BUF_STRIDE, 4));
    ...
    hit_depth_tx_.ensure_3d(gpu::TextureFormat::SFLOAT_32, int3(hit_list_size, hit_list_layer), ...);
    front_depth_tx_.ensure_2d(gpu::TextureFormat::SFLOAT_32_DEPTH_UINT_8, data_.tex_size.xy(), ...);
    ```
  - `blender/source/blender/draw/engines/eevee/eevee_volume.cc:171-210`: when `!enabled_`, `occupancy_tx_`..`integrated_transmit_tx_` call `.free()`, **but `volume_prop_buf_`, `occupancy_buf_`, `hit_count_buf_`, `hit_depth_tx_`, `hit_count_tx_`, and `front_depth_tx_` are NEVER freed or shrunk!**
  - Size math (`volumetric_tile_size=8`, `volumetric_samples=64`):
    - iPad 1× viewport (~900×700): `113×88×64` = 636k froxels × 48 B = **30.5 MB GPU** + **30.5 MB WASM CPU shadow** (Finding #3) = **61 MB**!
    - iPad 2× viewport (~2000×1400): `250×175×64` = 2.8M froxels × 48 B = **134.4 MB GPU** + **134.4 MB WASM CPU shadow** = **269 MB**!
    - Plus `hit_depth_tx_` (up to 16 layers × `SFLOAT_32`): 1–4 MB. Matches Lukáš's H50 Principled Volume crash scene (`demo/src/autotest.js:87`).
- **Estimated MB saved on iPad (estimate):** **60–270 MB** in any scene that uses (or previously used) a volume shader (0 MB if volumes never enabled).
- **How to measure:** Run `?auto=soak&soakscene=vol` and check `WGPU_SHADOW` (`ssbo_gpuonly`) + `gst.buf_mb` + `gst.tex_mb`, then remove the volume material and observe buffers stay allocated.
- **Minimal fix:**
  1. In `VolumeModule::end_sync()` `if (!enabled_)` branch (`eevee_volume.cc:171-210`), resize `volume_prop_buf_`, `occupancy_buf_`, `hit_count_buf_` to `4` (minimum valid placeholder so bound double-pointers stay non-null) and call `.free()` on `hit_depth_tx_`, `hit_count_tx_`, `front_depth_tx_`.
  2. Combine with Finding #3 (drop SSBO CPU shadow) to immediately halve active volume RAM.
  3. On iPad profile, consider defaulting `volumetric_tile_size = 16` (4× fewer froxels → 15 MB instead of 61 MB).
- **Risk:** Low. Double-pointers (`properties.volume_prop_buf_ = &volume_prop_buf_`) remain valid with a 16-byte placeholder buffer.
- **Confidence:** High.

### 5. `fb_dummy_attachment` (8192² = 64 MB `R8Unorm`) Static Never-Freed Texture on WebKit
- **Category:** GPU
- **Evidence:**
  - `blender/source/blender/gpu/webgpu/webgpu_framebuffer.cc:328-376`:
    ```cpp
    static WGPUTexture s_tex = nullptr; ...
    int nw = (s_dev == wctx->device()) ? std::max(s_w, int(width_)) : int(width_);
    ...
    if (s_tex) { wgpuTextureRelease(s_tex); s_tex = nullptr; } // lacks wgpu_texture_free / destroy!
    ...
    static const int s_transient = ... (typeof GPUTextureUsage !== 'undefined' && GPUTextureUsage.TRANSIENT_ATTACHMENT) | 0;
    ```
  - `blender/source/blender/draw/engines/eevee/eevee_shadow.cc:1346`: `render_fb_.ensure(int2(SHADOW_TILEMAP_RES * shadow_page_size_));` → `32 * 256 = 8192×8192` → **64 MB** `R8Unorm` texture.
  - WebKit/Safari does not implement `GPUTextureUsage.TRANSIENT_ATTACHMENT` (`s_transient == 0`, per `GPU_CAPS_AUDIT.md`), so enabling shadows even once allocates a real 64 MB GPU texture that lives **forever** (even after turning shadows off, switching to Solid, or `File > New`), and growth at line 345 leaks/defers destruction by calling `wgpuTextureRelease` instead of `wgpu_texture_free`.
- **Estimated MB saved on iPad (estimate):** **64 MB** whenever shadows are enabled or after leaving a shadow-enabled mode (0 MB while shadows stay off).
- **How to measure:** Check stderr log `WGPU_FB_DUMMY 8192x8192 transient=0` and `gst.tlive["fb_dummy_attachment ..."]` (shows `64` MB) after enabling shadows and then switching back to Solid.
- **Minimal fix:** Track last-used frame on `s_tex` and call `wgpu_texture_free(s_tex)` (with `wgpuTextureDestroy`) after N frames unused (e.g. 60 frames) or when `WebGPUTexturePool::reset(true)` runs; also replace `wgpuTextureRelease(s_tex)` at line 345 with `wgpu_texture_free(s_tex)`. (Longer-term: shrink shadow `render_fb_` or lower `SHADOW_PAGE_RES` to 128 on iPad → 16 MB instead of 64 MB.)
- **Risk:** Low. Re-creating on next shadow pass takes <1 ms.
- **Confidence:** High.

### 6. `g_buf_pool` Retains Up to 48 MB of Idle GPU Buffers Indefinitely
- **Category:** GPU
- **Evidence:**
  - `blender/source/blender/gpu/webgpu/webgpu_context.cc:254-286`:
    ```cpp
    if (sz <= (4u << 20) && g_pool_bytes + sz <= (48u << 20) && bucket.size() < 256 && g_pool_count < 400) {
      g_pool_count++; bucket.push_back({b, g_pool_epoch}); g_pool_bytes += sz; continue;
    }
    ...
    g_pool_epoch++;
    if ((g_pool_epoch & 63) == 0) {
      ... if (g_pool_epoch - pb.epoch > 1000) { ... wgpuBufferDestroy(pb.b); wgpuBufferRelease(pb.b); }
    ```
  - Because `g_pool_epoch` only increments on `wgpu_buffer_free_flush()`, when the viewport is idle, switching workspaces, or rendering at low FPS, 1000 flushes may take minutes or **never** happen — keeping up to 48 MB of dead VBO/IBO/SSBO/staging GPU buffers alive indefinitely.
- **Estimated MB saved on iPad (estimate):** **20–48 MB** steady/post-spike GPU RAM.
- **How to measure:** Log `g_pool_bytes` / `g_pool_count` in `wgpu_buffer_free_flush()`, or compare `gst.buf_mb` with `ENV.WGPU_NO_POOL="1"` vs default after loading/closing a scene.
- **Minimal fix:** On iPad/WebKit (or globally), lower `g_pool_bytes` cap from 48 MB to 8–12 MB, lower eviction age from `1000` flushes to `60` flushes (checked every 16 flushes), and flush the pool on `File > New`/`Open` or low-memory pressure (`memwarn`).
- **Risk:** Low. Pool is strictly an allocation-churn optimization; 8–12 MB covers per-frame scratch buffers.
- **Confidence:** High.

### 7. `ProviderFile` (`/assets` & Safari Dropped Folders) Never Frees Materialized Buffers in WASM Heap
- **Category:** WASM heap + Leak
- **Evidence:**
  - `demo/provider_backend.cpp:101-125`:
    ```cpp
    std::vector<uint8_t> buffer;
    bool loaded = false;
    void materialize() {
      if (loaded) return;
      ...
      if (p && n > 0) { buffer.assign(p, p + n); }
      if (p) free(p);
      loaded = true;
    }
    int open(oflags_t) override { materialize(); return 0; }
    int close() override { return flush(); }
    ```
  - `demo/provider-fs.js:34-36`: `const data = await geckoProv(mountId).readFile(...); p = _malloc(n); HEAPU8.set(data, p);`
  - Every file opened under `/assets` (startup.blend, Python `.py`/`.pyc`, OCIO LUTs, HDRIs `.exr`, matcaps, `brush-assets` 6.6 MB, `node-assets` 4.8 MB, CJK font 11.4 MB) or a Safari drag-dropped project folder allocates **2× file size** during `materialize()` (`_malloc(n)` + `buffer.assign`) and **never releases `buffer`** on `close()`. WasmFS dcache keeps `ProviderFile` instances alive for the entire process. This silently defeats `?tardisk=1` by slowly pulling the entire OPFS tar back into WASM heap!
- **Estimated MB saved on iPad (estimate):** **25–65 MB** (all read-only assets opened over a session, plus up to 100+ MB if user drops a project folder on Safari).
- **How to measure:** Add a static atomic counter `g_provider_bytes` incremented/decremented on `buffer.assign`/clear, or compare `malloc_stats` (`uordblks`) before/after opening Brush Assets, Sculpting, Material Preview, and CJK UI.
- **Minimal fix:** For read-only providers (`/assets`, or whenever `!dirty`), release `buffer` (`std::vector<uint8_t>().swap(buffer); loaded = false;`) in `close()` when open-handle refcount drops to 0 (or keep a small 4 MB LRU cache for hot Python files; for read-only OPFS files, stream/slice reads instead of materializing whole multi-MB `.blend`/`.exr`/font files).
- **Risk:** Low–Medium. Re-opening the same `/assets` file re-reads from OPFS (~0.2–2 ms); keeping a 2–4 MB LRU avoids re-reading tiny `.py` files while immediately freeing multi-MB `.exr`/`.blend`/font files.
- **Confidence:** High.

### 8. `WebGPUShader` Retains Both Full GLSL (`*_src_`) and Full WGSL (`*_wgsl_`) Strings Forever
- **Category:** WASM heap
- **Evidence:**
  - `blender/source/blender/gpu/webgpu/webgpu_shader.hh:68-76`:
    ```cpp
    std::string vertex_src_, fragment_src_, geometry_src_, compute_src_;
    std::string vertex_wgsl_, fragment_wgsl_, compute_wgsl_;
    ```
  - `blender/source/blender/gpu/webgpu/webgpu_shader.cc:2118-2220`: `ensure_translated()` translates `*_src_` → `*_wgsl_` → `WGPUShaderModule` and **never calls `.clear(); .shrink_to_fit()`** on `vertex_src_`, `fragment_src_`, `geometry_src_`, or `compute_src_`.
  - `blender/source/blender/gpu/webgpu/webgpu_shader.cc:1501-1520`: `vertex_wgsl_`, `fragment_wgsl_`, `compute_wgsl_` are kept alive after `wgpuDeviceCreateShaderModule` **solely** so `spec_entries()` can run `wgsl.find("@id(i)")`!
  - In Material Preview / EEVEE, 200–400+ `WebGPUShader` objects stay live simultaneously; EEVEE/overlay GLSL + translated WGSL averages ~100–250 KB combined per shader.
- **Estimated MB saved on iPad (estimate):** **25–55 MB** WASM heap (permanently dirtying fewer WASM pages during shader warmup!).
- **How to measure:** Sum `vertex_src_.capacity() + fragment_src_.capacity() + compute_src_.capacity() + vertex_wgsl_.capacity() + fragment_wgsl_.capacity() + compute_wgsl_.capacity()` across all live `WebGPUShader`s; compare `malloc_stats` (`uordblks`) in MP.
- **Minimal fix:**
  1. Immediately `std::string().swap(...)` on `vertex_src_`, `fragment_src_`, `geometry_src_`, `compute_src_` at the end of `ensure_translated()`.
  2. Precompute a `uint64_t vert_override_mask_`, `frag_override_mask_`, `comp_override_mask_` (or `SmallVector<uint16_t>` for IDs ≥ 64) when `*_wgsl_` is produced, then `std::string().swap(...)` on `vertex_wgsl_`, `fragment_wgsl_`, `compute_wgsl_` immediately after `wgpuDeviceCreateShaderModule` succeeds.
- **Risk:** Low. Verify no debug dump path requires `*_wgsl_` after module creation (if `WGPU_DUMP_WGSL` is set, dump before freeing).
- **Confidence:** High.

### 9. Pipeline Cache Leaks: Never Pruned on `~WebGPUShader()`, Point-Sprite Resize Explosion, Imm Hash Padding Bug
- **Category:** GPU + WebKit Malloc + Leak
- **Evidence:**
  - `blender/source/blender/gpu/webgpu/webgpu_shader.cc:1357-1361`:
    ```cpp
    WebGPUShader::~WebGPUShader() {
      WebGPUContext::clear_bind_group_cache_all_contexts();
      // NEVER removes render_pipelines_ or compute_pipelines_ referencing this shader!
    ```
  - `blender/source/blender/gpu/webgpu/webgpu_context.hh:131-132`: `std::unordered_map<uint64_t, WGPURenderPipeline> render_pipelines_;` and `compute_pipelines_;` have no eviction, no shader-pointer index, and no size cap. Every material edit, shader recompile, file open/close, or MP toggle leaks compiled Metal pipelines in WebKit's GPU process forever.
  - `blender/source/blender/gpu/webgpu/webgpu_batch.cc:1104-1106, 1880-1882`:
    ```cpp
    if (expand_points || expand_indexed) { hash_append(key, &vp_rect[2], sizeof(int) * 2); }
    ```
    Every 1-pixel viewport resize creates brand-new point-sprite pipelines (in addition to `specCache` modules, Finding #2) that are never freed.
  - `blender/source/blender/gpu/webgpu/webgpu_batch.cc:1876`:
    ```cpp
    hash_append(key, &layouts[li].attributes[a], sizeof(WGPUVertexAttribute));
    ```
    Hashes raw struct bytes (including padding after 4-byte `format` before 8-byte `offset`) instead of `hash_vattr()`, risking duplicate immediate pipelines if stack padding differs.
- **Estimated MB saved on iPad (estimate):** **20–100+ MB** over an active editing session (material tweaks, opening multiple files, resizing editors).
- **How to measure:** Watch `gst.pipelines_created` (`creator.cc:471`) and `render_pipelines_.size() + compute_pipelines_.size()` while editing a Principled BSDF node graph 10× or dragging an editor splitter 20×.
- **Minimal fix:**
  1. Store `{WebGPUShader *owner, WGPURenderPipeline/WGPUComputePipeline}` (or an auxiliary `unordered_map<WebGPUShader *, Vector<uint64_t>>`) and release+erase all pipelines belonging to `this` inside `~WebGPUShader()`.
  2. Move point-sprite viewport size (`vp_rect[2,3]`) out of pipeline specialization constants into a uniform/push-constant so resize creates 0 new pipelines.
  3. Replace `hash_append(..., sizeof(WGPUVertexAttribute))` at `webgpu_batch.cc:1876` with `hash_vattr(key, layouts[li].attributes[a])` (and zero-init `attrs`).
- **Risk:** Low–Medium. Ensure pipelines are released after any open render pass finishes (already safe: WebGPU command encoders retain pipeline refs).
- **Confidence:** High.

### 10. `WebGPUTexturePool` Lacks Aliasing & Retains Released MP/EEVEE Textures for 8 Redraw Cycles
- **Category:** GPU
- **Evidence:**
  - `blender/source/blender/gpu/webgpu/webgpu_texture_pool.hh:25`: `static constexpr int max_unused_cycles_ = 8;`
  - `blender/source/blender/gpu/webgpu/webgpu_texture_pool.cc:43-56, 125-134`: exact-match reuse only `(type, format, w, h, d, mips, usage)` — no sub-resource memory aliasing (unlike Vulkan's `VKTexturePool`), AND unused textures survive for 8 full `reset()` redraw cycles!
  - When a user switches Material Preview → Solid, closes a 3D viewport, or switches to a non-3D workspace, no redraws occur for the old pool or only sparse UI redraws run, leaving ~20–60 MB of pooled EEVEE GBuffer/HiZ/raytrace/DoF/film textures alive (`BACKLOG.md:268` already measured +21 MB residual after MP→Solid).
  - Related multiplier: `blender/source/blender/draw/engines/eevee/eevee_defines.hh:156`: `#define RAYTRACE_RADIANCE_FORMAT SFLOAT_16_16_16_16` (2× `UFLOAT_11_11_10`) doubles all pooled raytrace radiance/denoise/fast-GI textures when raytracing is enabled.
- **Estimated MB saved on iPad (estimate):** **20–60 MB** GPU RAM in MP and immediately after switching MP→Solid or switching workspaces.
- **How to measure:** Compare `gst.tex_mb` and `gst.tlive` immediately after switching MP → Solid (and after 1 vs 10 redraws).
- **Minimal fix:**
  1. Lower `max_unused_cycles_` from `8` to `2` on `__EMSCRIPTEN__`.
  2. Call `texture_pool->reset(true)` (force free) in `DRW_view_data_free_unused()` when an engine instance (e.g. `EEVEE::Instance`) is freed (MP→Solid, workspace switch, `File > Open/New`).
  3. Allow pooled reuse when `t->usage_get()` is a superset of requested `usage` (currently `wgpu_usage_covers` already does this, good — verify `format_view` mismatch isn't splitting buckets unnecessarily).
- **Risk:** Low (reducing `max_unused_cycles_` to 2 and force-freeing on engine teardown has negligible perf cost since workspace/mode switches are rare).
- **Confidence:** High.

### 11. `/uploads` MEMFS Files Never Deleted + `_pack_uploads()` Doubles Image RAM + Download 2–3× Copies
- **Category:** WASM heap + JS heap + Leak
- **Evidence:**
  - `demo/src/main.js:1075-1085` (and lines `1639-1653`, `1765-1806`, `1861-1894`, `1940-1951`): every file opened, imported (`.blend`, `.glb`, `.fbx`, `.obj`, `.usd`, images), or dragged-and-dropped is written into `/uploads/...` in **WASM MEMFS** and **never unlinked**, even after opening a different `.blend` or calling `File > New`!
  - `demo/src/main.js:2538-2550`:
    ```python
    def _pack_uploads():
      # ... if not ap.startswith('/uploads/') or not os.path.isfile(ap): continue
      im.pack()
    ```
    Packs `/uploads/<img.png>` into `bpy.data.images` **without unlinking `/uploads/<img.png>`** → the image exists 4× simultaneously: `/uploads` MEMFS + `im.packed_file` (WASM) + decoded RGBA `ImBuf` (WASM) + GPU texture!
  - `demo/src/touch.js:675-682` (and `__blenderSaveDownload` / `downloadFSFile`): copies the entire file out of WASM into a JS `Uint8Array`, wraps in `new Blob([data])`, and retains the Blob URL for 15 s (2–3× file size peak in JS + WASM).
- **Estimated MB saved on iPad (estimate):** **10–150+ MB** per user session opening/importing `.blend`/`.glb`/texture assets.
- **How to measure:** Run `sum(os.path.getsize(os.path.join(r,f)) for r,_,fs in os.walk('/uploads') for f in fs)` in Python after opening 2–3 `.blend` files and importing images; check `malloc_stats`.
- **Minimal fix:**
  1. Immediately `os.remove(ap)` inside `_pack_uploads()` after `im.pack()` succeeds.
  2. When opening a new `.blend` via `/tmp/open_req.txt` or `load_post` (after load completes), delete previously uploaded `.blend`/import files in `/uploads/` that are no longer referenced by `bpy.data.filepath` or `bpy.data.images`/`libraries` (or mount `/uploads` on OPFS instead of MEMFS so big uploads never touch WASM RAM).
  3. On downloads, revoke the Blob URL on `setTimeout(..., 1000)` after click (or use OPFS `File` directly without copying through WASM→JS `Uint8Array`).
- **Risk:** Low. Only unlink `/uploads/<file>` once Blender has finished loading/packing it (keep active `bpy.data.filepath` if user saves back there, or move uploads to `/opfs/uploads`).
- **Confidence:** High.

### 12. Undo Memory Cap (256 MB on iPad) + Non-Shrinking WASM Linear Memory
- **Category:** WASM heap
- **Evidence:**
  - `demo/src/main.js:2074-2076`:
    ```js
    const UNDO_MB = (new URLSearchParams(location.search).get("undomem") || (_undoIpad ? "256" : "300"))...
    const UNDO_STEPS = (new URLSearchParams(location.search).get("undosteps") || (_undoIpad ? "16" : ""))...
    ```
  - `scripts/.link53.sh:159`: `-sALLOW_MEMORY_GROWTH=1 -sINITIAL_MEMORY=1073741824 -sMAXIMUM_MEMORY=4294967296`
  - WebAssembly linear memory **cannot shrink**, and Emscripten's `dlmalloc` never `madvise(MADV_DONTNEED)`s freed pages. Because Safari counts every touched WASM page as dirty (`footprint`), a 256 MB undo history (or any transient 200 MB spike during sculpt/import/save) **permanently** raises the WASM dirty footprint for the rest of the tab's lifetime, even after `File > New` clears the undo stack (`wm_files.cc:866`).
- **Estimated MB saved on iPad (estimate):** **100–192 MB** ceiling reduction on iPad during sculpting/mesh editing (lowering iPad default from 256 MB / 16 steps to 64–128 MB / 10–12 steps prevents permanently dirtying 128–192 MB of WASM pages).
- **How to measure:** Sculpt a subdivided icosphere (`?auto=tour&tourpart=sculpt`) for 16 strokes, then run `File > New` and check Mac Safari `footprint` (`WebAssembly` / `MALLOC` dirty pages) + `malloc_stats` (`arena` vs `uordblks`).
- **Minimal fix:** Lower iPad default `UNDO_MB` from `256` to `96` (or `128`) and `UNDO_STEPS` from `16` to `12` (still user-overridable via `?undomem=` / Preferences), and eliminate transient WASM spikes (Findings #3, #4, #7, #11, #23) that permanently expand dirty pages.
- **Risk:** Medium (UX trade-off: fewer undo steps on heavy sculpt meshes; mitigated by keeping `?undomem=` and Blender Preferences editable).
- **Confidence:** High.

### 13. `WebGPUImmediate::ring_` Grow-Only to 32 MB + `data_` Vector Never Shrinks
- **Category:** GPU + WASM heap
- **Evidence:**
  - `blender/source/blender/gpu/webgpu/webgpu_immediate.cc:90-117`:
    ```cpp
    constexpr uint64_t max_ring = 32ull << 20;
    ...
    uint64_t cap = std::max<uint64_t>({ring_cap_ * 2, uint64_t(buf_size), 1ull << 20});
    ```
  - Starts at 1 MB and doubles up to **32 MB** on a single heavy UI/gizmo/overlay frame (e.g. dense wireframe, Grease Pencil, Outliner scroll), and **never shrinks** back to 1–2 MB for the rest of the session. Similarly, `data_` (`std::vector<uint8_t>`) stays at high-water mark in WASM heap.
- **Estimated MB saved on iPad (estimate):** **15–32 MB** GPU RAM (+ 1–4 MB WASM heap) after any bursty overlay/UI frame.
- **How to measure:** Check `gst.hist` / live `imm_ring` buffer size in `WebGPU` telemetry (`creator.cc:514`) after opening a complex scene or switching workspaces.
- **Minimal fix:** Cap `max_ring` at `4–8 MB` on `__EMSCRIPTEN__` (when full, `ctx->submit()` already reuses from offset 0 cleanly at line 94), and shrink `ring_` back to 2 MB if peak per-frame `ring_off_` stays `< 1 MB` for 120 frames.
- **Risk:** Low. At 4–8 MB cap, normal frames (<500 KB imm data) never hit extra submits.
- **Confidence:** High.

### 14. `StudioLight` Permanently Retains CPU Float32 RGBA `equirect_radiance_buffer` / Matcap `ImBuf`s After GPU Upload
- **Category:** WASM heap
- **Evidence:**
  - `blender/source/blender/blenkernel/intern/studiolight.cc:151-160`:
    ```cpp
    static void studiolight_free_temp_resources(StudioLight *sl) {
      const bool is_used_in_viewport = bool(sl->flag & (STUDIOLIGHT_EQUIRECT_RADIANCE_GPUTEXTURE |
                                                        STUDIOLIGHT_MATCAP_SPECULAR_GPUTEXTURE |
                                                        STUDIOLIGHT_MATCAP_DIFFUSE_GPUTEXTURE));
      if (is_used_in_viewport) { return; }
      studiolight_free_image_buffers(sl);
    }
    ```
  - `blender/source/blender/blenkernel/intern/studiolight.cc:383, 393-412`: `studiolight_create_equirect_radiance_gputexture()` loads the full HDRI into `sl->equirect_radiance_buffer` (float32 RGBA `ImBuf`, 16 B/px), uploads it to an `RGBA16F` GPU texture (8 B/px), sets `STUDIOLIGHT_EQUIRECT_RADIANCE_GPUTEXTURE`, and **never frees `sl->equirect_radiance_buffer`** (nor `matcap_diffuse.ibuf`/`matcap_specular.ibuf` after matcap GPU upload)!
  - Worse, switching between HDRIs or matcaps in Viewport Shading keeps BOTH the GPU texture AND the CPU float32 `ImBuf` of every previously selected studio light alive until Blender exits! (1024×512 HDRI = 8 MB CPU + 4 MB GPU; 2048×1024 HDRI = 32 MB CPU + 16 MB GPU per light.)
- **Estimated MB saved on iPad (estimate):** **8–40 MB** (8 MB on default `forest.exr` in MP; 24–40+ MB if user tries 2–4 HDRIs or matcaps).
- **How to measure:** Inspect `MEM_printmemlist_stats` (`wm.memory_statistics`) for `imb_addrectImBuf` / `studiolight_load_equirect_image` before and after entering MP and cycling 3 studio HDRIs.
- **Minimal fix:** Free `sl->equirect_radiance_buffer` (and matcap `ibuf`s) right after `GPU_texture_create_2d()` succeeds (clearing `STUDIOLIGHT_EXTERNAL_IMAGE_LOADED` so preview icons can reload lazily if ever needed again), and free GPU textures of non-active `StudioLight`s on `File > New` or when >2 lights are cached.
- **Risk:** Low. Verify preview icon generation (`studiolight_radiance_preview` / `studiolight_matcap_preview`) calls `BKE_studiolight_ensure_flag(sl, STUDIOLIGHT_EXTERNAL_IMAGE_LOADED)` — it already does, and `studiolight_free_temp_resources()` is already designed to reload on demand.
- **Confidence:** High.

### 15. `globalThis.__WGSL_CACHE__` Retains All 231+ Seed & Unbounded Runtime WGSL Strings in Render Worker Forever
- **Category:** JS / WebKit Malloc
- **Evidence:**
  - `blender/source/blender/gpu/webgpu/webgpu_shader.cc:559-600`:
    ```js
    globalThis.__WGSL_CACHE__ = new Map(JSON.parse(x.responseText));
    ...
    m.set(k, v); // wgpu_wgsl_cache_put: appends every runtime miss without bound
    ```
  - `wgsl-cache.json` is 5.2 MB JSON (231 shaders, `BACKLOG.md:82`). In JSC (UTF-16 strings + Map buckets), keeping all 231+ seed strings + every runtime miss in RAM permanently costs ~12–25 MB steady (plus ~15 MB transient `responseText` + parsed array peak during boot).
  - Once a shader's WGSL has been fetched into `WebGPUShader` and compiled to `WGPUShaderModule`, the seed string in `__WGSL_CACHE__` is rarely needed again (static shaders are cached in Blender's `ShaderModule` / `GPU_shader_get_builtin_shader`).
- **Estimated MB saved on iPad (estimate):** **12–25 MB** steady WebKit Malloc (+15 MB boot peak).
- **How to measure:** Check render worker JS heap / `footprint` `WebKit Malloc` with `?wgslcache=0` (or after `globalThis.__WGSL_CACHE__.clear()`) vs default.
- **Minimal fix:** Delete each entry from `__WGSL_CACHE__` on hit (or keep runtime misses in IndexedDB/OPFS instead of RAM, and clear `__WGSL_CACHE__` after boot/MP warmup once `m.size` stops changing for 30 s, re-reading from Cache API/OPFS only on miss). Also cap `wgpu_wgsl_cache_put` in-memory entries (e.g., LRU ≤ 64).
- **Risk:** Low. Worst case on rare re-translation of an evicted dynamic material shader: either re-reads from Cache API/IDB or re-translates via Tint.
- **Confidence:** High.

### 16. Conditional Fallback: `zstdMain` Leaks 2× `ZSTDDecoder` WASM Heaps (~230–460 MB) + `tarToDisk` Fallback Clones 64 MB & Leaks Blob URL
- **Category:** JS / WebKit Malloc + Leak (conditional on fallback)
- **Evidence:**
  - `demo/src/main.js:374-378`:
    ```js
    const zstdDecode = async (z, size) => {
      await zstdInit();
      if (zstdMain) { const { ZSTDDecoder } = await import("zstddec"); const d = new ZSTDDecoder(); await d.init(); return d.decode(z, size); }
    ```
    Called twice concurrently (`blender.wasm.zst` + `assets.tar.zst`). When `zstdMain = true` (H83 fallback when worker fails ping), it instantiates **two** separate `ZSTDDecoder` WASM instances on the main thread (each growing its WASM memory up to ~150–230 MB for `blender.wasm` + `assets.tar`, never terminated — main thread has no `worker.terminate()`!).
  - `demo/src/main.js:774-777`:
    ```js
    const wk = new Worker(URL.createObjectURL(new Blob([src], { type: "text/javascript" })));
    const r = await new Promise((res) => { wk.onmessage = (e) => res(e.data); wk.postMessage({ name, bytes }); });
    ```
    Older WebKit without `fh.createWritable` clones the entire 64 MB `assetsTar` (`postMessage({ name, bytes })` without transfer list `[bytes.buffer]`) AND never calls `URL.revokeObjectURL`.
- **Estimated MB saved on iPad (estimate):** **230–460 MB** if `zstdMain` fallback triggers + **64 MB peak** on older Safari without `createWritable` (**0 MB** on normal healthy iPadOS 18+ boot).
- **How to measure:** Load with `?zstdfail=1` (built-in test hook at `main.js:363`) and check Mac Safari `footprint` before/after boot.
- **Minimal fix:**
  1. Reuse a single `ZSTDDecoder` instance sequentially when `zstdMain` is true (never instantiate two), and drop all references to `d` after decoding so GC can reclaim its WASM memory.
  2. In `tarToDisk` fallback (`main.js:775-776`), save the Blob URL and call `URL.revokeObjectURL(u)` after `wk.terminate()`, and transfer `[bytes.buffer]` if `bytes` is not reused (or pass `bytes` only when caller won't need it).
- **Risk:** Low.
- **Confidence:** High.

### 17. `cjkBytes` Promise + `assetIndex.files` Retain 11.4 MB CJK Font Forever in JS RAM (+ WASM Copy)
- **Category:** JS + WASM heap
- **Evidence:**
  - `demo/src/main.js:676-700`:
    ```js
    let cjkBytes = null;
    const fetchCjk = () => cjkBytes || (cjkBytes = (async () => { ... return new Uint8Array(await r.arrayBuffer()); })()...);
    function loadCjkFont(why) { ... const b = await fetchCjk(); assetIndex.files.set(CJK_PATH, b); ... }
    ```
  - Once loaded (eagerly on CJK locale via `cjkEager()`, or lazily on language switch), `cjkBytes` retains the 11.4 MB `Uint8Array` forever, `assetIndex.files` retains it forever, AND when BLF opens the font, `ProviderFile::materialize()` (Finding #7) copies another 11.4 MB into WASM heap permanently (plus FreeType's own face cache).
- **Estimated MB saved on iPad (estimate):** **11–23 MB** when CJK font is loaded (0 MB for non-CJK locales unless user switches language).
- **How to measure:** Switch UI language to Japanese/Chinese or pass `?lang=ja` and check `window.__CJK_FONT__`, JS heap size, and `malloc_stats`.
- **Minimal fix:** Store `font-cjk.woff2` in OPFS alongside `tardisk` (or read on demand from Cache API inside `provider-fs.js` without holding `cjkBytes` / `assetIndex.files` in JS RAM), and null `cjkBytes = null` once installed.
- **Risk:** Low.
- **Confidence:** High.

### 18. `snapshot_buffers_` Unbounded Alias SSBO Map Never GC'd or Freed
- **Category:** GPU + Leak
- **Evidence:**
  - `blender/source/blender/gpu/webgpu/webgpu_context.cc:1488-1520`:
    ```cpp
    const uint64_t key = size;
    auto it = snapshot_buffers_.find(key);
    if (it != snapshot_buffers_.end()) { scratch = it->second; }
    else {
      scratch = wgpuDeviceCreateBuffer(device_, &bd);
      snapshot_buffers_[key] = scratch;
    }
    ```
  - Unlike `snapshot_textures_` (which has `snapshot_gc()` freeing unused entries every frame), `snapshot_buffers_` keeps one GPU buffer for **every distinct aliased SSBO byte size ever seen**, never GC'd and never released even in `~WebGPUContext()`!
- **Estimated MB saved on iPad (estimate):** **5–30 MB** in scenes that hit read+write buffer aliasing (EEVEE/compute/dynamic buffer resizes where every distinct size leaks another entry).
- **How to measure:** Log `snapshot_buffers_.size()` and sum `kv.first` in `WebGPUContext::end_frame()`.
- **Minimal fix:** Mirror `snapshot_textures_` (`snapshot_gc()`): record `last_frame` per entry and destroy+release any `snapshot_buffers_` entry unused for >2 frames, or reuse the single smallest buffer `>= size` via `wgpu_buffer_acquire`/`wgpu_buffer_free` instead of an exact-size permanent map. Also clear in `~WebGPUContext()`.
- **Risk:** Low.
- **Confidence:** High.

### 19. Viewport Depth Snapshot Keeps Full-Res CPU Float Buffer + 2 Largest `MapRead` GPU Buffers Forever
- **Category:** GPU + WASM heap
- **Evidence:**
  - `blender/source/blender/gpu/webgpu/webgpu_context.cc:1200-1207, 1408-1429`:
    ```cpp
    std::unordered_map<const WebGPUTexture *, DepthSnap> g_depth_snaps;
    std::vector<std::pair<uint64_t, WGPUBuffer>> g_depth_free_bufs;
    ```
    - Every 3D viewport (`dtxl_depth`, `w >= 256`) allocates a full-res CPU `std::vector<float>` (`w × h × 4 B`: ~3.5 MB at 1×, ~14 MB at 2×) in `DepthSnap::depth` (~120 ms after every redraw!).
    - `g_depth_free_bufs` permanently keeps the **2 largest** `MapRead` GPU buffers ever allocated (lines 1408–1421: 2 × 3.5–14 MB = **7–28 MB GPU**), never freed even when switching to non-3D workspaces (UV/Compositing/Shader) or shrinking the viewport.
- **Estimated MB saved on iPad (estimate):** **7–28 MB** (2× `MapRead` GPU buffers + CPU float copy when viewport shrinks/switches away).
- **How to measure:** Check `gst.buf_mb` + `gst.hist` for `MapRead` buffers (`usage & 1`) and `g_depth_free_bufs` capacities after opening a fullscreen 3D view and then switching to Compositing/UV Editing.
- **Minimal fix:** Keep at most **1** `g_depth_free_bufs` buffer (only 1 viewport captures at a time), release it if unused for >5 s or when `g_depth_snaps.empty()`, and consider 16-bit depth or half-res depth snapshot on iPad (4× smaller CPU+GPU footprint; depth snap is only used for click-orbit pivot / gizmo depth pick).
- **Risk:** Low. Half-res/16-bit depth pick needs a quick precision check on far-clip scenes; capping `g_depth_free_bufs` to 1 + idle release has near-zero risk.
- **Confidence:** High.

### 20. `WebGPUContext::~WebGPUContext()` Leaks Almost All Context-Owned GPU Resources
- **Category:** GPU + WebKit Malloc + Leak
- **Evidence:**
  - `blender/source/blender/gpu/webgpu/webgpu_context.cc:438-473`: destructor releases only `encoder_`, `default_sampler_`, `capture_src_`, `render_pipelines_`, `compute_pipelines_`, `queue_`.
  - **Leaked on every `~WebGPUContext()`** (secondary/offscreen contexts, preview/thumbnail renders, F12 render contexts):
    - `bind_group_cache_` (pins destroyed textures & buffers inside WebKit!)
    - `snapshot_textures_` & `snapshot_buffers_`
    - `backbuffer_color_`, `backbuffer_depth_`
    - `uni_arena_buf_`, `uni_arena_retired_`
    - `null_attr_buffer_`
    - `nearest_sampler_`, `state_samplers_`
    - `dummy_storage_views_` (AND at `webgpu_context.cc:827`, the backing `WGPUTexture tex` created for each dummy view is leaked immediately — never stored or released!)
    - `bound_ubo_[]`, `bound_ssbo_[]`, `bound_texbuf_[]` (which hold `wgpuBufferAddRef` references)
    - `occ_qset_`, `surface_`
- **Estimated MB saved on iPad (estimate):** **5–40 MB per destroyed context** (each F12 render or offscreen preview context that is created and torn down).
- **How to measure:** Trigger 5× F12 renders or `.blend` saves with thumbnail generation (`?thumbsolid=0`) and watch `gst.wgpu_live`, `gst.buf_mb`, `gst.tex_mb` climb monotonically.
- **Minimal fix:** Release/destroy every listed member in `~WebGPUContext()` (calling `clear_bind_group_cache()`, `wgpu_texture_free` / `wgpu_buffer_free`, releasing samplers/views/bound refs/surface/query set), and call `wgpuTextureRelease(tex)` right after `wgpuTextureCreateView(tex, &vd)` at `webgpu_context.cc:836` (the view retains the texture).
- **Risk:** Low. Standard destructor hygiene.
- **Confidence:** High.

### 21. Always-On `creator.cc` GPU Telemetry Instrumentation & Unbounded Label Maps
- **Category:** JS / WebKit Malloc + Leak
- **Evidence:**
  - `blender/source/creator/creator.cc:466-567`: runs unconditionally on **every** boot (even when `?tel=0`):
    - Wraps `createBuffer`, `createTexture`, `createView`, `createBindGroup`, `writeBuffer`, `writeTexture`, `submit`, `mapAsync`, `create*Pipeline*`.
    - Registers **every** GPU buffer and texture ever created in a `WeakMap` (`grecs`) + `FinalizationRegistry` (`greg`) + allocates `{k, size, dead, tk}` record + concatenated label/format/size key strings.
    - `gst.hist`, `gst.hbytes`, `gst.thist` (`creator.cc:514`) accumulate entries for every unique `label/usage` or `label/format/size` string **forever** (never bounded or reset).
    - Every 1 s (`gpost`, line 477) calls `Object.keys(WebGPU.Internals.jsObjects).length` (allocating an array of every live Emscripten WebGPU handle) and posts a full cloned copy of `gst` (including `hist`, `hbytes`, `thist`, `tlive`) over `BroadcastChannel("blender-gpumem")` — even when no telemetry listener is open.
- **Estimated MB saved on iPad (estimate):** **5–20 MB** JSC / WebKit Malloc over long sessions (plus avoids GC churn & `FinalizationRegistry` pressure on iPad Safari).
- **How to measure:** Compare Safari `WebKit Malloc` and GC pause frequency after 10 min of `?auto=soak` with `creator.cc:466-567` gated behind `ENV.WGPU_GPUMEM` vs always-on.
- **Minimal fix:** Keep only lightweight integer counters (`buf_mb`, `tex_mb`) needed by `memwarn` on production boots; gate `FinalizationRegistry` per-object `tlive`, unbounded `hist`/`hbytes`/`thist`, `Object.keys(WebGPU.Internals.jsObjects)`, and `BroadcastChannel` posting behind `telEnabled` / `ENV.WGPU_GPUMEM=1`.
- **Risk:** Low. Verify `main.js` `memwarn` only reads `buf_mb` + `tex_mb` (or feed `memwarn` from C++ `g_live_buf_bytes`/`g_live_tex_bytes` directly with zero JS wrappers).
- **Confidence:** Medium.

### 22. `wgpu_canvas_read_js` Un-Unconfigured `OffscreenCanvas` Strips + Static `g_capture_buf` + `read_color_sync` WASM Spike
- **Category:** GPU + WASM heap
- **Evidence:**
  - `blender/source/blender/gpu/webgpu/webgpu_context.cc:3130-3165`:
    ```js
    for (var r0 = 0; r0 < h; r0 += rowsPer) {
      var cv = new OffscreenCanvas(w, ch);
      var cx = cv.getContext('webgpu'); cx.configure(...);
      ...
      var s2 = new OffscreenCanvas(w, ch);
      var g = s2.getContext('2d', {willReadFrequently : true});
    ```
    Allocates a fresh WebGPU `OffscreenCanvas` (swapchain texture) + 2D `OffscreenCanvas` (CPU backing store) **for every strip** (`h / rowsPer` = 10–15 strips at 1080p) without calling `cx.unconfigure()` or setting `cv.width = cv.height = s2.width = s2.height = 0` — leaving 10–15 WebGPU+2D canvas backing stores awaiting Safari GC simultaneously (~30–60 MB transient GPU+CPU peak).
  - `blender/source/blender/gpu/webgpu/webgpu_context.cc:290, 636-645`: static `g_capture_buf` (`MapRead` GPU buffer, 16–32+ MB at F12 res) and `g_capture_pixels` are **never freed** once used.
  - `blender/source/blender/gpu/webgpu/webgpu_context.cc:3317-3326`: `read_color_sync()` allocates `std::vector<float> rgba(w * h * 4)` (~33 MB at 1920×1080) in WASM heap, permanently dirtying 33 MB of WASM pages on iPad!
- **Estimated MB saved on iPad (estimate):** **10–40 MB** peak/permanent dirty RAM on F12 render, thumbnail readback, or pixel capture.
- **How to measure:** Press F12 (1920×1080) and compare `footprint` (`IOAccelerator`, `WebKit Malloc`, WASM dirty pages) before/after.
- **Minimal fix:**
  1. Reuse a single `cv` + `s2` pair across all strips of the loop (resize once to `(w, Math.min(rowsPer, h) * K)`), and in `finally` call `cx.unconfigure(); cv.width = cv.height = s2.width = s2.height = 0;`.
  2. Free `g_capture_buf` / `g_capture_pixels` right after capture read completes.
  3. In `read_color_sync()`, convert directly into `r_data` strip-by-strip when format != RGBA32F instead of allocating a full-frame `std::vector<float>`.
- **Risk:** Low.
- **Confidence:** Medium.

### 23. `WebGPUUniformBuf` Permanent CPU Shadow + `WebGPUTexture::clear()` Full-Volume CPU Vector + Release Link Script Drift
- **Category:** WASM heap + Build/WASM code
- **Evidence:**
  - `blender/source/blender/gpu/webgpu/webgpu_uniform_buffer.cc:41-43`: `if (data_ == nullptr) { data_ = MEM_new_zeroed(alloc_size_, "WebGPUUniformBuf"); }` — never freed after upload (~2–6 MB across hundreds of UBOs).
  - `blender/source/blender/gpu/webgpu/webgpu_texture.cc:1062`: `std::vector<uint8_t> zeros(row * size_t(std::max(h_, 1)) * size_t(depth_or_layers), 0);` — clearing a non-renderable 3D/array texture allocates the **entire** volume in WASM heap (e.g. 20–50 MB spike on large 3D/array clear, permanently dirtying WASM pages).
  - `scripts/link_blender_release.sh:141-161` vs `scripts/.link53.sh:174-205`: `link_blender_release.sh` omits both `scripts/wasm_strip_names.py` (~76 MB `name` section → **+170 MB browser RAM**, per `.link53.sh:174`) AND `wasm-opt -O2` (151→125 MB wasm → **+79 MB** JIT/code RAM). (Production uses `.link53.sh`, so 0 MB today, but a dangerous trap if `link_blender_release.sh` is invoked.)
- **Estimated MB saved on iPad (estimate):** **2–10 MB** runtime steady (plus avoids 20–50 MB permanent WASM dirty-page spikes on 3D texture clears; **+170–249 MB** saved if `link_blender_release.sh` is ever used).
- **How to measure:** Check `malloc_stats` around `WebGPUTexture::clear` on 3D/array textures; check `wasm-objdump -h blender.wasm | grep name` on release builds.
- **Minimal fix:**
  1. Free `WebGPUUniformBuf::data_` after upload (UBO `update()` always receives caller's `const void *data`).
  2. In `WebGPUTexture::clear()`, upload slice-by-slice (`1` layer/depth slice buffer, or reuse a single row/slice buffer) instead of allocating `w * h * d * bpp` at once; skip CPU upload completely when `is_zero` on a freshly created (spec-zeroed) texture.
  3. Port `wasm_strip_names.py` + `wasm-opt` from `scripts/.link53.sh` into `scripts/link_blender_release.sh` (or remove the duplicate script).
- **Risk:** Low.
- **Confidence:** High.

---

## Already Fixed / Verified Non-Issues (Do Not Re-Investigate)

Verified directly in current code so future work does not duplicate solved items:
- **`wasmBytes` retention (`demo/src/main.js:738-742, 2674`):** Properly nulled after `WebAssembly.instantiate`; `Promise.all` result discarded.
- **`zstdWorker` (~230 MB WASM heap, `demo/src/main.js:743`):** Terminated immediately on normal path (`if (zstdWorker) zstdWorker.terminate()`). Only the `zstdMain` fallback leaks (Finding #16).
- **`assetsTar` (~64 MB) on WebKit (`demo/src/main.js:750-803`):** `?tardisk=1` defaults ON on WebKit, streams tar to OPFS and nulls `assetsTar = null` (but `ProviderFile` pulls files back into WASM heap — Finding #7).
- **Main-thread `__WGSL_CACHE__` duplicate (`demo/src/main.js:2720-2722`):** Dropped; only the render worker loads it (Finding #15).
- **Files panel download Blob URL (`demo/src/touch.js:681`):** `URL.revokeObjectURL(a.href)` fixed in G7 (`setTimeout(..., 15000)`).
- **`WebGPUIndexBuf` CPU shadow (`webgpu_index_buffer.cc:79-90`, `webgpu_batch.cc:1267`):** Non-point IBO shadows are already freed on first draw (`drop_shadow()`, G3 step 3).
- **`WebGPUVertexBuffer::upload_data()` dirty flag (`webgpu_vertex_buffer.cc:135`):** Cleared on upload (G3 step 1).
- **`snapshot_textures_` (`webgpu_context.cc:1601-1652`):** `snapshot_gc()` frees unused texture snapshots every `end_frame()` (R1).
- **EEVEE irradiance atlas (`eevee_lightprobe_volume.cc:42-76`):** Shrunk to 1 brick row (`64×4×17`) on `__EMSCRIPTEN__` when no baked volume probes exist.
- **EEVEE sphere probe atlas (`eevee_lightprobe_sphere.cc:18`, `main.js:2697`):** `BLENDER_WEB_PROBE_1K=1` defaults ON on iPad (1024² instead of 2048², −64 MB, R1).
- **EEVEE shadow tilemap pool when shadows OFF (`eevee_shadow.cc:157-207`):** Kept at 1×1 placeholder while `!module.enabled_` (R1).
- **Workspace switch / editor close viewport teardown (`screen_edit.cc:909, 947-971`, `wm_draw.cc:684-697`, `gpu_viewport.cc:643-655`):** `ED_screen_exit()` calls `WM_draw_region_free()` → `GPU_viewport_free()` → frees `DRWData` & viewport textures (residual RAM comes from `WebGPUTexturePool` 8-cycle delay, `g_buf_pool`, and `g_depth_free_bufs` — Findings #6, #10, #19).
- **`INITIAL_MEMORY=1073741824` (`scripts/.link53.sh:159`):** Safari `footprint` verified virtual reservation is not counted against Jetsam; only touched dirty pages (~150–210 MB) count (`PAMET.md:17`).
- **BLF glyph atlas (`blf_glyph.cc:1536-1552`):** Allocates minimal height `bitmap_len / tex_size_max + 1` rows (`R8Unorm`, ~64–256 KB per font size), not full 8192².
- **Service Worker `BIN_CACHE` (`demo/public/sw.js`):** Cache API is disk storage, not tab RAM (separate from iPad Jetsam limit).

---

## Suggested Fix Order (Max iPad MB per Effort)

1. **Quick wins (~160–350 MB, low risk, 1–2 days):**
   - Finding #2 (`ovrPatch` `WeakMap` outer key + gate on `_isWebKit` + move point-sprite `240/241` to uniform)
   - Finding #1 (iPad `THREADS_N=2`, `OPENIMAGEIO_THREADS=1`, `POOL_N=5`, single shared/revoked pthread boot script)
   - Finding #8 (drop `WebGPUShader` `*_src_` & `*_wgsl_` after module creation using override bitmask)
   - Finding #6 (`g_buf_pool` 48→10 MB cap + 60-flush eviction) & Finding #10 (`WebGPUTexturePool` `max_unused_cycles_=2` + force-free on engine teardown)
   - Finding #4 (`VolumeModule` free SSBO twins + aux textures when `!enabled_`) & Finding #5 (`fb_dummy_attachment` idle free)
   - Finding #11 (`_pack_uploads()` unlink + `/uploads` cleanup) & Finding #14 (`StudioLight` free CPU `ImBuf` after GPU upload)
   - Finding #9 (`~WebGPUShader()` prune pipelines) & Finding #20 (`~WebGPUContext()` cleanup)
2. **Medium effort (~80–250+ MB on real scenes):**
   - Finding #3 (drop `WebGPUStorageBuf` GPU-only CPU shadow; GPU instanced `PointExpand` so `DEVICE_ONLY` VBOs drop CPU shadow + eliminate 4× VBO & `point_quad_ibo`)
   - Finding #7 (`ProviderFile` release read-only `buffer` on `close()` with 2–4 MB LRU)
   - Finding #12 (`UNDO_MB=96..128` on iPad) & Finding #13 (`imm_ring` 4–8 MB cap) & Finding #15 (`__WGSL_CACHE__` evict/clear post-warmup)
3. **Polish / leak hygiene (~30–100 MB over long sessions / edge cases):**
   - Findings #16, #17, #18, #19, #21, #22, #23.
