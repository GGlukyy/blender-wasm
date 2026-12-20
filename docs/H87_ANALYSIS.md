# H87 — GPU Subdivision on WebGPU (`wasm32` / Blender 5.3.1): Full Source Trace & Patch Plan

Repo refs audited (read-only):
- `GGlukyy/blender-wasm` @ `master` (`BLENDER_REF = a7504de90fe`)
- `GGlukyy/blender` @ `a7504de90fee104fe531f34e7bb1ada509252db5` (v5.3.1 + WebGPU backend)
- `PixarAnimationStudios/OpenSubdiv` @ `v3_7_0` (matches `scripts/build_opensubdiv.sh:4`)

---

## 1. Executive Summary & Why `out/h87_gpu_cap.patch` Still Ran on CPU

### 1.1 Exact line that forced CPU tessellation even with `pref=1 ssbo_blocks=16 split=0`
**`[Confidence: high]`**

`BKE_subsurf_modifier_can_do_gpu_subdiv` (`source/blender/blenkernel/intern/subdiv_modifier.cc:122-127`) calls `is_subdivision_evaluation_possible_on_gpu()` (`subdiv_modifier.cc:91-102`):

```cpp
// source/blender/blenkernel/intern/subdiv_modifier.cc:91-102
static bool is_subdivision_evaluation_possible_on_gpu()
{
  /* Only OpenGL, Metal and Vulkan are supported for now. */
  if (GPU_backend_get_type() == GPU_BACKEND_NONE) {
    return false;
  }
  if (GPU_max_compute_shader_storage_blocks() < MAX_GPU_SUBDIV_SSBOS) {
    return false;
  }
  return true;
}
```

Now look at `GPU_backend_get_type()` in `source/blender/gpu/intern/gpu_context.cc:633-655`:

```cpp
// source/blender/gpu/intern/gpu_context.cc:633-655
GPUBackendType GPU_backend_get_type()
{
#ifdef WITH_OPENGL_BACKEND
  if (g_backend && dynamic_cast<GLBackend *>(g_backend) != nullptr) {
    return GPU_BACKEND_OPENGL;
  }
#endif
#ifdef WITH_METAL_BACKEND
  if (g_backend && dynamic_cast<MTLBackend *>(g_backend) != nullptr) {
    return GPU_BACKEND_METAL;
  }
#endif
#ifdef WITH_VULKAN_BACKEND
  if (g_backend && dynamic_cast<VKBackend *>(g_backend) != nullptr) {
    return GPU_BACKEND_VULKAN;
  }
#endif
  return GPU_BACKEND_NONE;
}
```

- `GPU_BACKEND_WEBGPU` exists in `GPU_platform_backend_enum.h:19` and is handled in `gpu_backend_type_name` (`gpu_context.cc:466`), `GPU_backend_type_selection_detect` (`508`), `gpu_backend_supported` (`557`), and `gpu_backend_create` (`601`), **but `GPU_backend_get_type()` (`633-655`) completely omits `#ifdef WITH_WEBGPU_BACKEND`**.
- `GPU_backend_get_type()` therefore **unconditionally returns `GPU_BACKEND_NONE`**.
- In `out/h87_gpu_cap.patch` (`docs/BACKLOG.md:7`), `H87DBG` printed the three visible inputs (`pref=1 ssbo_blocks=16 split=0`), assuming the gate passed, while `is_subdivision_evaluation_possible_on_gpu()` still returned `false` at `subdiv_modifier.cc:93-95` BEFORE checking `GPU_max_compute_shader_storage_blocks()`.
- Consequently, inside `modify_mesh` (`source/blender/modifiers/intern/MOD_subsurf.cc:230-244`):
  - `has_gpu_subdiv = BKE_subsurf_modifier_can_do_gpu_subdiv(smd, mesh)` evaluated to **`false`**.
  - `delay = G.background || is_render_mode || has_gpu_subdiv` evaluated to **`false`** in interactive viewport eval.
  - **`MOD_subsurf.cc:243` called `BKE_mesh_wrapper_ensure_subdivision(mesh)` synchronously inside depsgraph evaluation** (`view_layer.update()` / modal pose drag redraw), paying 42–48 ms CPU OpenSubdiv tessellation every frame.

### 1.2 Audit of all other `BKE_mesh_wrapper_ensure_subdivision` callers
**`[Confidence: high]`**

All 16 callers across Blender 5.3.1 were audited to verify nothing else forces CPU subdivision during Pose Mode bone `G`/`R` drag once `has_gpu_subdiv == true`:

| Caller (`file:line`) | When triggered | Fires during Pose `G`/`R` drag? |
|---|---|---|
| `modifiers/intern/MOD_subsurf.cc:243` | `!delay` (`!has_gpu_subdiv` in interactive viewport) | **YES — sole culprit during depsgraph eval when `has_gpu_subdiv == false`.** Skipped once `has_gpu_subdiv == true`. |
| `blenkernel/intern/mesh_data_update.cc:564` | After `editbmesh_calc_modifiers` ONLY if `!subsurf_only_modifier` (a non-subsurf modifier enabled in Edit Mode) | No (Object/Pose Mode uses `mesh_calc_modifiers`, which keeps `ME_WRAPPER_TYPE_SUBD` lazy). |
| `blenkernel/intern/mesh_data_update.cc:1032` | `mesh_build_data` if `ob->mode & OB_MODE_ALL_SCULPT` or `has_cloth_or_softbody_modifier` | No (mesh object is in `OB_MODE_OBJECT`; armature is in `OB_MODE_POSE`). |
| `blenkernel/intern/object_update.cc:285` → `geometry_set.cc:192` | `BKE_object_eval_uber_data` → `object_get_ evaluated` | Checked `geometry_set.cc:183-209`: reads `mesh_component` pointer only, does **not** call `ensure_subdivision`. |
| `draw/engines/overlay/overlay_armature.cc:518,551,1737` | Armature pose/envelope overlay | Safe: uses `BKE_object_get_evaluated_mesh_no_subsurf_unchecked`. |
| `draw/intern/draw_cache_impl_mesh.cc:1426` | `DRW_mesh_batch_cache_create_requested` when `!can_do_gpu_subdiv` | Skipped once `can_do_gpu_subdiv == true` (`DRW_create_subdivision` runs instead at line `1430`). |
| `draw/engines/select/select_instance.hh:214` (`#ifdef __EMSCRIPTEN__`) | Viewport click-select (`selection_type != DISABLED`) | No during modal `G`/`R` drag, **YES on viewport click** (calls `BKE_object_get_evaluated_mesh(ob)` → forces CPU subdiv; fixed in Patch P5). |
| `mesh_wrapper.cc:397-410` (`BKE_mesh_wrapper_minmax`) | `BKE_object_boundbox_get` | Safe: computes bounds on coarse wrapper `me` without subdividing; `mesh_eval_subdiv` only used if already materialized. |
| `object.cc:3751,4438`, `mesh_convert.cc:824,904,929`, `modifier.cc:1060`, `rna_object.cc:528` | Raycast/snap to surface, Apply Modifier, `to_mesh()`, Export, Cycles render | Only on explicit surface snap/apply/export/render (same on desktop). |

### 1.3 Why simply flipping the gates previously broke rendering ("un-subdivided base cage" / invisible mesh)
**`[Confidence: high]`**

