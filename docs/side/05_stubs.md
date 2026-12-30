# 05 stubs - UNVERIFIED

Code reading only, nothing built or run. Master `4e288af`, fork `./blender` `25c7a4f1` (`BLENDER_REF`, diffed against `v5.3.1` `6dba84d9`). Paths starting with `blender/` live in `./blender/`; all other paths live in `blender-wasm`.

## Missing or wrong in `docs/INVENTURA.md` (generated on 5.3.0)
- `WITH_KTX=OFF` (new in 5.3.1, `blender/build_files/cmake/config/blender_release.cmake:26`, not built on web + CPython lacks `_ctypes`): missing from `INVENTURA.md`; glTF KTX2 UI stays active (finding #3).
- `WITH_NANOVDB=OFF` (`scripts/cycles_pc_build.sh:7`, `scripts/build_openvdb.sh:13` `-DOPENVDB_BUILD_NANOVDB=OFF`): missing from `INVENTURA.md`; PC Cycles has `WITH_OPENVDB=ON` and `WITH_MOD_FLUID=ON` yet cannot render any VDB/volume grid (finding #5).
- `WITH_OPENVDB_BLOSC=OFF` (`cmake/blender-wasm-cache.cmake:46`, `scripts/build_openvdb.sh:16` `-DUSE_BLOSC=OFF`): missing from `INVENTURA.md`; standard Blosc `.vdb` files import silently as empty grids (finding #6).
- `INVENTURA.md:7` ("modifiers 83, constraints 29, Compositor 90"): existence only — `Mesh Sequence Cache` + `Transform Cache` (`WITH_ALEMBIC=OFF`, `WITH_USD=OFF`, finding #7) and Compositor `Movie Distortion` (`WITH_LIBMV=OFF`, finding #8) are broken in UI without warning. Compositor `Denoise` node (`WITH_OPENIMAGEDENOISE=OFF`, `blender/source/blender/nodes/composite/nodes/node_composite_denoise.cc:124-126`) draws an honest node error `"Disabled. Built without OpenImageDenoise"` (omitted from `INVENTURA.md:28`).
- `WITH_CYCLES_PATH_GUIDING=OFF` (`scripts/cycles_pc_build.sh:7`): missing from `INVENTURA.md`, but UI panel `CYCLES_RENDER_PT_sampling_path_guiding` hides cleanly via `poll()` (`blender/intern/cycles/blender/addon/ui.py:380-383`).
- `cmake/blender-wasm-cache.cmake:50` `WITH_OPENCOLORIO=OFF` is a dead CMake variable name (upstream removed the option; OCIO 2.5.0 is always linked via `scripts/build_ocio.sh`).
- Stale lines in `INVENTURA.md`: `:31` says Python `export_draco_mesh_compression_enable=True` finishes uncompressed without warning — fork now raises `RuntimeError("Draco compression is not available in the web build")` (`blender/scripts/addons_core/io_scene_gltf2/io/exp/draco.py:20-21`); `:34` OIIO is now `3.1.16` with DDS enabled (`docs/BACKLOG.md:3-4`).

## UI table (ranked by how often a beginner modeling small assets meets it)

| # | feature | where in the UI | today | wanted |
|---|---|---|---|---|
| 1 | Mouse / trackpad cursor shapes & brush cursor hide | Editor border split/resize, number sliders, text fields, Edit Mode (`Tab`), Knife (`K`), Eyedropper (`E`), Sculpt / Texture Paint brush (`WM_CURSOR_NONE`), wait cursor | **nothing** — OS arrow never changes and never hides over paint/sculpt brush | Map `GHOST_TStandardCursor` + visibility (`none`) to canvas CSS `style.cursor` (custom bitmap -> `url(...)` or closest CSS cursor) |
| 2 | Open Folder / Open Externally (`wm.path_open`) | Right-click any path field ▸ *Open File/Location Externally*, `Ctrl`+click folder icon, File Browser ▸ *Open Externally*, Asset Browser ▸ *Open File Location*, Preferences ▸ Add-ons / Extensions folder | **nothing** — `OSError` from `xdg-open` swallowed, returns `FINISHED` | Honest message (`"Cannot open system file manager in browser"`) or download / reveal virtual path |
| 3 | glTF 2.0 KTX2 texture compression (`WITH_KTX=OFF`) | `File ▸ Export ▸ glTF 2.0 ▸ Data ▸ Material ▸ Create Compressed Images ▸ KTX2`; `File ▸ Import ▸ glTF 2.0 ▸ Texture ▸ Import KTX Textures` | **wrong result** — export downloads corrupt `.glb` with 0-byte images (`b''`); import packs undecodable KTX2 bytes (pink texture) or 128×128 blank placeholder | Hide KTX2 UI options when `KtxEncoder` / `KtxDecoder` library is absent (same as Draco/Meshopt) and abort export on encoder error |
| 4 | PC Cycles Denoise (`WITH_OPENIMAGEDENOISE=OFF`) | `Properties ▸ Render (Cycles) ▸ Sampling ▸ Render ▸ Denoise` (checked by default) and `Viewport ▸ Denoise` | **nothing** — header checkbox is active and checked by default, no warning; Cycles skips denoising and outputs noisy image | Uncheck/disable header checkbox when `!show_denoise_active(context)` and show `"Built without OpenImageDenoise"` note |
| 5 | PC Cycles volumes (`WITH_NANOVDB=OFF`) | `Properties ▸ Render ▸ Render Engine = Cycles` (`Rendered` or `F12`) with `Mesh to Volume` modifier, `Quick Smoke`, GN `Volume Cube` / `Points to Volume`, or `Add ▸ Volume` | **wrong result** — every volume grid is 100% invisible in Cycles (visible in EEVEE), no error | Enable header-only NanoVDB (`-DOPENVDB_BUILD_NANOVDB=ON`, `-DWITH_NANOVDB=ON`) on PC Cycles build, or warn in Cycles volume UI |
| 6 | Blosc-compressed OpenVDB `.vdb` files (`WITH_OPENVDB_BLOSC=OFF`) | `Add ▸ Volume ▸ Import OpenVDB...`, Geometry Nodes `Import VDB`, or desktop `.blend` with baked Fluid `.vdb` cache | **wrong result** — import succeeds with no warning, `Properties ▸ Volume ▸ Grids` lists grid names, viewport + F12 draw empty volume | Propagate per-grid load error (`VolumeGridData::error_message_`) to operator report / `Volume Properties` / GN node warning (or link `c-blosc`) |
| 7 | `Mesh Sequence Cache` modifier & `Transform Cache` constraint (`WITH_ALEMBIC=OFF`, `WITH_USD=OFF`) | `Properties ▸ Modifiers ▸ Add Modifier ▸ Edit ▸ Mesh Sequence Cache ▸ Open`; `Properties ▸ Constraints ▸ Relationship ▸ Transform Cache ▸ Open` | **nothing** — OS picker uploads `.abc`/`.usd` into `/uploads`, creates `CacheFile` with empty `Object Path`, mesh/transform unchanged, no error | Report `"Built without Alembic/USD support"` in `CACHEFILE_OT_open` (remove `cachefile.open` from `_DIRECT_OK`) and set modifier/constraint warning |
| 8 | Compositor `Movie Distortion` node (`WITH_LIBMV=OFF`) | `Compositor ▸ Add ▸ Distort ▸ Movie Distortion` + pick any clip | **wrong result** — every output pixel samples corner `(0, 0)` (or principal point), wiping the render to a flat solid color | Override `set_node_warning` / pass through input with `"Disabled. Built without motion tracking (libmv)"` (same pattern as Compositor `Denoise` node) |
| 9 | Audio animation cache bake & residual audio UI (`WITH_AUDASPACE=OFF`) | `Properties ▸ Scene ▸ Audio ▸ Update Animation Cache` (`sound.bake_animation`), `Add ▸ Speaker`, `Timeline ▸ Playback ▸ Sync ▸ Sync to Audio`, `Sequencer ▸ Add ▸ Sound` | **nothing** (slow on heavy scenes) — steps whole frame range evaluating full depsgraph into no-op `BKE_sound_*`; `Sync to Audio` silently drops frames instead; `Add ▸ Sound` uploads file to RAM then says `"could not be loaded"` | Guard `SOUND_OT_bake_animation` and `SEQUENCER_OT_sound_strip_add` (and remove `sound.open*` / `sequencer.sound_strip_add` from `_DIRECT_OK`) with `"Compiled without sound support"` |
| 10 | Movie Clip `Refine` & `Plane Track` operators (`WITH_LIBMV=OFF`) | `Movie Clip Editor ▸ Sidebar (N) ▸ Track ▸ Refine ▸ Backwards/Forwards`; `Plane Track ▸ Create Plane Track` / `New Image from Plane Marker` | **nothing** / **wrong result** — `Refine` does nothing; `Create Plane Track` freezes homography at identity `I`; `New/Update Image from Plane Marker` creates all-zero transparent `Image` | Add the same `#ifndef WITH_LIBMV` `RPT_ERROR` `"Built without motion tracking (libmv)"` guard used by G16 on `detect_features` / `track_markers` |

## Findings

### 1. Every cursor shape change and brush cursor hide is an empty stub
Severity: cosmetic (usability hit across every editor; OS arrow covers Sculpt/Paint brush center).
Who meets it: PC + iPad with Magic Keyboard / trackpad / mouse, every session within seconds.
Steps:
- Move pointer over an editor border or corner action zone: arrow never becomes `↔`, `↕`, or `+` crosshair, so split/resize hit zones look inert.
- Hover a number slider or text box; press `Tab` (Edit Mode), `K` (Knife), or `E` (Eyedropper): arrow never changes.
- Switch to `Sculpt Mode` or `Texture Paint` and paint on the cube without pointer lock: Blender requests `WM_CURSOR_NONE`, yet the OS arrow stays parked on top of the brush dab center.

Code:
- `blender/intern/ghost/intern/GHOST_WindowWeb.hh:60-63` `hasCursorShape()` returns `GHOST_kSuccess` for every shape, telling WM (`blender/source/blender/windowmanager/intern/wm_cursors.cc:394-456`) native cursors work.
- `blender/intern/ghost/intern/GHOST_WindowWeb.hh:79-94` `setWindowCursorShape()`, `setWindowCustomCursorShape()`, and `setWindowCursorVisibility()` are empty bodies returning `GHOST_kSuccess` (unlike `GHOST_WindowWin32` / `Cocoa` / `Wayland`, which map `GHOST_TStandardCursor` and hide the OS cursor when `visible == false`). Nothing in `demo/src/` sets `canvas.style.cursor`.
- Why nothing else catches it: Playwright `page.screenshot()` does not render the OS/CSS pointer, and no test inspects `getComputedStyle(canvas).cursor`.

Test: move mouse over the 3D Viewport / Outliner border, into a text button, into Edit Mode, and start a Sculpt stroke; assert `document.getElementById('canvas').style.cursor` changes to `ew-resize` / `text` / `crosshair` / `none`.
Smallest fix: send standard cursor enum + visibility (`none`) from `GHOST_WindowWeb` (via `MAIN_THREAD_ASYNC_EM_ASM`, skipping duplicate state) to set `canvas.style.cursor` in CSS; map `setWindowCustomCursorShape` either to closest CSS cursor or a cached `data:image/png` cursor URL.

### 2. "Open Folder / Open Externally" (`wm.path_open`) swallows `OSError` and returns `FINISHED`
Severity: cosmetic (silent dead button across file fields, Asset Browser, and Preferences).
Who meets it: PC + iPad, common when checking where a saved file, texture, or add-on folder lives.
Steps:
- Save a file or render, or open `Edit ▸ Preferences ▸ Add-ons` / `Properties ▸ Output`.
- Right-click the output directory path (`/tmp/`) and click `Open Location Externally` (or `Ctrl`+click its folder icon, or right-click a file in File Browser ▸ `Open Externally`).
- Menu closes with no message, no download, and no action.

Code:
- `blender/scripts/startup/bl_operators/wm.py:1174-1216` (`WM_OT_path_open.execute`): `os.path.exists(filepath)` (`:1199`) succeeds on virtual paths (`/tmp`, `/opfs/home`, `/uploads`, `/assets`).
- `sys.platform` is `"emscripten"`, taking the `else:` branch (`:1207-1215`): `subprocess.check_call(["xdg-open", filepath])` raises `OSError: [Errno 138] emscripten does not support processes`, `except Exception:` prints traceback to stderr only (`:1210-1213`), and `:1215` returns `{'FINISHED'}` without `self.report(...)`.
- Reachable from `blender/source/blender/editors/interface/interface_context_menu.cc:542,1054`, `editors/space_buttons/buttons_ops.cc:357`, `editors/space_file/file_ops.cc:1916`, `scripts/startup/bl_operators/assets.py:192`, `scripts/startup/bl_ui/space_userpref.py:2599,2603`, `addons_core/bl_pkg/bl_extension_ui.py:311,635,639,1516`.
- Why nothing else catches it: `wm.url_open` was patched in `demo/src/main.js:2945-2949`, `wm.path_open` was not; returning `{'FINISHED'}` looks like success to callers.

Test: `bpy.ops.wm.path_open(filepath='/tmp')` must return `{'CANCELLED'}` and emit an error/warning report (or trigger download when `os.path.isfile(filepath)`).
Smallest fix: in `demo/src/main.js` startup Python (or `wm.py:1203`), handle `sys.platform == "emscripten"`: if `os.path.isfile(filepath)`, offer browser download (`WEB_EXPORT`) or report `"Cannot open external apps in browser; use Save As / Export"`; if directory, report `"Virtual folder '%s' cannot be opened in system file manager"` and return `{'CANCELLED'}`.

### 3. glTF 2.0 `KTX2` texture options stay active and export downloads a broken `.glb` with 0-byte images
Severity: data loss (exported `.glb` downloads as if valid, but its compressed texture buffers are 0 bytes).
Who meets it: PC + iPad, game-asset beginners exporting `.glb` for engines/web (`File ▸ Export ▸ glTF 2.0`).
Steps:
- Give the default cube a Principled BSDF with an Image Texture.
- `File ▸ Export ▸ glTF 2.0 (.glb/.gltf)` ▸ `Data ▸ Material`: check `Create Compressed Images`, set `Compressed Images Type` = `KTX2`, click `Export glTF 2.0`.
- Browser downloads `untitled.glb`; opening that `.glb` on desktop Blender or Three.js fails to load the KTX2 textures because their bufferViews have byteLength `0`.
- Import side: `File ▸ Import ▸ glTF 2.0` shows `Texture ▸ Import KTX Textures`; importing a `.glb`/`.gltf` with `KHR_texture_basisu` either packs raw undecodable `.ktx2` bytes into `Image` (renders pink) or silently falls back to a blank 128×128 placeholder.

Code:
- Blender 5.3.1 added `WITH_KTX` (`blender/build_files/cmake/config/blender_release.cmake:26`); web does not build `libktx` / `bf_intern_ktx_bridge`, and CPython has no `_ctypes` (`blender/scripts/addons_core/io_scene_gltf2/io/exp/ktx.py:6-8`, `io/imp/gltf2_io_ktx.py:6-9`).
- `blender/scripts/addons_core/io_scene_gltf2/__init__.py:1563-1566` hides Draco and Meshopt panels via `is_draco_available()` / `is_meshopt_available()`, **but** `:391, 1643-1650` unconditionally exposes `KTX2` in `export_compressed_images_type` and `:2069, 2250` exposes `import_ktx_texture`.
- On export, `blender/scripts/addons_core/io_scene_gltf2/blender/exp/material/encode_image.py:486-507` calls `KtxEncoder.encode_file(...)` -> `KtxEncoder.find_library()` (`io/exp/ktx.py:22-26`) raises `RuntimeError("KTX encoder library not found...")`, `:505-507` catches `Exception`, logs an error, and **returns `b''`**. Export still returns `{'FINISHED'}`, so `demo/src/main.js` triggers download of the corrupt `.glb`.
- On import, external `.ktx2` (`blender/scripts/addons_core/io_scene_gltf2/blender/imp/image.py:72-80`) catches `KtxDecoder` `ImportError` (`io/imp/gltf2_io_ktx.py:28`) and creates an empty `_placeholder_image` with console-only log; embedded `.glb` (`image.py:35, 88-100`) packs raw `.ktx2` bytes that Blender's `ImBuf` cannot decode.
- Why nothing else catches it: 3D format round-trip tests (`INVENTURA.md:39`) use default glTF settings (`WEBP` / `AUTO`), and `KTX` was added in 5.3.1 after `INVENTURA.md`.

Test: call `bpy.ops.export_scene.gltf(filepath='/tmp/t.glb', export_image_add_compressed_images=True, export_compressed_images_type='KTX2')` on a textured cube — must be rejected/unavailable in UI rather than writing a `.glb` with 0-byte image data.
Smallest fix: add `is_ktx_available()` (`ctypes is not None and dll_path('bf_intern_ktx_bridge', 'KTX') is not None`) in `io_scene_gltf2`, omit `'KTX2'` from `export_compressed_images_type` and hide `import_ktx_texture` when false, and raise in `KtxEncoder` when `ctypes is None` without writing empty `b''` buffers.

### 4. PC Cycles `Denoise` checkbox is checked by default, active in the UI, and silently skipped
Severity: wrong picture (user leaves `Denoise` checked expecting denoised Cycles output, gets noisy render with no warning).
Who meets it: PC (`WITH_CYCLES=ON`, `WITH_OPENIMAGEDENOISE=OFF`), every user who switches `Render Engine` to `Cycles` and presses `F12`.
Steps:
- Open PC build, `Properties ▸ Render ▸ Render Engine = Cycles`.
- Look at `Sampling ▸ Render ▸ Denoise`: the panel is closed by default and its header checkbox is **checked and bright (active)**.
- Press `F12` (or check `Sampling ▸ Viewport ▸ Denoise` and enter `Rendered` shading): render finishes noisy; expanding `Denoise` shows `Passes`, `Prefilter`, and `Quality` active, only `Denoiser` greyed out, and zero explanation.

Code:
- `startup.blend` defaults `scene.cycles.use_denoising = True`.
- `blender/intern/cycles/blender/addon/ui.py:337-347` (`CYCLES_RENDER_PT_sampling_render_denoise`, `DEFAULT_CLOSED`) and `:253-263` (`CYCLES_RENDER_PT_sampling_viewport_denoise`) draw `self.layout.prop(..., "use_denoising", text="")` directly in `draw_header` without checking `show_denoise_active(context)`.
- Inside `draw()` (`:272-277`, `:356-367`), `col.active` only checks `cscene.use_denoising`; `show_denoise_active(context)` dims only the single `sub` row (`Denoiser` enum at `:276, 360`), with no `"Built without OpenImageDenoise"` label (contrast Compositor's `Denoise` node at `blender/source/blender/nodes/composite/nodes/node_composite_denoise.cc:124-126`).
- At render time, `Denoiser::create()` (`blender/intern/cycles/integrator/denoiser.cpp:195-197`) hits `if (!openimagedenoise_supported()) return nullptr;` and silently skips denoising.
- Why nothing else catches it: `docs/BACKLOG.md:826` (`C1b-2`, marked `[x]` done) checked `scripts/cycles_denoise_ui_test.py`, which only asserted `show_denoise_active(bpy.context) == False` in Python without checking `draw_header`, default `use_denoising`, or a UI label.

Test: in a fresh PC session with `engine = 'CYCLES'`, verify `Denoise` header layout `active == False` (or `use_denoising == False` on startup) and that the panel draws an explicit `"Built without OpenImageDenoise"` label.
Smallest fix: in `ui.py:258-263, 342-347` set `self.layout.active = show_preview_denoise_active(context)` / `show_denoise_active(context)`, and when false draw `layout.label(text="Disabled, built without OpenImageDenoise", icon='ERROR')` at the top of `draw()` (or patch both classes in `demo/src/main.js`).

### 5. PC Cycles renders all VDB, Smoke, `Mesh to Volume`, and GN Volume Grids completely invisible
Severity: wrong picture (entire volume object / smoke domain missing in Cycles viewport and `F12`).
Who meets it: PC (`WITH_CYCLES=ON`), anyone switching a scene with `Mesh to Volume`, `Quick Smoke`, GN `Volume Cube` / `Points to Volume`, or `.vdb` from EEVEE to Cycles.
Steps:
- Add a Monkey, add `Modifiers ▸ Generate ▸ Mesh to Volume` (or run `Object ▸ Quick Effects ▸ Quick Smoke` and play 10 frames).
- Switch viewport to `Rendered` in `EEVEE`: volume cloud is visible.
- Switch `Properties ▸ Render ▸ Render Engine` to `Cycles` (viewport `Rendered` or `F12`): the volume vanishes completely, with no error in the status bar or `Render` window. (Note: homogeneous `Principled Volume` on a `Mesh` uses the mesh's own triangles and still renders; every voxel grid volume vanishes.)

Code:
- `scripts/cycles_pc_build.sh:7` passes `-DWITH_NANOVDB=OFF` (and `scripts/build_openvdb.sh:13` passes `-DOPENVDB_BUILD_NANOVDB=OFF`), even though `WITH_OPENVDB=ON` and `WITH_MOD_FLUID=ON`.
- `VDBImageLoader::load_metadata()` (`blender/intern/cycles/scene/image_vdb.cpp:39, 117-120`) and `load_pixels()` (`:125`) return `false` when `WITH_NANOVDB` is off.
- `GeometryManager::create_volume_mesh()` (`blender/intern/cycles/scene/volume.cpp:643-650, 714-716`) calls `volume->clear(true)` and skips `#if defined(WITH_OPENVDB) && defined(WITH_NANOVDB)`, leaving the Cycles `Volume` with 0 vertices and 0 triangles and reporting no error.
- Why nothing else catches it: `render_features_win.sh` `volume_object_mesh_to_volume` (`docs/BACKLOG.md:1808`) renders in EEVEE, and `cycles_win.sh` tests mesh shaders, not voxel volumes.

Test: add `Mesh to Volume` to the default cube, render 64×64 `F12` in `CYCLES`, assert center pixels differ from the world background (matches desktop Cycles).
Smallest fix: NanoVDB is header-only inside OpenVDB 13.0.0 (`openvdb/nanovdb`) — enable `-DOPENVDB_BUILD_NANOVDB=ON` in `scripts/build_openvdb.sh:13` and `-DWITH_NANOVDB=ON` in `scripts/cycles_pc_build.sh:7`.

### 6. Blosc-compressed `.vdb` files import without warning and render as empty volumes
Severity: wrong picture (imported `.vdb` or desktop Fluid `.vdb` cache appears loaded in UI lists, renders 100% empty in EEVEE and Workbench).
Who meets it: PC + iPad, anyone importing external `.vdb` assets (`bunny_cloud.vdb`, EmberGen/Houdini/Blender exports) or opening a desktop `.blend` with an external Fluid `.vdb` cache.
Steps:
- Take any standard `.vdb` saved with default Blosc compression (e.g. baked on desktop Blender where `FluidDomainSettings::openvdb_compression` defaults to `VDB_COMPRESSION_BLOSC = 0`, `blender/source/blender/makesdna/DNA_fluid_types.h:458, 772`, or saved by OpenVDB whose `Archive::DEFAULT_COMPRESSION_FLAGS` is `COMPRESS_BLOSC | COMPRESS_ACTIVE_MASK`).
- `Add ▸ Volume ▸ Import OpenVDB...` (or Geometry Nodes `Add ▸ Input ▸ Import ▸ Import VDB`) and pick the `.vdb`.
- Operator finishes with no warning; `Properties ▸ Volume ▸ Grids` lists `density` (`Float`), `Properties ▸ Volume ▸ OpenVDB File` shows no error, and the 3D Viewport + `F12` show an empty bounding box.

Code:
- `scripts/build_openvdb.sh:16` builds OpenVDB 13.0.0 with `-DUSE_BLOSC=OFF` (`cmake/blender-wasm-cache.cmake:46` `WITH_OPENVDB_BLOSC=OFF`).
- `OBJECT_OT_volume_import` (`blender/source/blender/editors/object/object_volume.cc:93-102`) and GN `Import VDB` (`blender/source/blender/nodes/geometry/nodes/node_geo_import_vdb.cc:37-43`) call `get_all_grids_from_file()` (`blender/source/blender/blenkernel/intern/volume_grid_file_cache.cc:289-304`) -> `create_file_cache()` (`:86-111`), which runs `file.open(false)` + `file.readAllGridMetadata()`. In OpenVDB 13.0.0, grid metadata/transforms with grid offsets are uncompressed, so `create_file_cache` succeeds with `error_message = ""`.
- When EEVEE draws the volume, `VolumeGridData::grid()` (`blender/source/blender/blenkernel/intern/volume_grid.cc:89-106`) calls `ensure_grid_loaded()` (`:331-367`) -> `file.readGrid()` (`volume_grid_file_cache.cc:199`), where OpenVDB `bloscFromStream` throws `openvdb::IoError("Blosc decoding is not supported")`.
- `ensure_grid_loaded()` catches `IoError` into per-grid `VolumeGridData::error_message_` (`volume_grid.cc:347-349`) and substitutes an empty dummy grid (`:354-367`). `Properties ▸ Volume` (`blender/scripts/startup/bl_ui/properties_data_volume.py:72-78`) only reads file-level `volume.grids.error_message` (`volume.cc:866-870` `grids->error_msg`, still `""`), never per-grid `error_message_`. (Mantaflow cache read in `blender/extern/mantaflow/preprocessed/fileio/iovdb.cpp:620-629` similarly catches `IoError` into console-only `debMsg` and returns an empty domain.)
- Why nothing else catches it: `p4_errpath_test.py:26-30` only tests missing/corrupt VDB headers (`v.grids.load()`), and in-session Fluid/Volume tests write `COMPRESS_ZIP` (`fluid.cc:4794-4796`, `iovdb.cpp:550-556`).

Test: write a minimal Blosc-compressed `.vdb` fixture from desktop Blender, run `bpy.ops.object.volume_import(filepath=...)` on web: must either decode non-empty voxels or report `"Blosc decoding is not supported"`.
Smallest fix: either build `c-blosc` (~100 KB static C lib, `-DUSE_BLOSC=ON`, `-DWITH_OPENVDB_BLOSC=ON`) so standard `.vdb` files work out of the box, or in `BKE_volume_grids_error_msg()` (`volume.cc:866`) fall back to the first non-empty `grid->error_message()` and force-load the first grid in `volume_import_exec` (`object_volume.cc:93`).

### 7. `Mesh Sequence Cache` modifier and `Transform Cache` constraint upload `.abc`/`.usd` via `Open` and silently do nothing
Severity: wrong picture (uploaded cache file produces no animation/deformation and no error).
Who meets it: PC + iPad, users adding a modifier/constraint from the standard menus or opening a `.blend` that uses `CacheFile`.
Steps:
- Select the default cube, `Properties ▸ Modifiers ▸ Add Modifier ▸ Edit ▸ Mesh Sequence Cache` (or `Constraints ▸ Add Object Constraint ▸ Relationship ▸ Transform Cache`).
- Click `Open`, pick an `.abc` or `.usd` file in the native file picker.
- File uploads into `/uploads/`, a `CacheFile` datablock appears as assigned, `Object Path` stays empty, scrubbing the timeline does nothing, and the modifier/constraint shows no red warning.

Code:
- `cmake/blender-wasm-cache.cmake:53-54` sets `WITH_ALEMBIC=OFF` and `WITH_USD=OFF`, yet `demo/src/main.js:2806` explicitly includes `'cachefile.open'` in `_DIRECT_OK` (direct native file picker bypass).
- `CACHEFILE_OT_open` (`blender/source/blender/editors/io/io_cache.cc:81-117`) has no `#if defined(WITH_ALEMBIC) || defined(WITH_USD)` check: it allocates `CacheFile` and returns `OPERATOR_FINISHED`.
- `BKE_cachefile_eval()` (`blender/source/blender/blenkernel/intern/cachefile.cc:161-209`) leaves `cache_file->type = CACHE_FILE_TYPE_INVALID` and `object_paths` empty when both options are off.
- `modify_geometry_set()` / `modify_mesh()` (`blender/source/blender/modifiers/intern/MOD_meshsequencecache.cc:150-218, 223-293`) hit `#else return;` / `return mesh;` without calling `BKE_modifier_set_error()`, even though `panel_draw` (`:351`) already draws `modifier_error_message_draw`. `transformcache_evaluate()` (`blender/source/blender/blenkernel/intern/constraint.cc:5449-5490`) also compiles to a no-op.
- Why nothing else catches it: `INVENTURA.md:7, 20-21` checked operator existence (`wm.alembic_*` / `wm.usd_*` absent) and modifier existence (all 83 present); `modifier_sweep` evaluates modifiers without a `CacheFile` expecting no crash.

Test: assign a `CacheFile` to `MeshSeqCacheModifier`, evaluate depsgraph, assert `modifier.execution_time` / `is_active` reports an error message (or `bpy.ops.cachefile.open` cancels with `RPT_ERROR`).
Smallest fix: remove `'cachefile.open'` from `_DIRECT_OK` in `demo/src/main.js:2806`, return `RPT_ERROR` `"Built without Alembic/USD support"` in `cachefile_open_exec` (`io_cache.cc:81`), and call `BKE_modifier_set_error(ctx->object, md, "Built without Alembic/USD support")` in the `#else` branch of `MOD_meshsequencecache.cc:215-218` when `mcmd->cache_file != nullptr`.

### 8. Compositor `Distort ▸ Movie Distortion` node wipes the entire image to pixel `(0, 0)`
Severity: wrong picture (entire composited render/viewport becomes a single flat solid color).
Who meets it: PC + iPad, anyone trying `Add ▸ Distort ▸ Movie Distortion` in the Compositor (e.g. lens distortion post-effect on a render) or opening a `.blend` with that node.
Steps:
- Open `Compositing`, enable `Use Nodes` (or viewport compositor), `Add ▸ Distort ▸ Movie Distortion` between `Render Layers` and `Composite` / `Viewer`.
- Click `Open` on the node and pick any image (`clip.open` accepts PNG/JPG).
- Even with default distortion coefficients `k1 = k2 = k3 = 0` (which on desktop leaves the image unchanged), the entire output turns into one flat solid color taken from corner `(0, 0)` (Undistort) or the center pixel (Distort), with no node warning.

Code:
- `MovieDistortionOperation::execute()` (`blender/source/blender/nodes/composite/nodes/node_composite_movie_distortion.cc:64-86`) builds a `DistortionGrid` whenever a `MovieClip` is set (`:73-78`).
- `DistortionGrid::DistortionGrid()` (`blender/source/blender/compositor/cached_resources/intern/distortion_grid.cc:183-220`) loops over every output texel and calls `BKE_tracking_distortion_distort_v2` (Undistort, `:202`) or `undistort_v2` (Distort, `:206`).
- Through `blender/source/blender/blenkernel/intern/tracking.cc:2384-2412`, those call `libmv_cameraIntrinsicsApply()` and `libmv_cameraIntrinsicsInvert()` in `blender/intern/libmv/intern/stub.cc:282-300` (`WITH_LIBMV=OFF`), which hardcode `*x1 = 0.0; *y1 = 0.0;` instead of returning the input `(x, y)`!
- Every texel in `distortion_grid_cpu` stores constant UV `(0, 0)` (or `(principal_px) / size`), smearing one pixel across the whole frame. (Contrast `libmv_cameraIntrinsicsUndistortFloat` right above at `stub.cc:241-252`, which copies the image unchanged!)
- Why nothing else catches it: `v2_compo` (`INVENTURA.md:32, 40`) tests 11 compositor setups, none with `CompositorNodeMovieDistortion`.

Test: compositor tree `Image (checker) -> Movie Distortion (Undistort, default clip) -> Viewer`: output variance must match input checker (pass-through) or node must emit a warning, not flat color.
Smallest fix: in `blender/intern/libmv/intern/stub.cc:282-300`, return identity (`*x1 = x; *y1 = y;` in normalized/pixel coordinates matching `cameraIntrinsicsExtractOptions`), and in `node_composite_movie_distortion.cc` add `#ifndef WITH_LIBMV` `context().set_node_warning(..., "Disabled, built without motion tracking (libmv)")` + `output_image.share_data(input_image)`.

### 9. `Scene Properties ▸ Audio ▸ Update Animation Cache` steps the whole timeline into empty sound stubs
Severity: slow / cosmetic (freezes UI while evaluating full depsgraph for every frame of the scene, producing nothing; sibling audio UI also misleads).
Who meets it: PC + iPad, occasional when exploring `Properties ▸ Scene ▸ Audio`, `Timeline ▸ Playback`, or `Video Editing`.
Steps:
- Open `Properties ▸ Scene ▸ Audio` and click `Update Animation Cache`: Blender steps `cfra` across `frame_start - 1 .. frame_end + 1`, evaluating all modifiers/rigs/GN on every frame, then finishes silently having cached nothing.
- In `Video Editing`, click `Add ▸ Sound` (`sequencer.sound_strip_add`) and pick a `.wav`/`.mp3`: `demo/src/main.js:2806` uploads the entire audio file into `/uploads/` RAM, then Blender reports `"File '/uploads/...' could not be loaded"` instead of `"Compiled without sound support"`.
- (`Add ▸ Speaker`, `Preferences ▸ System ▸ Sound`, and `Timeline ▸ Playback ▸ Sync ▸ Sync to Audio` — which silently falls back to `Frame Dropping` at `blender/source/blender/editors/screen/screen_ops.cc:6604-6622` because `BKE_sound_sync_scene` returns `NAN_FLT` at `sound.cc:1972-1975` — are also active no-ops.)

Code:
- `SOUND_OT_bake_animation` (`blender/source/blender/editors/sound/sound_ops.cc:296-332`) has no `#ifdef WITH_AUDASPACE` guard (unlike `SOUND_OT_open` `:122-127` and G16's `SOUND_OT_mixdown` `:505-507`); its loop (`:307-312`) runs `BKE_scene_graph_update_for_newframe(depsgraph)` on every frame while every `BKE_sound_*` function in `blender/source/blender/blenkernel/intern/sound.cc:1931-2041` is an empty stub.
- `demo/src/main.js:2806` puts `'sound.open'`, `'sound.open_mono'`, and `'sequencer.sound_strip_add'` in `_DIRECT_OK`, prompting file upload before `sound.open` / `sequencer_add.cc:1615` rejects it.
- Why nothing else catches it: `INVENTURA.md:18` marked audio absent as a feature; G16 (`docs/WEB_PATCHES_AUDIT.md` #10) only patched `sound.mixdown`.

Test: `bpy.ops.sound.bake_animation()` must return `{'CANCELLED'}` with `"Compiled without sound support"` without stepping frames.
Smallest fix: add `#ifndef WITH_AUDASPACE BKE_report(op->reports, RPT_ERROR, "Compiled without sound support"); return OPERATOR_CANCELLED; #endif` to `sound_bake_animation_exec` (`sound_ops.cc:296`) and `sequencer_add_sound_strip_invoke`/`exec`, and remove `'sound.open'`, `'sound.open_mono'`, `'sequencer.sound_strip_add'` from `_DIRECT_OK` in `demo/src/main.js:2806`.

### 10. Movie Clip `Refine Markers` and `Plane Track` operators missed by G16 fail silently or create blank images
Severity: wrong picture / cosmetic (silent no-op tracking/homography and blank 0-alpha `Image` datablock creation).
Who meets it: PC + iPad, anyone opening `Movie Clip Editor` and clicking the tracking buttons next to the ones G16 guarded.
Steps:
- Open `Movie Clip Editor`, open any image/sequence, `Ctrl`+click to place 4 markers.
- Sidebar (`N`) ▸ `Track ▸ Refine ▸ Backwards` or `Forwards`: nothing moves, no message.
- Select the 4 markers, `Track ▸ Plane Track ▸ Create Plane Track`: plane quad is created, but scrubbing frames never warps it with the markers (homography is stuck at identity).
- With the plane track active, click `Track ▸ Plane Track ▸ New Image from Plane Marker`: creates a new `Image` datablock (`Plane Track`) whose pixels are 100% transparent zeros, with no error.

Code:
- G16 (`docs/BACKLOG.md:109`, `WEB_PATCHES_AUDIT` #10) added `#ifndef WITH_LIBMV` `RPT_ERROR` `"Built without motion tracking (libmv)"` only to `CLIP_OT_detect_features` (`tracking_ops_detect.cc:73-76`) and `CLIP_OT_track_markers` (`tracking_ops_track.cc:291-294`).
- `CLIP_OT_refine_markers` (`blender/source/blender/editors/space_clip/tracking_ops_track.cc:448-467`) calls `BKE_tracking_refine_marker` -> `libmv_trackRegion` (`blender/intern/libmv/intern/stub.cc:24-47`, returns `false`) and returns `OPERATOR_FINISHED`.
- `CLIP_OT_create_plane_track` and `CLIP_OT_slide_plane_marker` (`blender/source/blender/editors/space_clip/tracking_ops_plane.cc:62, 217`) call `BKE_tracking_track_plane_from_existing_motion` -> `libmv_homography2DFromCorrespondencesEuc` (`stub.cc:302-310`, writes `H = diag(1, 1, 1)`).
- `CLIP_OT_new_image_from_plane_marker` and `CLIP_OT_update_image_from_plane_marker` (`blender/source/blender/editors/space_clip/tracking_ops.cc:2137-2157, 2195-2216`) allocate `plane_ibuf`, call `libmv_samplePlanarPatchFloat` / `Byte` (`blender/source/blender/blenkernel/intern/tracking.cc:2785-2812` -> `stub.cc:49-78`, empty `/* TODO */` body leaving zeroed buffer untouched), and create/overwrite the `Image` datablock with `OPERATOR_FINISHED`.
- Why nothing else catches it: G16 tested only `detect_features`, `track_markers`, and `solve_camera`.

Test: with 4 selected tracks and a plane track on a non-black image clip, `bpy.ops.clip.refine_markers()`, `bpy.ops.clip.create_plane_track()`, and `bpy.ops.clip.new_image_from_plane_marker()` must each return `{'CANCELLED'}` with `"Built without motion tracking (libmv)"`.
Smallest fix: add the same 4-line `#ifndef WITH_LIBMV` `BKE_report(..., RPT_ERROR, "Built without motion tracking (libmv)"); return OPERATOR_CANCELLED;` guard to `refine_marker_exec`, `create_plane_track_tracks_exec`, `new_image_from_plane_marker_exec`, and `update_image_from_plane_marker_exec`.

## Checked (honest message, harmless stub, or already in `INVENTURA.md` / open `BACKLOG.md`)
- Window creation / multi-window (`GHOST_SystemWeb.cc:215` single window): `wm.window_new`, `wm.window_new_main` (`blender/source/blender/windowmanager/intern/wm_window.cc:1548, 1560`), and `screen.area_dupli` (`editors/screen/screen_ops.cc:1758`) report honest `RPT_ERROR` (`"Failed to create window"` / `"Failed to open window!"`); `Preferences`, `File Browser`, and `Render In = New Window` are forced to temp fullscreen area (`wm_files.cc:538-556`).
- External browser / image editor: `wm.url_open` / `Help ▸ Manual` patched via `_WebBrowser` in `demo/src/main.js:2945-2949`; `image.external_edit` (`scripts/startup/bl_operators/image.py:78-85`) reports honest error `"Image editor could not be launched..."`.
- Image clipboard (`GHOST_SystemWeb.hh:131-141` `getClipboardImage` / `putClipboardImage` return `nullptr` / `GHOST_kFailure`): hidden from `Image` menu on Emscripten (`scripts/startup/bl_ui/space_image.py:225-236`) and has no default keymap; only reachable via `F3` search `"Copy Image"` / `"Paste Image"` (`editors/space_image/image_ops.cc:3091-3175`, paste reports `"Clipboard is empty"`, copy returns `OPERATOR_CANCELLED` silently — too minor for top 10). Text clipboard works (`GHOST_SystemWeb.cc:239-277` + `demo/src/clipboard.js`).
- Operators already guarded with honest errors: `CLIP_OT_solve_camera` (`tracking_solver.cc:317-321`), `CLIP_OT_detect_features` (`tracking_ops_detect.cc:73-76`), `CLIP_OT_track_markers` (`tracking_ops_track.cc:291-294`), `SOUND_OT_mixdown` (`sound_ops.cc:505-507`), `SOUND_OT_open` (`:122-127`), `GRAPH_OT_sound_to_samples` (`editors/space_graph/graph_edit.cc:1218-1223`), Compositor `Denoise` node (`node_composite_denoise.cc:124-126`).
- Operators cleanly unregistered when `WITH_*=OFF` (no dead menu entries): `wm.alembic_*`, `wm.usd_*`, `wm.otio_*`, `grease_pencil.trace_image` (`WITH_POTRACE`), `render.generate_texture_cache` / `clear_texture_cache` on iPad `lean` (`editors/render/render_ops.cc:79-82`), `wm.xr_*` (`WITH_XR_OPENXR`).
- iPad `lean` (`WITH_CYCLES=OFF`, `WITH_MOD_FLUID=OFF`, `WITH_CODEC_FFMPEG=OFF`): opening a `.blend` saved with `engine == 'CYCLES'` falls back cleanly to `BLENDER_EEVEE` (`render/intern/engine.cc:110-120`, `makesrna/intern/rna_scene.cc:1927-1940`); `OBJECT_OT_bake` reports standard EEVEE `"Bake disabled"` message; Fluid Physics tab + `Quick Smoke` / `Quick Liquid` show honest iPad message (`demo/src/main.js:3494-3507`); `SEQUENCER_OT_movie_strip_add` (`sequencer_add.cc:1322-1340`) reports `"File '...' has no streams to load"`.
- WebGPU backend empty `override {}` methods (`blender/source/blender/gpu/webgpu/`): `WebGPUIndexBuf::strip_restart_indices()` (`webgpu_index_buffer.hh:91`) is handled during GPU point expansion (`webgpu_batch.cc:482, 1038`); memory barriers / fence / flush / `warm_cache` no-ops are architectural or covered by `01_review_gpu.md`.
- `cmake/stubs/extra_stubs.cc`, `demo/web_stubs.cpp`, `cmake/wasm_compat.h`, `demo/src/web_lzma.py`: POSIX/OpenMP stubs are unreachable or single-thread safe; `_lzma` decompress works (`.blend` / `.xz`), compress raises `LZMAError` (no core Blender UI writes `.xz`).
- Already in open `docs/BACKLOG.md` (not repeated): `GHOST_SystemWeb::handleWheel` ignoring `deltaX` (G8 `:261`, W1 `:889`), Grease Pencil F12 render / `render_result_z` (`:609, 1775, 1786`, `WEB_PATCHES_AUDIT` #8), `Ctrl+F11` View Animation (V2d `:1895`), AVIF write (V2g `:657, 1849`), GIF movie frames on PC (`:13`), WebM/VP9/AV1/Theora codecs (V2b `:1892`), `Get Extensions` / online assets (X1 `:812-818`, N1b `:834`), material/world/light slot preview icons disabled on purpose (G16 #13 `:112`), SLIM Minimum Stretch UV unwrap (H64 `:541`), `Image.pixels` > 1 GB (F8 `:650`).

## Not checked
- No builds, tests, desktop Blender, or browser runs were executed (read-only static review).
- Third-party extensions / add-ons outside `blender/scripts/addons_core/` (community extensions users install via `.zip`).
- `wasm32` pointer/integer truncation, WGSL vs GLSL shader semantics, and shell JS async/storage races (covered by side quests 03, 04, 07).
- Uncompiled desktop-only GHOST backends (`Win32`, `X11`, `Wayland`, `Cocoa`) except for cursor behavior comparison, and `blender/extern/` third-party C++ sources other than `extern/mantaflow/preprocessed/fileio/iovdb.cpp` and `intern/libmv/intern/stub.cc`.
