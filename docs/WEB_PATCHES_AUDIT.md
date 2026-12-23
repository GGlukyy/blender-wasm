## 1. Paint Mask selection in Weight, Vertex, and Texture Paint selects nothing and clears selection (`certain from code`)
- **File:** `source/blender/draw/intern/draw_select_buffer.cc:74-246`, `source/blender/draw/intern/draw_select_buffer.cc:301-306`
- **Desktop:** `DRW_select_buffer_read` reads the GPU select-ID buffer rendered for evaluated object-mode meshes (`SCE_SELECT_FACE` / `SCE_SELECT_VERTEX`) as well as edit meshes, supporting click, box, circle, and lasso face/vertex mask selection in paint modes.
- **Web:** `DRW_select_buffer_read` (`draw_select_buffer.cc:304-305`) runs an unused GPU select draw, zeroes `buf`, and calls `select_buffer_cpu_fallback`, which immediately skips any object without a `BMEditMesh` (`BMEditMesh *em = BKE_editmesh_from_object(ob); if (!em || !em->bm) continue;` at lines `144` and `182`). In Weight Paint, Vertex Paint, and Texture Paint (`ob->mode != OB_MODE_EDIT`), `em` is always `nullptr`, so `buf` stays all zeros: clicking or box/circle/lasso selecting deselects everything (`SEL_OP_SET`) and never selects any face or vertex.
- **UI steps:** Select default Cube → switch mode to **Texture Paint** or **Weight Paint** → enable **Paint Mask** (`M`, header icon next to mode menu) → click any face on the Cube or drag **Select Box** (`B`) / **Select Circle** (`C`) across it. All faces deselect and nothing can be selected.
- **Smallest fix:** In `select_buffer_cpu_fallback` (`draw_select_buffer.cc:143, 181`), when `BKE_editmesh_from_object(ob)` is `nullptr`, fall back to `BKE_object_get_evaluated_mesh(ob)` (or `BKE_mesh_from_object(ob)`), rasterize non-hidden `corner_tris()` into `zbuf` (writing face select IDs across each triangle when `select_mode & SCE_SELECT_FACE`), and splat vertices/edges using `select_ctx->elem_ranges`; also skip the wasted `DRW_draw_select_id` + `GPU_framebuffer_read_color` above `#ifdef __EMSCRIPTEN__`.
- **Test:** Enter `WEIGHT_PAINT` on default Cube, set `cube.data.use_paint_mask = True`, invoke `view3d.select` and `view3d.select_box` over the viewport center, and assert `sum(p.select for p in cube.data.polygons) > 0`.

## 2. `Render ▸ Render Animation` (`Ctrl+F12`) skips edit flush, never opens Render View, fights playback, drops Local Camera, and silently succeeds on movie error (`certain from code`)
- **File:** `source/blender/editors/render/render_internal.cc:195-268`, `source/blender/editors/render/render_internal.cc:334-348`, `source/blender/editors/render/render_internal.cc:985-990`, `source/blender/render/intern/pipeline.cc:2601-2628`
- **Desktop:** `screen_render_invoke` (`render_internal.cc:992-1025`) stops competing jobs (`WM_jobs_kill_all_except`) and timeline playback (`ED_screen_animation_play`), flushes Edit/Sculpt changes to `Mesh` (`ED_editors_flush_edits`), opens the Render View (`render_view_open`), binds `RE_SetReports(re, op->reports)`, forwards `camera_override`, and aborts with an error banner if `MOV_write_begin` fails.
- **Web:** `screen_render_invoke` returns `OPERATOR_FINISHED` at line `988` before lines `992-1025`:
  1. Unflushed Edit Mode / Sculpt Mode edits are missing from rendered animation frames.
  2. No Render View / Image Editor opens.
  3. Active timeline playback (`Space`) keeps running and fights `ED_render_web_anim_tick` over `scene->r.cfra`.
  4. `web_anim_start` (`line 195`) drops `camera_override` and passes `nullptr` to `RE_RenderFrame` (`line 264`), even when line `338` passed the camera check solely via `camera_override`.
  5. `RE_web_movie_begin` (`pipeline.cc:2605`) runs with `re->reports == nullptr`; when movie init fails (e.g., `.blend` set to `FFmpeg Video` on the lean build with `WITH_CODEC_FFMPEG=OFF`, or odd H.264 dimensions `1921×1080` on the PC build), `web_anim_start` sets `g_web_anim.active = false` and the operator returns `OPERATOR_FINISHED` with zero frames written and zero UI error.
- **UI steps:**
  1. Select Cube → `Tab` (Edit Mode) → `G Z 2 Enter` (stay in Edit Mode) → **Render ▸ Render Animation** (`Ctrl+F12`). No Render View opens, and saved PNG frames show the unmoved Cube.
  2. Set Output → File Format = `FFmpeg Video` (or load a `.blend` with `FFmpeg Video` on lean build; on PC build set Resolution X = `1921`, H.264) → **Render ▸ Render Animation**. Nothing renders and no error banner appears.
- **Smallest fix:** Move `#ifdef __EMSCRIPTEN__` in `screen_render_invoke` (`render_internal.cc:985`) below `WM_jobs_kill_all_except`, playback stop, `ED_editors_flush_edits(bmain)`, and `render_view_open` (clearing `WM_cursor_wait(false)` before return). Pass `camera_override` and `op->reports` to `web_anim_start`, temporarily bind `RE_SetReports(re, reports)` around `RE_web_movie_begin`, and return `OPERATOR_CANCELLED` on failure.
- **Test:** (1) Move a vertex in Edit Mode without leaving Edit Mode, invoke 1-frame `render.render('INVOKE_DEFAULT', animation=True)`, assert Render View opened and output image differs from default Cube. (2) Set odd H.264 width `1921` (or `FFMPEG` on lean), invoke `render.render(animation=True)`, assert `CANCELLED` and non-empty error report.

## 3. Chromium `File ▸ Save` fails on unmounted `/mnt/` paths after restore, and folder-pick Phase 2 drops `Save Copy` / `Save Incremental` (`certain from code`)
- **File:** `source/blender/windowmanager/intern/wm_files.cc:3467-3480`, `source/blender/windowmanager/intern/wm_files.cc:4305-4339`, `source/blender/windowmanager/intern/wm_files.cc:4391-4401`, `source/blender/windowmanager/intern/wm_files.cc:4674-4689`
- **Desktop:** `File ▸ Save` in the top menu (`EXEC_AREA` when `bmain->filepath` is non-empty), `"Save"` in the close dialog, `File ▸ Save Copy...` (`copy=True`), and `File ▸ Save Incremental` (`incremental=True`) write reliably and preserve operator properties.
- **Web:** On Chromium (`g_web_has_fsaccess == 1`):
  1. After page reload + autosave restore of a file previously opened from `/mnt/<folder>/scene.blend`, `/mnt/<folder>` is unmounted. `Ctrl+S` hits `wm_save_mainfile_invoke` (`line 4679`, checks `!BLI_is_dir(blendfile_dir)`), **but `File ▸ Save` in the top menu and `"Save"` in `"Save changes?"` call `wm_save_as_mainfile_exec` directly**. Line `4395` guards the fallback with `if (!g_web_has_fsaccess ...)`, skipping Chromium; `wm_file_write` then fails with `"Cannot open file /mnt/<folder>/scene.blend"`.
  2. When no folder is mounted (`!g_web_has_mount`), `File ▸ Save Copy...` (`copy=True`) or `File ▸ Save Incremental` (`incremental=True`) hits `wm_web_save_intercept` (`line 4326`), which discards `op->ptr` and cancels; Phase 2 (`wm_web_poll_pending_file_open:3478`) re-invokes `"WM_OT_save_as_mainfile"` with `nullptr` properties, silently turning **Save Copy** into **Save As** (overwriting `bmain->filepath` and clearing dirty state).
- **UI steps:**
  1. In Chrome, open `/mnt/proj/a.blend` via `File ▸ Open`, move Cube, wait for autosave, reload page, restore autosave → click **`File ▸ Save`** in the top bar menu. Error banner: cannot open `/mnt/proj/a.blend`.
  2. In a fresh Chrome session (no mounted folder), move Cube → click **`File ▸ Save Copy...`** → pick folder → click **Save Copy**. Session filepath mutates to the saved copy instead of staying untitled/unchanged.
