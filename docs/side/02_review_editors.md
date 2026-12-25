# 02 review_editors - UNVERIFIED

Code reading only, nothing was run: no build, test or browser. All steps are predictions. Fork `7570f7a88f5` (= `BLENDER_REF`), compared with tag v5.3.1. Paths without a folder are in `../blender/source/blender/`.
8 findings, sorted by severity x how many users meet them. #1 freezes every time. #3, #4, #5, #7 have one root: Render Animation on the web is a loop of single F12 renders (`RE_RenderFrame`) from the main loop, not `RE_RenderAnim` and not a job.

### 1. View > Render Playblast freezes Blender for ever
Severity: freeze, page has to be reloaded (work since the last autosave lost).
Who meets it: PC + iPad, every time. Common for anybody who animates.
Steps: default scene, 3D View > View > Render Playblast. Same: Render Playblast on Keyframes, Sequencer > Render Sequencer Animation / Render Sequence Preview.
Code:
- The menu entry is INVOKE -> job (`editors/render/render_opengl.cc:1365-1377`). `WM_jobs_get()` creates the job's ticket mutex and locks it on the calling thread (`windowmanager/intern/wm_jobs.cc:250-251`).
- Web: `WM_jobs_start()` runs the job on the same thread and does not release that lock (`wm_jobs.cc:541-552`).
- `opengl_render_startjob()` first takes the same lock (`render_opengl.cc:1305`). The mutex is not recursive (`blenlib/intern/threads.cc:542-546`, `BLI_ticket_mutex_lock` passes `check_recursive = false`) -> waits for itself.
- It is the only job that takes this lock (grep `WM_job_main_thread_lock_acquire`), so the others work.
- Until 7. 12. the operator refused with a message. ebd04ed3ec8 (H74) removed the guard for still AND animation, only the still image was tested.

Why nothing catches it: every test calls `render.opengl(write_still=True)` from Python (EXEC, no job). `opfx_test.py:18` skips the whole `render` module.
Test: `bpy.ops.render.opengl('INVOKE_DEFAULT', animation=True)` in a 3D View override, 3 frames, PNG: 3 files with content and the main loop counter (`blender_web_main_steps`) still counts. Then the same with MP4 on PC (the write pool has never run on the web either).
Smallest fix: in the web branch of `WM_jobs_start()`: `WM_job_main_thread_lock_release(wm_job)` before `do_job_thread()`, acquire after it (what `wm_jobs_kill_job()` does around the thread end).

### 2. Shift / Ctrl + click is a plain click when Blender was busy
Severity: wrong result (selection replaced instead of extended, or the other way round).
Who meets it: PC + iPad with a keyboard. Needs click and key release in one Blender frame: rare at 60 fps, normal in heavy scenes and in every stall (autosave of a big scene, shader compile, slow modifier).
Steps: heavy scene, one object selected, Shift + click a second one and let go of Shift quickly, while Blender hangs for a moment. Result: only the second is selected. Reverse: click B, at once Shift+D -> B is ADDED to the selection and both are duplicated.
Code:
- `windowmanager/intern/wm_window.cc:2139-2142`: `win->active == 0` -> `wm_window_update_eventstate_modifiers()` before every button event. On the web `active` is always 0 (GHOST_SystemWeb never sends WindowActivate, LESSONS 23. 12.).
- That function asks GHOST for the modifiers held NOW (`wm_window.cc:893-929`, `:1645`) and sends key up / key down events until the event state matches.
- `GHOST_SystemWeb::modifiers_` is already at the end of the queue: the DOM callbacks of the whole frame ran before `dispatchEvents()` (`intern/ghost/intern/GHOST_SystemWeb.cc:444-446`, `:519-531`).
- Queue [Shift down, press, release, Shift up]: at the press the live state is "no Shift" -> a Shift up is put in front of the click.
- G14 fixed the same thing for the cursor position two lines below (19b98159ba1), the modifier call stayed.

Why nothing catches it: tests wait between events, every event gets its own frame.
Test: a bpy timer with `time.sleep(0.5)`, during the sleep send Shift down, click on object 2, Shift up. Both must be selected. Second case: click, Shift down, D.
Smallest fix: `handleMouse()` compares `shiftKey` / `ctrlKey || metaKey` / `altKey` with `modifiers_` and pushes key down / up events for a difference BEFORE the mouse event; then skip `wm_window_update_eventstate_modifiers()` on the web. Do not only skip the call: Cmd + click and touch taps with a modifier have no key event and need it today.

