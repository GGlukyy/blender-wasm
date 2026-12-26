# UPSTREAM — candidate bugs of Blender itself (CLAUDE.md 3b). Desktop 5.3.0 (02f0899d78e3, Windows, `-b --factory-startup`).
Only REPRODUCED get a ready report. Scripts in `scripts/upstream/`.
Linux desktop 5.3.0 (official tarball, same hash) for cross-OS checks: `~/ref/blender-linux/run.sh script.py` (libSM/libICE extracted locally, no sudo).

**Re-check 13. 12. on desktop 5.3.1 (6dba84d904e6, Windows Steam + Linux official), R531:** all unchanged → none fixed by 5.3.1. #1 limit 1 MB → 12 undos (Obj Mode 1) Win+Linux; #2 returns at once; #5 implicit std 0.2847; #7 c12_exact Win 86.16 / Linux 98.42; #8 fan/ngon8/ngon32 seam UV sum 0.0 Win+Linux; #9 QuadriFlow Win 221 / Linux 258. Reports below still valid (say version 5.3.1).

| # | candidate | verdict | notes |
|---|---|---|---|
| 1 | Edit Mode undo step size 0 → `undo_memory_limit` ignored | **REPRODUCED** (6. 12.) | `editmesh_undo_count.py` (12 steps, each moves all 33k verts) limit 0 → 12 undos, **limit 1 MB → still 12 undos**; control `objmode_undo_count.py` (same moves in Object Mode): limit 1 MB → 1 undo. Code: `editmesh_undo.cc` never sets `undo_size`. Report below. |
| 2 | `uv.select_edge_ring` endless loop | NOT REPRODUCED | `uv_edge_ring_hang.py` (cube, UV reset, sticky DISABLED / SHARED_LOCATION, edge mode): returns at once. Code: closed ring revisits the start loop, which is selected → terminates. Web freeze (BACKLOG, fixed with step cap) likely web-only. |
| 3 | Boolean Float solver on overlapping cubes | DROPPED | Manual (Boolean modifier, Solver Options): Float "lacks support for overlapping geometry" = documented limitation, not a bug. |
| 4 | Info editor line missing property name | not run (needs GUI) | |
| 5 | Bump + Noise without Texture Coordinate flat | NOT REPRODUCED | 5. 12. `bump_noise_implicit.py` (EEVEE F12, emission = Bump Normal, red = normal.x std): none 0.0017, implicit **0.2847**, explicit 0.2847 → desktop tilts with implicit coords. If web is flat → web bug (BACKLOG kolo 66 note), not upstream. |
| 6 | python paint `stroke=[...]` ignores radius | not run | LESSONS 4. 12.: seen on desktop too, but python stroke harness is a known weak API → low value |
| 7 | Smart UV Project result depends on OS (equal-area faces) | **REPRODUCED** (7. 12.) | `smart_uv_ties.py`: exact 12-vert cylinder `smart_project(angle_limit=0.6)` UV sum **Windows 86.16, Linux 98.42** (official 5.3.0 builds, same hash), web 97.1; 16-vert 116.31 / 116.36 / 116.29. Jittered cylinders (no equal areas) = identical on all 3. Cause (odhad, strong): `smart_project_exec` sorts faces by area with libc `qsort` (unstable; MSVC/glibc/musl order ties differently) → different projection normals/islands. Fix idea: `std::stable_sort` (or index tie-break in `smart_uv_project_thickface_area_cmp_fn`). Low user impact (all results valid). Explains H65. |
| 8 | Unwrap ▸ Minimum Stretch (SLIM) silently gives all-zero UVs | **REPRODUCED** (7. 12.) | `slim_two_vert_boundary.py`: cylinder + seam on ONE side edge (chart boundary = 2 vertices) → Windows AND Linux 5.3.0: 8-vert, 32-vert and tri-fan caps **UV sum 0.0**; 12-vert ngon 86.07 (FP luck; web 0.0). Web debug (H64): `solve_weighted_arap` LDLT returns NaN (solver info Success) → `SlimFailedException` → chart dropped, UVs left zero, no warning. Same seam with ANGLE_BASED/CONFORMAL works. Explains H64. |
| 9 | QuadriFlow remesh result depends on OS | **REPRODUCED** (8. 12.) | `quadriflow_os.py`: monkey, `quadriflow_remesh(target_faces=300, seed=1, use_mesh_symmetry=False)` → **Windows 221 faces, Linux 258, web 271** (each deterministic). Web = 3rd platform, not a port bug (BACKLOG Q1 closed). Low impact (all results valid quad meshes); report only if Lukáš wants (title: 'QuadriFlow Remesh gives different meshes on Windows and Linux with the same seed'). |
| 10 | `uv.select_circle` called from Python crashes | **REPRODUCED** (23. 12., 5.3.1 Windows with windows + Linux -b) | `uv_select_circle_exec.py`: EXCEPTION_ACCESS_VIOLATION in `uv_circle_select_exec` (reads the gesture, `op->customdata` is null without invoke). Users cannot hit it from the UI. Web crashes the same way. |
| 11 | `grease_pencil.select_ends(amount_start=2)` in Draw Mode damages memory | seen, not minimised (23. 12.) | crash in Linux 5.3.1 -b, on the web the next Python call failed with "object does not support vectorcall"; Windows GUI finished. Found by `opfx_test.py` (kind gp_draw). |
| 12 | `grease_pencil.convert_curve_type(type='NURBS')` leaves uninitialised attributes | **REPRODUCED** (23. 12., `opfx`) | handle positions = random numbers (1e+30, nan), different in every run, desktop Windows + Linux + web. |
| 13 | Sculpt ▸ Color Filter ▸ Smooth depends on the order of the vertices | seen (23. 12., `opfx`) | smooths in place: Windows and web differ on a 5×5 grid. |
| 14 | Text turns into boxes after the UI fonts are reloaded (stale FreeType character cache) | **REPRODUCED** (23. 12., Linux 5.3.0 + 5.3.1 -b) | `blf_stale_cmap.py`: control 0/8, evicted face 7-8/8, face reopened before the unload 0/8. Cause of our H62 (CJK flake since 4. 12.); on the web avoided in `main.js` `_fonts_reload`. |
| 15 | Loading a file from a timer while a popup / modal operator is open crashes | seen (26. 12., 5.3.1 Windows, `evsim_test.py`) | access violation in tbbmalloc.dll after `wm.read_homefile` from `bpy.app.timers` with an open popup or running modal; gone when ESC is sent first. Only scripts can do it. |
| 16 | Clicking the Outliner before its first redraw after a file load crashes | seen (26. 12., 5.3.1 Windows) | null `runtime->tree_display` in `outliner_shows_mode_column` <- `outliner_item_activate_invoke`. Needs a click within a few ms after the load (simulated events). Web: `dnd` test "clicks while a file opens" = no crash. |
| 17 | Shader to RGB in the World crashes EEVEE | **REPRODUCED** (26. 12.) | `world_shader_to_rgb.py`: desktop 5.3.1 Windows (Rendered viewport) + Linux (`-b` F12) access violation; control without the node renders. Web: no crash, unbound textures -> dummies (fork c07b58afd9a). |