- **Smallest fix:** (1) In `wm_save_as_mainfile_exec` (`wm_files.cc:4395`), when `g_web_has_fsaccess && !is_save_as && !RNA_struct_property_is_set(op->ptr, "filepath")` and `STRPREFIX(cur, "/mnt/")` with `!BLI_is_dir(dir)`, trigger `wm_web_save_intercept` (or `wm_web_save_download` if in close-dialog callback). (2) Copy `op->ptr->data` (`IDP_CopyProperty`) in `wm_web_save_intercept` and pass it (plus `op->type->idname`) to `WM_operator_name_call_with_properties` at `wm_files.cc:3478`.
- **Test:** In Chrome Playwright: (1) set `bmain` filepath to unmounted `/mnt/lost/a.blend`, click `File ▸ Save` menu item, assert `__blenderSaveHook` fires without write error; (2) invoke `File ▸ Save Copy...` before mounting, mount folder, finish save, assert `bpy.data.filepath == ""`.

## 4. Edit-Mode Solid Face Box, Lasso, and Circle Select require hitting the hidden face center, fail when only the center is occluded, and ignore cross-object occlusion (`certain from code`)
- **File:** `source/blender/editors/space_view3d/view3d_select.cc:104-108`, `source/blender/editors/space_view3d/view3d_select.cc:460-468`, `source/blender/editors/space_view3d/view3d_select.cc:881-885`, `source/blender/editors/space_view3d/view3d_select.cc:912-919`, `source/blender/editors/space_view3d/view3d_select.cc:4173-4177`, `source/blender/editors/space_view3d/view3d_select.cc:4198-4205`, `source/blender/editors/space_view3d/view3d_select.cc:4940-4942`, `source/blender/editors/space_view3d/view3d_select.cc:4979-4986`
- **Desktop:** With Solid/Material/Rendered shading and X-Ray OFF, `SELECT_USE_ZBUF(v3d)` is `true`: face-center dots are hidden, Box/Lasso/Circle select any face whose visible surface pixels intersect the region, and Multi-Object Edit Mode occludes across all edited meshes together.
- **Web:** `SELECT_USE_ZBUF(v3d)` is forced to `(false)` (`view3d_select.cc:105`), routing Solid Box/Lasso/Circle select through X-Ray center-dot callbacks gated by `web_occ_face_ok` (`line 460`):
  1. Touching up to nearly half of a face without crossing its invisible `BM_face_calc_center_median` point selects nothing.
  2. If small foreground geometry occludes only a face's median center (e.g., a pillar on a floor quad, or an L/ring face), `web_occ_face_ok` rejects the face even when box-selecting the entire viewport.
  3. `do_lasso_select_mesh` (`line 916`), `do_mesh_box_select` (`line 4202`), and `mesh_circle_select` (`line 4983`) pass only `Span<Object *>(&web_ob, 1)` to `WebOccl` (unlike single-click in `editmesh_select.cc:540`), so Multi-Object Edit Mode selects right through a foreground edited object into occluded faces/vertices of a second edited object behind it.
- **UI steps:**
  1. Select Cube → `Tab` (Edit Mode) → `3` (Face Select), Solid shading (X-Ray OFF, no face dots shown) → press `C` (Circle Select) and drag across the upper third of the front face without crossing its center → face stays unselected.
  2. Add a second Cube behind the first in Object Mode, select both, press `Tab`, drag **Select Box** (`B`) around the front Cube → occluded vertices/faces of the rear Cube are selected too.
- **Smallest fix:** Build one `WebOccl` from all edit-mode `bases` outside the per-base loop in `view3d_lasso_select`, `view3d_box_select`, and `view3d_circle_select`, and for Solid Face selection test projected `BMLoop` triangles against the box/circle/lasso with triangle-corner/centroid visibility fallback instead of only the median point.
- **Test:** In Solid Edit Mode (X-Ray OFF): (1) box-select top 30% of default Cube front face → assert face selected; (2) occlude `(0,0)` of a large quad with a small quad in front, box-select full quad → assert large quad selected; (3) two overlapping cubes in Multi-Object Edit Mode, box-select front cube → assert rear hidden geometry unselected.

## 5. Touch gestures on overlapping 3D View Tool Header, Header, and Brush Asset Shelf are treated as 3D viewport, breaking 1-finger slider drag and 2-finger Asset Shelf scroll (`certain from code`)
- **File:** `source/blender/windowmanager/intern/wm_draw.cc:1962-1989` (consumed by `demo/src/touch.js:262-277`, `demo/src/touch.js:473-478`, `demo/src/touch.js:497-501`)
- **Desktop:** Dragging sliders in the 3D View Tool Header (`Radius`, `Strength`), resizing/scrolling the Sculpt/Paint Brush Asset Shelf (`RGN_TYPE_ASSET_SHELF`), and scrolling overflowing headers work identically to all other UI regions.
- **Web:** With Region Overlap ON (default), `ED_region_is_overlap` (`area.cc:1680-1692`) marks `RGN_TYPE_HEADER` (default alpha `0xb3 < 255`), `RGN_TYPE_TOOL_HEADER` (`RGN_ALIGN_TOP`), `RGN_TYPE_ASSET_SHELF`, `RGN_TYPE_ASSET_SHELF_HEADER`, and `RGN_TYPE_FOOTER` (`RGN_ALIGN_BOTTOM`) as overlapping, so `RGN_TYPE_WINDOW.winrct` spans underneath them. `wm_web_publish_viewports` (`wm_draw.cc:1980`) skips everything except `RGN_ALIGN_LEFT` and `RGN_ALIGN_RIGHT`:
  1. `inViewport(x, y)` returns `true` over the Tool Header and Brush Asset Shelf, so a 1-finger drag sends **Middle Mouse (`MMB`, `orbit`)** instead of **Left Mouse (`LMB`, `uidrag`)** — users cannot 1-finger drag Brush `Radius` / `Strength` sliders in the Tool Header or drag the Asset Shelf resize edge/scrollbar.
  2. A 2-finger scroll on the Brush Asset Shelf or Header passes `two.v3d = 1` (`Shift + TRACKPADPAN`), which `View2D` (`view2d.pan`, `shift = KM_NOTHING` at `blender_default.py:1010`) ignores.
- **UI steps:** On iPad or `?touch=1`, switch default Cube to **Sculpt Mode** (top Tool Header with `Radius` / `Strength` and bottom **Brush Asset Shelf** appear) → (1) drag the **`Radius`** or **`Strength`** slider left/right with 1 finger (value does not change); (2) narrow/shorten the window so the Brush Asset Shelf has multiple rows and 2-finger drag vertically on the shelf (brushes do not scroll).
- **Smallest fix:** In `wm_web_publish_viewports` (`wm_draw.cc:1980`), also clip `r` against overlapping `RGN_ALIGN_TOP` and `RGN_ALIGN_BOTTOM` regions (`if (abs(r.ymax - other.winrct.ymax) < 2) r.ymax = other.winrct.ymin;`, `if (abs(r.ymin - other.winrct.ymin) < 2) r.ymin = other.winrct.ymax;`) or push them into `holes`.
- **Test:** With `?touch=1` in Sculpt Mode, synthetic touch-drag 1 finger across the Tool Header `Radius` slider and 2 fingers vertically over `RGN_TYPE_ASSET_SHELF`; assert `unified_paint_settings.size` changes and `region.v2d.cur.ymin` scrolls.

## 6. `Image.pixels` 32-bit guard checks `>= SIZE_MAX` (4 GB) instead of `INT_MAX` / heap limit, crashing the tab on 2–4 GB float allocations (`certain from code`)
- **File:** `source/blender/makesrna/intern/rna_image.cc:624-631` (callers: `source/blender/python/intern/bpy_rna.cc:2825`, `source/blender/python/intern/bpy_rna.cc:6461`)
- **Desktop:** 64-bit `size_t` / `Py_ssize_t`; large `Image.pixels` accesses either allocate in 64-bit virtual address space or fail cleanly without 32-bit signed wrap.
- **Web:** `rna_Image_pixels_get_length` (`rna_image.cc:627`) rejects only `uint64_t(pixel_count) * channels * sizeof(float) >= SIZE_MAX` (`4,294,967,295`). On `wasm32`, `int` / `Py_ssize_t` max out at `INT_MAX` (`2,147,483,647`, 2 GiB − 1) and Emscripten `dlmalloc` cannot allocate ≥ 2 GiB. A 512 MB 8-bit `16384 × 8192` RGBA texture (standard 16K×8K environment map) needs `2,147,483,648` bytes (`< SIZE_MAX`) as floats, bypassing the guard; even slicing 1 pixel (`img.pixels[0:4]`) calls `PyMem_MALLOC(sizeof(float) * array_length)` (`bpy_rna.cc:2825`) with no null check (or aborts `MEM_new_array`), crashing the whole browser tab.
- **UI steps:** Open **Scripting** workspace → Python Console → run `img = bpy.data.images.new("m", 16384, 8192)` → run `img.pixels[0:4]`. Tab aborts/crashes immediately.
- **Smallest fix:** In `rna_Image_pixels_get_length` (`rna_image.cc:627`), cap `uint64_t(pixel_count) * channels * sizeof(float)` at a safe 32-bit heap bound (e.g. `> (1ULL << 30)` = 1 GiB, and strictly `< INT_MAX`).
- **Test:** In Python Console create a `16384 × 8192` 8-bit image, evaluate `len(img.pixels)` and `img.pixels[0:4]`, assert `"too large for Image.pixels on web"` is logged and `()` is returned without crashing.