### 3. Render Animation + File Output node: every frame goes into the same file
Severity: data loss (after a long render only the last frame is there).
Who meets it: PC + iPad, everybody who renders an animation with a File Output node, every time. Rare for small assets.
Steps: compositor with a File Output node (default name, no `####`), frames 1-10, Render > Render Animation. Desktop: 10 numbered files. Web: 1 file.
Code:
- The node adds the frame number only when `is_animation_render` (`nodes/composite/nodes/node_composite_file_output.cc:188-199` -> `blenkernel/intern/image_format.cc:678`).
- That is `re->flag & R_ANIMATION` (`render/intern/pipeline.cc:1334`). Only `RE_RenderAnim()` sets it (`:2746`); the web renders frames with `RE_RenderFrame()` (`editors/render/render_internal.cc:283`), which resets the flags (`pipeline.cc:1952`).
- The main output got its own switch `g_web_write_frame_numbers` (`pipeline.cc:2159`), the node did not.
- Same place: Output > Save Output OFF (only the nodes should write) is ignored. The stepper passes `write_still = true`, so the main frames are written too, and with a video format an existing file is replaced (`RE_web_movie_begin`, `:2605`, does not look at `R_SAVE_OUTPUT` like `:2696-2706`).

Why nothing catches it: no test uses the node (`vpcomp_test.py:16` skips it). Before H74 the compositor did not run in animations at all.
Test: File Output node into a folder, 3 frames, INVOKE and EXEC: 3 numbered files. With Save Output off: nothing at the main output path.
Smallest fix: `run_compositor()`: `is_animation_render = (re->flag & R_ANIMATION) || g_web_write_frame_numbers`. In the stepper pass `write_still = scene->r.mode & R_SAVE_OUTPUT`, open the video only then.

### 4. Undo or a second Ctrl+F12 during Render Animation destroys the video
Severity: data loss (long render), the next video is broken too.
Who meets it: PC (video exists only there), sometimes. The UI stays usable while it renders and no progress is shown, so people go on working or press again.
Steps:
- (a) Output = FFmpeg Video, Ctrl+F12, Object Mode, Ctrl+Z while it renders. The render stops without a message, the MP4 cannot be played. Render again: broken as well, until the page is reloaded. File > New / Open stops it the same way.
- (b) Ctrl+F12 twice. PNG: the tab is frozen for the whole animation, afterwards the rest is rendered a second time. Video: broken file.

Code:
- (a) Undo in Object Mode replaces `Main` (`blenkernel/intern/blendfile.cc:1165`). `ED_render_web_anim_tick()` sees another `bmain` and only sets `active = false` (`render_internal.cc:243-246`): no `RE_web_movie_end()`, so no MP4 trailer, no report. Desktop: undo kills the render job (`editors/undo/ed_undo.cc:176`) and `RE_RenderAnim()` closes the file (`pipeline.cc:2935`), the part so far can be played.
- The writer stays in `re->movie_writers`. The `Render` belongs to the scene address, which undo keeps, so the next `RE_web_movie_begin()` appends a second writer (`pipeline.cc:2626`), but frames go to index 0 = the old one (`:2131`, `:2307`).
- (b) The "only one render" check looks for a job (`render_internal.cc:993`), the stepper is none. With `g_web_anim.active` the operator falls through to the normal blocking job (`:1039`, `:1150`) on the same `Render`: again two writers, at the end `re_movie_free_all()` also closes the one of the stepper.

Why nothing catches it: `v2_cancel_test.mjs` presses Esc (handled), nothing sends undo, a file load or a second start.
Test: MP4, 30 frames, after 5 frames `ed.undo`: the file opens as a movie clip with >= 4 frames; then render 5 frames to a new name: 5 frames in it. Second: start twice, exactly one file with all frames.
Smallest fix: keep the `Render *` in `g_web_anim`; on the mismatch call `RE_web_movie_end()` + report "Render stopped". `RE_web_movie_begin()` starts with `re_movie_free_all(re)`. Invoke with `g_web_anim.active` -> report + CANCELLED.

