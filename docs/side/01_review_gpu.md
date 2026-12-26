# 01 review_gpu
VERIFIED: 5 confirmed, 0 wrong, 0 unsure
DONE 26. 12.: all findings fixed, see docs/BACKLOG.md "Side quests 01 + 02".

Code reading only (both readers), nothing was run. CONFIRMED IN CODE = the second reader followed the path in today's files and found no caller, guard or BACKLOG item that handles it; not that somebody saw it happen. Fork `7570f7a88f5` (= `BLENDER_REF`), master `e3942a1`. `git log --since=2026-12-19 -- source/blender/gpu` = 22 commits (not re-checked: git on the fork was not allowed in the second session, same for every "new since / older than"). Paths without a folder are in `../blender/source/blender/gpu/webgpu/`.
5 findings. New since 19. 12.: #5, half of #3, the hole in #4. #1 and #2 are older, but sit in code that G18 / P9 changed or declared fixed.
Sorted by how many users meet them; the numbers are the first reader's and stay (cross references). #2 can hit everybody who edits meshes, but rarely and for one redraw (estimate). #1 hits fewer people, but every time: fix #1 first.

### 2. A flush between "bind group built" and "draw recorded" restarts the push constant arena
Verdict: CONFIRMED IN CODE - slice taken in `build_bind_group()` (`webgpu_batch.cc:1388`, `webgpu_context.cc:2768`), index upload after it (`webgpu_batch.cc:1393` -> `webgpu_index_buffer.cc:71`) flushes, `webgpu_context.cc:1023` resets the arena, nothing between there and `SetBindGroup` looks at the epoch again. (b) holds: the arena buffer is Uniform | CopyDst (`webgpu_context.cc:1744`), not poolable (`:168`), so it is really destroyed (`:263`).
- Window is small: every dispatch flushes (`webgpu_backend.hh:354`, `:710`), and a flush without an open encoder does nothing (`webgpu_context.hh:367`). So the chunk has to fill up between the last dispatch and this draw, with another draw recorded in between. A few slices out of 1024 fits "some hundreds", still an estimate.
- (b) is the more likely form: constants rarely change (`push_const_store` compares, `webgpu_shader.cc:1702`), so most slices are cached in the old chunk.
- Nothing repairs it before the next redraw: the wrong picture stays until something else redraws the view.

Severity: wrong picture for one frame (one draw with the constants of another draw, or a whole command buffer lost = flicker / black part).
Who meets it: PC + iPad, anything that makes new index buffers while drawing (edits that change topology, entering Edit Mode, loading a scene). Estimate, not measured: around one redraw in some hundreds that upload index buffers. Looks like random flicker nobody can repeat.
Steps: Edit Mode on a mesh with overlays, keep extruding / undoing for a minute, watch for a one frame flash.
Code:
- `webgpu_batch.cc:1388` `build_bind_group()` takes the push constant slice (buffer + offset). `:1393` THEN uploads a new index buffer: `webgpu_index_buffer.cc:71` `flush_if_pass_open("ibo")` -> `flush_encoder()`.
- `webgpu_context.cc:1023`: if an arena chunk was retired since the last flush -> `uniform_arena_reset()` (`webgpu_context.hh:560`): offset back to 0, retired chunks freed, and `wgpu_flush_buffer_frees()` destroys them at once (no encoder is open).
- The draw is recorded after that with the OLD slice:
  - (a) slice in the current chunk: the next draws allocate from offset 0 and overwrite it; the queue write runs before the submit, so this draw reads their data.
  - (b) shader with unchanged constants, slice cached in the retired chunk (`webgpu_shader.cc:2026` reuses it while the epoch is the same): destroyed buffer in a submit = the whole command buffer is dropped.
- The viewport context never presents, so its arena only restarts this way: one chunk = 256 KB = 1024 slices.
- Same hole when `snapshot_for_sampling()` / `snapshot_buffer()` flush inside `build_bind_group()`. Compute is mostly safe (each dispatch is submitted at once), except (b) when draws still wait in the same encoder.