Once `has_gpu_subdiv == true`, `DRW_create_subdivision` (`draw_cache_impl_subdivision.cc:1619`) runs and hits **two hard fatal bugs** plus **two WebGPU performance/UX bugs**:
1. **Hard Blocker B1 (`intern/opensubdiv/CMakeLists.txt:75-83` + `evaluator_capi.cc:12-14, 52-54`)**: `WITH_WEBGPU_BACKEND` is missing from both files; `openSubdiv_getGLSLPatchBasisSource()` omits `GLSLPatchShaderSource::GetPatchBasisShaderSource()` and returns only 3 `#define` lines. Every patch-evaluation compute shader (`osd_eval_patches_comp`, `subdiv_patch_evaluation.bsl.hh`) fails GLSL compilation (`OsdEvaluatePatchBasis` undefined).
2. **Hard Blocker B2 (`source/blender/gpu/webgpu/webgpu_index_buffer.cc:34, 92-105` & `webgpu_index_buffer.hh:74-76`)**: Subdivided IBOs (`tris`, `lines`, `lines_loose`, `fdots`) are allocated via `GPU_indexbuf_build_on_device(len)` (`data_ == nullptr`). `WebGPUIndexBuf::ensure_buffer()` checks `if (... || data_ == nullptr) return;` and **never creates `WGPUBuffer buffer_`**. `GPU_indexbuf_bind_as_ssbo` binds `nullptr` → `WebGPUContext::build_bind_group` logs `WGPU_BG unresolved` and skips the compute dispatch; `WebGPUBatch::record_draw` sees `ibuf == nullptr` and skips indexed draws (leaving only any coarse cage overlay visible, matching the comment in `wm_files.cc:556-558`).
3. **Click-Stall Bug B3 (`source/blender/draw/engines/select/select_instance.hh:214`)**: Web-only CPU click-pick calls `BKE_object_get_evaluated_mesh(ob)` instead of `BKE_object_get_evaluated_mesh_no_subsurf(ob)`, forcing a full 42–84 ms CPU tessellation on every click.
4. **Per-Frame Copy/Leak Bug B4 (`intern/opensubdiv/internal/evaluator/eval_output.h:236-242` + `webgpu_context.cc:1488-1520, 2600-2616`)**: `GpuEvalOutput::refine()` calls `EvalStencils` with `srcBuffer == dstBuffer`. `WebGPUContext::build_bind_group` rescues WebGPU validation via `WGPU_BG ALIAS-SNAP` (`snapshot_buffer`), which allocates a never-freed `snapshot_buffers_[size]` GPU buffer per mesh byte size and records an extra full-buffer `CopyBufferToBuffer` + `wgpuQueueSubmit` before every `EvalStencils` dispatch.

---

## 2. Where the Web Build Turns GPU Subdivision Off & All Web Guards

### 2.1 UserDef default vs `wm_files.cc` override
**`[Confidence: high]`**

- **Default (`source/blender/makesdna/DNA_userdef_types.h:1021-1022`)**:
  ```cpp
  int gpu_flag = USER_GPU_FLAG_OVERLAY_SMOOTH_WIRE | USER_GPU_FLAG_SUBDIVISION_EVALUATION;
  ```
  (`USER_GPU_FLAG_SUBDIVISION_EVALUATION = (1 << 3)` at `DNA_userdef_types.h:204`, exposed as `preferences.system.use_gpu_subdivision` at `rna_userdef.cc:6557-6563`).
- **Web override (`source/blender/windowmanager/intern/wm_files.cc:556-560`, inside `wm_init_userdef`)**:
  ```cpp
  #ifdef __EMSCRIPTEN__
    /* GPU subdivision compute dispatch isn't wired in the WebGPU backend yet
     * (rendered the un-subdivided base cage); use the CPU OpenSubdiv path. */
    U.gpu_flag &= ~USER_GPU_FLAG_SUBDIVISION_EVALUATION;
  #endif
  ```
  `wm_init_userdef` runs on startup AND after every `bpy.ops.wm.read_userpref()` (`demo/src/main.js:2113` reloads `/config/userpref.blend` on boot), so even if a user enables `use_gpu_subdivision` and saves preferences, `wm_init_userdef` clears the bit again on reload unless removed.
- **Verified**: no code in `GGlukyy/blender-wasm` (`demo/`, `scripts/`, `cmake/`) clears `use_gpu_subdivision` or `USER_GPU_FLAG_SUBDIVISION_EVALUATION`.

### 2.2 Complete inventory of `__EMSCRIPTEN__` / `WITH_WEBGPU_BACKEND` sites affecting GPU subdivision
**`[Confidence: high]`**

| File:Line | Guard / Omission | Effect on GPU Subdivision |
|---|---|---|
| `source/blender/windowmanager/intern/wm_files.cc:556-560` | `#ifdef __EMSCRIPTEN__` clears `USER_GPU_FLAG_SUBDIVISION_EVALUATION` | Turns preference off on startup & `read_userpref()`. |
| `source/blender/gpu/intern/gpu_context.cc:633-655` | Missing `#ifdef WITH_WEBGPU_BACKEND` in `GPU_backend_get_type()` | Returns `GPU_BACKEND_NONE` → `subdiv_modifier.cc:93` hard-fails GPU subdiv even when pref & SSBO caps are true. |
| `source/blender/gpu/webgpu/webgpu_backend.hh:171-172` | Hardcoded `GCaps.max_compute_shader_storage_blocks = 8` | `< MAX_GPU_SUBDIV_SSBOS` (`12`) → `subdiv_modifier.cc:97` fails unless populated from `WGPUDevice` limits. |
| `intern/opensubdiv/CMakeLists.txt:75-83` | Missing `add_With_Backend(WITH_WEBGPU_BACKEND)` | `evaluator_capi.cc` compiled without backend macro. |
| `intern/opensubdiv/internal/evaluator/evaluator_capi.cc:12-14, 52-54` | `#if defined(WITH_OPENGL_BACKEND) \|\| defined(WITH_VULKAN_BACKEND)` omits `WITH_WEBGPU_BACKEND` | `openSubdiv_getGLSLPatchBasisSource()` omits `GetPatchBasisShaderSource()` → patch compute shaders fail compilation. |
| `intern/opensubdiv/internal/evaluator/eval_output_gpu.h:17-20` & `gpu_compute_evaluator.cc:7-9` | `#ifndef __EMSCRIPTEN__` around unused `#include <epoxy/gl.h>` | Harmless (already done in fork; code uses `blender::gpu::*`, zero raw GL calls). |
| `source/blender/draw/intern/mesh_extractors/extract_mesh_corner_gpu.cc:118-120` | `#ifdef __EMSCRIPTEN__` CPU corner gather when `src.data != nullptr` | Harmless for GPU subdiv (`mesh_buffer_cache_create_requested_subdiv` uses `extract_*_subdiv`, not `extract_mesh_corner_gpu`). |
| `source/blender/draw/engines/select/select_instance.hh:213-219` | `#ifdef __EMSCRIPTEN__` CPU click-pick calls `BKE_object_get_evaluated_mesh(ob)` | Forces CPU subdivision on click-select (`object.cc:4438`). Must use `BKE_object_get_evaluated_mesh_no_subsurf(ob)`. |

---

## 3. Complete Numbered Decision & Execution Call Chain

All line numbers refer to `GGlukyy/blender` @ `a7504de90fe`.

### 3.1 Numbered Call Chain (Startup → Pose Eval → Viewport Draw)
**`[Confidence: high]`**

1. **WebGPU Device Acquisition (`source/creator/creator.cc:417-449`)**:
   Pthread worker runs `requestAdapter()` + `requestDevice({ requiredFeatures, requiredLimits })`, copying adapter limits including `maxStorageBuffersPerShaderStage`, `maxStorageBufferBindingSize`, `maxBufferSize`, `maxComputeWorkgroupSizeX/Y/Z`, `maxComputeInvocationsPerWorkgroup`, and `maxComputeWorkgroupsPerDimension` (`creator.cc:421-443`), and stores `Module["preinitializedWebGPUDevice"] = device` (`448`) before re-entering `main()`.
2. **Backend & `GCaps` Init (`source/blender/gpu/intern/gpu_context.cc:579-618` → `source/blender/gpu/webgpu/webgpu_backend.hh:139-184`)**:
   `gpu_backend_create()` allocates `WebGPUBackend`; `gpu_backend_init_resources()` runs `WebGPUBackend::init_resources()`, currently setting static `GCaps.max_compute_shader_storage_blocks = 8` (`172`) and `GCaps.max_storage_buffer_size = 128 MiB` (`174`).