## 7. Object-Mode CPU picking treats faceless/edge-only meshes (`Add ▸ Mesh ▸ Circle`) as solid world-space bounding boxes (`certain from code`)
- **File:** `source/blender/draw/engines/select/select_instance.hh:215-220`, `source/blender/draw/engines/select/select_instance.hh:515-529`, `source/blender/draw/engines/select/select_instance.hh:692-700`
- **Desktop:** GPU object selection draws only the 32 wire edges of an unfilled Mesh Circle; clicking empty space or smaller objects inside the circle ignores the circle unless clicking near its wire perimeter.
- **Web:** `SelectMap::select_id` (`select_instance.hh:216`) sets `pick_mesh = nullptr` whenever `pick_mesh->faces_num == 0`, even though `mesh_hit` (`lines 515-529`) already implements per-edge segment picking (`seg_touches_rect`). With `pick_mesh == nullptr`, `cpu_pick_fallback` (`lines 580-601, 693-700`) raycasts the object's entire world-space AABB as a solid box: clicking empty space inside a Mesh Circle selects the Circle, and from angled views the Circle's larger AABB has a closer ray `tmin` than an object inside it, stealing clicks.
- **UI steps:** Default scene (Cube at origin) → `Shift+A ▸ Mesh ▸ Circle` (default `Fill Type = Nothing`) → `S 4 Enter` → click empty background inside the Circle (Circle gets selected) or click on the Cube inside the Circle from default perspective view (outer wire Circle steals selection from Cube).
- **Smallest fix:** In `select_instance.hh:216`, change `if (pick_mesh && pick_mesh->faces_num == 0)` to `if (pick_mesh && pick_mesh->faces_num == 0 && pick_mesh->edges_num == 0)`.
- **Test:** Add an unfilled `Mesh ▸ Circle` (`radius=4`) around default Cube, click Cube center and an empty interior point in Object Mode, assert Cube is selected on center click and Circle is not hit on interior empty space.

## 8. Grease Pencil `F12` render overwrites the scene's `Depth` (`Z`) render pass with `1e10` everywhere (`certain from code`)
- **File:** `source/blender/draw/engines/gpencil/gpencil_render.cc:174-232`, `source/blender/draw/engines/gpencil/gpencil_render.cc:436-456`
- **Desktop:** After EEVEE populates Combined + Depth, `gpencil::Engine::render_to_image` composites Grease Pencil depth and `render_result_z` (`gpencil_render.cc:455`) reads back the merged GPU depth attachment via `GPU_framebuffer_read_depth`, converting `[0..1]` depth to camera-space `Z`.
- **Web:** `gpencil_render.cc:436-444` patched `render_result_color` for WebGPU, **but left `render_result_z` (`line 455`) unguarded**. `WebGPUFrameBuffer::read` (`webgpu_framebuffer.cc:480`) cannot read depth synchronously and fills `1.0f` (`std::fill_n(out, px, 1.0f)`), which `render_result_z` (`lines 206, 222`) converts to `1e10f` at every pixel — wiping out EEVEE's valid `Depth` pass (`Z` is enabled by default in `startup.blend`) whenever any Grease Pencil object is in the scene.
- **UI steps:** Default scene (Cube, View Layer → Passes → Data → `Z` enabled by default) → `Shift+A ▸ Grease Pencil ▸ Stroke` → press **`F12`** → in the Render View top-right Pass dropdown switch `Combined` to **`Depth`** (or connect `Render Layers.Depth → Normalize → Composite`). Desktop shows Cube + Stroke depth; web shows uniform `1e10` flat white everywhere.
- **Smallest fix:** Guard `render_result_z(draw_ctx, render_layer, viewname, inst, &rect);` at `gpencil_render.cc:455` with `#ifndef __EMSCRIPTEN__` so EEVEE's `Depth` pass is preserved instead of overwritten with `1e10f` (or output GP linear/device depth to an `R32F` color target read via `read_color_sync`).
- **Test:** Render default Cube + Grease Pencil Stroke (`F12`) with `Z` pass enabled, read `Depth` pass via Compositor `Viewer`/`Normalize`, assert center pixel `< 100.0` instead of `1e10`.

## 9. `Render ▸ Render Audio...` (`sound.mixdown`) is shown in menus (`WITH_AUDASPACE=OFF`), opens File Browser, writes nothing, and reports success (`certain from code`)
- **File:** `cmake/blender-wasm-cache.cmake:58` (`WITH_AUDASPACE=OFF`), `source/blender/editors/sound/sound_ops.cc:504-509`, `scripts/startup/bl_ui/space_topbar.py:597`, `scripts/startup/bl_ui/properties_scene.py:299-300`
- **Desktop:** `WITH_AUDASPACE=ON`; `Render ▸ Render Audio...` mixes scene/VSE audio down to the chosen audio file on disk.
- **Web:** `WITH_AUDASPACE=OFF`, yet `TOPBAR_MT_render` (`space_topbar.py:597`, **Render ▸ Render Audio...**) and `SCENE_PT_audio` (`properties_scene.py:299-300`, **Scene ▸ Audio ▸ Render Audio...**) do not check `bpy.app.build_options.audaspace`. Choosing a path and clicking **Mixdown** hits `sound_mixdown_exec` (`sound_ops.cc:504-509`), where `#else` does `(void)C; (void)op;` and returns `OPERATOR_FINISHED` — creating no file and showing no error (unlike `sound_open_exec` at `sound_ops.cc:124`, which reports `"Compiled without sound support"` and cancels).
- **UI steps:** Top bar → **Render ▸ Render Audio...** → enter `mix.wav` → click **Mixdown**. Dialog closes cleanly with no error banner, and no file is written or downloaded.
- **Smallest fix:** In `sound_mixdown_exec` (`sound_ops.cc:505`), report `BKE_report(op->reports, RPT_ERROR, "Compiled without sound support"); return OPERATOR_CANCELLED;`, and hide/disable `sound.mixdown` when `not bpy.app.build_options.audaspace` in `space_topbar.py:597` and `properties_scene.py:300` (or in `demo/src/main.js` alongside `PHYSICS_PT_fluid`).
- **Test:** Call `bpy.ops.sound.mixdown(filepath="/tmp/out.wav")`, assert `CANCELLED` / `RuntimeError("Compiled without sound support")`.

## 10. Movie Clip Editor `Detect Features` and `Track Markers` (`Ctrl+T`) are shown (`WITH_LIBMV=OFF`) and silently report `OPERATOR_FINISHED` while doing nothing (`certain from code`)
- **File:** `cmake/blender-wasm-cache.cmake:54` (`WITH_LIBMV=OFF`), `intern/libmv/intern/stub.cc:159-178`, `intern/libmv/intern/stub.cc:325-336`, `source/blender/editors/space_clip/tracking_ops_detect.cc:82-98`, `source/blender/editors/space_clip/tracking_ops_track.cc:206-253`, `source/blender/editors/space_clip/tracking_ops_track.cc:353-358`
- **Desktop:** `WITH_LIBMV=ON`; `Detect Features` places feature markers on the clip frame and `Track Markers` (`Ctrl+T`) tracks markers across frames.
- **Web:** `WITH_LIBMV=OFF`, yet `File ▸ New ▸ VFX` and all Movie Clip Editor tracking panels (`space_clip.py:109-118, 463-472`) are shown. Unlike `Solve Camera Motion` (`tracking_solver.cc:317`), which checks `#ifndef WITH_LIBMV` and shows `"Blender is compiled without motion tracking library"`, **`Detect Features`** calls `libmv_detectFeatures*` (`stub.cc:159`, returns `nullptr`), deselects existing markers, adds zero markers, pushes an Undo step, and returns `OPERATOR_FINISHED` with no error; **`Track Markers`** (`Ctrl+T` / `▶`) calls `libmv_autoTrackMarker` (`stub.cc:325`, returns `false`), disables the marker on frame 1, and finishes with no error.
- **UI steps:** **File ▸ New ▸ VFX** → click **Open** in Movie Clip Editor and pick any image → in left **Track** panel click **Detect Features** (Adjust Last Operation HUD appears as if successful, 0 markers created) → `Ctrl+Click` to place a marker → click **Track Markers Forward** (`▶` / `Ctrl+T`) → marker disables itself with no error message.
- **Smallest fix:** Guard `detect_features_exec` (`tracking_ops_detect.cc:68`) and `track_markers_exec` / `track_markers_invoke` (`tracking_ops_track.cc:353, 376`) with `#ifndef WITH_LIBMV BKE_report(op->reports, RPT_ERROR, RPT_("Blender is compiled without motion tracking library")); return OPERATOR_CANCELLED; #endif`.
- **Test:** Load an image into `bpy.data.movieclips`, run `bpy.ops.clip.detect_features()`, assert `CANCELLED` and `"compiled without motion tracking"` report.