### 5. Scripts: `bpy.ops.render.render(animation=True)` returns before anything is rendered
Severity: wrong result without an error (missing animation, wrong settings).
Who meets it: PC + iPad, batch render / sprite sheet scripts and add-ons. Rare, but typical for game assets.
Steps: script: for each of 3 actions set the action + `scene.render.filepath`, then `bpy.ops.render.render(animation=True)`. Desktop: 3 sequences. Web: sequence 1 is missing. A script that restores resolution / camera after the call gets the restored values in all frames.
Code: `screen_render_exec()` (blocking by definition) starts the stepper and returns FINISHED (`render_internal.cc:354-366`). Call 2 and 3 find `g_web_anim.active` and take the blocking way (`:386`), they are right. After the script the stepper renders animation 1 with the state of the last loop, over the files of number 3.
Why nothing catches it: the tests start one animation and wait for the files.
Test: the script above with 2 colours, 2 frames each: 4 files, the first two in colour 1.
Smallest fix: no stepper in exec. The blocking way works since H74 (synchronous readback), call 2 already uses it. Keep the stepper only for invoke and when `wgpu_canvas` readback is off.

### 6. Brush texture overlay (Stencil) is a flat dark rectangle, the texture cannot be seen
Severity: wrong picture, stencil brushes cannot be placed.
Who meets it: PC + iPad. Sculpt with a texture: Mapping = Stencil every time; View Plane / Tiled when the overlay is switched on (Cursor panel, off by default). Also mask textures in Texture / Vertex Paint.
Steps: Sculpt Mode > Texture > New (Clouds) > Mapping = Stencil. Desktop: the clouds are visible in the rectangle. Web: even 33 % dark rectangle.
Code: `load_tex()` uploads R8 and relies on the swizzle "rrrr" (`editors/sculpt_paint/paint_cursor.cc:307-322`). `WebGPUTexture::swizzle_set` is empty (`gpu/webgpu/webgpu_texture.hh:125`) -> samples (r, 0, 0, 1), alpha is always 1. Overlay colour is black by default, so nothing of r is left (`:595-600`).
- `load_tex_cursor()` 100 lines below got the RGBA8 workaround (H11), this one did not.
- WEBGPU_BACKEND_AUDIT #2 names this line. BACKLOG G18 says "all worked through", its list of what was left does not have it.

Why nothing catches it: no test sets a brush texture mapping.
Test: `viewcmp`: Sculpt Mode, stencil brush with an image, cursor over the viewport, compare with desktop.
Smallest fix: same as H11: when `!col`, `expand_r_to_rgba()` + RGBA8 texture. `draw/intern/draw_fluid.cc:127` ("rrr1", smoke) is one more caller nobody lists; not checked, belongs to draw.

### 7. Cloth that was not played or baked stands still in Render Animation
Severity: wrong picture.
Who meets it: PC + iPad, EEVEE / Workbench, cloth rendered beyond the frames that were played in the viewport. Rare (most people play it first). Desktop Cycles without Persistent Data has the same limit.
Steps: plane + Cloth, do not press play, Render Animation 1-30. Desktop EEVEE: falls. Web: one step, then the picture of frame 2 until the end.
Code:
- `render_pipeline_free()` after every `RE_RenderFrame()` frees the engine and its depsgraph (`pipeline.cc:2046`, `:2200`). `RE_RenderAnim()` does it once at the end, on purpose for GPU engines (`render/intern/engine.cc:670-677`).
- A new depsgraph = new cloth object with `last_frame = MINFRAME - 1` (`blenkernel/intern/cloth.cc:251`) -> `can_simulate` is false (`:384`) -> from frame 3 on the cache returns the last old frame and the function stops there (`:389-404`).
- Side effect: the whole scene is evaluated and uploaded again for every frame. Slower than desktop, not measured.

Why nothing catches it: `v2_phys_test.py` steps the viewport, it does not render.
Test: cloth as above, 10 frames, compare the last picture with desktop `-b`.
Smallest fix: `render_pipeline_free()` keeps `re->engine` while the stepper runs, free it at its end, on Esc and on the mismatch of #4.
Guess: soft body and particles behave the same (not read). Rigid bodies and simulation nodes need the active depsgraph on desktop too.