3. **UserDef Init (`source/blender/windowmanager/intern/wm_files.cc:531-561`)**:
   `wm_init_userdef()` clears `U.gpu_flag &= ~USER_GPU_FLAG_SUBDIVISION_EVALUATION` (`559`).
4. **Depsgraph Relation Build (`source/blender/depsgraph/intern/builder/deg_builder_relations.cc:1126-1142` → `subdiv_modifier.cc:129-145`)**:
   `BKE_subsurf_modifier_has_gpu_subdiv(mesh)` checks `is_subdivision_evaluation_possible_on_gpu()`; when `true`, adds `OperationCode::SIMULATION_INIT` → `GEOMETRY_EVAL` relation (metadata/ordering only).
5. **Pose Bone `G`/`R` Drag Triggers Mesh Depsgraph Eval (`source/blender/blenkernel/intern/object_update.cc:179-290` → `mesh_data_update.cc:1005-1155`)**:
   `BKE_object_handle_data_update` → `BKE_mesh_eval_geometry` → `mesh_build_data` → `mesh_calc_modifiers` (`mesh_data_update.cc:592-880`).
   - Armature modifier deforms the 63k-tri coarse mesh on CPU (`MOD_armature`).
   - Loop reaches the `Subsurf` modifier (`md`).
6. **Modifier Stack Position Rules (`source/blender/blenkernel/intern/subdiv_modifier.cc:50-75` & `MOD_subsurf.cc:200-248`)**:
   Inside `modify_mesh(md, ctx, mesh)` (`MOD_subsurf.cc:200`):
   - `BKE_subsurf_modifier_runtime_init(smd, (ctx->flag & MOD_APPLY_RENDER) != 0)` (`200`) initializes `SubsurfRuntimeData` (returns coarse `mesh` early if effective levels == 0, e.g. `H87SIMP=1` Simplify).
   - Checks `(ctx->flag & MOD_APPLY_TO_ORIGINAL) == 0` (`217`): if applying modifier permanently (`Apply`), skips lazy path and runs CPU `subsurf_make_derived_from_derived` (`250+`).
   - Checks **last-enabled-modifier rule** (`MOD_subsurf.cc:223-229`):
     ```cpp
     const bool is_render_mode = (ctx->flag & MOD_APPLY_RENDER) != 0;
     const bool is_editmode = (mesh->runtime->edit_mesh != nullptr);
     const int required_mode = BKE_subsurf_modifier_eval_required_mode(is_render_mode, is_editmode);

     /* Check if we are the last modifier in the stack. */
     ModifierData *md = modifier_get_last_enabled_for_mode(scene, ctx->object, required_mode);
     if (md == reinterpret_cast<const ModifierData *>(smd)) {
     ```
     (`modifier_get_last_enabled_for_mode` in `subdiv_modifier.cc:50-75` scans `ob->modifiers` from tail backward, skipping modifiers disabled for `required_mode`; any enabled modifier after Subsurf forces eager CPU `subsurf_make_derived_from_derived` at `250+`).
7. **Lazy Wrapper Creation & GPU Subdiv Gate (`source/blender/modifiers/intern/MOD_subsurf.cc:230-247`)**:
   ```cpp
   // source/blender/modifiers/intern/MOD_subsurf.cc:230-247
   const bool has_gpu_subdiv = BKE_subsurf_modifier_can_do_gpu_subdiv(smd, mesh);
   subdiv_cache_mesh_wrapper_settings(ctx, mesh, smd, runtime_data, has_gpu_subdiv);
   ...
   const bool delay = G.background || is_render_mode || has_gpu_subdiv;
   if (!delay) {
     BKE_mesh_wrapper_ensure_subdivision(mesh);
   }

   return result;
   ```
   When `has_gpu_subdiv == true`, `subdiv_cache_mesh_wrapper_settings` marks `mesh->runtime->wrapper_type = ME_WRAPPER_TYPE_SUBD`, `delay` is `true`, line `243` is skipped, and depsgraph eval finishes with `mesh_eval_subdiv == nullptr` (~3–5 ms instead of 42–48 ms).
8. **Viewport Draw Entry (`source/blender/draw/intern/draw_context.cc:365-379` & `draw_cache_impl_mesh.cc:1247-1265, 1409-1435`)**:
   - `DRW_mesh_get_for_drawing(ob)` returns the `ME_WRAPPER_TYPE_SUBD` mesh without forcing CPU subdivision.
   - `DRW_mesh_batch_cache_create_requested` (`draw_cache_impl_mesh.cc:1414-1434`):
     ```cpp
     const bool can_do_gpu_subdiv = BKE_subsurf_modifier_can_do_gpu_subdiv(smd, &mesh);
     if (!can_do_gpu_subdiv) {
       BKE_mesh_wrapper_ensure_subdivision(&mesh);
     }
     else {
       const bool do_cage = !is_editmode || !subsurf_Modifier_show_on_cage(smd);
       has_subdiv_cache = DRW_create_subdivision(
           ob, mesh, cache, mbc, is_editmode, is_paint_mode, ob->object_to_world(), true, do_cage, smd);
     }
     ```
     If `DRW_create_subdivision` returns `false`, `draw_cache_impl_mesh.cc` falls back safely (no crash).
9. **OpenSubdiv GPU Evaluator Creation (`source/blender/draw/intern/draw_cache_impl_subdivision.cc:1619-1745`)**:
   `DRW_create_subdivision` computes `subdiv_settings` + `ToMeshSettings`, then calls:
   - `bke::subdiv::update_from_mesh(subdiv, &subdiv_settings, &mesh)` (`subdiv_eval.cc:209` — builds topology refiner on CPU only when topology changes; cached across Pose Mode frames!).
   - `bke::subdiv::eval_begin_from_mesh(subdiv, &mesh, SUBDIV_EVALUATOR_TYPE_GPU)` (`subdiv_eval.cc:285` → `evaluator_capi.cc` → `openSubdiv_createEvaluatorInternal(SUBDIV_EVALUATOR_TYPE_GPU)`).
10. **OpenSubdiv Stencil & Patch Table Upload + Coarse Refinement (`intern/opensubdiv/internal/evaluator/evaluator_impl.cc:380-575`, `eval_output_gpu.cc:28-110`, `eval_output.h:210-255`, `gpu_compute_evaluator.cc:332-415`)**:
    - On topology build (once): `Far::StencilTableFactory` + `Far::PatchTableFactory` build stencil & patch tables on CPU; `GPUComputeEvaluator::Compile(stencil_table)` uploads `offsets`, `sizes`, `indices`, `weights` as `gpu::StorageBuf`s and compiles `osd_eval_stencils_comp.glsl`; `GPUPatchTable` uploads `patchArrayBuffer`, `patchIndexBuffer`, `patchParamBuffer` as `gpu::StorageBuf`s.
    - Every Pose Mode frame (`eval_begin_from_mesh` → `setCoarsePositions` → `refine()`):
      1. `GPU_vertbuf_update_sub` uploads deformed 63k coarse vertex positions (e.g. `~32k verts * 12 B ≈ 384 KB`, vs uploading 125k subdivided verts or 500k corners!) into `src_data_`.
      2. `GPUComputeEvaluator::EvalStencils` dispatches `osd_eval_stencils_comp` (`workgroup_size = 64`) to compute refined + local-point control vertices in `src_data_`.
      3. Face-varying (UVs) and vertex-varying attributes refine via `src_face_varying_data_` / `src_varying_data_` only when requested/dirty.
11. **Draw Subdiv Traversal Cache (`source/blender/draw/intern/draw_cache_impl_subdivision.cc:1395-1615`)**:
    `draw_subdiv_build_cache` builds `DRWSubdivCache` on topology change (cached across Pose Mode frames!):
    - Patch coords `(patch_index, u, v)` per subdivided loop (`subdiv_loop_patch_coord`), vertex-loop map, edge factors, loose geom, corner/face origindex, `DRWSubdivUboStorage` (`UBO` binding `0`), and `subdiv_vertex_face_adjacency` SSBOs for smooth normals.