Why nothing catches it: needs a chunk change in the few draws before the flush; tests compare settled pictures. Vertex buffers got a guard for exactly this gap (`webgpu_batch.cc:1613-1625`), push constants did not. P9 (`WebGPUWriteBatch`) relies on "flush before the offsets restart", which is not enough here.
Test: make the chunk size an env value (e.g. 2 KB) and run `viewcmp edfeat` + `h67_points`; or log when `uniform_arena_epoch()` before `SetBindGroup` differs from the epoch at `push_const_slice()`.
Smallest fix: move the index buffer fetch (`webgpu_batch.cc:1390-1397`) above `build_bind_group()`, and do not restart the arena while a bind group is being built (flag, the next flush does it).

### 1. Tools that need the depth of the whole viewport get uninitialised memory
Verdict: CONFIRMED IN CODE - `dtxl_depth` is SFLOAT_32_DEPTH_UINT_8 (`gpu/intern/gpu_viewport.cc:177`) = Depth32FloatStencil8 (`webgpu_texture.cc:98`), 4 "channels" (`:303`), the canvas regex refuses it (`webgpu_context.cc:3565`), `:3736-3740` returns false without touching `r_data`, `WebGPUTexture::read()` ignores the result (`webgpu_texture.cc:1204`). No tool checks the content. Not in BACKLOG / G18 #7 (that one is about colour, mips, cube faces).
- Step 2 needs a Sun / Spot / Area light or a camera: a Point light (the one in the default scene) passes through (`editors/object/object_transform.cc:2023`).
- Limit of the proposed fix: the snapshot is refused while stale (`webgpu_context.cc:1534`) and refreshed only after 120 ms without a redraw (`:1498`) + an async map; regions narrower than 256 px have none (`:1514`). Every finished stroke redraws the view, so a second GP stroke started quickly would miss and land on the view plane.
- Better candidate, not tried: copy the depth aspect into a buffer (as `depth_snapshot_capture()` does, `:1638-1646`) and read that synchronously with `wgpu_canvas_read_buffer_js` (`:3589`). Exact, no delay, and it is the depth pass the tool asked for (without GP strokes, only selected).

Severity: wrong result (strokes / lights land in the wrong place, particle brushes do nothing).
Who meets it: PC + iPad, every time these tools are used. Rare for box modeling, normal for Grease Pencil; Shift+T is a common light shortcut.
Steps:
- Grease Pencil > Draw > Stroke Placement = Surface, draw on the cube, orbit: the stroke is not on the cube.
- Sun / Spot / Area light or camera selected, Shift+T, point at the cube: does not aim, or aims at random.
- Same source: GP fill / pen / primitives on Surface or Stroke, Annotate with Placement = Surface, Curve Draw tool with Projection = Surface, Particle Edit brushes without X-Ray (`key_test_depth` thinks every key is hidden).

Code:
- `editors/space_view3d/view3d_draw.cc:2428` `GPU_texture_read(depth_tx, GPU_DATA_FLOAT, 0)` -> `gpu/intern/gpu_texture.cc:543` allocates with `MEM_new_uninitialized`.
- `webgpu_texture.cc:1185` `read()` -> `webgpu_format_channels()` (`:278`) has no depth formats, returns 4 -> `read_color_sync`: the canvas path refuses depth formats (regex in `webgpu_context.cc:3565`), the zero fill at `:3731` is only for < 4 channels, `:3736-3740` returns false WITHOUT writing `r_data`.
- Content = whatever malloc had, often 0.0 (guess). Then GP strokes go to the near clip plane (`ED_view3d_depth_read_cached` accepts everything != 1.0) and Shift+T / Curve Draw ignore the surface (they want 0 < depth < 1).

Why nothing catches it: the 3D cursor and auto depth use another function (`GPU_framebuffer_read_depth` with `&depth_read_fb` -> depth snapshot), they work. G18 #7 fixed `read()` for colour only. No test in `scripts/` uses surface placement, `transform_axis_target`, annotate or a particle brush (`h67_points` only draws Particle Edit).
Test: real pointer stroke (not python `stroke=[]`) with `gpencil_stroke_placement_view3d='SURFACE'` over the default cube; every point must lie on the cube, compare with desktop. Add a second stroke right after the first (< 100 ms). Second: Shift+T on a Sun light, compare its rotation.
Smallest fix: at the top of `WebGPUTexture::read()`: depth format -> `wgpu_depth_snapshot_read(this, {0, 0, w, h}, dst)`, on a miss fill with 1.0f ("nothing there", tools fall back to the view plane). The snapshot also holds things desktop leaves out (GP strokes), same compromise as the 3D cursor. See the limit above.