## 11. User preferences `Render In` (`Keep User Interface` / `Image Editor`) and `File Preview Type = None` are overwritten on every startup and preferences load (`certain from code`)
- **File:** `source/blender/windowmanager/intern/wm_files.cc:538-555`
- **Desktop:** `Edit ▸ Preferences ▸ Interface ▸ Temporary Editors ▸ Render In` preserves `Keep User Interface`, `Image Editor`, `Maximized Area`, or `New Window`; `Save & Load ▸ File Preview Type` preserves `None`, `Auto`, `Screenshot`, or `Camera View`.
- **Web:** `wm_init_userdef` runs on startup and every userpref read:
  1. Line `544` unconditionally forces `U.render_display_type = USER_RENDER_DISPLAY_SCREEN` (`Maximized Area`), overwriting valid single-window choices `Keep User Interface` (`NONE`) and `Image Editor` (`AREA`) instead of only remapping `New Window` (`WINDOW`).
  2. Lines `553-555` unconditionally rewrite `if (U.file_preview_type == USER_FILE_PREVIEW_NONE) U.file_preview_type = USER_FILE_PREVIEW_AUTO;` with no one-time migration bit (unlike `web_gpu_subdiv_done` right below at line `558`), preventing users from ever saving `File Preview Type = None` to skip offscreen thumbnail rendering on save. Meanwhile `"New Window"` and `"Screenshot"` remain selectable during the session (`Screenshot` then writes no thumbnail because of `#ifndef __EMSCRIPTEN__` at `wm_files.cc:2320`).
- **UI steps:** **Edit ▸ Preferences ▸ Interface ▸ Editors ▸ Temporary Editors ▸ Render In → `Keep User Interface`**, and **Save & Load ▸ Blend Files ▸ File Preview Type → `None`** → **Save Preferences** → reload page → open Preferences. Both settings reverted to `Maximized Area` and `Auto`.
- **Smallest fix:** In `wm_files.cc:544-546`, only remap `*_WINDOW` values (`if (U.render_display_type == USER_RENDER_DISPLAY_WINDOW) U.render_display_type = USER_RENDER_DISPLAY_SCREEN;`, and same for `filebrowser_display_type` / `preferences_display_type`), and guard the `USER_FILE_PREVIEW_NONE → AUTO` migration with a one-time flag bit in `U` like `web_gpu_subdiv_done` (`line 558`).
- **Test:** Set `prefs.view.render_display_type = 'NONE'` and `prefs.filepaths.file_preview_type = 'NONE'`, run `bpy.ops.wm.save_userpref()` and `bpy.ops.wm.read_userpref()`, assert both remain `'NONE'`.

## 12. Shader `Image Texture` `Extension = Clip` emulation (`H61`) only handles `Flat` projection; `Box`, `Sphere`, and `Tube` stretch edge pixels (`certain from code`)
- **File:** `source/blender/nodes/shader/nodes/node_shader_tex_image.cc:80-83`, `source/blender/nodes/shader/nodes/node_shader_tex_image.cc:115-171`
- **Desktop:** `SHD_IMAGE_EXTENSION_CLIP` binds hardware `GPU_SAMPLER_EXTEND_MODE_CLAMP_TO_BORDER` (`lines 81-82`), returning `(0, 0, 0, 0)` outside `[0, 1]` across all four projections (`Flat`, `Box`, `Sphere`, `Tube`).
- **Web:** Because WebGPU lacks `ClampToBorder` (backend falls back to clamp-to-edge), `#ifdef __EMSCRIPTEN__` (`lines 119-124`) appends `node_tex_image_web_clip` — **but only inside `case SHD_PROJ_FLAT:`**. `SHD_PROJ_BOX` (`lines 127-150`), `SHD_PROJ_SPHERE` (`lines 151-160`), and `SHD_PROJ_TUBE` (`lines 161-170`) omit it, so scaled/offset `Mapping` coordinates outside `[0, 1]` smear border texels across the mesh instead of clipping to transparent black.
- **UI steps:** Switch viewport to **Material Preview** → open **Shader Editor** on Cube → connect **Texture Coordinate (`Generated`) → Mapping (Scale = `3, 3, 3`, Location = `-1, -1, -1`) → Image Texture** (non-black image, **Extension = `Clip`**, **Projection = `Tube`** or **`Sphere`** or **`Box`**) → `Principled BSDF.Base Color`. Desktop clips outside `[0, 1]` to black/alpha 0; web smears the border color across the whole Cube.
- **Smallest fix:** In `node_shader_tex_image.cc`, also link `node_tex_image_web_clip(*texco, ...)` after `GPU_stack_link` in `SHD_PROJ_SPHERE` (`line 158`) and `SHD_PROJ_TUBE` (`line 168`) (both remap `*texco` to `[0, 1]²` in `point_map_to_sphere`/`point_map_to_tube`), and zero out out-of-range planar UVs in `tex_box_sample_linear` / `tex_box_sample_cubic` when clipping.
- **Test:** Render EEVEE mesh with `Mapping(Scale=3, Location=-1) → ImageTexture(projection='TUBE', extension='CLIP')` using a solid white image; assert pixels outside `[0, 1]` UV bounds render black `(0, 0, 0)`.

## 13. Material, World, and Light preview icons never generate or update in the UI (`ED_preview_icon_job` skips `ID_MA`, `ID_WO`, `ID_LA`) (`certain from code`)
- **File:** `source/blender/editors/render/render_preview.cc:2343-2351`
- **Desktop:** Material slots, ID selector dropdowns, and Shader Editor headers render and live-update preview icons whenever materials, worlds, or lights are created or edited.
- **Web:** `ED_preview_icon_job` (`render_preview.cc:2348`) returns immediately for `ID_MA`, `ID_WO`, and `ID_LA` unless `BLENDER_WEB_ICON_PREVIEWS` (`?iconprev=1`) is set. All new materials/worlds/lights show blank icons, and any material loaded from a desktop `.blend` with an embedded icon loses its icon permanently (`BKE_previewimg_clear` on edit) the moment the user changes a color or socket.
- **UI steps:** Select Cube → open **Material Properties** → inspect `Material` in the material slot list and change **Base Color** to red. The slot icon stays blank instead of showing a red sphere.
- **Smallest fix:** Fill `PreviewImage` (`ICON_SIZE_ICON`) with a fast CPU diffuse/Base-Color shaded sphere swatch when `BLENDER_WEB_ICON_PREVIEWS` is off (or throttle EEVEE icon jobs to 1 per idle second once `wgsl-cache.json` pipelines are warm) instead of leaving icons empty.
- **Test:** Edit `Principled BSDF` Base Color to `(1, 0, 0, 1)`, redraw Material Properties, assert `bpy.data.materials["Material"].preview.icon_pixels` contains non-zero red pixels without UI stall.