12. **GPU VBO/IBO Compute Extraction (`source/blender/draw/intern/draw_cache_extract_mesh.cc:379-538` & `mesh_extractors/extract_mesh_*.cc`)**:
    `mesh_buffer_cache_create_requested_subdiv` runs extractors into `GPU_USAGE_DEVICE_ONLY` `VertBuf`s (`GPU_vertbuf_init_build_on_device`) and device `IndexBuf`s (`GPU_indexbuf_build_on_device`):
    - **Static across Pose frames** (rebuilt only on topology/level change):
      - `extract_tris_subdiv` (`extract_mesh_ibo_tris.cc:123`) → dispatches `subdiv_tris_single_material` or `subdiv_tris_multiple_materials` (`subdiv_ibo_generate.bsl.hh`).
      - `extract_lines_subdiv` (`extract_mesh_ibo_lines.cc:338`) → dispatches `subdiv_lines` / `subdiv_lines_loose`.
      - `extract_points_subdiv` (`extract_mesh_ibo_points.cc`).
      - Static UVs / non-deforming attributes (`subdiv_attrib_interp.bsl.hh`).
    - **Dynamic per Pose frame** (re-dispatched on GPU in < 1 ms total):
      - `extract_positions_subdiv` (`extract_mesh_vbo_pos.cc`): `draw_subdiv_extract_pos_nor` dispatches `patch_evaluation_verts` (`subdiv_patch_evaluation.bsl.hh`) writing subdivided corner `pos` VBO (`float3` / `float4`).
      - `extract_normals_subdiv` (`extract_mesh_vbo_lnor.cc`): dispatches `subdiv_normals_accumulate` (per-subdiv-vertex smooth normal sum via `face_adjacency_lists`, **no atomics**) + `subdiv_normals_finalize` / `custom_normals_finalize` writing `lnor` VBO.
13. **WebGPU Compute & Render Execution (`source/blender/gpu/webgpu/webgpu_backend.hh:193-329` & `webgpu_batch.cc:1874-2052`)**:
    - `WebGPUBackend::compute_dispatch` binds SSBOs/UBOs (including `VertBuf` and `IndexBuf` bound via `bind_as_ssbo`), dispatches `wgpuComputePassEncoderDispatchWorkgroups`, and flushes.
    - Workbench Solid renders `WebGPUBatch` directly from the GPU-populated `pos`/`lnor` `WGPUBuffer`s (`Usage_Vertex | Usage_Storage`) and `tris`/`lines` `WGPUBuffer` (`Usage_Index | Usage_Storage`) with **zero CPU readback**.

---

### 3.2 Condition-by-Condition Decision Matrix
**`[Confidence: high]`**

| # | Condition & `file:line` | What It Checks | True on Current WebGPU Build? | Minimal Change Required |
|---|---|---|---|---|
| C1 | `wm_init_userdef` (`wm_files.cc:556-560`) | `#ifdef __EMSCRIPTEN__` clears `USER_GPU_FLAG_SUBDIVISION_EVALUATION` | **No** (forced `0`) | Remove `U.gpu_flag &= ~USER_GPU_FLAG_SUBDIVISION_EVALUATION;` once B1–B3 + C2–C3 are fixed. |
| C2 | `is_subdivision_evaluation_possible_on_gpu` (`subdiv_modifier.cc:93-95`) | `GPU_backend_get_type() != GPU_BACKEND_NONE` (`gpu_context.cc:633-655`) | **No** (`GPU_backend_get_type()` omits `WITH_WEBGPU_BACKEND`, returns `GPU_BACKEND_NONE`) | Add `#ifdef WITH_WEBGPU_BACKEND` branch returning `GPU_BACKEND_WEBGPU` in `gpu_context.cc:653` + `case GPU_BACKEND_WEBGPU: break;` in `gpu_shader.cc:179` (+ `gpu_py_platform.cc:291`, `display_driver.cpp:625,652`). |
| C3 | `is_subdivision_evaluation_possible_on_gpu` (`subdiv_modifier.cc:97-99`) | `GPU_max_compute_shader_storage_blocks() >= MAX_GPU_SUBDIV_SSBOS` (`12`, `BKE_subdiv_modifier.hh:22`) | **No** (`GCaps.max_compute_shader_storage_blocks = 8` hardcoded at `webgpu_backend.hh:172`) | Read actual `maxStorageBuffersPerShaderStage` & `maxStorageBufferBindingSize` from `Module["preinitializedWebGPUDevice"].limits` in `WebGPUBackend::init_resources()` (clamped to `WEBGPU_MAX_SSBO = 32`). Chrome=16, Safari/iPad=44 → `>= 12`; 8-SSBO devices stay `< 12` → clean CPU fallback. |
| C4 | `BKE_subsurf_modifier_can_do_gpu_subdiv` (`subdiv_modifier.cc:122-127`) | `(U.gpu_flag & USER_GPU_FLAG_SUBDIVISION_EVALUATION) && is_subdivision_evaluation_possible_on_gpu() && !BKE_subsurf_modifier_has_split_normals(smd, mesh)` | False today (C1–C3); `split_normals` (`subdiv_modifier.cc:85-89`) is `false` for smooth/flat character meshes, `true` only if `Corner` custom normals + `UseCustomNormals` or sharp-edge corner normal domain (matches desktop Blender 5.3). | Add web safety guards here: (a) estimated subdivided corner buffer size `<= std::min(GPU_max_storage_buffer_size(), 256 MiB)` (prevents OOM/limit overflow at high subdiv level), and (b) `!(mesh->runtime->edit_mesh && (smd->modifier.mode & eModifierMode_OnCage))` (preserves multi-px Edit Mode vertex/facedot sprites when `On Cage` is toggled on). |
| C5 | Stack position check (`MOD_subsurf.cc:213-222`, `subdiv_modifier.cc:50-75`) | `md == modifier_get_last_enabled_for_mode(ctx->object, required_mode)` (no enabled modifier after Subsurf) | **Yes** when Subsurf is after Armature and last enabled modifier (standard rigged character stack). | None (upstream rule: any enabled modifier after Subsurf needs a real `Mesh`, so desktop also runs CPU subdiv there). |
| C6 | Interactive vs Apply/Render (`MOD_subsurf.cc:210, 225, 230-245`) | `!is_render_mode`, `!(ctx->flag & MOD_APPLY_TO_ORIGINAL)`, effective `levels > 0` | **Yes** in viewport Object/Pose/Edit modes. | None. |
| C7 | OpenSubdiv GLSL Patch Basis (`intern/opensubdiv/CMakeLists.txt:75-83`, `evaluator_capi.cc:12-14, 52-54`) | `#if defined(WITH_OPENGL_BACKEND) \|\| defined(WITH_VULKAN_BACKEND)` includes `GLSLPatchShaderSource::GetPatchBasisShaderSource()` | **No** (`WITH_WEBGPU_BACKEND` missing → empty `osd_patch_basis.glsl` → compile failure) | Add `add_With_Backend(WITH_WEBGPU_BACKEND)` in `intern/opensubdiv/CMakeLists.txt:81` and `\|\| defined(WITH_WEBGPU_BACKEND)` in `evaluator_capi.cc:12, 52`. |
| C8 | Device-built IBO allocation (`webgpu_index_buffer.cc:34, 92-105`, `webgpu_index_buffer.hh:74-76`) | `GPU_indexbuf_build_on_device(len)` allocates GPU storage/index buffer with `data_ == nullptr` | **No** (`ensure_buffer()` returns early when `data_ == nullptr` → `buffer_ == nullptr`) | Allow `data_ == nullptr` in `WebGPUIndexBuf::ensure_buffer()` when `needed > 0`: create `WGPUBuffer` (`Index \| CopyDst \| Storage \| CopySrc`) without calling `wgpuQueueWriteBuffer`, set `uploaded_ = true`. |
| C9 | Device-built VBO allocation (`webgpu_vertex_buffer.cc:42-95, 194-218`) | `GPU_vertbuf_init_build_on_device` + `bind_as_ssbo` + vertex attribute binding | **Yes** (`allocate()` handles `GPU_USAGE_DEVICE_ONLY`, `ensure_buffer()` creates `Vertex \| CopyDst \| Storage \| CopySrc` buffer even when `data_ == nullptr`). | None (`gpu_vertex_buffer_wrapper.hh:66` `use_update_sub = GPU_backend_get_type() != GPU_BACKEND_VULKAN` stays `true` for `GPU_BACKEND_WEBGPU`, using `GPU_vertbuf_update_sub` cleanly). |
| C10 | Web CPU click-pick (`select_instance.hh:213-219`) | `#ifdef __EMSCRIPTEN__` pick mesh retrieval | **Broken perf** (calls `BKE_object_get_evaluated_mesh(ob)` → forces CPU subdiv on click) | Change line `214` to `BKE_object_get_evaluated_mesh_no_subsurf(ob)`. |