### 8. Screenshot reads leave the context without area and region
Severity: wrong result, maybe crash.
Who meets it: PC + iPad, rare: asset preview from a screenshot, Python scripts.
Steps: Asset Browser > sidebar > Preview menu > Capture Screenshot Preview, drag a rectangle over any editor that is not a 3D View (node group: Node Editor). Expected: new preview. Web: most likely "Failed to load asset".
Code:
- `wm_web_canvas_redraw()` calls `wm_draw_window()` (`windowmanager/intern/wm_draw.cc:1602-1608`) -> `wm_draw_area_offscreen()` sets area and region to null for every area (`:1094`). Desktop reads through `wm_draw_window_onscreen()`, which puts them back, with a comment that says why (`:1152-1160`).
- `screenshot_preview_exec()` then asks `CTX_wm_asset(C)` = null and calls a method on it (`editors/asset/intern/asset_ops.cc:1385-1394`). wasm does not trap on address 0, so it goes on with garbage.
- Python: `context.window.screenshot()` in an operator (`python/intern/bpy_rna_wm.cc:197`), afterwards `context.area` is None.
- Eyedropper and Sample Color use the same read. I found no use of the context after it there.

Why nothing catches it: `asset_prev` uses `ed.lib_id_generate_preview`; the screenshot tests check pixels, not the context.
Test: in an area override: `a = context.area; context.window.screenshot(); assert context.area == a`.
Smallest fix: save and restore area + region in `wm_web_canvas_redraw()`, like `WM_redraw_windows()` (`wm_draw.cc:2147`).

## Seen, not a finding
- Render Animation ignores Overwrite off and Placeholders, so existing frames are rendered again and replaced. Known (`docs/STATUS.md:2823`), but in no open list; `v2_overwrite` passes because it only compares size. Same root as #3 / #4.
- iPad, File > Save from the menu with painted textures: the "save modified images" dialog in between runs the save a second time with `/tmp/websave/x.blend` set (`wm_files.cc:4433-4451`). The download still happens (`_on_saved` in `main.js`), but the session then lives under `/tmp/websave`, so `//textures` no longer resolve until the file is opened again.
- Esc during a blocking job (bake) is read after the job is done: `wm_job_end()` then runs the "cancelled" callback for a finished job. Only add-on handlers notice.
- Material / world / light previews are off by design (G16 #13), that includes the thumbnails of material assets.

## Checked, nothing found
- Jobs: finished jobs without a thread, start inside a draw (suspended, restarted by the timer), kill / undo between the run and the end, no other startjob waits for the main thread.
- Save / open: compression flag after an autosave (put back, not a GUI call), recovery flag, thumbnails, two phase picker, Save Copy, Save Incremental, folder gone, async path ownership.
- `readfile` / `writefile` / DNA: pointer keys per file, asset data pointer, id uniqueness in 32 bit, undo ids against real addresses, padding members, failed save for blocks > 2 GB.
- Undo cache keys of images and objects in 32 bit: no collision with the other identifiers.
- `immDrawPixels` texture cache (two draws of the same size in one frame: the upload flushes first), studio light image freed after the upload (all readers load it again), GPU subdivision limits, sound packing, ICC profile, EXR threads, grayscale upload.
- Async film capture (`wm.cc`, pending write / compositor): only reachable with the canvas readback off or failing; read only for use after free on file load and undo.
- Cycles display driver: lock and unlock on all paths, resize between update and draw.
- GHOST: touch pan / pinch rest, end of gesture, pointer lock, tablet data. Wheel steps (W1 / G8) are known.
- Context after the eyedropper, Sample Color and the grease pencil eyedropper.

## Not checked
- Nothing was run. Text of the reports, freeze times and the "Failed to load asset" in #8 are predictions.
- `intern/opensubdiv`, build files, glTF / FBX Python changes: only skimmed. `gpu` and `draw` belong to 01.
- `demo/src` only where a C++ path ends there.
- The JS wrappers in `source/creator/creator.cc` beyond start and mounts.
- Soft body, particles, dynamic paint in Render Animation (#7).
- Multi view / stereo video in the stepper (one writer only, looks wrong for "Individual", not followed).