### 3. Gaussian splats can never be drawn on the web
Verdict: CONFIRMED IN CODE - every splat draw (Solid `draw/engines/workbench/shaders/workbench_prepass.bsl.hh:305`, EEVEE `eevee_geom_gsplat.bsl.hh:61`, overlays, edit dots) loads `shape_data_tx` (`draw/intern/shaders/draw_gsplat_lib.bsl.hh:497`, `:577`, `:589`). Bound element = 16 B (`webgpu_vertex_buffer.cc:234`), kind `u` expects 4 (`webgpu_shader.cc:1383`) -> null -> `return nullptr` -> draw skipped (`webgpu_batch.cc:1603`). No `GPU_WEBGPU` branch in the splat files avoids it. Splats are the only shaders with a `usamplerBuffer`, so the fix touches nobody else.
- BACKLOG N1 (a) is open, but says "not a bug of the port". That conclusion is wrong, the item should point here.
- `ellipses_comp_tx` has the same problem (uint2 = 8 B, `draw/intern/draw_cache_impl_gsplat.cc:362`); its fetch is dead code today (`if constexpr (false)`). The proposed fix covers it.
- `scripts/gsplat_win.sh` cannot show the message today: its `grep` and `ops_test.mjs:22` (needs `OPS_ALL=1`, not passed on) both drop `WGPU_TEXBUF` / `WGPU_BG` lines. Change that first, else the test passes without the fix.

Severity: wrong picture (object invisible).
Who meets it: PC + iPad, everybody who imports a splat .ply / .spz (new in 5.3). Rare for small assets.
Steps: File > Import > PLY with splats, Solid or Material Preview: empty.
Code:
- `draw/intern/shaders/draw_gsplat_lib.bsl.hh:490,497`: every splat draw reads `usamplerBuffer shape_data_tx` as uint4. The buffer is uint4 = 16 B (`draw/intern/draw_cache_impl_gsplat.cc:287`).
- `promote_texel_buffers()`: kind `u` is always ONE uint per texel (`webgpu_shader.cc:2564`, fetch returns `uvec4(x, 0, 0, 1)` `:2592`), `texel_bytes = 4` (`:1383`).
- `build_bind_group()` (`webgpu_context.cc:2792`): 16 != 4 -> no buffer -> bind group incomplete -> draw skipped.
- New with 883924d5208: `radiance_comp_tx` is 4 half floats = 8 B (`draw_cache_impl_gsplat.cc:365`); `bind_as_texture()` (`webgpu_vertex_buffer.cc:234`) only looks at the byte size and passes it as float2 -> wrong colours once the first problem is fixed.

Why nothing catches it: BACKLOG N1 (a) saw an empty view on the web AND on desktop and blamed the synthetic data. The data may be bad too, but the web cannot draw any splat.
Test: `scripts/gsplat_win.sh` (with the message let through) must not print `WGPU_TEXBUF element size mismatch 'shape_data_tx'` / `WGPU_BG unresolved`. Works with any data, no picture needed.
Smallest fix: `usamplerBuffer` gets the scheme of kind `v` (words per element in the bound size, returns uvec4); `radiance_comp_tx` by name = 2 words through `unpackHalf2x16`. Only the splat shaders change their seed keys. `eevee_geom_gsplat` also has no NDC scale (GPU_CAPS_AUDIT F2), needed before `multi_viewport_support`.

### 4. A pipeline that fails with an INTERNAL error still gives a black view for ever
Verdict: CONFIRMED IN CODE - `main.js` has no other error scope than the two for `"validation"` (`demo/src/main.js:3751`, `:3793`), `drop_bad_pipelines()` only looks at `__bad`, a failed background request goes to the synchronous path (`webgpu_context.cc:454`) and that result is cached (`webgpu_batch.cc:1374`). Not confirmed: that a browser reports a driver failure this way (WebGPU spec from memory, page could not be opened; nothing about it in our logs or docs).
- The second hole does not need an internal error: a pipeline rejected by VALIDATION leaves its invalid bind group in the cache as well, key = shader + resources (`webgpu_context.cc:3070`). It ends when a shader is deleted (`webgpu_shader.cc:1655` clears all groups), a resource changes or the LRU drops it. Needs two pipelines of one shader, one good and one bad.