---

## 4. OpenSubdiv Build, Evaluator Architecture & Shader Inventory

### 4.1 Does our `wasm32` OpenSubdiv build lack a required GPU backend?
**`[Confidence: high]` — NO rebuild of `libosd*.a` is needed.**

Evidence in `scripts/build_opensubdiv.sh:15-24`:
```bash
emcmake cmake "$SRC" \
  -DNO_EXAMPLES=ON -DNO_TUTORIALS=ON -DNO_REGRESSION=ON -DNO_DOC=ON \
  -DNO_OMP=ON -DNO_TBB=ON -DNO_CUDA=ON -DNO_OPENCL=ON -DNO_DX=ON -DNO_METAL=ON -DNO_OPENGL=ON \
  -DOSD_PATCH_SHADER_SOURCE_GLSL=ON
```
- `-DNO_OPENGL=ON -DNO_METAL=ON` disables OpenSubdiv's own `Osd::GLComputeEvaluator` / `MTLComputeEvaluator`, **which Blender 5.3 does NOT use on any backend** (OpenGL, Vulkan, and Metal all use Blender's own `blender::opensubdiv::GpuEvalOutput` + `GPUComputeEvaluator` in `intern/opensubdiv/internal/evaluator/eval_output_gpu.{h,cc}` and `gpu_compute_evaluator.{h,cc}`, built exclusively on `blender::gpu::Shader`, `VertBuf`, and `StorageBuf`).
- `-DOSD_PATCH_SHADER_SOURCE_GLSL=ON` **is already enabled** in `scripts/build_opensubdiv.sh:21` and builds `libosdGPU.a` containing `OpenSubdiv::Osd::GLSLPatchShaderSource::GetPatchBasisShaderSource()`, which `cmake/blender-wasm-cache.cmake` and `scripts/link_blender_web.sh` already link!
- Only `intern/opensubdiv/CMakeLists.txt:75-83` and `evaluator_capi.cc:12,52` prevented Blender from calling `GetPatchBasisShaderSource()`.

### 4.2 Audit of `GetPatchBasisShaderSource()` & All Subdivision Compute Shaders vs WebGPU (`glslang` → SPIR-V → Tint WGSL)
**`[Confidence: high]`**

Audited `PixarAnimationStudios/OpenSubdiv@v3_7_0` (`opensubdiv/osd/glslPatchShaderSource.cpp`, `patchBasisTypes.h`, `patchBasis.h`) with `OSD_PATCH_BASIS_GLSL` (`source/blender/draw/intern/shaders/osd_patch_defines.glsl:24`):
- Pure GLSL 450 structs (`OsdPatchParam`, `OsdPatchArray`, `OsdPatchCoord`), fixed-size float arrays (`float wP[20]`, `out float wP[20]`), bitfield ops (`>>`, `&`, `int`/`uint`), array constructors (`float[](...)`). Already compiled through `shaderc`/`glslang` to SPIR-V on Blender's Vulkan backend.
- Note in `osd_eval_stencils_comp.glsl:73` & `osd_eval_patches_comp.glsl:82`: `void addWithWeight(Vertex &v, ...)` is preprocessed at Blender build time by `shader_tool` (`glsl_osd_metadata_list.hh`) into `inout Vertex v` — already compiled into the binary today.

Complete GPU subdivision compute shader inventory:

| Shader / Entry Point | Source File | Workgroup | SSBOs (WGSL) | UBOs / Uniforms | Atomics | Storage Textures | 2D Dispatch (`> 65535` groups) |
|---|---|---|---|---|---|---|---|
| `osd_eval_stencils_comp` (pos, no derivs) | `intern/opensubdiv/.../osd_eval_stencils_comp.glsl` | `(64, 1, 1)` | **6** (`0..5`: `src`, `dst`, `offsets`, `sizes`, `indices`, `weights`) | Push-const UBO (`batchStart`, `batchEnd`, `srcOffset`, `dstOffset`) | 0 | 0 | Uses `getGlobalInvocationIndex()` (`gl_NumWorkGroups.x`, lines `36-40`) + `current >= batchEnd` check (`104`) — **OK** |
| `osd_eval_stencils_comp` (1st derivs) | `osd_eval_stencils_comp.glsl` | `(64, 1, 1)` | **10** (`0..9`: +`du`, `dv`, `duWeights`, `dvWeights`) | Push-const UBO (+`duDesc`, `dvDesc`) | 0 | 0 | **OK** |
| `osd_eval_patches_comp` *(only via `evalPatches`, unused by `draw_subdiv`)* | `osd_eval_patches_comp.glsl` | `(64, 1, 1)` | 6 or 8 | Push-const UBO | 0 | 0 | **Latent bug (`line 113`)**: `int(gl_GlobalInvocationID.x)` ignores `.y` and has no bounds check (not called by `draw_subdiv`, which uses `subdiv_patch_evaluation.bsl.hh`). |
| `subdiv_patch_evaluation` (`verts` / `verts_with_orco` / `fdots` / `fdots_with_normals`) | `draw/intern/shaders/subdiv_patch_evaluation.bsl.hh` | `(64, 1, 1)` | `verts`: **8** (`0..6,8`); `verts_orco`: **10** (`0..6,8..10`); `fdots_normals`: **11** (`0..3,5..11`; slot 4 bound in C++ `draw_cache_impl_subdivision.cc:1283` is undeclared in WGSL) | `1` (`DRWSubdivUboStorage` @ UBO `0`) | 0 | 0 | `get_global_invocation_index()` (`subdiv_common.bsl.hh`) + `quad_index >= total_dispatch_size` — **OK** |
| `subdiv_normals_accumulate` | `subdiv_vbo_generate.bsl.hh:70-124` | `(64, 1, 1)` | **5** (`pos`, `vert_loop_map`, `face_adj_offsets`, `face_adj_lists`, `vert_normals`) | `1` (UBO `0`) | **0** (1 thread/subdiv-vert loops serially over incident faces) | 0 | **OK** |
| `subdiv_normals_finalize` / `custom_normals_finalize` | `subdiv_vbo_generate.bsl.hh:132-209` | `(64, 1, 1)` | **3** (`vert_normals` or `custom_normals`, `subdiv_vert_index`, `lnor`) | `1` (UBO `0`) | 0 | 0 | **OK** |
| `subdiv_tris_single_material` / `multiple_materials` | `subdiv_ibo_generate.bsl.hh` | `(64, 1, 1)` | **2–4** (`ibo`, `loop_subdiv_vert`, opt `face_mat_offset`, `coarse_face_flag`) | `1` (UBO `0`) | 0 | 0 | **OK** |
| `subdiv_lines` / `subdiv_lines_loose` | `subdiv_ibo_generate.bsl.hh` | `(64, 1, 1)` | **3–5** | `1` (UBO `0`) | 0 | 0 | **OK** |
| `subdiv_vbo_edge_fac` / `lnor` / `sculpt_data` / `attrib_interp` | `subdiv_vbo_generate.bsl.hh`, `subdiv_attrib_interp.bsl.hh` | `(64, 1, 1)` | **2–5** | `1` (UBO `0`) | 0 | 0 | **OK** |

