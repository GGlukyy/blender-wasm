# GPU Memory Analysis (Blender 5.3.1 WebGPU, `6eed539dc4c`)

Epistemic tags used throughout:
- **`[certain from code]`**: directly verified in C++/JS source at cited `file:line` (or measured constants in `docs/REALFILES.md` / `docs/BACKLOG.md`).
- **`[estimate]`**: calculated from code formulas + scene/compiler parameters (arithmetic shown).
- **`[guess]`**: browser GPU-process internal allocator / driver behavior not directly observable from JS/WASM without native profiler.

Note on `"textures 0.7 GB"` **`[certain from code]`**: HUD/perf `tex_mb` (`webgpu_context.cc:95, 2156`, `demo/src/main.js:1039, 1227`) reads `g_stat_tex_bytes`, which **only** counts `WebGPUTexture::init_internal()` (`webgpu_texture.cc:285, 387`). It excludes **all** `WGPUBuffer`s, **all** `WGPUShaderModule`s & pipelines, Dawn/WebKit `writeBuffer` staging slabs, `snapshot_textures_`, window backbuffers + canvas swapchain, and `fb_dummy_attachment`.

---

## 1. Every GPU Allocation (`[certain from code]`)

Paths under `source/blender/gpu/webgpu/` unless prefixed with `demo/`. `align4(x) = (x + 3) & ~3`, `align16(x) = (x + 15) & ~15`, `align256(x) = (x + 255) & ~255`.

### 1.1 Buffers (`WGPUBuffer`)