Severity: wrong picture (viewport black until the material is gone or the page reloads).
Who meets it: mostly PC (driver / D3D compiler rejects a valid but huge shader). Rare, no known shader does it today. G18 #10 promises "an invalid pipeline is never used twice", this kind is.
Steps: material whose pipeline the driver refuses -> Material Preview.
Code:
- `demo/src/main.js:3751` and `:3793` only open an error scope for `"validation"`. WebGPU reports driver failures as `"internal"` and returns an invalid pipeline all the same -> `er` is null -> no `__bad` -> `drop_bad_pipelines()` never sees it -> every frame records it and loses the command buffer.
- Background way: status `InternalError` is not handled (`webgpu_context.cc:512`, `:539` only take `ValidationError`); `async_request_begin()` (`:454`) then sends the next draw to the synchronous path = freeze + the case above.
- Second hole: `drop_bad_pipelines()` (`:567`) keeps the bind groups built from the rejected pipeline's layout (`:3174`). They are invalid too, and the cache key (`:3070`) is shader + resources, not the pipeline: another, valid pipeline of the same shader with the same resources hits them -> black again.

Why nothing catches it: tests only make validation errors; `?pipethrow` returns pipelines that are already marked.
Test: hook `pipethrow=internal` for one label: make a broken pipeline inside its own error scope (swallowed) and return it unmarked. The view must be back after 2 s.
Smallest fix: also `pushErrorScope("internal")` in both functions; treat `InternalError` like `ValidationError` in the two callbacks; `clear_bind_group_cache()` in `drop_bad_pipelines()` when something was dropped.

### 5. `GPUTexture.read()` writes past its buffer for packed and RGB formats (new in G18 #7)
Verdict: CONFIRMED IN CODE - R11F: allocated 4 B per pixel (`gpu/intern/gpu_texture_private.hh:584` via `gpu_texture.cc:558`), not a canvas data format (`webgpu_context.cc:3664`), 4 "channels" so no early return (`:3731`), `memset` of 16 B per pixel (`:3802`). RGB16F: component length 3 -> 12 B, RGBA16Float passes the canvas path and writes 4 floats (`:3670-3676`).
- "Blender itself reads no such texture" holds: image / render pass textures have 1 or 4 channels (`imbuf/intern/util_gpu.cc:89-110`), compositor results are RGBA (`compositor/intern/result.cc:94`, `:144`), the light probe bake reads float4 / float.
- One more format, only on devices without texture-formats-tier1: `RG16` falls back to RGBA8Unorm (`webgpu_texture.cc:57`) -> 8 B allocated, 16 written. Same fix.

Severity: crash (heap corruption, may show up much later).
Who meets it: PC + iPad, only Python scripts / add-ons. Blender itself reads no such texture. Rare.
Steps: `gpu.types.GPUTexture((256, 256), format='R11F_G11F_B10F').read()`.
Code:
- `python/gpu/gpu_py_texture.cc:749` asks for `GPU_DATA_10_11_11_REV` = 4 bytes per PIXEL (`gpu/intern/gpu_texture_private.hh:584`). `webgpu_data_format_bytes()` (`webgpu_context.hh:148`) says 4 bytes per CHANNEL, channels = 4 -> `memset` of 16 B per pixel into 4 B per pixel (`webgpu_context.cc:3802`): 256 x 256 = 786 KB of zeros over the heap. Before G18 the fallback cleared 1 B x 4 channels, which happened to fit.
- `RGB16F`: 12 B per pixel allocated, 16 written, because the channel count comes from the padded RGBA format. Older than 19. 12.

Why nothing catches it: no test reads these two formats.
Test: `ops_test` script with `read()` for every format of `gpu_py_texture.cc:92-136`, twice, with allocations in between; check no crash and the length of the result.
Smallest fix: in `WebGPUTexture::read()` take the channel count from `to_component_len(format_)` and return zeros of `read_size_get()` for the packed data formats.