**Peak SSBO bindings in a single compute stage: `11`** (`patch_evaluation_fdots_normals`), `< MAX_GPU_SUBDIV_SSBOS (12)` and `<< WEBGPU_MAX_SSBO (32)` (`webgpu_context.hh:101`).

---

## 5. WebGPU / Safari / iPad Risks & Safe Fallback Design

### 5.1 Storage Buffers per Compute Stage (`> 8` SSBOs on low-tier devices vs iPad/Chrome)
**`[Confidence: high]`**
- **Measured hardware limits**:
  - Real **iPad Air M1, iPadOS 26.5 Safari** (`docs/STATUS.md:2673`) and Mac Safari (`docs/BACKLOG.md:730`): `maxStorageBuffersPerShaderStage = 44`.
  - **Chrome (Dawn Vulkan/D3D12/Metal)**: `maxStorageBuffersPerShaderStage >= 16` (`creator.cc:425` requests adapter limit).
  - **WebGPU baseline / constrained adapters / `?webkit_sim=1&sim_nos1=1` / `WGPU_CAP_MAX_SSBO_STAGE=8`**: `maxStorageBuffersPerShaderStage = 8` (or `10`).
- **Safe fallback**: Populate `GCaps.max_compute_shader_storage_blocks` dynamically from `Module["preinitializedWebGPUDevice"].limits.maxStorageBuffersPerShaderStage` (clamped to `WEBGPU_MAX_SSBO = 32`, with `getenv("WGPU_CAP_MAX_SSBO_STAGE")` override for testing). Whenever a device reports `< 12` (`MAX_GPU_SUBDIV_SSBOS`), `is_subdivision_evaluation_possible_on_gpu()` (`subdiv_modifier.cc:97`) returns `false` and **Blender automatically falls back to CPU subdivision with zero shader compile or bind-group creation attempt**.

### 5.2 Storage Buffer Binding Size & iPad Shared-Memory / Jetsam Risk (High Subdiv Levels)
**`[Confidence: high]`**
- **Measured hardware limits**: iPad Air M1 Safari reports `maxStorageBufferBindingSize = 1 GiB`, `maxBufferSize = 1 GiB` (`STATUS.md:2673`); some desktop/mobile adapters report `128 MiB`.
- **H87 workload (63k tris, Subsurf level 1 → ~250k tris, ~500k subdiv corners)**: largest buffer (`pos` or `lnor` VBO) is `500k * 16 B = 8 MB` (`6 MB` for `float3`) — `< 7%` of `128 MiB`.
- **Extreme level risk**: On a 63k-tri mesh (`189k` coarse corners), cranking Viewport Levels to `4` produces `189k * 4^4 = 48.4M` corners → **`774 MB` for one `float4` VBO alone**, exceeding `128 MiB` binding limits on constrained adapters and risking iPad Safari Jetsam tab kill (~1.2–1.5 GB total tab budget).
- **Safe fallback**: In `BKE_subsurf_modifier_can_do_gpu_subdiv` (`subdiv_modifier.cc:122`), estimate worst-case single subdivided corner buffer bytes:
  `const uint64_t est_subdiv_corners = uint64_t(mesh->corners_num) << (2 * std::min(levels, 10));`
  `const uint64_t est_vbo_bytes = est_subdiv_corners * 16ULL;`
  Require `est_vbo_bytes <= std::min<uint64_t>(GPU_max_storage_buffer_size(), 256ULL << 20)` (e.g. 256 MiB cap on `__EMSCRIPTEN__`, ~16M subdiv corners / ~8M subdiv quads). Above that, return `false` so Blender either runs CPU path or user's Simplify limit without invalidating WebGPU command buffers.

### 5.3 Writable Storage Buffer Aliasing in `GPUComputeEvaluator::EvalStencils`
**`[Confidence: high]`**
- In `intern/opensubdiv/internal/evaluator/eval_output.h:236-242, 461-496`, `VolatileEvalOutput::refine()` allocates a single `src_data_` buffer holding `[0 .. num_coarse)` followed by `[num_coarse .. num_coarse + num_stencils)` and calls `EvalStencils(src_data_, src_desc_, src_data_, dst_desc, ...)` (`srcBuffer == dstBuffer`).
- `GPUComputeEvaluator::EvalStencils` (`gpu_compute_evaluator.cc:363-366`) binds `srcBuffer` to slot `0` (`Qualifier::read` → `read-only-storage`) and `dstBuffer` to slot `1` (`Qualifier::write` → `storage`).
- **What happens today on our WebGPU backend**:
  - `WebGPUBackend::compute_dispatch` (`webgpu_backend.hh:285`) calls `ctx->build_bind_group(...)` **before** opening `wgpuCommandEncoderBeginComputePass`.
  - `WebGPUContext::build_bind_group` (`webgpu_context.cc:2600-2616`) detects `entries[i].buffer == entries[j].buffer` with `i_writable != j_writable` (`WGPU_BG ALIAS-SNAP`) and calls `snapshot_buffer(src, size)` (`webgpu_context.cc:1488-1520`).
  - **Good news**: It does **not** fail WebGPU validation; functional output is valid even without patching `EvalStencils`.
  - **Bad news (perf + VRAM leak)**: `snapshot_buffer` caches `snapshot_buffers_[size]` forever (never freed until `~WebGPUContext`) AND issues a full-buffer `wgpuCommandEncoderCopyBufferToBuffer` + `flush_encoder()` (`wgpuQueueSubmit`) on **every** `EvalStencils` call per frame!
- **Minimal optimization (Patch P6)**: Because OpenSubdiv's `StencilTable` (with `AppendLocalPointStencilTable`, `evaluator_impl.cc:513-540`) expresses all refined + local-point stencils strictly over `[0 .. num_coarse_verts)` (`srcOffset`) and writes strictly to `[num_coarse_verts .. end)` (`dstOffset`), source and destination ranges never overlap. When `srcBuffer == dstBuffer`, `EvalStencils` can compile/use an `#ifdef OSD_INPLACE_BUFFER` variant where `vertexBuffer` is a single `Qualifier::read_write` binding at slot `0` (eliminating slot `1`, zero `ALIAS-SNAP` copies, zero `snapshot_buffers_` leak, and `-1` SSBO binding).

### 5.4 Atomics & Storage Texture Formats on Safari
**`[Confidence: high]`**
- **Zero atomics** and **zero storage textures (`image2D` / `texture_storage_*`)** exist anywhere in `intern/opensubdiv/` or `source/blender/draw/intern/shaders/subdiv_*.bsl.hh`. Completely unaffected by Safari/WebKit tier1 `read_write` storage-texture limitations (`LESSONS.md:40,71`).
- Subdivided VBO formats (`GPU_COMP_F32` `pos`, `lnor`, `orco`, `uvs`; `GPU_COMP_U32`/`I32` `origindex`; `GPU_COMP_U8` normalized `edge_fac` bound as `uint[]` packed 4-per-uint in `subdiv_vbo_edge_fac`) are all bound in compute as raw `uint[]`/`float[]` SSBOs (`GPU_vertbuf_bind_as_ssbo`), requiring zero special storage texture formats.