## Report #1 (ready to paste, projects.blender.org)
**Title:** Edit Mode undo steps ignore "Undo Memory Limit" (step size is always 0)

**System:** Windows 11, Blender 5.3.0 (02f0899d78e3), also reproduces in background mode.

**Description:** Preferences ▸ System ▸ Undo Memory Limit has no effect on Edit Mode (mesh) undo steps. `editmesh_undo.cc` reads `us->step.data_size`/`undo_size` when the stack is limited but never sets it for mesh undo steps, so they count as 0 bytes and are never trimmed. Object Mode (memfile) steps are trimmed correctly.

**Steps (scripted):** `blender -b --factory-startup --python editmesh_undo_count.py -- 1`
1. Undo Memory Limit = 1 MB, Undo Steps = 256.
2. UV sphere 256×128, Edit Mode, 12× (select all, move +0.1 X, undo push).
3. Undo until nothing changes.

**Expected:** like Object Mode with the same limit (`objmode_undo_count.py -- 1`): only ~1 step undoable.
**Actual:** all 12 Edit Mode steps undoable (limit 0 and 1 give the same result). Edit Mode undo memory is then capped only by Undo Steps, so on big meshes it can exceed the configured limit many times over (measured: 98k faces, ~4–5 MB per step).

Scripts: `scripts/upstream/editmesh_undo_count.py`, `scripts/upstream/objmode_undo_count.py`.
- iPad impact (6. 12.): 98k-face mesh, all-vert moves: ~4–5 MB/step, plateau +78 MB at the 16-step cap (`editmesh_undo_stepsize.py`).

## Report #7 (ready to paste)
**Title:** Smart UV Project gives different results on Windows and Linux (unstable qsort on equal face areas)

**System:** Blender 5.3.0 (02f0899d78e3), Windows 11 and Linux x64 official builds, background mode.

**Description:** On meshes with equal-area faces (any primitive cylinder) Smart UV Project produces a different island layout on Windows vs Linux. `smart_project_exec` (`uvedit_unwrap_ops.cc`) orders faces with libc `qsort` + `smart_uv_project_thickface_area_cmp_fn`; `qsort` is not stable and C libraries order ties differently, so the greedy projection-normal search sees faces in a different order. Meshes without area ties give identical results on both OSes.

**Steps:** `blender -b --factory-startup --python smart_uv_ties.py` → compare `c12_exact` / `c16_exact` lines between Windows and Linux.
**Expected:** same UVs on every OS (deterministic operator).
**Actual:** 12-vert cylinder, angle 0.6: UV checksum 86.16 (Windows) vs 98.42 (Linux); jittered variants identical.
**Suggested fix:** `std::stable_sort` with a face-index tie-break.

Script: `scripts/upstream/smart_uv_ties.py`.