| `file:line` | Creator | Size formula | When freed | Shrinks? |
|---|---|---|---|---|
| `webgpu_storage_buffer.cc:87` | `WebGPUStorageBuf::ensure_buffer` (`wgpuDeviceCreateBuffer`, bypasses `g_buf_pool`) | `align4(size_in_bytes_)` | `~WebGPUStorageBuf` (`:40`) via `wgpu_buffer_free`, or replaced by COW (`:114`) | Never on `WebGPUStorageBuf`; caller `StorageArrayBuffer::trim_to_next_power_of_2` (`DRW_gpu_wrapper.hh:396`) recreates SSBO but never below template `len` |
| `webgpu_storage_buffer.cc:109` | `WebGPUStorageBuf::cow_if_pass_open` (`wgpu_buffer_acquire`) | `alloc_size_` | Replaces `buffer_` on `update()`/`:151` or `clear(v!=0)`/`:213` while `ctx->pass_open()`; old buffer queued to `wgpu_buffer_free` | No |
| `webgpu_storage_buffer.cc:250` | `WebGPUStorageBuf::read` (`read_staging_`, `MapRead\|CopyDst`) | `align4(size_in_bytes_)` | On size mismatch (`:242`), first sync-map failure without JSPI (`s_dead`, `:270`), or `~WebGPUStorageBuf` (`:44`) | Reallocated exact on size mismatch |
| `webgpu_vertex_buffer.cc:96` | `WebGPUVertexBuffer::ensure_buffer` (`wgpu_buffer_acquire` if `data_`, else `wgpuDeviceCreateBuffer`) | `align4(padded)`; `padded = align16(used) + align4(stride)` if `attr_len==1 && stride<16` (`:74`), else `size_used_get()` | `release_data()` (`:61`), `~WebGPUVertexBuffer` (`:29`), or growth (`:101`) via `wgpu_buffer_free` | **No** (`buffer_size_ >= padded` early-out at `:81`) |
| `webgpu_vertex_buffer.cc:119` | `WebGPUVertexBuffer::cow_if_pass_open` (`wgpu_buffer_acquire`) | `buffer_size_` | Old buffer queued to `wgpu_buffer_free` on `upload_data()`/`update_sub()` while `pass_open()` | No |
| `webgpu_index_buffer.cc:46` | `WebGPUIndexBuf::ensure_buffer` (`wgpu_buffer_acquire`) | `align4(size_get())` (`0` for subrange IBO sharing `src_`) | `~WebGPUIndexBuf` (`:24`) or growth (`:51`) via `wgpu_buffer_free` | **No** (`buffer_size_ >= needed` at `:33`) |
| `webgpu_uniform_buffer.cc:58` | `WebGPUUniformBuf::ensure_buffer` (`wgpu_buffer_acquire`) | `align16(size_in_bytes_)` | `~WebGPUUniformBuf` (`:36`) via `wgpu_buffer_free` | No (fixed at construction) |
| `webgpu_uniform_buffer.cc:77` | `WebGPUUniformBuf::cow_if_pass_open` (`wgpu_buffer_acquire`) | `alloc_size_` | Old buffer queued to `wgpu_buffer_free` on `update()` (when `memcmp != 0` or `ever_bound_as_ssbo_`, `:96`) or `clear_to_zero()` while `pass_open()` | No |
| `webgpu_immediate.cc:105` (fallback `:129`) | `WebGPUImmediate::end` (`imm_ring`) | Starts `max(aligned_draw, 1 MB)`, doubles (`cap * 2`) up to `max_ring = 32 MB` (wraps to 0 with `flush_encoder` at 32 MB) | On growth (`:111`) or `~WebGPUImmediate` (`:36`) via `wgpu_buffer_free` | **No** (measured 1–2 MB in 97% of frames, max 8 MB in `BACKLOG.md` G12 #13) |
| `webgpu_context.cc:180-288` | `g_buf_pool` (freed-buffer cache inside `wgpu_flush_buffer_frees` / `wgpu_buffer_acquire`) | Retains freed buffers `<= 4 MB` each (`pow2` buckets `>= 256 B`), cap `48 MB` total / `400` total / `256` per `(size, usage)` bucket | Evicted & `wgpuBufferDestroy`ed when unused for `> 1000` `wgpu_flush_buffer_frees()` calls (swept every 64 flushes, `:275`) | Yes, after 1000 flushes idle (measured 0.3–5 MB in `BACKLOG.md` G12 #6) |
| `webgpu_context.cc:755, 787, 886, 3530` | `g_capture_buf` (`CopyDst\|MapRead`, fallback sync readback & debug probes) | `align256(w * bpp) * h` | Only replaced when `need > g_capture_cap` (**never freed at shutdown**) | **No** |
| `webgpu_context.cc:1207, 1212` | `WebGPUContext::occlusion_pool_read` (`occ_resolve`, `occ_map`) | `count * 8` B each | `occ_resolve` via `wgpu_buffer_free` after `flush_encoder` (`:1220`); `occ_map` destroyed+released in `mapAsync` callback (`:1160`) | Transient |
| `webgpu_context.cc:1359` | `WebGPUContext::film_capture_async` (`film_map`, `CopyDst\|MapRead`) | `align256(w * bpp) * h` | Destroyed+released in `mapAsync` callback (`:1286`) | Transient |
| `webgpu_context.cc:1582` | `WebGPUContext::depth_snapshot_capture` (`depth_snapshot`, `CopyDst\|MapRead`, 120 ms idle timer) | `align256(w * 4) * h` | Recycled into static `g_depth_free_bufs`, keeping **2 largest** buffers forever (`:1476-1492`); smaller ones destroyed | **No** (top 2 kept, ~7–16 MB total; G12 #19) |
| `webgpu_context.cc:1699` | `WebGPUContext::uniform_arena_alloc` (`uniform_arena`, `Uniform\|CopyDst`, push-constant slices) | `max(align256(bytes), 256 KB)` per slab | Rolled slabs in `uni_arena_retired_` queued to `wgpu_buffer_free` on `uniform_arena_reset()` (`:1656`, every `present_backbuffer` or `flush_encoder`) | Active slab `uni_arena_buf_` stays (`256 KB`); retired slabs freed every frame |
| `webgpu_context.cc:1720` | `WebGPUContext::null_attribute_buffer` (`null_attr`, `mappedAtCreation`) | `64` B | Never (`~WebGPUContext` omits release) | Fixed 64 B |
| `webgpu_context.cc:1756` | `WebGPUContext::snapshot_buffer` (`snapshot_buffers_`, read-only SSBO alias copy) | `size` B per `(size ^ (ordinal << 60))` key | **Never** | **No** (measured tiny, only EEVEE `light_buf`, G12 #18) |
| `webgpu_context.cc:3215` | `WebGPUContext::read_small_sync` (`CopyDst\|MapRead`, gated on `WGPU_SYNC_READ`) | `align4(bytes)` | Destroyed+released synchronously (`:3239`) | Transient |
| `webgpu_context.cc:3331` | `wgpu_canvas_read_js` (`ubuf`) | `16` B | `ubuf.destroy()` in `finally` (`:3387`) | Transient |
| `webgpu_batch.cc:450` | `point_quad_index_buffer` (`point_quad_ibo`, static) | `max(points, s_cap * 2, 4096) * 24` B | Old freed on growth; **latest never freed** | **No** |
| `webgpu_batch.cc:483` | `fan_index_buffer` (`tri_fan_ibo`, static) | `(max(verts, s_cap * 2, 256) - 2) * 12` B | Old freed on growth; **latest never freed** | **No** |
| `webgpu_batch.cc:569, 573` | `point_indirect_convert` (`point_indirect_in`, `point_indirect_out`, static) | `max(count, 64) * 20` B each | Old freed on growth; **latest never freed** | **No** |
| `webgpu_batch.cc:952, 982` | `WebGPUBatch::draw_expanded` (`point_expand_ibo`, `point_expand_vbo` per VBO) | IBO: `points * 24` B; each VBO: `points * 4 * stride` B | `PointExpand::free()` via `wgpu_buffer_free` on VBO/IBO generation change or `~WebGPUBatch` | Rebuilt to exact `points` when source VBO/IBO changes |
| `webgpu_backend.hh:457, 501, 594` | Debug `MapRead` buffers (`WGPU_SUM_SHADER`/`UBO`/`TEX`, off by default) | `src_size` / `alloc_size` / `bpr * h` | Destroyed+released synchronously | Transient |

### 1.2 Textures, Views & Swapchains (`WGPUTexture`, `WGPUTextureView`)

| `file:line` | Creator | Size formula | When freed | Shrinks? |
|---|---|---|---|---|
| `webgpu_texture.cc:367, 402` (+ views `:432, 480, 498, 540, 600`) | `WebGPUTexture::init_internal` (`wgpuDeviceCreateTexture` + default/attachment/mip/sample/storage `WGPUTextureView`s) | $\sum_{m=0}^{\text{mips}-1} \max(1, w \gg m)\max(1, h \gg m) L_m \cdot \text{bpp} \cdot \text{samples}$ (**only** allocation counted in `tex_mb`) | `~WebGPUTexture` (`:250-291`) releases views & queues `wgpu_texture_free` (`wgpuTextureDestroy` at next `flush_encoder`) | No (recreated by caller on resize) |
| `webgpu_texture_pool.cc:76` | `WebGPUTexturePool::acquire_texture_impl` | Exact `(w, h, format, usage)` `WebGPUTexture` per miss (no cross-format memory aliasing, unlike `VKTexturePool`) | `WebGPUTexturePool::reset()` deletes entries with `unused_cycles >= 8` (`max_unused_cycles_ = 8`, `:46`) or `force_free` | Yes, after 8 unused frames (G12 #10: 19–24 MB) |
| `webgpu_framebuffer.cc:385-386` | `WebGPUFrameBuffer::begin_render_pass` (`fb_dummy_attachment`, static `R8Unorm`) | `max(s_w, width_) * max(s_h, height_) * 1` B (up to `8192² = 64 MB`; `0 MB` backing when `TRANSIENT_ATTACHMENT` `0x20` supported, `:367-378`) | Old destroyed on growth; **latest never freed** | **No** (G12 #5) |
| `webgpu_context.cc:1076, 1086` | `WebGPUContext::dummy_storage_view` (`dummy_storage_views_`) | `1 * 1 * 1 * bpp` (4–16 B each) | `~WebGPUContext` (`:946`) | No (< 1 KB total) |
| `webgpu_context.cc:1825, 1858` | `WebGPUContext::snapshot_for_sampling` (`snapshot_textures_` + per-draw `make_view_of`) | Full-mip/layer clone of aliased sampled+storage texture (**untracked** in `tex_mb`) | `snapshot_gc()` at `end_frame()` (`:1872-1895`) destroys entries **not** used in 2 consecutive frames (`hot = last==f && prev+1==f`) | Freed after 1 non-using frame; **stays live while pass runs every consecutive frame** |
| `webgpu_context.cc:1956-1959, 1978, 2008` | `ensure_backbuffer` & `present_backbuffer` (`window_backbuffer_color`, `window_backbuffer_depth`, `WGPUSurface` swapchain) | Backbuffers: `w * h * (4 + 8)` B + browser canvas swapchain `2..3 * w * h * 4` B (**untracked** in `tex_mb`) | Recreated on window resize (`:1945`); freed in `~WebGPUContext` (`:953`) | Yes, on window shrink |
| `webgpu_context.cc:3325, 3334, 3356` | `wgpu_canvas_read_js` (`tmp` texture + WebGPU `OffscreenCanvas(w, min(h,1024))` + 2D `OffscreenCanvas`) | `tmp`: `w * h * bpp`; strip canvases: `w * min(h,1024) * 4` B × swapchain count (only on `read_color_sync`: F12 / thumbnails) | `tmp.destroy()` in `finally` (`:3387`); `OffscreenCanvas` swapchains not `unconfigure()`d, wait for JS GC | Transient (GC-delayed) |

### 1.3 Shaders, Pipelines, Bind Groups, Queries & Implicit Staging

| `file:line` | Creator | Size formula | When freed | Shrinks? |
|---|---|---|---|---|
| `webgpu_shader.cc:63` (`:28, 39, 49, 69`) | `WebGPUShader::vertex_module[_depth_bias]` / `fragment_module` / `compute_module` (`wgpuDeviceCreateShaderModule`) | 2–3 unspecialized `WGPUShaderModule`s per drawn graphics `WebGPUShader` (1 per compute): GPU-process WGSL AST + semantic IR (`tint::Program` / WebKit IR, ~25–50× WGSL bytes **`[estimate]`**) + C++ `vertex_wgsl_` in WASM | **Only in `~WebGPUShader()`** (`:1365-1376`) | **Never** |
| `demo/src/main.js:3504, 3541-3542` | `ovrPatch` (`createShaderModule` `codeIds`/`srcOf` + `specialize` -> `specCache`) | `+1` specialized `GPUShaderModule` in `specCache` (`Map`) per unique `(shader_id, constants_json)` + full raw WGSL string key in `codeIds` (`Map`) | **`specCache` and `codeIds` are NEVER freed or evicted (not even after `~WebGPUShader()`)** | **Never (session-long leak)** |
| `webgpu_batch.cc:1243, 2003`; `webgpu_context.cc:510, 534`; `webgpu_backend.hh:286, 663` | `WebGPUContext::render_pipelines_` & `compute_pipelines_` (+ static utility pipelines at `webgpu_batch.cc:553`, `webgpu_context.cc:2060, 2330, 3317`) | 1 PSO (driver ISA + metadata, ~1–4 MB for uber-shaders **`[estimate]`**) per 64-bit hash `(shader->uid, spec_hash, topo, targets, depth/stencil/blend/cull, vb_layouts, expand_points)` | **Only when `~WebGPUShader()` calls `free_shader_pipelines_all_contexts(uid)`** (`webgpu_shader.cc:1364`) or `~WebGPUContext()` | **Never while `WebGPUShader` lives** |
| `webgpu_context.cc:3000` (+ transient `:2096, 2373, 2520, 2531`, `webgpu_batch.cc:601`) | `WebGPUContext::build_bind_group` (`bind_group_cache_`) | Up to `2048` `WGPUBindGroup`s per context; `AddRef`s every bound `WGPUBuffer`, `WGPUTextureView`, `WGPUSampler` (`:3025-3036`) | Evicts oldest `1024` at `2048` (`:2964`); views scrubbed on texture free (`:314`); cleared in `~WebGPUShader()` (`webgpu_shader.cc:1363`); **not** scrubbed on buffer free | Capped at 2048 (evicts 1024) |
| `webgpu_context.cc:1004, 1049, 1123, 1933` | Samplers (`default_sampler_`, `nearest_sampler_`, `state_samplers_`) & `occ_qset_` (`WGPUQuerySet`) | `< 64` samplers; `occ_qset_`: `max(needed, 256) * 8` B | `default_sampler_` & `occ_qset_` in `~WebGPUContext`; `state_samplers_`/`nearest_sampler_` never | **No** (< 64 KB) |
| `webgpu_context.hh:60`; `webgpu_texture.cc:864, 1080` | `wgpuQueueWriteBuffer` / `wgpuQueueWriteTexture` -> **Dawn / WebKit IPC + GPU-process `UploadAllocator` ring slabs** | $\ge \sum(\text{bytes written across all uncompleted } \text{Queue::Submit serials})$, sub-allocated from 4 MB–64+ MB upload ring slabs **`[estimate]`** | Reclaimed by Dawn/WebKit after GPU hardware fence signals for that `submit()` | Ring slabs release after GPU drains queue (high-water mark may persist **`[guess]`**) |

### 1.4 Comparison with `gpu/vulkan/` Memory Reuse (`[certain from code]`)

1. **Shader modules (`vk_shader.cc:669-675`)**: `VKShader::finalize_shader_module` clears `original_sources`, `combined_sources`, and `spirv_binary` immediately after `vkCreateShaderModule`, creates **1** `VkShaderModule` per stage (specialization constants pass via `VkSpecializationInfo`, zero duplicated modules), uses `VK_EXT_vertex_input_dynamic_state` (`vk_shader.cc:1385`) so vertex buffer layouts do **not** multiply pipelines, and deduplicates ISA via `VkPipelineCache`.
2. **Static VBO CPU shadows (`vk_vertex_buffer.cc:231-233`)**: `VKVertexBuffer::upload_data()` runs `if (usage_ == GPU_USAGE_STATIC) { MEM_SAFE_DELETE(data_); }`. `WebGPUVertexBuffer::upload_data()` (`webgpu_vertex_buffer.cc:129-145`) keeps `data_` in WASM forever.
3. **Pooled texture memory aliasing (`vk_texture_pool.cc`)**: `VKTexturePool` sub-allocates non-overlapping transient render targets as offset segments inside shared `VmaAllocation` memory blocks. WebGPU 1.0 has no `vkBindImageMemory` / heap aliasing, so `WebGPUTexturePool` holds separate `GPUTexture` allocations per exact `(w, h, format, usage)`.
4. **Frames-in-flight backpressure (`vk_work_in_flight.cc:27-46` vs `webgpu_backend.hh:98-103`)**: `VKWorkInFlight` throttles submissions via timeline semaphores and reclaims `VKDiscardPool` resources per completed timeline value; `WebGPUWorkInFlight` is a no-op (`WGPU_BP=1` only runs in `wm.cc:842` on iPad, off on PC).

---

## 2. What Grows with Instances, Materials, and Every Redraw

### 2.1 Growth with Instances ($N$ `ResourceHandle`s, $P = \text{next\_pow2}(N)$) **`[certain from code]`**

Each Geometry Nodes `DupliObject` instance receives its own `ResourceHandle` (`draw_manager.hh:392-405`). `StorageArrayBuffer::get_or_resize` rounds capacity to $P = \text{power\_of\_2\_max\_u}(N)$ (`DRW_gpu_wrapper.hh:386`), so at $N = 2^k + 1$ allocated bytes are **$2\times$ used bytes**. Also, `StorageArrayBuffer` allocates a **1:1 CPU `MEM_new` mirror in WASM heap even when `device_only = true`** (`DRW_gpu_wrapper.hh:344, 362`).

| Owner (`file:line`) | Buffers | GPU bytes formula | Notes |
|---|---|---|---|
| `draw::Manager` (`draw_manager.hh:57-61, 95-103`, `draw_shader_shared.hh:93-155`) | `matrix_buf` (`SwapChain<...,2>` of `ObjectMatrices` 128 B), `bounds_buf` (`2×` `ObjectBounds` 80 B), `infos_buf` (`2×` `ObjectInfos` 64 B), `attributes_buf` (`ObjectAttribute` 20 B) | $544 \cdot P + 20 \cdot \text{next\_pow2}(N \cdot A)$ | Current + previous frame swapchains; uploaded every sync (`push_update()`) |
| `eevee::VelocityModule` (`eevee_velocity.hh:93-98`, `eevee_velocity.cc:172-209`, `eevee_velocity_shared.hh:56`) | `object_steps[CURRENT, PREVIOUS]` (`2×` `float4x4` 64 B), `indirection_buf` (`VelocityIndex` 48 B) | $176 \cdot P$ | Runs on every instance even in static viewport; also grows CPU `velocity_map` (`Map<ObjectKey, VelocityObjectData>`) |
| Single-view `draw::View` (`draw_view.cc:280-287`) | `visibility_buf_` (`view_len == 1`, 1 bit/instance) | $\text{ceil4}(\lceil N/32 \rceil) \cdot 4 \approx N/8$ | Cleared to `0xFFFFFFFFu` via CPU `writeBuffer` every `compute_visibility` |
| 64-view `ShadowView` (`eevee_shadow.hh:311`, `eevee_shadow.cc:1294-1303`) | `visibility_buf_` (`view_len == 64`, 2 words/instance; **PC only**, skipped when `shadows.enabled_ == false`) | $8 \cdot N$ | Cleared to `0xFFFFFFFFu` via CPU `writeBuffer` every shadow loop |
| Each single-view `PassMain` `DrawMultiBuf` (`draw_command.hh:652-678`, `draw_command.cc:861-866`) | `prototype_buf_` (16 B), `resource_id_buf_` (`4 B * view_len`, `view_len=1`) | $20 \cdot \text{next\_pow2}(N_p)$ per pass | Active in Material Preview: `Deferred.Prepass` + `Deferred.Shading` (+ `Overlay` passes if overlays on; + `Probe` / `Forward` if used) |
| **`Shadow.Surface` `PassMain` `DrawMultiBuf`** (`eevee_pipeline.hh:124`, `draw_command.cc:864`) | `prototype_buf_` ($16 \cdot P_{\text{sh}}$) + **`resource_id_buf_` ($\text{next\_pow2}(64 \cdot N_{\text{sh}}) \times 4\text{ B}$)** | **$272 \cdot P_{\text{sh}}$** (`resource_id_buf_` alone = **$256 \cdot P_{\text{sh}}$**) | **PC (`shadows.enabled_ == true`)**: at $N_{\text{sh}} = 131{,}073 \implies P_{\text{sh}} = 262{,}144$, single `resource_id_buf_` = **67.1 MB** GPU + **67.1 MB** WASM. On iPad (`shadows.enabled_ == false`), only `prototype_buf_` ($16 \cdot P_{\text{sh}}$) is populated during sync; `generate_commands` never runs |
| `ShadowModule` caster lists (`eevee_shadow.cc`) | `curr_casters_`, `prev_casters_`, `jittered_transparent_casters_` | $4 \cdot N_{\text{casters}}$ each | Only when `shadows.enabled_ == true` |

**Total persistent GPU SSBO bytes per instance** (1 copy, excluding equal WASM mirror):
- **iPad (`use_shadows = False`, 2 deferred `PassMain`s + `Shadow.Surface` `prototype_buf_`)**: $\approx \mathbf{776 \cdot P\text{ B}}$ (`776–1,552 B/instance`).
- **PC (`use_shadows = True`, + 64-view `Shadow.Surface` `resource_id_buf_` + `ShadowView` visibility)**: $\approx \mathbf{1,040 \cdot P\text{ B}}$ (`1.04–2.08 KB/instance`).

### 2.2 Growth with Materials ($M$ unique `(Material, eMaterialGeometry, PrepassPipe, VisibilityFlag)` keys) **`[certain from code]`**

1. **`WebGPUShader` multiplication (`eevee_material.cc:307-369`)**:
   - Every surface `MaterialKey` compiles **3** `GPUMaterial`/`WebGPUShader`s: `prepass` (`MAT_PIPE_PREPASS_DEFERRED[_VELOCITY]` or `_FORWARD*`), `shading` (`MAT_PIPE_DEFERRED` or `_FORWARD`), and `shadow` (`MAT_PIPE_SHADOW` whenever `!(ob->visibility_flag & OB_HIDE_SHADOW)` — **compiled and WGSL-translated at `eevee_material.cc:180, 359` even when `inst_.shadows.enabled() == false` on iPad**).
   - `+2` shaders (`lightprobe_sphere_prepass`, `lightprobe_sphere_shading`) if any `OB_LIGHTPROBE` sphere object updates (`eevee_lightprobe_sphere.cc:153`); `+2` if planar probe updates; `+2` if material has volume output.
   - Re-multiplied if the **same** Blender `Material` is assigned to both `OB_MESH` and `OB_CURVES`/`OB_POINTCLOUD`, or to both static and moving objects (`has_motion` changes `prepass_pipe` in `MaterialKey`, `:307`).
2. **`GPUShaderModule` multiplication (`webgpu_shader.cc:28-60`, `demo/src/main.js:3498-3547`)**:
   - Each drawn graphics `WebGPUShader` creates **2** unspecialized `GPUShaderModule`s (`vertex_module_`, `fragment_module_`; **3** if `BLENDER_WEB_DEPTH_BIAS=1`), **plus** `ovrPatch` `specialize()` creates **2+** specialized `GPUShaderModule`s in `specCache` (because **100% of vertex shaders** emit `override` `constant_id = 240..242` at `webgpu_shader.cc:473-475` and EEVEE fragment shaders emit `override` specialization constants at `:2450-2462`).
   - Result: **$\ge 4$ live `GPUShaderModule`s in the GPU process per drawn material pass shader ($12+$ per material on PC, $8+$ on iPad)**, holding massive parsed WGSL AST/semantic graphs.
3. **`GPURenderPipeline` multiplication (`webgpu_batch.cc:1182-1248`)**:
   - 1 PSO per `(shader->uid, spec_hash, vb_layouts, cull, depth/stencil/blend, target_formats)`. Different meshes using the same material with different vertex attribute sets/strides create separate PSOs; while async materials compile, `MaterialModule::default_surface` also compiles a fallback PSO for every encountered vertex layout and **never releases them**.
4. **Material textures & GBuffer layers**:
   - Unique image textures add mipmapped `WebGPUTexture`s (`1.33 * w * h * bpp`, inside `tex_mb`).
   - Multi-closure materials (e.g. diffuse + glossy + translucent leaf = 2–3 closure bins + refraction layer) grow fullscreen `gbuf_closure_tx` (`2 * bins` layers) and `gbuf_normal_tx` (`bins + transmission` layers, `eevee_pipeline.hh:335-352`, inside `tex_mb`).

### 2.3 Growth with Every Redraw **`[certain from code]`**

- **Monotonic (never freed during scene/session)**:
  1. **`ovrPatch` `specCache` (`Map<string, GPUShaderModule>`) & `codeIds` (`Map<string, number>`)** (`demo/src/main.js:3493-3504, 3542`): every new shader or specialization constant tuple adds `GPUShaderModule`s and raw WGSL string keys that **never leave memory**, even across `.blend` loads or `~WebGPUShader()`.
  2. **`render_pipelines_` / `compute_pipelines_`** (`webgpu_context.hh:619-620`): every newly encountered vertex layout, cull state, attachment mask, or specialization tuple adds a PSO kept until `~WebGPUShader()`.
  3. **Grow-only statics**: `imm_ring` ($\le 32\text{ MB}$), `point_quad_ibo`, `tri_fan_ibo`, `point_indirect_in/out`, `fb_dummy_attachment` ($\le 64\text{ MB}$ if non-transient), `g_depth_free_bufs` (top 2), `snapshot_buffers_`, `state_samplers_`, `occ_qset_`.
- **Transient per-redraw (accumulates across in-flight frames / until JS GC)**:
  1. **Dawn/WebKit `UploadAllocator` staging slabs** for every `wgpuQueueWriteBuffer` (full pow2 `StorageArrayBuffer` capacities + CPU `writeBuffer` clears of `0xFFFFFFFFu` + dirty UBOs + `uniform_arena` + `imm_ring`).
  2. **Mid-pass COW `WGPUBuffer` clones** (`cow_if_pass_open`): buffers `> 4 MB` bypass `g_buf_pool` (`webgpu_context.cc:181`) and stay pinned in the GPU process until the submitted command buffer finishes on hardware.
  3. **`snapshot_textures_`** (`webgpu_context.cc:1825, 1872`): stay `hot` across consecutive TAA/orbit redraws; freed only after 1 frame does not touch them.
  4. **Short-lived JS WebGPU wrappers** (`dst_view` & `bg` in `present_backbuffer`, `src_view` & `bg` in `generate_mipmaps`, `make_view_of` in `snapshot_for_sampling`, temporary `WGPUBindGroupLayout`/`WGPUPipelineLayout` on pipeline misses, evicted `bind_group_cache_` entries) awaiting V8/JSC GC.

---

## 3. Per-Frame-Written Buffers: Copies in Flight, Staging & Mapped Memory

### 3.1 Staging & Mapped Memory **`[certain from code]`**

- **`MapWrite` / `mappedAtCreation` upload buffers in `gpu/webgpu/`**: **None** (except the one-time 64 B `null_attr_buffer_` at `webgpu_context.cc:1720`).
- **Explicit `MapRead` staging buffers**: readback-only (`depth_snapshot` 2-buffer pool ~7–16 MB, `occ_map` tiny, `film_map`/`g_capture_buf` on non-canvas F12 fallback, `read_staging_` freed on first failed sync map).
- **Upload path**: **100% of dynamic uploads call `wgpuQueueWriteBuffer`** (`webgpu_context.hh:60`). Across the browser process boundary:
  1. Renderer copies WASM bytes into Dawn Wire / WebKit IPC shared-memory transfer buffers.
  2. The **GPU process** copies them into Dawn's `UploadAllocator` (`RingBuffer` of 4 MB–64+ MB upload-heap staging slabs **`[estimate]`**) or WebKit's Metal `StorageModeShared` staging ring, which **cannot be recycled until the GPU fence for that `Queue::Submit` signals**.

### 3.2 Frames in Flight ($F$) & Mid-Pass COW Overwrites ($C$) **`[certain from code]`**

- **iPad (`ENV.WGPU_BP = "1"`, `demo/src/main.js:3398`, `wm.cc:836-853`)**: skips `wm_draw_update` while `(submits - completed) >= 2`. Because each EEVEE frame issues ~15–40 `wgpuQueueSubmit`s (`flush_encoder()` runs on **every compute dispatch**, `webgpu_backend.hh:345, 698`), **`F = 1` frame is in flight** (up to $F = 2$ only if a single stall exceeds 120 rAF ticks).
- **PC (`WGPU_BP` off, `WebGPUWorkInFlight` no-op `webgpu_backend.hh:98-103`)**: unthrottled; during heavy shadow/instance frames or pipeline stalls, CPU queues **`F = 2..6+` frames in flight** before `onSubmittedWorkDone` catches up.
- **When `cow_if_pass_open` ($C \ge 1$) triggers within a frame**: whenever `update()` or `clear(v != 0)` runs while `render_pass_ != nullptr` **or** `encoder_ != nullptr` (e.g. after `wgpuCommandEncoderClearBuffer` in `clear(0)` at `webgpu_storage_buffer.cc:210` or texture clears, before the next compute dispatch flushes `encoder_`). Note: `wgpu_flush_buffer_frees()` calls `wgpuBufferDestroy(old_buf)` right after `wgpuQueueSubmit` (`webgpu_context.cc:263, 983`), which drops the WebGPU handle on the device timeline, **but the GPU driver in the GPU process must keep the physical buffer backing alive on the queue timeline until that submitted command buffer finishes executing**.

### 3.3 Simultaneous Copies Alive Until GPU Completion **`[certain from code]`**

| Buffer class | WASM (Renderer) copies | GPU-process device `WGPUBuffer` copies | GPU-process upload staging copies | Total GPU-process copies (iPad $F=1, C=0..1$ / PC $F=4, C=0..1$) |
|---|---|---|---|---|
| `SwapChain<StorageArrayBuffer, 2>` (`matrix_buf`, `bounds_buf`, `infos_buf`, `VelocityModule::object_steps`) | **2** full pow2 copies (`curr` + `prev` `data_`; `WebGPUStorageBuf::data_` skipped for `> 4 KB`, `:126`) | $2 + F \cdot C$ | $F \cdot (1 + C)$ (uploads **full pow2 capacity**, `DRW_gpu_wrapper.hh:240`) | **3–4×** pow2 size on iPad (+2× in WASM = **5–6× unified RAM**); **6–10×** on PC |
| Single `StorageArrayBuffer` written per frame (`prototype_buf_`, `group_buf_`, `attributes_buf`, `indirection_buf`) | **1** full pow2 copy (`data_`) | $1 + F \cdot C$ | $F \cdot (1 + C)$ (full pow2 capacity) | **2–3×** pow2 size on iPad; **5–9×** on PC |
| `VisibilityBuf` / `render_map_buf_` cleared to `0xFFFFFFFFu` (`webgpu_storage_buffer.cc:213-217`) | **1** (`StorageArrayBuffer::data_` + temporary 1 MB `std::vector` chunk) | $1 + F \cdot C$ | $F \cdot (1 + C)$ (looped 1 MB `writeBuffer` chunks over full `alloc_size_`) | **2–3×** on iPad; **5–9×** on PC |
| `WebGPUUniformBuf` (dirty UBO) | **2** (caller `UniformBuffer<T>` + `WebGPUUniformBuf::data_` shadow, `:92`) | $1 + F \cdot C$ (`0` extra if `memcmp == 0` and never SSBO-bound) | $F \cdot (1 + C)$ if dirty, `0` if unchanged | **1×** if unchanged; **2–3×** iPad / **5–9×** PC if dirty |
| Push-constant `uniform_arena` (`webgpu_context.cc:1686`) | 1 `push_const_data_` per shader | 1 active 256 KB slab + retired slabs of $F$ frames | $F \times$ dirty push-constant bytes | ~0.5–2 MB total |

---

## 4. Shader Modules & Pipelines: Counts, Waste, and Post-Pipeline Release

### 4.1 How Many Live **`[certain from code]`**

- **Live `WebGPUShader` objects**: ~60–120 static EEVEE/Draw/Workbench/Overlay shaders + $3M$ to $5M$ material pass shaders + 4 localized `MaterialModule::default_surface` fallback shaders (`eevee_material.cc:437-440`).
- **Live `GPUShaderModule`s in the GPU process**:
  1. `WebGPUShader` holds **2** unspecialized `WGPUShaderModule`s per drawn graphics shader (`vertex_module_`, `fragment_module_`; **3** with `BLENDER_WEB_DEPTH_BIAS=1`) and **1** per compute shader (`webgpu_shader.hh:177-180`).
  2. `ovrPatch` (`demo/src/main.js:3541-3542`) creates **+1 specialized `GPUShaderModule` per unique `(module_id, constants)`** in `specCache` (`\boverride\b` matches 100% of vertex shaders and almost all EEVEE fragment/compute shaders).
  - Total live `GPUShaderModule`s = **$(2..3)S_g + S_c$ (unspecialized) $+ |\text{specCache}| \ge 4 S_g + 2 S_c$**.
- **Live `WGPURenderPipeline` / `WGPUComputePipeline`s**: `WebGPUContext::render_pipelines_` + `compute_pipelines_` (`webgpu_context.hh:619-620`) hold every unique `(shader->uid, spec_hash, state, targets, vb_layouts)` variant ever drawn while its `WebGPUShader` is alive.

### 4.2 What Is Kept That Is No Longer Needed **`[certain from code]`**

1. **100% of unspecialized `GPUShaderModule`s (`vertex_module_`, `fragment_module_`, `compute_module_`) for stages with `override`**: `specialize()` (`demo/src/main.js:3545`) overwrites `stage.module = mod` before calling `origRP`/`origRPA`/`origCP`/`origCPA`. The browser never compiles a single pipeline from the unspecialized `GPUShaderModule`, yet Dawn/WebKit parses its full 300 KB–1.2 MB WGSL into a `tint::Program` AST / IR and keeps it alive until `~WebGPUShader()`.
2. **100% of specialized `GPUShaderModule`s in `specCache` (`demo/src/main.js:3493, 3542`) after pipeline creation — and leaked past `~WebGPUShader()`**: `specCache` is an unbounded `Map` with zero eviction or deletion.
3. **100% of raw WGSL strings in `codeIds = new Map()` (`demo/src/main.js:3494, 3502`)**: uses the entire multi-hundred-KB WGSL string as a `Map` key forever (P13 shortened `specCache` keys, but moved the full WGSL string into `codeIds` keys).
4. **C++ `WebGPUShader::vertex_wgsl_` (`webgpu_shader.hh:163`, `webgpu_shader.cc:2353`)**: retained forever in WASM heap (~300–800 KB/material shader) even when `BLENDER_WEB_DEPTH_BIAS` is unset (`eevee_pipeline.cc:39`, default off).
5. **`MAT_PIPE_SHADOW` `GPUMaterial` + WGSL translation on iPad when `use_shadows == False`**: `eevee_material.cc:358-360, 440` compiles and translates `MAT_PIPE_SHADOW` (`:180` -> `ensure_translated()`) even though `ShadowModule::render()` exits at line 1 of `eevee_shadow.cc:1329`.
6. **Fallback `MaterialModule::default_surface` pipelines across all scene vertex layouts**: compiled only while async scene materials are `GPU_MAT_QUEUED` (`eevee_material.cc:198`), then kept forever in `render_pipelines_`.

### 4.3 What Can Be Released After a Pipeline Exists **`[certain from code]`**

- **Every `WGPUShaderModule` / `GPUShaderModule` (both unspecialized and specialized)**: per the WebGPU spec (and already practiced at `webgpu_batch.cc:553-554`, where `wgpuShaderModuleRelease(mod)` runs on the line immediately after `wgpuDeviceCreateComputePipeline`), a `GPURenderPipeline` / `GPUComputePipeline` is self-contained once `create*Pipeline[Async]` returns/resolves. Releasing all references to `GPUShaderModule` lets Dawn/WebKit free `ShaderModuleBase` (`tint::Program` AST + `sem::Info` + symbol tables + MSL/HLSL intermediate text) in the GPU process while retaining only compact final GPU ISA on the pipeline object.
- **`WGPUBindGroupLayout` and `WGPUPipelineLayout`**: already released immediately after pipeline creation (`webgpu_context.cc:2520, 2531`).
- **How to handle later pipeline state misses for the same shader without keeping `GPUShaderModule`s**: keep only flat WGSL text (in JS `WeakMap` keyed by a lightweight token object, ~0.5–1 MB text vs ~20–40 MB 64-bit AST in the GPU process) and materialize a short-lived `GPUShaderModule` only when `render_pipelines_` misses. Note: `GPUShaderModule` has no `.destroy()` in WebGPU JS; dropping strong JS references (`specCache`) is mandatory so V8/JSC GC can finalize the wrapper and send `ShaderModuleDestroy` to the GPU process.

---

## 5. Scene `"Tree, leaves, moss"`: MB Breakdown, Top 3 Suspects & Proposals

### 5.1 Anchor Facts & WASM-Mirror Upper Bound

- **Measured anchors (`[certain from code]` / `docs/REALFILES.md:16, 46`, `docs/BACKLOG.md:41`)**:
  - **PC** (shadows ON, 2K probe atlas, `pRun <= 12` concurrent async pipelines, `WGPU_BP=0`): Renderer `2.5 GB` | **GPU process `7.9 GB`** (`6–7 GB` steady) | **`wasm heap = 1.0 GB`** | **`tex_mb = 0.7 GB`** | MP ready `150 s`, `68 fps`.
  - **iPad-sim** (`?ipad=1`: shadows OFF, 1K probe atlas, `preview_pixel_size=2`, `pRun <= 1` serialized async pipelines, `WGPU_BP=1`): **GPU process `4.0 GB`** | MP ready `> 150 s`, **single shaders compile up to `32 s`** | HUD `page est = 2.8 GB`.
  - **Cross-scene control (`REALFILES.md:15, 17`)**: `Procedural buildings` (heavy Geometry Nodes, simple shaders, MP ready `5 s`) has `wasm heap = 1.0 GB` and **GPU process `1.9 GB`**; `4.0 splash` (150 material shaders, MP ready `120 s`) has `wasm heap = 1.0 GB` and **GPU process `3.5 GB`**.
- **Hard upper bound on live SSBOs + static VBOs (`[certain from code]` + `[estimate]`)**:
  - Every `StorageArrayBuffer` (even `device_only = true`, `DRW_gpu_wrapper.hh:344`) and every static `WebGPUVertexBuffer` (`webgpu_vertex_buffer.cc:41`) allocates an equal-sized `MEM_new` block in `wasm heap`.
  - Because `wasm heap` stays **`1.0 GB`** (0 GB growth over `2.82 splash` / `Procedural buildings`, vs `3.8 GB` on `3.5 splash`), after ~500–580 MB baseline Blender/Python/compiler heap and ~150–220 MB evaluated `.blend` DNA/depsgraph/`vertex_wgsl_`, **all `StorageArrayBuffer` mirrors + static `VertBuf` mirrors combined are strictly $\le 220\text{--}350\text{ MB}$** (`N` $\approx 60\text{k}..180\text{k}$ instances, $P = 131{,}072$ or $262{,}144$). Thus a single copy of instance SSBOs + static mesh VBOs **cannot** explain the missing 3.3–7.2 GB.

### 5.2 Estimated GPU-Process MB by Category (`"Tree, leaves, moss"`)

| Category | iPad-sim (~4,000 MB) | PC Peak (~7,900 MB) | Confidence & calculation |
|---|---:|---:|---|
| 1. Tracked `WebGPUTexture`s (`tex_mb` = `g_stat_tex_bytes`) | 380–480 MB | **700 MB** | PC **`[certain from code]`** (`BACKLOG.md:41`); iPad **`[estimate]`**: PBR bark/leaf/moss mipmaps ~280 MB + 1K probe atlas (-50 MB vs 2K) + 0 MB shadow atlas (-80 MB) + half-res GBuffer/film ~120 MB |
| 2. Untracked textures + swapchain + `snapshot_textures_` | 60–140 MB | 70–180 MB | **`[estimate]`**: `window_backbuffer` color+depth (`w*h*12`) + 3× canvas swapchain (`w*h*12`) = `24 B/px` (~50 MB at 1080p) + `snapshot_textures_` (`3` RGBA16 closure layers / HiZ mip clones while TAA is `hot`: 20–65 MB) + `fb_dummy_attachment` (0 MB if transient, 64 MB if not) |
| 3. Geometry buffers (Mesh VBOs + IBOs + `DEVICE_ONLY` Curves VBOs) | 150–380 MB | 150–380 MB | **`[estimate]`**: static Mesh VBOs 80–160 MB (bounded by WASM mirror) + IBOs 30–70 MB (WASM `data_` freed after upload) + `draw_cache_impl_curves.cc:572` `GPU_USAGE_DEVICE_ONLY` evaluated curve pos/rad/attr VBOs 0–150 MB (0 B in WASM; e.g. 2M pts × 52 B = 104 MB if moss uses `OB_CURVES`) |
| 4. Per-instance & draw SSBOs/UBOs (1 live GPU copy) | 120–240 MB | 160–320 MB | **`[estimate]`** from Q2 formulas at $P = 131{,}072..262{,}144$: iPad `776 * P` = 102–203 MB + ~25 MB static EEVEE/Draw UBOs/SSBOs; PC adds 64-view `Shadow.Surface` `resource_id_buf_` (`256 * P` = 34–67 MB) + `ShadowView` visibility + caster lists |
| 5. **Suspect #3**: In-flight `writeBuffer` upload staging slabs + mid-pass COW buffers | **150–340 MB** | **350–850 MB** | **`[estimate]`**: full-pow2 uploads/frame (`matrix`+`bounds`+`infos` `272*P` + `velocity` `64*P` + pass `prototype`/`group` `48*P` + CPU `writeBuffer` `0xFFFFFFFFu` visibility clears + UBOs/arena) = `~55–120 MB/frame` × ($F=1$ frame on iPad `WGPU_BP=1` + Dawn/WebKit ring slab rounding; $F=3..6$ unthrottled frames on PC `WGPU_BP=0`) + unpooled `> 4 MB` COW buffers awaiting GPU fence |
| 6. **Suspect #1**: Live `GPUShaderModule`s (unspecialized `WebGPUShader` + leaked `ovrPatch` `specCache`) | **1,500–2,300 MB** | **2,200–3,500 MB** | **`[estimate]`**: procedural bark/moss/leaf shaders (up to 32 s single-shader compile, ~0.6–1.3 MB WGSL/stage; default surface alone is 0.6 MB/stage, `BACKLOG.md:356`). $M \approx 15..25$ `(Material, GeomType, Motion)` keys × 2 drawn passes on iPad (3 on PC w/ `MAT_PIPE_SHADOW`) × 4 modules/shader (`2` unspecialized + `2` `specCache`) + ~100 static/specialized EEVEE modules = `130..220` large modules (iPad) / `190..330` (PC) × `~12–16 MB` avg Dawn `tint::Program` AST+`sem::Info` / WebKit WGSL IR (~20–30× WGSL size) |
| 7. **Suspect #2**: Compiled `GPURenderPipeline` PSOs + concurrent backend shader compiler peak/retained arenas | **350–650 MB** | **1,800–3,100 MB** | **`[estimate]`** + **`[guess]`** (allocator retention): `150..350` live uber-shader PSOs across vertex-layout/cull/fallback permutations × `1.5..2.5 MB` = `250..700 MB`; **plus** compiler working heap for 32-second uber-shaders (`~150–250 MB` per active DXC/LLVM/Metal compile): iPad-sim runs **1** at a time (`150–250 MB`), PC runs **12 concurrently** (`demo/src/main.js:3695` -> **`12 × 150..220 MB = 1.8–2.6 GB`** peak in Chrome GPU process, partially retained in OS/CRT heap arenas) |
| 8. Browser GPU-process / driver / Dawn baseline | 350–500 MB | 400–600 MB | **`[estimate]`** from `Procedural buildings` (`1.9 GB` total GPU process) minus its scene textures/shaders |
| **Total** | **~3,060–5,030 MB** (~4.0 GB) | **~5,830–9,630 MB** (~7.9 GB) | Matches measured `4.0 GB` (iPad-sim) and `7.9 GB` (PC peak) |

### 5.3 Top 3 Suspects

1. **Suspect #1 — Unreleased & Duplicated `GPUShaderModule`s (`WebGPUShader` + JS `ovrPatch` `specCache`) (`~1.5–2.3 GB` iPad-sim, `~2.2–3.5 GB` PC)**:
   - Explains why `GPU process` reaches **4.0 GB even in iPad-sim** (where shadows are OFF, async compile is serialized to 1, `WGPU_BP=1`, and `wasm heap` is 1.0 GB), why `4.0 splash` (150 shaders) also hits 3.5 GB, while `Procedural buildings` (Geometry Nodes, few shaders) stays at 1.9 GB.
2. **Suspect #2 — 12-Way Concurrent `createRenderPipelineAsync` Compiler Spike on PC + Unpruned PSO Permutations (`~1.8–3.1 GB` PC peak, `~0.35–0.65 GB` iPad-sim)**:
   - Explains the bulk of the **+3.9 GB gap between iPad-sim (4.0 GB, concurrency = 1) and PC (7.9 GB, concurrency = 12)**, plus steady PSO bloat from `MaterialModule::default_surface` fallback pipelines across every scene vertex layout.
3. **Suspect #3 — Per-Frame Full-Pow2 `writeBuffer` Staging + CPU `writeBuffer` Non-Zero Clears + Unthrottled PC Queue (`~0.15–0.34 GB` iPad-sim, `~0.35–0.85 GB` PC; plus `Shadow.Surface` 64-view `resource_id_buf_` & WASM mirrors)**:
   - Amplifies every `next_pow2` instance buffer into 3–4 GPU-process copies on iPad (5–6 copies across unified RAM including WASM mirrors) and 6–10 copies on PC when `WGPU_BP=0`.

---

## 6. Proposals (7 Total, Falsified First, Zero PC Quality Loss)

Items already measured/rejected or completed in `docs/BACKLOG.md` are **excluded** (`bind_group_cache_` texture-view scrub B3, G12 #3/#4/#5/#6/#8/#9/#10/#13/#15/#18/#19/#20, P6 dispatch merge, P13 key-only shortening, PC probe/shadow quality reductions).

### Proposal 1 (Suspect #1): Lazy ShaderModule Tokens + Ephemeral `specCache` in `ovrPatch` (`demo/src/main.js:3493-3547`, `webgpu_shader.cc:2353`)
- **Disproof attempt**:
  1. *Does C++ or `emdawnwebgpu` touch a `GPUShaderModule` directly before pipeline creation?* Checked all `gpu/webgpu/` and `demo/src/main.js`: `getCompilationInfo` is never called; `emdawnwebgpu` stores whatever JS object `P.createShaderModule` returns in `WebGPU.Internals.jsObjects` and passes it back as `stage.module` in `create*Pipeline[Async]`, where `specialize()` replaces `stage.module` before calling native WebGPU.
  2. *What about stages without `override`?* If only `/\boverride\b/` stages were tokenized, non-override modules would remain alive on `WebGPUShader`. Wrapping **all** `createShaderModule` calls in a lightweight JS token `{ __ovr: 1, label }` (keeping the H15b `read_write` regex check at `:3509`) and materializing real `origCSM` modules inside `specialize()` releases 100% of `GPUShaderModule`s once evicted from `specCache`.
  3. *Will JS GC delay GPU-process release?* Possible short delay in JSC/V8 because `GPUShaderModule` has no `.destroy()`, **unless** `specCache` drops all strong refs promptly — right now `specCache` pins 100% of specialized modules forever and `WebGPUShader` pins 100% of unspecialized modules forever.
- **Cheapest measurement**:
  1. Run existing `scripts/ram_top_win.sh` (`?tel=1&memtop=1`) on `"Tree, leaves, moss"` (`Q="cycles=0&webkit_sim=1&ipad=1"` and PC `Q="cycles=0"`) to read `MEMTOP mp` (`modules`, `specCache`, `wgsl_mb`, `buf_mb`, `tex_mb`, `pipes`) vs `gpu_priv`.
  2. Add a 10-line `?drop_smod=1` branch in `demo/src/main.js:3498-3547` returning a token object from `createShaderModule` and calling `specCache.clear()` whenever `pRun === 0 && pQ.length === 0` (plus `globalThis.gc()` in Playwright `--js-flags=--expose-gc`); compare `gpu_priv` in `MEMTOP mp`.
- **Smallest fix**:
  - In `demo/src/main.js:3493-3547`: replace `origCSM` in `P.createShaderModule` with a token `{ __ovr: 1, label: desc && desc.label }` mapped in `WeakMap` `srcOf` to `{ desc, id: nextId++ }` (delete `codeIds = new Map()` so raw WGSL strings are not pinned forever); in `specialize()`, materialize `origCSM` for all tokens, cap `specCache` to a 16-entry LRU, and `specCache.clear()` when `pRun === 0 && pQ.length === 0` (and 2 s after last sync pipeline build).
  - In `webgpu_shader.cc:35` (`vertex_module()`): if `getenv("BLENDER_WEB_DEPTH_BIAS")` is not `"1"`, run `std::string().swap(vertex_wgsl_)` right after `create_wgsl_module` (saves another ~20–60 MB WASM heap).
- **Expected saving**: **`1,200–2,100 MB` GPU process on iPad-sim; `1,800–3,200 MB` on PC** **`[estimate]`** (+ ~40% less WGSL parse CPU time by eliminating double `origCSM` parse on every override shader).
- **Risk**: Low. Malformed-WGSL errors surface at first `create*Pipeline[Async]` instead of `createShaderModule`; a late pipeline-state cache miss re-parses WGSL from `srcOf` once. Zero PC quality change.

### Proposal 2 (Suspect #2): Cap PC `createRenderPipelineAsync` Concurrency from `12` to `4` (`demo/src/main.js:3695`)
- **Disproof attempt**:
  1. *Does this reduce iPad memory?* **Disproved for iPad**: `demo/src/main.js:3692` sets `serial = isWebKit || sim`, so Safari and `?ipad=1` already use concurrency `1`. This proposal targets **PC GPU-process peak only** (`7.9 GB -> ~5.8 GB`).
  2. *Could capping `12 -> 4` slow PC shader compilation?* On 8–16 thread desktop CPUs, 12 parallel 32-second DXC/LLVM compiles contend for L3 cache and RAM alongside Blender's worker threads; `BACKLOG.md:41` specifically queued `"12 pipelines compile at once, try 4"`.
- **Cheapest measurement**: Edit `12` to `+(new URLSearchParams(globalThis.__PT_SEARCH||location.search).get("pmax")||12)` at `demo/src/main.js:3695` (0 C++ build) and compare peak `gpu_priv`/`gpu_ws` and MP-ready seconds on `"Tree, leaves, moss"` between `pmax=12`, `pmax=4`, and `pmax=2`.
- **Smallest fix**: Change `(serial ? 1 : 12)` at `demo/src/main.js:3695` to `(serial ? 1 : 4)`.
- **Expected saving**: **`1,000–2,000 MB` off PC peak GPU process** **`[estimate]`** (`8` fewer simultaneous 150–250 MB DXC/driver compiler heaps); **`0 MB` on iPad**.
- **Risk**: Very low; verify MP-ready wall time stays within ~10% on `4.0 splash` and `Tree, leaves, moss`. Zero PC quality change.

### Proposal 3 (Suspect #2): Evict Unused Fallback & Stale PSOs from `render_pipelines_` (`webgpu_context.cc`, `webgpu_context.hh`)
- **Disproof attempt**:
  1. *Are `MaterialModule::default_surface` PSOs reused for unassigned material slots?* **Disproved**: `MaterialModule::default_surface` (`eevee_material.cc:79`) is a private localized copy used **only** while real shaders are `GPU_MAT_QUEUED` (`:198`) or have `nodetree == nullptr` (`:155`); empty object slots use `BKE_material_default_surface()` (`:388`). Once async compilation finishes (`g_async_count == 0`), all vertex-layout permutations compiled for `MaterialModule::default_surface` (and superseded specialization variants of `eevee_deferred_light_*`) are dead weight.
- **Cheapest measurement**: Inspect `pipeLabels` and `pipes` in `?memtop=1` (`MEMTOP mp`) on `"Tree, leaves, moss"` to count PSOs under `MADefault Surface*` and `eevee_deferred_light*` vs total `pipes`.
- **Smallest fix**: Track `last_used_frame` alongside `WGPURenderPipeline` in `WebGPUContext::render_pipelines_` (`webgpu_context.hh:619`); when `end_frame()` runs with `g_async_count == 0` (every ~120 frames), `wgpuRenderPipelineRelease` and erase entries unused for `> 300` frames.
- **Expected saving**: **`80–250 MB` GPU process on iPad & PC** **`[estimate]`** (~35–100 dead uber-shader PSOs × 1.5–2.5 MB).
- **Risk**: Low; if a rarely used state (e.g. toggling overlays/wireframe or editing a material) recurs after 300 frames, its pipeline recreates once from cached WGSL. Zero PC quality change.

### Proposal 4 (Suspect #3): GPU-Compute Non-Zero SSBO Clear + Used-Range `StorageArrayBuffer` Upload (`webgpu_storage_buffer.cc:213`, `DRW_gpu_wrapper.hh:238`)
- **Disproof attempt**:
  1. *Doesn't `clear(0)` already avoid `writeBuffer`?* Yes (`wgpuCommandEncoderClearBuffer`, `:210`), **but** `View::compute_visibility` (`draw_view.cc:287`), `ShadowView::compute_visibility` (`eevee_shadow.cc:1303`), and `ShadowModule::render` (`:1368`) all pass `0xFFFFFFFFu != 0`, hitting the `:213-217` fallback (`cow_if_pass_open` + 1 MB `wgpuQueueWriteBuffer` chunks).
  2. *Won't a compute clear add `wgpuQueueSubmit` overhead like rejected P6?* **Not if recorded directly on `ctx->ensure_encoder()`** (same pattern as `point_indirect_convert` at `webgpu_batch.cc:592`, without calling `GPU_compute_dispatch`'s `flush_encoder()`).
  3. *Can sub-range `writeBuffer` corrupt in-flight draws if `ctx->pass_open()` is true?* Yes — sub-range `writeBuffer` without COW is valid **only** when `!ctx->pass_open()` (true during `Manager::end_sync` and right after `compute_visibility`'s `flush_encoder()`). When `ctx->pass_open()` is true, fall back to existing full-buffer COW.
- **Cheapest measurement**: Read `WGPU_STATS writes=<n>/<KB> big=<n>` (`webgpu_context.cc:2175`) and `gst.write_mb_s` (`creator.cc:483`) on `"Tree, leaves, moss"` during TAA accumulation / orbit.
- **Smallest fix**:
  1. In `WebGPUStorageBuf::clear(uint32_t v)` (`webgpu_storage_buffer.cc:213`), replace the `cow_if_pass_open` + `wgpu_counted_write` loop for `v != 0` with a cached static 10-line WGSL compute pipeline recorded directly on `ctx->ensure_encoder()` (0 staging bytes, 0 COW buffers, 0 extra submits).
  2. Add `push_update(int64_t used_elems)` on `StorageArrayBuffer` (`DRW_gpu_wrapper.hh:238`) calling `GPU_storagebuf_update_sub` (`used_elems * sizeof(T)`) when `!ctx->pass_open()`, and pass `resource_len_`, `prototype_count_`, `group_count_` in `draw_manager.cc` and `draw_command.cc:861-862`.
- **Expected saving**: **`60–160 MB` GPU upload staging + COW memory on iPad; `150–380 MB` on PC** **`[estimate]`** (eliminates up to 50% power-of-2 tail padding uploads and all `0xFFFFFFFFu` staging/COW churn).
- **Risk**: Low; guard sub-range non-COW update strictly on `!ctx->pass_open()`. Zero PC quality change.

### Proposal 5 (Suspect #3): Frame-Level `WebGPUWorkInFlight` Cap (`2` Frames) on PC (`webgpu_backend.hh:98`, `wm.cc:842`)
- **Disproof attempt**:
  1. *Does this save memory on iPad?* **Disproved for iPad**: `ENV.WGPU_BP = "1"` is already active on iPad (`demo/src/main.js:3398`).
  2. *Would enabling iPad's `q_depth >= 2` (2 submits) on PC hurt PC framerate (`68 fps`)?* Yes, because 1 EEVEE frame is ~25 submits, so `q_depth >= 2` serializes CPU and GPU to 1 frame. Tracking **frame-end** `onSubmittedWorkDone` serials in `present_backbuffer()` and capping at **`2` frames in flight** (matching Vulkan's `VKWorkInFlight`, `vk_work_in_flight.cc:27-46`) keeps full CPU/GPU overlap at 68+ fps while preventing 4–8 frames of `writeBuffer` upload slabs and COW buffers from queuing up during heavy frames.
- **Cheapest measurement**: Run `"Tree, leaves, moss"` on PC with existing URL flag `?bp=1` (`demo/src/main.js:3397`) and compare peak `gpu_priv` and steady FPS.
- **Smallest fix**: Increment `g_frames_submitted` once per `WebGPUContext::present_backbuffer()` with a single `onSubmittedWorkDone` callback incrementing `g_frames_completed`, and gate `wm_web_skip_draw` (`wm.cc:842`) on `(g_frames_submitted - g_frames_completed) >= 2` on all platforms (keep `q_depth >= 2` on iPad if tighter 1-frame cap is preferred).
- **Expected saving**: **`200–550 MB` off PC peak GPU process** **`[estimate]`**; **`0 MB` on iPad**.
- **Risk**: Very low; retain the 120-tick safety valve in `wm.cc:843`. Zero PC quality change.

### Proposal 6 (Suspect #1/#3 — iPad Unified RAM & Compile Time): Skip `MAT_PIPE_SHADOW` Compilation When `!inst_.shadows.enabled()` (`eevee_material.cc:358, 440`)
- **Disproof attempt**:
  1. *Does `MAT_PIPE_SHADOW` allocate `GPUShaderModule`s or PSOs in the GPU process on iPad when `use_shadows == False`?* **Disproved for GPU process**: `ShadowModule::render()` returns at `eevee_shadow.cc:1329` when `enabled_ == false`, so `vertex_module()`/`fragment_module()` are never called.
  2. *What DOES it still allocate on iPad?* `eevee_material.cc:180` calls `wgpu_shader_is_waiting(sh, ...)` -> `sh->ensure_translated()` on every material's `MAT_PIPE_SHADOW`, burning ~25–33% of iPad shader translation time, holding `GPUMaterial` + `vertex_wgsl_` + `Shadow.Surface` `prototype_buf_` in WASM heap, and filling worker `__WGSL_CACHE__` — all of which count directly against iPad Safari's ~4.3 GB **combined WebContent + GPU** Jetsam limit.
- **Cheapest measurement**: Count `WGPU_SHADER_MS` lines matching `_shadow_` in console with `?ipad=1` on `"Tree, leaves, moss"`.
- **Smallest fix**: Guard `eevee_material.cc:358` with `if ((inst_.shadows.enabled() || inst_.is_baking()) && !(ob->visibility_flag & OB_HIDE_SHADOW))` and `eevee_material.cc:440` with `if (inst_.shadows.enabled())`. (`material_map_` clears every `begin_sync()` at `:144`, so enabling shadows later compiles them automatically.)
- **Expected saving**: **`0 MB` in GPU process; `30–75 MB` in iPad WebContent (WASM + JS worker)** **`[estimate]`** + **~25–33% faster iPad Material Preview warmup**. Zero PC change (`shadows.enabled()` is true on PC).
- **Risk**: Minimal; toggling `use_shadows` ON mid-session triggers normal async shadow compilation on that frame.

### Proposal 7 (Unified iPad Jetsam RAM): Stop Allocating WASM Mirrors for `device_only` `StorageArrayBuffer`s & Free `GPU_USAGE_STATIC` VBO Shadows After Upload (`DRW_gpu_wrapper.hh:344`, `webgpu_vertex_buffer.cc:129`)
- **Disproof attempt**:
  1. *Does this shrink Chrome's GPU process on PC?* **Disproved for PC GPU process**: both allocations live in WASM linear memory (Renderer/WebContent process), not the GPU process (and WASM linear memory never shrinks once grown, though freeing prevents `memory.grow` to higher ceilings such as `3.5 splash`'s 3.8 GB). On **8 GB unified-memory iPad**, Jetsam kills the page on combined WebContent + WebKit.GPU footprint, so preventing WASM heap growth leaves headroom directly for the GPU process.
  2. *Is `StorageArrayBuffer<T, len, true>` CPU `data_` ever dereferenced?* Checked `draw_command.cc:864-866`: callers invoke `resource_id_buf_.get_or_resize(count)` ignoring the returned `T&` (`return this->data_[index]` at `DRW_gpu_wrapper.hh:389` would dereference `nullptr`!). Must add/use `ensure_size(count)` returning `void` when `device_only == true`.
  3. *Can `GPU_USAGE_STATIC` VBOs need `data_` later for `cow_if_pass_open`?* Checked `vk_vertex_buffer.cc:231-233`: Vulkan already executes `if (usage_ == GPU_USAGE_STATIC) { MEM_SAFE_DELETE(data_); }` in `upload_data()`; static VBOs are uploaded once (`flag` flips `DIRTY -> UPLOADED`, `webgpu_vertex_buffer.cc:143-144`) and never rewritten mid-pass.
- **Cheapest measurement**: Log `g_shadow_vbo` (`webgpu_vertex_buffer.cc:19`) and sum `sizeof(T) * len_` for `StorageArrayBuffer<..., true>` on `"Tree, leaves, moss"` and `"3.5 splash"`.
- **Smallest fix**:
  1. In `WebGPUVertexBuffer::upload_data()` (`webgpu_vertex_buffer.cc:144`), after successful upload, add `if (usage_ == GPU_USAGE_STATIC) { MEM_SAFE_DELETE(data_); shadow_account(); }` (matching `vk_vertex_buffer.cc:231-233` and `webgpu_index_buffer.cc:72`).
  2. In `StorageArrayBuffer<T, len, true>` (`DRW_gpu_wrapper.hh:344, 362`), skip `MEM_new_uninitialized_aligned`/`memset` when `device_only == true` and add `void ensure_size(int64_t min_len)` for `draw_command.cc:864-866` (`resource_id_buf_`, `command_buf_`) and `draw_view.cc:284` (`visibility_buf_`).
- **Expected saving**: **`0 MB` GPU process; `100–250 MB` WASM allocator headroom on `"Tree, leaves, moss"` (and `500–1,200 MB` lower WASM peak on `"3.5 splash"`)** **`[estimate]`**, directly reducing iPad unified-memory Jetsam pressure.
- **Risk**: Low; verify no caller calls `GPU_vertbuf_update_sub` or `read` on a `GPU_USAGE_STATIC` VBO without re-acquiring data (matches Vulkan contract). Zero PC quality change.