### 5.5 Hidden Geometry Restart Indices (`0xFFFFFFFFu`) & Edit Mode `On Cage` Point Sprites
**`[Confidence: high]`**
- **Hidden faces/edges (`0xFFFFFFFFu`)**: `subdiv_ibo_generate.bsl.hh:61, 96, 151` writes `0xFFFFFFFFu` for hidden elements (`use_hide` in Edit/Sculpt/Paint). WebGPU forbids `stripIndexFormat` on `TriangleList` / `LineList` (`webgpu_batch.cc:1213-1216`). In WebGPU `TriangleList` / `LineList`, robust buffer access clamps all 3 triangle indices (or both line indices) to the same vertex → zero-area degenerate primitive → **zero fragments rasterized** (visually hidden). *(Note: vertex shaders using `gl_VertexID` to index an SSBO also benefit from Tint's automatic WGSL bounds clamping).*
- **Edit Mode `On Cage` (`eModifierMode_OnCage`)**:
  - **Default Subsurf in Edit Mode (`show_on_cage = false`)**: `do_cage = true` (`draw_cache_impl_mesh.cc:1429`), so Edit Mode cage wires, vertex dots (`MBC_EDIT_VERTICES`), and face dots (`MBC_EDIT_FACEDOTS`) are built from `BufferList::Cage` (CPU VBOs with full CPU shadows → multi-pixel point-sprite quad expansion in `webgpu_batch.cc:835-895` works identically to today!).
  - **When user toggles `On Cage` ON in Edit Mode (`show_on_cage = true`)**: `do_cage = false`, so `MBC_EDIT_VERTICES` and `MBC_EDIT_FACEDOTS` draw from `BufferList::Final`, whose `pos` VBO is `DEVICE_ONLY` (`cpu_data() == nullptr`) and whose `fdots` IBO is device-built (`idata == nullptr`). `WebGPUBatch` (`webgpu_batch.cc:873-894`) skips CPU quad expansion and draws **1-px `PointList` dots** (hard to see on Retina iPad, plus hidden `0xFFFFFFFFu` facedots draw a 1-px dot at clamped vertex).
  - **Safe fallback**: Guard `!(mesh->runtime->edit_mesh != nullptr && (smd->modifier.mode & eModifierMode_OnCage))` inside `BKE_subsurf_modifier_can_do_gpu_subdiv` (`#ifdef __EMSCRIPTEN__`). Result: Object Mode, Pose Mode, and default Edit Mode (`On Cage` off) all get full GPU subdivision; Edit Mode with `On Cage` explicitly toggled on cleanly falls back to CPU subdivision so multi-pixel vertex/facedot selection and hiding remain 100% desktop-accurate (can be lifted once G3 step 4 GPU point-sprite expansion lands).

### 5.6 `GPU_backend_get_type()` Blast-Radius Audit & WGSL Cache Seed Preservation
**`[Confidence: high]`**

Audited all 27 callers of `GPU_backend_get_type()` in Blender 5.3.1 when changing return value from `GPU_BACKEND_NONE` to `GPU_BACKEND_WEBGPU`:
1. **`source/blender/gpu/intern/gpu_shader.cc:168-182` (`gpu_shader_standard_defines`) — CRITICAL**:
   ```cpp
   switch (GPU_backend_get_type()) {
     case GPU_BACKEND_OPENGL: ... break;
     case GPU_BACKEND_METAL: ... break;
     case GPU_BACKEND_VULKAN: ... break;
     default:
       BLI_assert_msg(false, "Invalid GPU Backend Type");
       break;
   }
   ```
   - Previously hit `default:` (only survived in release builds because `BLI_assert_msg` is a no-op without `NDEBUG` asserts!).
   - Adding `case GPU_BACKEND_WEBGPU: break;` (emitting **zero** new text into `defines`, because `webgpu_glsl_patch` at `webgpu_shader.cc:417` already prepends `#define GPU_WEBGPU\n`) fixes the debug assert AND **keeps all 402 existing WGSL cache hashes in `demo/public/wgsl-cache.json` 100% unchanged** (`LESSONS.md:13,78`).
2. **`source/blender/python/gpu/gpu_py_platform.cc:291` (`pygpu_platform_backend_type_get`)**:
   Switches on `GPU_backend_get_type()` — add `case GPU_BACKEND_WEBGPU: return PyUnicode_FromString("WEBGPU");` (currently hits `BLI_assert_unreachable()` and returns `Py_None`).
3. **`intern/cycles/blender/display_driver.cpp:625, 652`** (if `WITH_CYCLES` enabled; `OFF` in `cmake/blender-wasm-cache.cmake`, add `case GPU_BACKEND_WEBGPU:` next to `GPU_BACKEND_NONE` for `-Wswitch` hygiene).
4. **`intern/opensubdiv/internal/evaluator/gpu_vertex_buffer_wrapper.hh:66`**:
   `use_update_sub = GPU_backend_get_type() != GPU_BACKEND_VULKAN;` remains `true` for `GPU_BACKEND_WEBGPU` → uses `GPU_vertbuf_init_build_on_device` + `GPU_vertbuf_update_sub`, which `WebGPUVertBuf` supports natively.
5. **All remaining 22 callers** compare `== GPU_BACKEND_OPENGL`, `== GPU_BACKEND_METAL`, or `== GPU_BACKEND_VULKAN`: behavior for `GPU_BACKEND_WEBGPU` is identical to `GPU_BACKEND_NONE` (zero unintended branch flips).
6. **WGSL Seed Cache (`demo/public/wgsl-cache.json`)**:
   GPU subdivision compiles ~15–18 new compute shader variants (`osd_eval_stencils_comp` stride/length permutations + `subdiv_patch_evaluation*`, `subdiv_normals_*`, `subdiv_tris_*`, `subdiv_lines*`, `subdiv_vbo_edge_fac`, `subdiv_attrib_interp*`). Must re-run the full WGSL seed union (`wgsl_seed` + `h78_seed` + `tour_seed` + `journey_seed` + subsurf scene in PC and `?webkit_sim=1&ipad=1`, `LESSONS.md:78,87`) before release so iPad first-use does not stall compiling Tint in wasm.

---

## 6. Concrete Patch Plan (Smallest First)

Ordered from minimal functional bring-up (**P1–P5**, ~65 lines of C++ total, zero `libosd` rebuild) to optional perf polish (**P6**) and WGSL seed (**P7**).

### P1 — Teach `GPU_backend_get_type()` about `GPU_BACKEND_WEBGPU` (without shifting WGSL cache hashes)
**`[Confidence: high]`** — Fixes the exact gate that defeated `out/h87_gpu_cap.patch`.

- **`source/blender/gpu/intern/gpu_context.cc:633-655`**:
  ```cpp
  #ifdef WITH_WEBGPU_BACKEND
    if (g_backend && dynamic_cast<WebGPUBackend *>(g_backend) != nullptr) {
      return GPU_BACKEND_WEBGPU;
    }
  #endif
  ```
- **`source/blender/gpu/intern/gpu_shader.cc:179`** (`gpu_shader_standard_defines`):
  ```cpp
    case GPU_BACKEND_WEBGPU:
      /* GPU_WEBGPU is injected by webgpu_glsl_patch(); keep standard defines unchanged
       * so pre-seeded wgsl-cache.json hashes stay valid. */
      break;
  ```
- **`source/blender/python/gpu/gpu_py_platform.cc:291`**:
  ```cpp
    case GPU_BACKEND_WEBGPU:
      backend_str = "WEBGPU";
      break;
  ```

### P2 — Enable OpenSubdiv GLSL Patch Basis Source for `WITH_WEBGPU_BACKEND`
**`[Confidence: high]`** — Fixes Blocker B1 (`OsdEvaluatePatchBasis` missing in `osd_patch_basis.glsl`).

- **`intern/opensubdiv/CMakeLists.txt:75-83`**:
  ```cmake
  add_With_Backend(WITH_METAL_BACKEND)
  add_With_Backend(WITH_OPENGL_BACKEND)
  add_With_Backend(WITH_VULKAN_BACKEND)
  add_With_Backend(WITH_WEBGPU_BACKEND)
  ```
- **`intern/opensubdiv/internal/evaluator/evaluator_capi.cc:12-14` and `52-54`**:
  ```cpp
  #if defined(WITH_OPENGL_BACKEND) || defined(WITH_VULKAN_BACKEND) || defined(WITH_WEBGPU_BACKEND)
  #  include <opensubdiv/osd/glslPatchShaderSource.h>
  #endif
  ...
  const char *openSubdiv_getGLSLPatchBasisSource()
  {
  #if defined(WITH_OPENGL_BACKEND) || defined(WITH_VULKAN_BACKEND) || defined(WITH_WEBGPU_BACKEND)
    return OpenSubdiv::Osd::GLSLPatchShaderSource::GetPatchBasisShaderSource();
  #else
    return "";
  #endif
  }
  ```

### P3 — Allocate `WGPUBuffer` for Device-Built Index Buffers (`GPU_indexbuf_build_on_device`)
**`[Confidence: high]`** — Fixes Blocker B2 (`tris`/`lines`/`fdots` IBO `buffer_ == nullptr` when `data_ == nullptr`).

- **`source/blender/gpu/webgpu/webgpu_index_buffer.cc:27-47` & `70-77`**:
  ```cpp
  // ensure_buffer() line 34 — remove `|| data_ == nullptr`:
  if (ctx == nullptr || ctx->device() == nullptr || needed == 0) {
    return;
  }
  ...
  // upload_data() lines 70-77 — mark device-built (data_ == nullptr) buffer ready once allocated:
  if (buffer_ && ctx && ctx->queue() && data_) {
    ctx->flush_if_pass_open("ibo");
    wgpu_counted_write(ctx->queue(), buffer_, 0, data_, (this->size_get() + 3) & ~size_t(3));
    uploaded_ = true;
    g_shadow_ibo += (long long)this->size_get() - (long long)shadow_counted_;
    shadow_counted_ = this->size_get();
  }
  else if (buffer_ && data_ == nullptr) {
    uploaded_ = true;
  }
  ```
  (`bind_as_ssbo` at line `98` and `wgpu_buffer()` at `webgpu_index_buffer.hh:74` both check `if (!uploaded_) upload_data();`, so on first `GPU_indexbuf_bind_as_ssbo` a device-built IBO allocates its zero-initialized `WGPUBuffer` (`Index | CopyDst | Storage | CopySrc`), sets `uploaded_ = true`, and skips CPU `writeBuffer`.)

### P4 — Query Real WebGPU Device SSBO Limits in `GCaps` + Enable `USER_GPU_FLAG_SUBDIVISION_EVALUATION` + Safe Size/Edit-OnCage Fallbacks
**`[Confidence: high]`** — Turns GPU subdivision on where supported and guarantees clean CPU fallback on 8-SSBO devices, extreme subdiv levels, and Edit Mode `On Cage`.

- **`source/blender/gpu/webgpu/webgpu_backend.hh:171-174`** (`WebGPUBackend::init_resources`):
  Query `Module["preinitializedWebGPUDevice"].limits.maxStorageBuffersPerShaderStage` and `maxStorageBufferBindingSize` via `#ifdef __EMSCRIPTEN__` `EM_ASM_INT` / `EM_ASM_DOUBLE` (falling back to `8` and `128 MiB` if device is absent, clamping SSBO count to `WEBGPU_MAX_SSBO` (`32`), and honoring `getenv("WGPU_CAP_MAX_SSBO_STAGE")` so Playwright can regression-test the `< 12` CPU fallback!).
- **`source/blender/windowmanager/intern/wm_files.cc:556-560`**:
  Remove `U.gpu_flag &= ~USER_GPU_FLAG_SUBDIVISION_EVALUATION;`.
- **`source/blender/blenkernel/intern/subdiv_modifier.cc:122-127`** (`BKE_subsurf_modifier_can_do_gpu_subdiv`):
  Under `#ifdef __EMSCRIPTEN__`:
  1. If `mesh->runtime->edit_mesh != nullptr && (smd->modifier.mode & eModifierMode_OnCage)`: return `false` (keeps multi-pixel Edit Mode vertex/facedot point sprites intact when `On Cage` is enabled).
  2. Compute effective viewport `levels` (`std::max(0, smd->levels)` clamped by `Simplify` if available, or `smd->levels`) and check `(uint64_t(mesh->corners_num) << (2 * std::min<int>(smd->levels, 10))) * 16ULL <= std::min<uint64_t>(GPU_max_storage_buffer_size(), 256ULL << 20)`; if exceeded, return `false` (clean CPU fallback instead of OOM/validation failure).

### P5 — Avoid CPU Subdivision in Web Click-Select Fallback
**`[Confidence: high]`** — Fixes Bug B3 (42–84 ms stall when clicking a GPU-subdivided mesh).

- **`source/blender/draw/engines/select/select_instance.hh:214`**:
  ```cpp
  // Before:
  pick_mesh = BKE_object_get_evaluated_mesh(ob);
  // After:
  pick_mesh = BKE_object_get_evaluated_mesh_no_subsurf(ob);
  ```

### P6 (Perf/VRAM Polish) — De-alias In-Place `EvalStencils` (`srcBuffer == dstBuffer`)
**`[Confidence: high]`** — Eliminates `WGPU_BG ALIAS-SNAP` per-frame `CopyBufferToBuffer` + extra `wgpuQueueSubmit` + permanent `snapshot_buffers_[size]` leak during Pose Mode drag.

- **`intern/opensubdiv/internal/evaluator/gpu_compute_evaluator.cc:220-260, 355-375`** & **`shaders/osd_eval_stencils_comp.glsl:55-71`**:
  Add `#ifdef OPENSUBDIV_GLSL_COMPUTE_INPLACE_BUFFER` variant compiled when `EvalStencils` sees `srcBuffer == dstBuffer`: declare only `dstVertexBuffer` with `Qualifier::read_write` at slot `0` and have `readVertex()` read from `dstVertexBuffer[srcOffset + index * SRC_STRIDE + i]`.

### P7 — WGSL Seed Cache Update (`demo/public/wgsl-cache.json`)
**`[Confidence: high]`** — Prevents first-use Tint translation stutter on iPad Safari (`LESSONS.md:78,87`).

- Add a Subsurf modifier + Pose deform step to the seed generator (or dedicated `h87_seed`) and run the union merge (`wgsl_seed` + `h78_seed` + `tour_seed` + `journey_seed`) in both PC and `Q='webkit_sim=1&ipad=1'` modes.

---

## 7. Verification Checklist (When Implementing P1–P7)

1. **Pose Mode FPS (`scripts/h87_drag_win.sh` & `scripts/h87_pose_perf_win.sh`)**:
   - PC Chrome lean + `?webkit_sim=1`: 63k-tri + Armature + Subsurf lvl1 bone `R`/`G` drag rises from `17 fps` (PC) / `8 fps` (sim iPad) toward `~45–58 fps`; zero `BKE_mesh_wrapper_ensure_subdivision` calls during drag; zero `WGPU_BG unresolved` or WebGPU validation errors.
2. **Visual & Selection Parity**:
   - Subdivided silhouette smooth (not base cage, not invisible) in Solid, Wireframe, Material Preview, Object Mode, Pose Mode, Edit Mode (`On Cage` off -> GPU subdiv + multi-px cage verts/facedots; `On Cage` on -> clean CPU subdiv fallback with multi-px verts/facedots).
   - Click-select on subdivided character in Object/Pose Mode selects immediately without CPU subdiv stall (P5).
3. **Fallback Safety**:
   - Run with `WGPU_CAP_MAX_SSBO_STAGE=8`: verify automatic fallback to CPU subdivision with zero console/WebGPU errors.
   - Full regression suite: `scripts/regress_sim.sh` + PC Chrome `tour_win.sh`, `h86_select_win.sh`.
   - Real iPad Air M1 Safari 26.5 confirmation by Lukáš via `cloudflared` HTTPS tunnel (after clearing site data / private tab to verify seeded `wgsl-cache.json`).