## Seen, not a finding (verdicts of the second reader, not counted in line 2)
- Audit #12 (16 bit index squeeze) is not in the G18 list in BACKLOG. Read it: hidden primitives have the SAME index in all corners, they stay degenerate after the squeeze. No spikes, can be closed. CONFIRMED - `gpu/intern/gpu_index_buffer.cc:229` writes one value 3x, `:403` maps equal values to equal values (it cuts to 16 bit, it does not clamp to 0xFFFF).
- Two read+write images bound to textures of another format share one 256 B buffer (`webgpu_context.cc:1963`, source = nullptr) -> the dispatch would be skipped. No shader binds dummies there today. CONFIRMED - the only shader with two or more such images is the light probe bake (`eevee_lightprobe_volume_bake.bsl.hh:286-289`), it binds real textures.
- GPU_CAPS_AUDIT F12 fits: the compositor has its own limits (8 outputs, 15 inputs), it does not ask `GPU_max_images()`. CONFIRMED - `compositor/COM_shader_operation.hh:72-73`; only Python asks (`python/gpu/gpu_py_capabilities.cc:139`).
- `StorageBuf::read()` of the shadow statistics (`eevee_shadow.cc:656`, every EEVEE viewport redraw) makes and frees a staging buffer + one submit although mapping is known to be dead. Small cost, not measured. CONFIRMED - `webgpu_storage_buffer.cc:253-287`, also with shadows switched off (the read is not behind `enabled_`).

## Checked, nothing found
First reader's list. The second reader only re-checked: both draw paths pass the sampler variant, the 3 emulated image formats, pipelines + bind groups of deleted shaders, point index buffers keep their copy. The rest has no file:line to test against and was not repeated.
- Sampler merging: grouping, variant hash, layout, rename of parameters, vertex + fragment, depth textures, all callers pass the variant.
- `wgsl_emulate_read_write_images`: every read_write image in the tree is r32 or one of the 3 supported formats, all in compute; row alignment, mips, layers, 3D, aliasing, free after 10 frames.
- `wgsl_emulate_clip_distances`: argument lookup, free locations, order with the other WGSL patches (read only, no WGSL dumped).
- Freed CPU copies: every `GPU_vertbuf_read` / `GPU_indexbuf_read` / `copy_sub` caller outside of the tests (none left that needs the copy), Python `attr_fill` (same error as desktop), partial updates after `GPU_vertbuf_use`, `StorageBuf::read` callers, point index buffers keep their copy.
- Point expansion on the GPU: cache key, generation of buffers only the GPU fills, stride, hidden points, order inside the encoder, life of the temporary buffers.
- Keys: render + compute pipelines, bind groups, snapshots, texture pool, samplers. No missing state found (bind groups: see #4).
- Release: pipelines / bind groups of deleted shaders, async requests of deleted shaders and contexts, snapshot views, buffer pool with buffers now written by compute.
- P15 (pass stays open after a clear), clears at bind time, stencil kept by a depth clear, empty scissor, depth write only with a test.
- H71 bake: canvas read of buffers (tail, > 1024 rows), when the scope is active. Wireframe attribute: colouring, subdivision, Edit Mode.

## Not checked
- Nothing was run: no build, no test, no browser. All "steps" are predictions.
- H82, H87 and the uid commit only as they look in today's files, not diff by diff. `webgpu_shader_interface.cc`, `webgpu_state.cc`, shader_tool.
- The JS pipeline seed (`warmRun`) beyond the error handling. EEVEE's use of the background pipelines only in `eevee_instance.cc` / `eevee_material.cc`.
- That a browser really reports a driver failure as `internal` for these shaders (from the WebGPU spec, not tried).
- Real WebKit behaviour of any of this.
- Second reader: no git history or diff against v5.3.1 (see top), dates and commit names in the text are the first reader's.

## WRONG
No whole finding. Details that were wrong, corrected above:
- #1: "Light selected, Shift+T" - not with a Point light (`editors/object/object_transform.cc:2023`).
- #1: "often 0.0 because the zeroed `rgba` vector was freed just before" - order is the other way round: the result is allocated first (`gpu/intern/gpu_texture.cc:543`), `rgba` after it (`webgpu_context.cc:3667`). Only the leftover of an EARLIER read can give zeros, or old pixels.
- #3: the test as proposed could not fail, the script hides the message (`scripts/gsplat_win.sh`, `scripts/ops_test.mjs:22`).
- Audit #12 note: indices are cut to 16 bit, not clamped to 0xFFFF (`gpu/intern/gpu_index_buffer.cc:403`). Same conclusion.