## 14. Async film readback (`wm_step_apply_film_result`) injects pixels into `CTX_data_scene(C)` instead of the rendered scene, dropping non-active / Sequencer scene renders (`certain from code`)
- **File:** `source/blender/windowmanager/intern/wm.cc:716-723`, `source/blender/windowmanager/intern/wm.cc:801-819` (vs `source/blender/render/intern/pipeline.cc:184-197`, `source/blender/render/intern/pipeline.cc:2535-2564`)
- **Desktop:** `RE_RenderFrame` writes directly into the `Render *re` of the target `scene`, even when rendering a secondary scene (`bpy.ops.render.render(scene="Other")`, pinned scene, or Blender 5's separate VSE `sequencer_scene`).
- **Web:** Whenever async `mapAsync` film readback is used (fallback when 2D canvas readback is disabled or unavailable), `pipeline.cc:185` records the exact target `{re, bmain, scene}` in `g_web_pending_write` / `g_web_pending_compo`, **but `wm_step_apply_film_result` (`wm.cc:716-717`) ignores it and fetches `Scene *scene = CTX_data_scene(C); Render *re = RE_GetSceneRender(scene);`**. When the rendered scene differs from `CTX_data_scene(C)`, `rr` is missing or wrong-sized (`injected = false`) and `RE_web_flush_pending_write(..., false)` drops the saved image.
- **UI steps:** Launch with `?env=WGPU_CANVAS_READ_OFF=1`, create a second scene `Scene.001` with a camera + light + cube, switch active window back to `Scene`, and run `bpy.ops.render.render(scene="Scene.001", write_still=True)` (or render a VSE strip referencing `Scene.001`). Output write is dropped (`WGPU_FILM write dropped`).
- **Smallest fix:** Record the armed `Render *` (or `Scene *`) inside `wgpu_film_capture_arm` (`pipeline.cc:2090`) and look up that `Render *` (verified live in `Main`) in `wm_step_apply_film_result` (`wm.cc:716`) instead of `CTX_data_scene(C)`.
- **Test:** With `WGPU_CANVAS_READ_OFF=1` and two scenes (`Scene` active, `Scene.001` target), run `bpy.ops.render.render(scene="Scene.001", write_still=True)`, step 3 frames, assert output PNG exists and has non-zero pixels.

## 15. Compressed `.blend` saves and 30 s autosaves run Zstd compression single-threaded on the main thread (`ZstdWriteWrap::write`) (`needs a test`)
- **File:** `source/blender/blenloader/intern/writefile.cc:434-440`
- **Desktop:** `ZstdWriteWrap::write` dispatches each chunk via `BLI_task_pool_push(pool, compress_task_run, ...)` across TBB worker threads in parallel with ongoing DNA serialization.
- **Web:** `#ifdef __EMSCRIPTEN__` (`writefile.cc:434-437`) runs `compress_task_run(pool, frame_p)` synchronously on the calling thread due to an outdated pre-`PROXY_TO_PTHREAD` comment (`"Worker threads cannot progress while the main thread blocks joining them (browser main thread)"`), even though `main()` now runs on a proxied pthread with `-sPTHREAD_POOL_SIZE=32`, `WITH_TBB=ON` runs `BLI_task_pool` in parallel everywhere else, and line `362` still allocates `pool`. Every compressed save (`wm_files.cc:4265`) and every 30 s OPFS autosave (`main.js:2872`, `compress=True`) stalls the main Blender thread 2–4× longer on large scenes.
- **UI steps:** Subdivide a mesh to ~500k–1M vertices → trigger **File ▸ Save** (`Compress` ON) or wait for the 30 s autosave while orbiting → viewport freezes noticeably longer during single-threaded Zstd compression.
- **Smallest fix:** Remove the `#ifdef __EMSCRIPTEN__` bypass at `writefile.cc:434-440` so `ZstdWriteWrap::write` uses `BLI_task_pool_push` on TBB workers like desktop.
- **Test:** Save and reload a >100 MB multi-chunk compressed `.blend` on both PC (`threads=0`) and iPad simulator (`-t 4`), verifying no pthread pool starvation/deadlock, identical loaded mesh data, and lower `AUTOSAVE` wall time.

---

| File:Line | Purpose (5 words) | Verdict |
|---|---|---|
| `extern/fast_float/fast_float.h:184` | Select 32-bit float parser path | ok |
| `extern/json/include/json.hpp:507` | Define Emscripten compiler version macro | ok |
| `extern/tinygltf/tiny_gltf.h:2919` | Skip wordexp in disabled code | ok |
| `extern/ufbx/ufbx.c:734` | Mark WebAssembly architecture as little-endian | ok |
| `extern/ufbx/ufbx.c:865` | Set ufbx pointer size four | ok |
| `extern/ufbx/ufbx.c:900` | Use 64-bit ufbx fast integers | ok |
| `intern/cycles/blender/display_driver.cpp:188` | Defer texture resize to main | ok |
| `intern/cycles/blender/display_driver.cpp:433` | Lock display buffer during update | ok |
| `intern/cycles/blender/display_driver.cpp:471` | Allocate tile buffer without GPU | ok |
| `intern/cycles/blender/display_driver.cpp:540` | Defer tile upload to draw | ok |
| `intern/cycles/blender/display_driver.cpp:781` | Skip GPU flush on worker | ok |
| `intern/cycles/blender/display_driver.cpp:819` | Upload deferred Cycles display texture | ok |
| `intern/cycles/blender/display_driver.h:143` | Add mutex for display buffer | ok |
| `intern/cycles/blender/session.cpp:1129` | Skip display driver when headless | ok |
| `intern/opensubdiv/internal/evaluator/eval_output_gpu.h:17` | Omit unused OpenGL evaluator headers | ok |
| `intern/opensubdiv/internal/evaluator/gpu_compute_evaluator.cc:7` | Omit unused epoxy GL header | ok |
| `intern/opensubdiv/internal/evaluator/gpu_compute_evaluator.cc:363` | Avoid aliased read-write storage binding | ok |
| `source/blender/blenkernel/intern/blendfile.cc:1228` | Clear recovered untitled autosave filepath | ok |
| `source/blender/blenkernel/intern/studiolight.cc:953` | Free HDRI float pixels post-upload | ok |
| `source/blender/blenkernel/intern/subdiv_modifier.cc:127` | Guard GPU subdivision buffer limits | ok |
| `source/blender/blenlib/intern/storage.cc:145` | Return unknown free disk space | ok |
| `source/blender/blenloader/intern/writefile.cc:434` | Run Zstd compression single-threaded inline | finding 15 |
| `source/blender/draw/engines/eevee/eevee_defines.hh:151` | Use RGBA16F for raytrace radiance | ok |
| `source/blender/draw/engines/eevee/eevee_light.cc:126` | Debug dump EEVEE light parameters | can be removed |
| `source/blender/draw/engines/eevee/eevee_lightprobe_volume.cc:42` | Check if small atlas suffices | ok |
| `source/blender/draw/engines/eevee/eevee_lightprobe_volume.cc:62` | Allocate smaller viewport irradiance atlas | ok |
| `source/blender/draw/engines/eevee/eevee_lightprobe_volume.cc:225` | Upgrade irradiance atlas when needed | ok |
| `source/blender/draw/engines/eevee/eevee_lightprobe_volume.hh:233` | Track small irradiance atlas state | ok |
| `source/blender/draw/engines/eevee/eevee_pipeline.cc:28` | Helper for WebKit depth bias | ok |
| `source/blender/draw/engines/eevee/eevee_pipeline.cc:561` | Bias reverse-Z forward opaque pass | ok |
| `source/blender/draw/engines/eevee/eevee_pipeline.cc:983` | Omit DEPTH_LESS on light eval | ok |
| `source/blender/draw/engines/eevee/eevee_pipeline.cc:1124` | Bias reverse-Z deferred GBuffer pass | ok |
| `source/blender/draw/engines/eevee/eevee_pipeline.cc:1636` | Bias reverse-Z deferred probe pass | ok |
| `source/blender/draw/engines/eevee/eevee_shader.hh:32` | Read WGPU_NO_DUALSRC environment override flag | ok |
| `source/blender/draw/engines/eevee/eevee_shadow.cc:1214` | Run analytic shadow setup loop | ok |
| `source/blender/draw/engines/eevee/eevee_shadow.cc:1355` | Debug log shadow tile counts | can be removed |
| `source/blender/draw/engines/eevee/eevee_shadow.cc:1397` | Split shadow pass reducing races | ok |
| `source/blender/draw/engines/eevee/eevee_shadow.cc:1433` | Bind two-pass shadow render pipeline | ok |
| `source/blender/draw/engines/gpencil/gpencil_antialiasing.cc:30` | Two-pass blend without dual-source blending | ok |
| `source/blender/draw/engines/gpencil/gpencil_render.cc:30` | Declare WebGPU film capture hooks | ok |
| `source/blender/draw/engines/gpencil/gpencil_render.cc:100` | Clear GP targets when capturing | ok |
| `source/blender/draw/engines/gpencil/gpencil_render.cc:436` | Capture GP color; clobbers depth | finding 8 |
| `source/blender/draw/engines/overlay/overlay_armature.cc:1425` | Record octahedral bone pick geometry | ok |
| `source/blender/draw/engines/overlay/overlay_armature.cc:1544` | Record B-Bone pick segment boxes | ok |
| `source/blender/draw/engines/overlay/overlay_armature.cc:1660` | Record custom bone shape triangles | ok |
| `source/blender/draw/engines/overlay/overlay_armature.cc:1765` | Submit recorded bone pick bounds | ok |
| `source/blender/draw/engines/select/select_instance.hh:13` | Include headers for CPU picking | ok |
| `source/blender/draw/engines/select/select_instance.hh:106` | Store per-item CPU pick data | ok |
| `source/blender/draw/engines/select/select_instance.hh:167` | Accept optional object pick bounds | ok |
| `source/blender/draw/engines/select/select_instance.hh:174` | Collect pick meshes; drops edge-only | finding 7 |
| `source/blender/draw/engines/select/select_instance.hh:303` | Clear CPU pick item lists | ok |
| `source/blender/draw/engines/select/select_instance.hh:416` | CPU object/bone ray-rect pick fallback | finding 7 |
| `source/blender/draw/engines/select/select_instance.hh:732` | Invoke CPU object pick fallback | ok |
| `source/blender/draw/engines/workbench/workbench_effect_dof.cc:211` | Two-pass DOF resolve without dual-source | ok |
| `source/blender/draw/intern/DRW_gpu_wrapper.hh:292` | Zero-initialize new UniformArrayBuffer host memory | ok |
| `source/blender/draw/intern/DRW_gpu_wrapper.hh:346` | Zero-initialize new StorageArrayBuffer host memory | ok |
| `source/blender/draw/intern/DRW_gpu_wrapper.hh:364` | Zero-initialize resized StorageArrayBuffer host memory | ok |
| `source/blender/draw/intern/draw_select_buffer.cc:41` | Include BMesh headers for selection | ok |
| `source/blender/draw/intern/draw_select_buffer.cc:74` | CPU select buffer; skips paint | finding 1 |
| `source/blender/draw/intern/draw_select_buffer.cc:301` | Replace GPU readback with fallback | finding 1 |
| `source/blender/draw/intern/mesh_extractors/extract_mesh_corner_gpu.cc:118` | Keep CPU copy of corners | ok |
| `source/blender/editors/include/ED_mesh_web_occl.hh:14` | Edit-mesh BVH raycast occlusion helper | ok |
| `source/blender/editors/include/ED_mesh_web_occl.hh:226` | Close ED_mesh_web_occl Emscripten header guard | ok |
| `source/blender/editors/interface/interface_handlers.cc:3810` | Export active text-input flag getter | ok |
| `source/blender/editors/interface/interface_handlers.cc:3823` | Mark text button editing active | ok |
| `source/blender/editors/interface/interface_handlers.cc:3982` | Clear text button editing flag | ok |
| `source/blender/editors/interface/view2d/view2d_ops.cc:1201` | Apply exact View2D pinch ratio | ok |
| `source/blender/editors/mesh/editmesh_select.cc:50` | Include web mesh occlusion helper | ok |
| `source/blender/editors/mesh/editmesh_select.cc:80` | Disable GPU Z-buffer element pick | ok |
| `source/blender/editors/mesh/editmesh_select.cc:391` | Collect edit objects from bases | ok |
| `source/blender/editors/mesh/editmesh_select.cc:428` | Pass occlusion context for vertices | ok |
| `source/blender/editors/mesh/editmesh_select.cc:451` | Skip occluded vertices during pick | ok |
| `source/blender/editors/mesh/editmesh_select.cc:537` | Build multi-object vertex occlusion context | ok |
| `source/blender/editors/mesh/editmesh_select.cc:548` | Forward vertex occlusion to walker | ok |
| `source/blender/editors/mesh/editmesh_select.cc:643` | Pass occlusion context for edges | ok |
| `source/blender/editors/mesh/editmesh_select.cc:692` | Skip occluded edges during pick | ok |
| `source/blender/editors/mesh/editmesh_select.cc:817` | Build multi-object edge occlusion context | ok |
| `source/blender/editors/mesh/editmesh_select.cc:828` | Forward edge occlusion to walker | ok |
| `source/blender/editors/mesh/editmesh_select.cc:972` | Raycast frontmost face on click | ok |
| `source/blender/editors/render/render_internal.cc:169` | Non-blocking per-frame web animation stepper | finding 2 |
| `source/blender/editors/render/render_internal.cc:334` | Route animation exec to stepper | finding 2 |
| `source/blender/editors/render/render_internal.cc:985` | Early-return animation invoke before flush | finding 2 |
| `source/blender/editors/render/render_preview.cc:2326` | Load asset preview thumbnails synchronously | ok |
| `source/blender/editors/render/render_preview.cc:2343` | Skip material/world/light preview icon jobs | finding 13 |
| `source/blender/editors/render/render_shading.cc:1507` | Helper refusing volume lightprobe bake | ok |
| `source/blender/editors/render/render_shading.cc:1525` | Cancel active irradiance volume bake | ok |
| `source/blender/editors/render/render_shading.cc:1609` | Cancel all irradiance volume bakes | ok |
| `source/blender/editors/screen/area.cc:527` | Optional WGPU_REGIONLOG region draw telemetry | ok |
| `source/blender/editors/sculpt_paint/paint_cursor.cc:369` | Allocate RGBA8 buffer for cursor | ok |
| `source/blender/editors/sculpt_paint/paint_cursor.cc:441` | Expand R8 cursor alpha channel | ok |
| `source/blender/editors/sculpt_paint/paint_cursor.cc:447` | Upload RGBA8 cursor texture data | ok |
| `source/blender/editors/sculpt_paint/paint_cursor.cc:462` | Skip redundant cursor texture swizzle | ok |
| `source/blender/editors/space_clip/clip_ops.cc:631` | Apply exact Clip pinch ratio | ok |
| `source/blender/editors/space_image/image_ops.cc:672` | Apply exact Image pinch ratio | ok |
| `source/blender/editors/space_view3d/view3d_draw.cc:98` | Declare canvas readback toggle hook | ok |
| `source/blender/editors/space_view3d/view3d_draw.cc:2106` | Enable synchronous offscreen canvas readback | ok |
| `source/blender/editors/space_view3d/view3d_draw.cc:2116` | Restore canvas readback toggle state | ok |
| `source/blender/editors/space_view3d/view3d_navigate_view_dolly.cc:309` | Scale touch pinch dolly delta | ok |
| `source/blender/editors/space_view3d/view3d_navigate_view_zoom.cc:364` | Apply exact View3D pinch zoom | ok |
| `source/blender/editors/space_view3d/view3d_navigate_view_zoom.cc:564` | Apply exact camera-locked pinch zoom | ok |
| `source/blender/editors/space_view3d/view3d_select.cc:95` | Include web mesh occlusion helper | ok |
| `source/blender/editors/space_view3d/view3d_select.cc:104` | Force SELECT_USE_ZBUF macro to false | finding 4 |
| `source/blender/editors/space_view3d/view3d_select.cc:439` | Edit-mesh occlusion helpers; center-only face | finding 4 |
| `source/blender/editors/space_view3d/view3d_select.cc:469` | Close edit-mesh occlusion helper block | finding 4 |
| `source/blender/editors/space_view3d/view3d_select.cc:480` | Store occlusion pointer for lasso | finding 4 |
| `source/blender/editors/space_view3d/view3d_select.cc:779` | Filter occluded vertices in lasso | finding 4 |
| `source/blender/editors/space_view3d/view3d_select.cc:819` | Filter occluded edges in lasso | finding 4 |
| `source/blender/editors/space_view3d/view3d_select.cc:855` | Filter occluded wire edges lasso | finding 4 |
| `source/blender/editors/space_view3d/view3d_select.cc:881` | Filter lasso faces by center | finding 4 |
| `source/blender/editors/space_view3d/view3d_select.cc:912` | Build single-object lasso occlusion context | finding 4 |
| `source/blender/editors/space_view3d/view3d_select.cc:3804` | Store occlusion pointer for box | finding 4 |
| `source/blender/editors/space_view3d/view3d_select.cc:4073` | Filter occluded vertices in box | finding 4 |
| `source/blender/editors/space_view3d/view3d_select.cc:4114` | Filter occluded edges in box | finding 4 |
| `source/blender/editors/space_view3d/view3d_select.cc:4150` | Filter occluded wire edges box | finding 4 |
| `source/blender/editors/space_view3d/view3d_select.cc:4173` | Filter box faces by center | finding 4 |
| `source/blender/editors/space_view3d/view3d_select.cc:4198` | Build single-object box occlusion context | finding 4 |
| `source/blender/editors/space_view3d/view3d_select.cc:4854` | Store occlusion pointer for circle | finding 4 |
| `source/blender/editors/space_view3d/view3d_select.cc:4897` | Filter occluded vertices in circle | finding 4 |
| `source/blender/editors/space_view3d/view3d_select.cc:4919` | Filter occluded edges in circle | finding 4 |
| `source/blender/editors/space_view3d/view3d_select.cc:4940` | Filter circle faces by center | finding 4 |
| `source/blender/editors/space_view3d/view3d_select.cc:4979` | Build single-object circle occlusion context | finding 4 |
| `source/blender/gpu/intern/gpu_select_sample_query.cc:33` | Declare cursor hint for pick | ok |
| `source/blender/gpu/intern/gpu_select_sample_query.cc:69` | Pass pick region center coordinates | ok |
| `source/blender/gpu/intern/gpu_storage_buffer.cc:33` | Registry tracking live StorageBuf instances | ok |
| `source/blender/gpu/intern/gpu_storage_buffer.cc:51` | Register live StorageBuf on construction | ok |
| `source/blender/gpu/intern/gpu_storage_buffer.cc:58` | Unregister live StorageBuf on destruction | ok |
| `source/blender/gpu/intern/gpu_storage_buffer.cc:129` | Query whether StorageBuf pointer lives | ok |
| `source/blender/gpu/intern/gpu_texture_mipmap.cc:341` | Force render-pass mipmap generation path | ok |
| `source/blender/imbuf/intern/colormanagement.cc:1392` | Reject truncated ICC profile headers | ok |
| `source/blender/imbuf/intern/oiio/openimageio_support.cc:395` | Debug dump OIIO metadata attributes | can be removed |
| `source/blender/imbuf/intern/openexr/openexr_api.cpp:2714` | Respect thread override in OpenEXR | ok |
| `source/blender/makesrna/intern/rna_image.cc:624` | Guard Image.pixels length; wrong limit | finding 6 |
| `source/blender/nodes/shader/nodes/node_shader_tex_image.cc:119` | Emulate Clip extension; Flat only | finding 12 |
| `source/blender/render/intern/compositor.cc:122` | Force CPU compositor execution device | ok |
| `source/blender/render/intern/engine.cc:59` | Declare pending film capture query | ok |
| `source/blender/render/intern/engine.cc:1173` | Defer Freestyle while film pending | ok |
| `source/blender/render/intern/pipeline.cc:178` | State for deferred film/movie output | ok |
| `source/blender/render/intern/pipeline.cc:1401` | Run Freestyle before deferred composite | ok |
| `source/blender/render/intern/pipeline.cc:2051` | Skip immediate composite when pending | ok |
| `source/blender/render/intern/pipeline.cc:2072` | Queue deferred post-readback compositor run | ok |
| `source/blender/render/intern/pipeline.cc:2087` | Arm WebGPU film capture fallback | ok |
| `source/blender/render/intern/pipeline.cc:2121` | Defer still write until readback | ok |
| `source/blender/render/intern/pipeline.cc:2158` | Keep render textures alive pending | ok |
| `source/blender/render/intern/pipeline.cc:2166` | Clear scene update flag post-render | ok |
| `source/blender/render/intern/pipeline.cc:2477` | Skip blocking anim movie writer | ok |
| `source/blender/render/intern/pipeline.cc:2601` | Movie writer wrappers; unattached reports | finding 2 |
| `source/blender/windowmanager/gizmo/intern/wm_gizmo_intern.hh:117` | Flag tracking visible non-nav gizmos | ok |
| `source/blender/windowmanager/gizmo/intern/wm_gizmo_map.cc:381` | Reset visible gizmo flag pre-draw | ok |
| `source/blender/windowmanager/gizmo/intern/wm_gizmo_map.cc:440` | Record visible interactive 3D gizmos | ok |
| `source/blender/windowmanager/gizmo/intern/wm_gizmo_map.cc:784` | Export visible gizmo query getter | ok |
| `source/blender/windowmanager/gizmo/wm_gizmo_wmapi.hh:96` | Declare visible gizmo query function | ok |
| `source/blender/windowmanager/intern/wm.cc:42` | Include Emscripten browser main-loop headers | ok |
| `source/blender/windowmanager/intern/wm.cc:77` | Include render pipeline film declarations | ok |
| `source/blender/windowmanager/intern/wm.cc:642` | Apply async film; wrong scene | finding 14 |
| `source/blender/windowmanager/intern/wm.cc:891` | Run WM_main via requestAnimationFrame loop | ok |
| `source/blender/windowmanager/intern/wm_draw.cc:1577` | Declare synchronous canvas readback hooks | ok |
| `source/blender/windowmanager/intern/wm_draw.cc:1583` | Enable canvas readback for window | ok |
| `source/blender/windowmanager/intern/wm_draw.cc:1594` | Restore canvas readback after read | ok |
| `source/blender/windowmanager/intern/wm_draw.cc:1698` | Read frontbuffer pixels via OffscreenCanvas | ok |
| `source/blender/windowmanager/intern/wm_draw.cc:1824` | Publish viewport rects; misses top/bottom | finding 5 |
| `source/blender/windowmanager/intern/wm_draw.cc:2059` | Update published touch state per-frame | ok |
| `source/blender/windowmanager/intern/wm_draw.cc:2076` | Increment web main-loop step counter | ok |
| `source/blender/windowmanager/intern/wm_event_system.cc:4307` | Merge alternating touch pan/zoom events | ok |
| `source/blender/windowmanager/intern/wm_files.cc:31` | Include Emscripten headers for files | ok |
| `source/blender/windowmanager/intern/wm_files.cc:538` | Override userprefs; clobbers valid choices | finding 11 |
| `source/blender/windowmanager/intern/wm_files.cc:2086` | Force Solid shading for thumbnails | ok |
| `source/blender/windowmanager/intern/wm_files.cc:2320` | Skip unsafe screenshot save thumbnail | ok |
| `source/blender/windowmanager/intern/wm_files.cc:3370` | Poll deferred file open/save timers | ok |
| `source/blender/windowmanager/intern/wm_files.cc:3413` | Register deferred file open timer | ok |
| `source/blender/windowmanager/intern/wm_files.cc:3429` | Deferred open/save; drops save properties | finding 3 |
| `source/blender/windowmanager/intern/wm_files.cc:3498` | Trigger async JS open picker | ok |
| `source/blender/windowmanager/intern/wm_files.cc:4241` | Declare untitled download save path | ok |
| `source/blender/windowmanager/intern/wm_files.cc:4246` | Serialize blend for browser download | ok |
| `source/blender/windowmanager/intern/wm_files.cc:4357` | Download directly without FS Access | ok |
| `source/blender/windowmanager/intern/wm_files.cc:4371` | Intercept Save As without mount | finding 3 |
| `source/blender/windowmanager/intern/wm_files.cc:4391` | Menu Save fallback; skips Chromium | finding 3 |
| `source/blender/windowmanager/intern/wm_files.cc:4482` | Treat OPFS _autosave as recovery | ok |
| `source/blender/windowmanager/intern/wm_files.cc:4653` | Download Ctrl+S without FS Access | ok |
| `source/blender/windowmanager/intern/wm_files.cc:4674` | Re-mount missing /mnt on Ctrl+S | finding 3 |
| `source/blender/windowmanager/intern/wm_files.cc:4694` | Intercept untitled Ctrl+S without mount | ok |
| `source/blender/windowmanager/intern/wm_jobs.cc:531` | Run wmJob inline on main | ok |
| `source/blender/windowmanager/intern/wm_jobs.cc:768` | Guard inline job cleanup null | ok |
| `source/blender/windowmanager/intern/wm_operators.cc:2769` | Bake alpha swizzle into radial | ok |
| `source/blender/windowmanager/intern/wm_window.cc:2143` | Preserve click coordinates before move | ok |
| `source/blender/windowmanager/intern/wm_window.cc:2283` | Skip idle sleep inside rAF | ok |
| `source/blender/windowmanager/intern/wm_window.cc:2468` | Suppress irrelevant OpenGL fallback dialog | ok |
| `source/creator/creator.cc:11` | Acquire worker WebGPU device handle | ok |
| `source/creator/creator.cc:391` | Mount OPFS and preload assets | ok |
| `source/creator/creator.cc:658` | Keep runtime alive after main | ok |
| `cmake/blender-wasm-cache.cmake:8` | Disable Python module library target | ok |
| `cmake/blender-wasm-cache.cmake:9` | Skip installing bundled Python tree | ok |
| `cmake/blender-wasm-cache.cmake:10` | Ignore desktop precompiled library directory | ok |
| `cmake/blender-wasm-cache.cmake:11` | Relax strict compiler warning flags | ok |
| `cmake/blender-wasm-cache.cmake:19` | Disable CPython NumPy build integration | ok |
| `cmake/blender-wasm-cache.cmake:26` | Keep windowed GHOST mode enabled | ok |
| `cmake/blender-wasm-cache.cmake:29` | Disable desktop OpenGL GPU backend | ok |
| `cmake/blender-wasm-cache.cmake:30` | Disable desktop Vulkan GPU backend | ok |
| `cmake/blender-wasm-cache.cmake:31` | Disable SDL GHOST window backend | ok |
| `cmake/blender-wasm-cache.cmake:35` | Disable X11 GHOST window backend | ok |
| `cmake/blender-wasm-cache.cmake:36` | Disable Wayland GHOST window backend | ok |
| `cmake/blender-wasm-cache.cmake:37` | Disable OpenImageDenoise CPU denoiser dependency | ok |
| `cmake/blender-wasm-cache.cmake:38` | Disable gettext UI translation catalogs | ok |
| `cmake/blender-wasm-cache.cmake:39` | Disable HarfBuzz complex text shaping | ok |
| `cmake/blender-wasm-cache.cmake:40` | Disable FriBidi bidirectional text layout | ok |
| `cmake/blender-wasm-cache.cmake:43` | Disable Cycles in lean preset | ok |
| `cmake/blender-wasm-cache.cmake:46` | Disable Blosc codec in OpenVDB | ok |
| `cmake/blender-wasm-cache.cmake:47` | Disable legacy OpenVDB ABI compatibility | ok |
| `cmake/blender-wasm-cache.cmake:50` | Use fallback colormanagement without OpenColorIO | ok |
| `cmake/blender-wasm-cache.cmake:53` | Disable TBB global malloc replacement | ok |
| `cmake/blender-wasm-cache.cmake:54` | Disable libmv; tracking UI silent | finding 10 |
| `cmake/blender-wasm-cache.cmake:55` | Disable Draco glTF mesh compression | ok |
| `cmake/blender-wasm-cache.cmake:56` | Disable meshoptimizer library build option | ok |
| `cmake/blender-wasm-cache.cmake:58` | Disable Audaspace; mixdown silent no-op | finding 9 |
| `cmake/blender-wasm-cache.cmake:59` | Disable FFmpeg in lean preset | ok |
| `cmake/blender-wasm-cache.cmake:60` | Disable libsndfile audio file codec | ok |
| `cmake/blender-wasm-cache.cmake:61` | Disable SDL audio/joystick library dependency | ok |
| `cmake/blender-wasm-cache.cmake:62` | Disable Linux JACK audio backend | ok |
| `cmake/blender-wasm-cache.cmake:63` | Disable Linux PulseAudio sound backend | ok |
| `cmake/blender-wasm-cache.cmake:64` | Disable OpenAL 3D audio backend | ok |
| `cmake/blender-wasm-cache.cmake:72` | Disable Potrace bitmap-to-GP tracing library | ok |
| `cmake/blender-wasm-cache.cmake:77` | Disable 3Dconnexion NDOF space-mouse input | ok |
| `cmake/blender-wasm-cache.cmake:79` | Obsolete Blender 4 compositor option | can be removed |
| `cmake/blender-wasm-cache.cmake:80` | Disable desktop OpenXR VR integration | ok |
| `cmake/blender-wasm-cache.cmake:81` | Disable Alembic scene cache I/O | ok |
| `cmake/blender-wasm-cache.cmake:82` | Disable Universal Scene Description I/O | ok |
| `cmake/blender-wasm-cache.cmake:83` | Disable USD Hydra render delegate | ok |
| `cmake/blender-wasm-cache.cmake:84` | Disable MaterialX shader interchange library | ok |
| `cmake/blender-wasm-cache.cmake:87` | Prevent false Emscripten NEON detection | ok |
| `cmake/blender-wasm-cache.cmake:88` | Disable CMake test suite targets | ok |
| `cmake/blender-wasm-cache.cmake:89` | Disable C++ GoogleTest unit binaries | ok |
| `cmake/cycles-wasm-cache.cmake:6` | Build standalone Cycles without Blender | ok |
| `cmake/cycles-wasm-cache.cmake:8` | Disable standalone Cycles GUI window | ok |
| `cmake/cycles-wasm-cache.cmake:9` | Disable Python module in standalone | ok |
| `cmake/cycles-wasm-cache.cmake:10` | Disable embedded Python in standalone | ok |
| `cmake/cycles-wasm-cache.cmake:13` | Disable OpenGL in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:14` | Disable Vulkan in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:15` | Disable GPU backend test targets | ok |
| `cmake/cycles-wasm-cache.cmake:16` | Disable SDL in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:17` | Disable X11 in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:18` | Disable Wayland in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:19` | Disable OpenXR in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:21` | Disable translations in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:22` | Disable HarfBuzz in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:23` | Disable FriBidi in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:24` | Avoid host system FreeType headers | ok |
| `cmake/cycles-wasm-cache.cmake:27` | Ignore precompiled desktop libraries directory | ok |
| `cmake/cycles-wasm-cache.cmake:28` | Relax strict build warning options | ok |
| `cmake/cycles-wasm-cache.cmake:31` | Disable NVIDIA CUDA Cycles backend | ok |
| `cmake/cycles-wasm-cache.cmake:32` | Disable NVIDIA OptiX Cycles backend | ok |
| `cmake/cycles-wasm-cache.cmake:33` | Disable AMD HIP Cycles backend | ok |
| `cmake/cycles-wasm-cache.cmake:34` | Disable Intel oneAPI Cycles backend | ok |
| `cmake/cycles-wasm-cache.cmake:35` | Disable Apple Metal Cycles backend | ok |
| `cmake/cycles-wasm-cache.cmake:36` | Skip compiling CUDA kernel binaries | ok |
| `cmake/cycles-wasm-cache.cmake:39` | Use BVH2 without Intel Embree | ok |
| `cmake/cycles-wasm-cache.cmake:40` | Disable OpenShadingLanguage and LLVM dependency | ok |
| `cmake/cycles-wasm-cache.cmake:41` | Disable OpenPGL path guiding library | ok |
| `cmake/cycles-wasm-cache.cmake:42` | Disable OpenVDB in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:43` | Disable NanoVDB in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:44` | Disable OpenSubdiv in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:45` | Disable OpenImageDenoise in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:46` | Disable OpenColorIO in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:47` | Disable Alembic in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:48` | Disable USD in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:49` | Disable Hydra in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:50` | Disable MaterialX in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:55` | Disable TBB malloc proxy replacement | ok |
| `cmake/cycles-wasm-cache.cmake:61` | Prevent false Emscripten NEON probe | ok |
| `cmake/cycles-wasm-cache.cmake:65` | Disable libmv in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:66` | Disable Draco in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:67` | Disable meshoptimizer in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:68` | Disable Mantaflow in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:69` | Disable Remesh in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:70` | Disable Audaspace in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:71` | Disable FFmpeg in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:72` | Disable libsndfile in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:73` | Disable SDL audio in standalone | ok |
| `cmake/cycles-wasm-cache.cmake:74` | Disable JACK in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:75` | Disable PulseAudio in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:76` | Disable OpenAL in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:79` | Disable OpenJPEG in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:80` | Disable GMP in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:81` | Disable Potrace in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:82` | Disable libharu in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:83` | Disable Manifold in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:84` | Disable QuadriFlow in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:85` | Disable NDOF in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:86` | Disable Bullet in Cycles standalone | ok |
| `cmake/cycles-wasm-cache.cmake:87` | Obsolete Blender 4 compositor option | can be removed |
| `cmake/cycles-wasm-cache.cmake:90` | Disable glog Cycles debug logging | ok |
| `cmake/cycles-wasm-cache.cmake:91` | Disable extra Cycles debug asserts | ok |
| `cmake/cycles-wasm-cache.cmake:92` | Disable CMake test targets standalone | ok |
| `cmake/cycles-wasm-cache.cmake:93` | Disable GTest targets in standalone | ok |
| `cmake/cycles-wasm-cache.cmake:94` | Skip Unix manpage generation step | ok |
| `demo/web_stubs.cpp:11` | Weak malloc_stats shim using mallinfo | ok |
| `demo/web_stubs.cpp:23` | Lock-free thread-local GMP small-block cache | ok |