## Report #8 (ready to paste)
**Title:** UV Unwrap "Minimum Stretch" collapses UVs to (0,0) without warning when a chart's boundary has only 2 vertices

**System:** Blender 5.3.0 (02f0899d78e3), Windows 11 and Linux x64 official builds, background mode.

**Description:** Closed mesh opened by a seam on a single edge (e.g. capped cylinder, seam on one side edge) gives a chart whose boundary loop has 2 vertices. Angle Based / Conformal unwrap it fine. Minimum Stretch (SLIM) fails: the ARAP solve (`slim.cpp` `solve_weighted_arap`, SimplicialLDLT) yields non-finite values, `SlimFailedException` marks the chart failed, and the operator finishes with all UVs at 0 and no report. Whether it fails depends on vertex count (8, 32 fail; 12 succeeds), i.e. on round-off.

**Steps:** `blender -b --factory-startup --python slim_two_vert_boundary.py` → lines `ngon8_seam`, `ngon32_seam`, `fan_seam` print UV sum 0.0.
**Expected:** a valid unwrap (or at least fall back to the Angle Based result / report "SLIM failed").
**Actual:** all UVs (0,0), operator reports FINISHED.

Script: `scripts/upstream/slim_two_vert_boundary.py`.

## Report #9 (ready to paste)
**Title:** Compositor GPU: morphological distance dilate/erode loop uses `end.y` instead of `end.x` (Keying "Postprocess Dilate Size" differs from CPU at image edge)

**System:** Blender 5.3.0 (02f0899d78e3), Windows 11 and Linux x64 official builds, background mode.

**Description:** `compositor_morphological_distance.glsl` computes the window bounds `start`/`end` per axis, but the inner x loop reads `for (int x = start.x; x < end.y; x++)`. For pixels where `end.x != end.y` (image borders) the GPU result misses neighbours; the CPU implementation gives a different (correct) result.

**Steps:** `blender -b --factory-startup --python compositor_dilate_gpu_end_y.py` (Keying, Postprocess Dilate Size 1, 16x16 gradient, `compositor_device` CPU vs GPU).
**Expected:** identical output on CPU and GPU.
**Actual:** pixel (4, 15) alpha CPU 1.0, GPU 0.0 (printed list `DILATE differing pixels`).

Script: `scripts/upstream/compositor_dilate_gpu_end_y.py`. Reproduced on Windows and Linux. (Web build matches CPU result: v2_cm2 baseline uses `DESKCPU=1`.)

## Report #14 (ready to paste)
**Title:** Characters disappear (empty boxes) after fonts are reloaded: `blf_font_free` leaves stale entries in the FreeType character map cache

**System:** Blender 5.3.1 and 5.3.0, Linux x64 official builds, background mode.

**Description:** `blf_font_free()` calls `FTC_Manager_RemoveFaceID()` only `if (font->face)`. FreeType's manager keeps at most `BLF_CACHE_MAX_FACES` (8) faces; when more fonts are in use a face is evicted and `blf_face_finalizer` sets `font->face = nullptr`. Freeing such a font then leaves its entries in `ftc_charmap_cache`. They are keyed by the `FontBLF` pointer, so a new font allocated at the same address gets the old answers, usually "no glyph". `style_init()` (changing the UI font in the Preferences) frees and loads all fallback fonts, so text of some scripts can turn into boxes until restart.

**Steps:** `blender -b --factory-startup --python blf_stale_cmap.py`. It asks Inter for Japanese text (not in the font), uses 12 more fonts, unloads Inter, loads Noto Sans CJK and measures the text.
**Expected:** the width is always the same (114.0).
**Actual:** wrong width in 7-8 of 8 rounds; 0 of 8 without the 12 fonts, 0 of 8 when the face is opened again before the unload.
**Suggested fix:** in `blf_font_free()` call `FTC_Manager_RemoveFaceID(ftc_manager, font)` always (it does nothing for an unknown id), not only when `font->face` is set.

Script: `scripts/upstream/blf_stale_cmap.py`.

## Report #17 (ready to paste)
**Title:** EEVEE: crash with a Shader to RGB node in the World

**System:** Blender 5.3.1 official builds, Windows 11 (viewport) and Linux x64 (background render).

**Steps:** `blender -b --factory-startup --python world_shader_to_rgb.py` (default scene, World: Emission -> Shader to RGB -> Background -> World Output, F12). In the UI: the same nodes, viewport shading Rendered.
**Expected:** renders (or the node is ignored in the World).
**Actual:** access violation / segmentation fault when the world is drawn. The world shader is compiled with light evaluation, but the world pipeline does not bind the shadow, light and planar probe resources it then reads (guess from the unbound resource names seen in our WebGPU port: `light_tile_buf`, `shadow_atlas_tx`, `shadow_tilemaps_tx`, `probe_planar_buf`, `planar_radiance_tx`, `planar_depth_tx`).

Script: `scripts/upstream/world_shader_to_rgb.py`.
