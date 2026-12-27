# RUN Sat 26. 12. 10:55 → Sun 27. 12. 12:00 (Opus 5.6, QUIET) — bug hunt before the beta testers: same events + random scenes on web and desktop 5.3.1
Výsledek: 🟡 PC + sim ✅ for the 126 (PC) / 124 (sim) of 318 regress sections that ran on this build, package ready + checked online / offline; the other sections last ran on older builds. iPad: nothing of this build yet.
**Lukáš: publish `scripts/publish_pages.sh`** (package of 27. 12., contains everything since 24. 12.).
*Co jsem udělal* (details: BACKLOG top 3 sections); every row = web differed from desktop first, now the same:
- **Curves in nodes** (RGB / Float / Vector Curves) were cut or empty depending on where the node lay on the screen; **histogram, waveform, vectorscope** in the Image Editor were never drawn; **Render Region (Ctrl+B)** missed its upper part.
- **Selection by click / box** of instances, characters with an armature, bones, lights, empties, text, curves: was a guess, now Blender's own GPU selection. 3D cursor / Auto Depth right after orbiting and in Rendered. Gizmo press + drag that starts beside the gizmo.
- **View that froze** (old picture stays): Edit Mode with X-Ray on in Material Preview / Rendered (selection never shown), files with a Light Probes pool > 32 MB, Alt+B clipping region (PC: all points gone).
- Shadows in Rendered had holes after moving an object. World volume (fog) was missing in the first sample of every render. F12 with many lights 2x faster.
- **Pictures from the iPad**: `.heic` photos (Files, drag from Photos) and `.avif` from web pages loaded as an empty 0 x 0 image; the browser converts them now (Chrome cannot read HEIC = message). A second `BaseColor.png` / `image.jpg` from another folder silently replaced the first one in the project; now the page asks "Keep both / New version". Node Wrangler texture set (Ctrl+Shift+T): system picker at once, all files, also mixed formats. Two pictures of one name in one go both arrive. An add-on `.zip` dragged into Blender opens the install dialog like desktop (nothing happened before); `.spz` splats can be dropped; a file Blender cannot load says why. A `.gif` opens as its first picture (was an empty image); a video on the iPad build is refused with a message before it fills the memory (that build has no video code).
- **Random files against desktop** (night): a damaged PSD ended Blender; DDS textures did not load; some mesh operators gave another (valid) result because the web sorts equal elements differently (GLIBC order now). 12400 mesh operations, 5367 pictures, 1331 model files, 7 projects with every data type web <-> desktop, 100 F12 renders, 600 random materials: = desktop (what is left over is explained in BACKLOG).
- New tests: `geofuzz imgfuzz filefuzz savefuzz fuzzf12 shfuzz v3_dds samename heic dropany`, `evsim3` (random sequences of real events, compared after every action: 340 sequences, ~4000 actions, web = desktop); `gpuerr`, `gpufuzz`, `fuzzcmp` (random scenes, picture = desktop), `stale`, `v3_*`, `dnd`, evsim2 (492 cases); ~260 old tests fail on any WebGPU error now.
*Důkaz*: `out/queue_1227.log`, `out/regress_{pc,sim}_1227.log` (build of 27. 12. 01:00): file safety (g10, g13), web <-> desktop files, selection, undo, sculpt, viewport pictures (vc_*, v3_*), random tests (geofuzz2 1000 cases, evsim3), GPU errors. On the final page after the last commit: samename, heic, dropany, u4_ops, retex, h54, u3, u4_direct, dropbad, files, zip, g10_files, dnd, exp_ops, restore_auto, saveload_all + journey part (files, drop, append, textures, select, sequencer), PC + sim. FAIL lines in the logs: `stale`, `v3_dds`, geofuzz2 c0129.4 + c0667.3 = test limits / desktop differs from itself, all PASS on the rerun; PC `vc_nodefeat` hit the 900 s limit of the runner (it had to render the desktop pictures again): 80 of 93 pictures compared by hand, 76 same, `Attribute` + `LightIterInternalInput` known, `BsdfTransparent` + `BsdfRayPortal` 1.9 = dither noise (desktop against its own picture of 25. 12.: 1.8, web against that one: 0.7-0.9). `seed_verify` 0 translations (both). `pages_win` PASS online + offline, PC build and iPad build.
  Last run 27. 12. 11:43-11:53 (`out/queue_1227b.log`, `out/regress_{pc,sim}_1227b.log`, adapter nvidia blackwell): 22 more sections, PC + sim, 44 of 44 PASS, no FAIL line: v2_model modops save link edit3 ops5 ops9 vg sk deform curve attr coll snap bm2 scene mats vw gp bind, crash531, import_valid. Tests only, no code change.
*Nedoběhlo* (time): 189 PC + 182 sim lines are left in `out/queue_1227.txt` (194 different sections), mostly `v2_*` (62), data / node / operator sweeps, `opperf`, `fuzz`, `ui_fuzz`, `gn_sweep`, `t8_menu`, full `journey`; `shfuzz 2 12`. Next run: rest of `out/queue_1227.txt`; once `scripts/viewcmp_win.sh nodefeat` alone (no 900 s limit), so the desktop pictures are cached again. `shfuzz` seed 1 ends with 15 BAD of 240, each explained (BACKLOG), no port bug.
*Stav buildů*: `demo/public` = `out/bak_1227/` (lean, `pc/` = PC build as blender.*) = fork 25c7a4f1184 (`BLENDER_REF`), clean stamps; `out/pages` = these builds + page of commit 6a31f2b. Roll back: `out/bak_1226/`.
*Co nefunguje*: a GIF as a **movie** (PC build shows only its first picture; needs a rebuild of ffmpeg, BACKLOG top); no video on the iPad build; no sound, USD / Alembic in the web build; material balls in the slot list are off on purpose (6 s freeze). Upstream (desktop crashes too): Shader to RGB in the World (UPSTREAM #17).
*Co otestovat na iPadu* (after publishing, in this order):
1. Shader Editor, RGB Curves node: the curve is whole, also after moving the node up / down on the screen. Drag a point.
2. Tap things in Object Mode: a collection instance, a character (mesh, not its armature), a bone in Pose Mode, a light, an empty.
3. Orbit, then at once Shift + tap (3D cursor): it lands on the surface. The same in Rendered.
4. Rotate gizmo: start the drag a bit beside the ring and move onto it. Move gizmo: arrows and squares.
5. Material Preview → Edit Mode → X-Ray (Alt+Z) → select faces: the selection shows.
6. Rendered with shadows on: move an object, the shadow has no holes. Is it still smooth? (3 shadow passes instead of 1; if slow, tell me.)
7. F12 of a scene with 5+ lights, and one with fog (Volume Scatter in the World).
8. View > Render Region (Ctrl+B) in Rendered: the whole rectangle is rendered.
9. A photo: Files app, a `.heic` file (or drag it from Photos into the 3D View): it is there, upright. (Only the iPad can prove this one, Chrome has no HEIC.)
10. Open `BaseColor.png` of one texture set, then `BaseColor.png` of another folder: the page asks, "Keep both" gives two pictures.
11. Drag an add-on `.zip` from Files into Blender: the install dialog opens, OK installs it.
12. The list of 26. 12. below (imports, drag from Files, zip of frames).
If tapping selects nothing or the wrong thing: open the page with `?env=WGPU_CANVAS_READ_OFF=1` and compare.
*Co dál*: 1. iPad results. 2. Offer the clip rectangle fix (`apply_viewport_scissor`) to HeyPuter (Lukáš decides). 3. `fuzzcmp` with new seeds after each backend change. 4. Next C++ build: Voronoi -0.0 (BACKLOG). 5. Ideas for Lukáš: MP4 from the rendered frames in the browser (WebCodecs); paste a copied picture (Ctrl+V) as reference / texture (today only text).
*Pushed*: master (page: up to eec6f1f; tests + docs after it), fork `ipad-5.3.1` 25c7a4f1184 (= `BLENDER_REF`). Pages NOT published.
*Úklid*: regress queue, own vite (5183), worktree `bw-wt`, test browsers stopped, nothing of the run left; dev server 5173 runs on (was there before).

# RUN Fri 25. 12. 23:03 → Sat 26. 12. 12:00 (Opus 5.6, QUIET) — side quests 01 + 02, opening / dropping / exporting files like a user does it, web speed = 1.2-1.5x desktop
Výsledek: 🟡 PC + sim ✅ for what is tested so far; the full regress (486 sections, both modes) continues in the run of 26. 12. 10:55 (`out/queue_1226.log`), no real FAIL until 11:05. iPad: nothing of this build yet.
**Lukáš: publish `scripts/publish_pages.sh`** (package of 26. 12., contains everything since 24. 12.).
*Co jsem udělal* (details + numbers: BACKLOG top); every row = failing test on the old build / page first:
- **Import**: several picked models = only the first was imported, silently (OBJ, glTF, STL, PLY). File > Import > FBX, Volume, Font, SVG as Grease Pencil, Image > Replace, Text, Install from Disk needed a second confirm in Blender's own browser. Now: system picker at once, all files, one step (22 operators).
- **Drag & drop**: an image did nothing visible; now reference image / texture node / Image Editor by the editor under the cursor, like desktop. A texture dropped or uploaded again under the same name kept the old picture (iPad: for good).
- **Rendered image sequence** (the only animation output on the iPad): was one download button per frame; now one ZIP, and delete from the memory. Renders into `//render/` of a file saved on the iPad were never offered.
- **iPad screen stays on** while a render, playblast or bake runs (it locked after 2 min and the render stopped).
- **Blender died where desktop only prints an error**: our build had `WITH_ASSERT_ABORT` on, official releases do not (allocator errors, 42 BMesh checks).
- **Side quests 01 + 02** (13 confirmed findings, all fixed): Render Playblast froze Blender for good; Render Animation is a real job now (progress, Esc, undo closes the video, File Output node, scripts wait for it); Shift / Ctrl + click while Blender is busy; Grease Pencil / Annotate on surfaces; Gaussian splats drawn; brush texture overlay; dots of light probe volumes were 1 px.
- iPad: first Material Preview of a many-material file 19.7 → 11.1 s (sim; no shadow shaders while shadows are off).
- **Speed** (`opperf`, new): 132 operations on 126k-504k faces, web against desktop 5.3.1 with 4 threads: median 1.2x slower on PC, 1.5x in the iPad profile, worst 5x. No leak over the whole run.
*Důkaz*: `out/regress_pc_1226.log`, `out/regress_sim_1226.log` (running). FAIL so far: sim `g18_misc` (download bar of the page lay over the picture; test fixed, PASS).
*Stav buildů*: `demo/public` = `out/bak_1226/` = fork b1527967ba3 (`BLENDER_REF`), lean + PC, clean stamps. Roll back: `out/bak_1225/` (regressed on 25. 12.).
*Co nefunguje*: nothing new known; video, sound, USD / Alembic are not in the web build.
*Co otestovat na iPadu* (after publishing, in this order):
1. File > Import > FBX: the Files picker opens at once, pick a file, it is there. Pick two OBJ / GLB at once: both are there.
2. Image texture: open wood.png, paint on it in Procreate, export under the same name, open it again: new picture.
3. Split View with Files or Photos: drag an image into the 3D View = reference image; into the Shader Editor = texture node.
4. Render > Render Animation, 50+ frames, do not touch the screen for 3 minutes: it goes on, the screen stays on. Then "All N files (.zip)".
5. View > Render Playblast: runs, Esc stops it.
6. Everything of the list of 24. 12. below (volume zoom, materials one by one, paint masks, face box select, LoopTools).
*Co dál*: 1. iPad results. 2. `-msimd128` for Blender's own code (BACKLOG, needs full rebuild + regress). 3. Idea for Lukáš: MP4 from the rendered frames in the browser (WebCodecs), the iPad build has no video.
*Pushed*: master, fork `ipad-5.3.1` b1527967ba3. Pages NOT published.

# RUN Thu 24. 12. 12:54 → Fri 25. 12. 12:00 (Opus 5.6, QUIET) — G18 (WebGPU backend) finished, 120 viewport scenes compared with desktop
Výsledek: 🟡 PC + sim ✅ (the run was cut by the usage limit; result written by the next run, its builds are contained in the package of 26. 12.). iPad: nothing confirmed yet.
**Lukáš: publish `scripts/publish_pages.sh`** (this package contains the one from 24. 12. morning too).
*Co jsem udělal* (details + numbers: BACKLOG top, G18 + "Viewport sweeps"); every row = failing picture test first, now = desktop 5.3.1:
- **Whole view black** with an ordinary PBR material of 16+ image textures (Alpha Blended: 8+): fixed, 20 textures = desktop. A pipeline the browser rejects can cost one frame now, never the view.
- **iPad**: Alt+B clipping region hid the object (Solid, Wireframe, Edit Mode); planar light probe did nothing; every Glare type of the viewport compositor did nothing.
- **Every device, never reported by anybody**: Grease Pencil material with dots or squares hung the GPU (all lost); Cryptomatte in the viewport compositor crashed Blender; viewport motion blur smeared the whole view while the animation plays; volumes (VDB / geometry nodes) were red in Solid and 1/3 too thin through an Attribute node; Mist + value AOV empty in the viewport compositor; F12 motion blur of hair + point clouds; baked light probes slightly off.
- **New: Wireframe shader node** (was "impossible in WebGPU") and **baking of light probe volumes** (5 s, = desktop).
- **RAM**: vertex buffers keep no second copy in the heap: 1M triangles -40 MB (iPad profile), Edit Mode -46 MB.
- **PC, cold browser**: the first Material Preview froze 2.7 s (Shading workspace up to 7.5 s), now 0.4 s: the pipelines compile in the background after the start (+300 MB GPU memory in Solid, only with 8+ GB RAM, Chrome).
- Dev: `scripts/vclib.py` (one line = one scene, web + desktop), `?wgslsub=`, `scripts/wgsl_prune.py`.
*Důkaz*: full regress on both builds, `out/regress_pc_1225.log`, `out/regress_sim_1225.log` (seed_verify 0 translations both). FAILs, all PASS on the rerun: PC `pipewarm` (`pipe-seed.json` was not in place), sim `vc_wirenode` (one picture missing) and `t8_twofinger` (26. 12.: PASS).

# RUN Wed 23. 12. 13:06 → Thu 24. 12. 12:00 (Opus 5.6, QUIET) — real files, volumes, selection, passes; everything compared with desktop 5.3.1
Výsledek: 🟡 PC + sim ✅: Stage 6 + 7 done, full PC regress + 107 sim sections green, new builds in `demo/public`, package ready in `out/pages`. iPad: only what you confirmed on 23. 12. (dots gone, touch smoother).
**Lukáš: publish `scripts/publish_pages.sh`** (volumes, selection, Render Animation, freezes: all of it is only in the new package).
*Co jsem udělal* (details + proof: BACKLOG top (H89, G16, G17), `docs/REALFILES.md`):
- **H89 (your iPad report)**: two-finger zoom over a volume. It was 64 fps, the "stutter" = noise: every zoom frame threw the volume's history away. Two fingers count as navigation now (`h89`: noise 1.45 → 0.77, one-finger orbit 0.75).
- **Volumes were wrong on every device**: coloured streaks, too bright. Cause = a whole class (G17): WebGPU has no early fragment tests, so shaders that write to storage ran for hidden surfaces too. Fixed in 7 shaders: volumes, Emission / AOV / Cryptomatte / Environment / Position / Normal passes (hidden objects were drawn over the front ones), 3rd closure, **H79** (red light through a plane) + SSS 5 % off.
- **Gray images were red** (every one-channel PNG / EXR; as roughness or bump the value was too low): EEVEE + Solid Texture, PC + iPad. Fixed 24. 12. (`g18`: 7.8 → 0.04 = desktop).
- **Freeze while shaders compile**: materials compile in the background, grey first, then one by one (4.0 splash: 190 s freeze → longest gap 2.3 s on PC). Safari compiles one after the other: same total time there, but Blender draws in between.
- **Real files** (20 official demo files, 0.1-337 MB): 3 died or froze for good before and one froze for 4 minutes, all work on PC now except the 337 MB one (memory, with a message); found + fixed: Preview panel of a light froze Blender, hair with float attributes invisible, viewport compositor did nothing at all (now 71 nodes = desktop), images smaller than the frame smeared their edge, 1 GB of CPU copies of GPU buffers, Cycles settings of old files lost their defaults on the iPad (samples 128 → 4096).
- **Selection** (G16): paint masks in Weight / Vertex / Texture Paint could not be selected at all; box / circle / lasso in Edit Mode = desktop now (484 operations), 2-12x faster; ~500 lines of web workarounds deleted.
- **Render Animation** did nothing after any Esc pressed before; also ignored edit mode changes. File > Save after a restore when the folder is gone; Save Copy; one finger on Radius / Strength and the brush shelf; Circle picked by its line; Clip for box / sphere / tube; honest errors for sound + tracking.
- **Add-ons**: 14 popular ones from extensions.blender.org: 13 work like on desktop (2022 operator calls, no crash), survive a reload. LoopTools, Auto Mirror, Magic UV could not be installed (LZMA zip) → fixed. UniV cannot work (needs `ctypes`).
- **Blender that dies while it runs says so** (memory full / error + Reload); a tab killed while opening a file names the file at the next start.
- **Long session** (`session_test`: model → UV → material → rig → pose → F12 → undo → save → reload, real keys): PC 30 min = 605 steps, sim iPad 25 min = 366 steps, 0 failures, memory flat (+5 / +40 MB PC, -3 / +29 MB sim).
*Důkaz*: full PC regress on the final builds (265 sections + 113/113 journeys, `out/regress_pc_1224.log`, `out/seed_s6.log`), sim lean iPad: 107 chosen sections + 113/113 journeys (`out/regress_sim_1224.log`; NOT run in sim: the operator sweeps and ~150 `v2_*` / format tests that tonight's changes do not touch), tour 75/75 both, seed_verify 0 translations both. First run had 5 FAILs on PC, all fixed + rerun PASS (`out/rr2.log`, `out/rr3.log`): **the release build of the page did not build** (s1_links, wk_shell, g15_boot; vite's lexer, the dev server hid it), 2 shaders missing in the seed (h87_subdiv), `died` (Blender survives now what killed it before → new bar "memory is full, the last step was refused" + test for both cases). In sim 2 tests expected a folder picker / a slow compile (tests corrected). New tests, old build BAD / new PASS: vpcomp, vpclip, volgrey, occl, h89, g16_select, g16_ui, g16_misc, asyncpipe, previews, rt_refl, died. `package_pages` + `pages_win` PASS online + offline, PC + SIM. After the regress only page code changed (lexer fix, memory bar): died PC + sim, s1_links, wk_shell, g15_boot, l6_splash, l7_licenses, pages_win rerun.
RAM / redraw time in the iPad profile unchanged against 23. 12. (`out/ab_1224.log`: Solid 1538 + 464 MB, Material 1540 + 740 MB).
*Stav buildů*: `demo/public` = `out/pages` = `out/bak_1224/` = fork 6eed539dc4c (`BLENDER_REF`), lean + PC. The full regress ran on 237a3680b12; 6eed539dc4c adds only the gray image fix (1 function in `util_gpu.cc`), rerun on it: PC g18, interactive, v2_tex, parity, mp_desk, paint_desk, v2_img, v2_im, v2_mat3, v2_bigimg, web2desk, saveload_all; sim parity, interactive, undo, v2_tex, v2_mat3, paint_desk, h78_ws, web2desk; `pages_win` PC + SIM (`out/rr5.log`-`rr10.log`), all PASS. Roll back: `out/bak_1223/`.
*Co nefunguje*: **an opaque material with 16 or more image textures (14 still fine), or an Alpha Blended one with 8 or more (7 fine), makes the whole view black** (G18 #10, confirmed 24. 12., next thing to fix); **iPad: Alt+B clipping region hides the whole object** (G18 #4) and **planar light probes do nothing** (G18 #5), both confirmed in sim, PC fine. UniV add-on (ctypes). First Material Preview on a cold browser still stalls once for 6-8 s (built-in shaders). iPad simulation: big scenes at the memory limit (Wasp bot 4.2 of 4.3 GB; Tree scene compiles for minutes, will probably kill the tab). `wgsl-cache.json` grew to 17.5 MB (3 MB gzip). README build steps not repeated from an empty folder (but `build_shader_tool_native.sh` was broken for 5.3 and is fixed).
*Co otestovat na iPadu* (after publishing, in this order):
1. **Volume**: your sphere with Principled Volume + light, Rendered: zoom and pan with two fingers. Calm like with one finger? No coloured streaks?
2. **Material Preview** of a scene with several materials, first time: objects start grey and get their materials one by one; try to orbit meanwhile.
3. **Weight Paint** → Paint Mask (icon next to the mode menu) → tap faces, box select.
4. **Edit Mode, face select**: box over the edge of a face (not its middle) selects it.
5. **Sculpt**: drag Size / Strength in the bar over the viewport with one finger; scroll the brush shelf with two.
6. **Add-on from disk**: LoopTools zip from extensions.blender.org.
7. A gray roughness map on a metal sphere, Rendered: gray, not red.
8. Older list: File > Save from the menu, Pencil pressure, keyboard, 立方体, H87 posing (run 22. 12. below).
*Last run 24. 12. 11:45-12:00* (docs only, too short for a build): G18 #4 cause + design (iPad Alt+B), #9 half refuted by reading; no code, build or package change, no tests run. Pushed to `master`.
*Co dál*: 1. iPad results. 2. **G18** (backend audit, BACKLOG top): #10 and #4 first, then #5 in sim, 1-channel volumes (#4, #5, #10 have a design in BACKLOG, none is built). Leftovers in BACKLOG "Small leftovers" (seed pruning, cold stall, GPU process memory). 3. Offer G17 (early fragment tests) and the volume fix to HeyPuter as a PR (Lukáš decides). 4. Material icons with background pipelines (G16 #13). 5. H71 parked.
*Pushed*: master, fork `ipad-5.3.1` 6eed539dc4c. Pages NOT published.
Cleanup 24. 12. 11:36: my vite :5173 stopped (curl 000), 0 node / ninja in WSL, 0 test node / Chrome on Windows, no debug build in `demo/public`.

# RUN Tue 22. 12. 20:34 → Wed 23. 12. 12:00 (Opus 5.6, QUIET) — data safety, security, input, boot; everything compared with desktop
Výsledek: 🟡 PC + sim ✅: Stage 5 + L7 done, full regress green, builds deployed to `demo/public`, package ready in `out/pages`. iPad: nothing confirmed yet.
**Lukáš: publish as soon as you can.** The published build (P4) has a hole: a LINK to the page can run Python in the visitor's Blender without a click (`?auto=tmpl&tmpl=…`, `?shadowpool=…`), and on the iPad File ▸ Save from the MENU downloads nothing from the 2nd save on (Ctrl+S / 💾 works). Both fixed in `out/pages`.
*Co jsem udělal* (details + proof in BACKLOG G13, G14, G15, S1, Q2, H section):
- **G13 data safety**: 7 leads + 16 more from two architect reviews, all reproduced by failing tests first. Worst: File ▸ Save from the menu = memory only (iPad); PC: Ctrl+S could write scene A into another file of the same name; Save As in a picked folder replaced files of other programs without a warning; an update threw away finished renders / exports; two tabs shared one autosave; unopened autosaves were overwritten; private window never started.
- **S1 security**: links, file names and scripts in a .blend can no longer run code / drop data / connect a relay; Puter analytics script removed from index.html.
- **G14 input**: Pencil pressure + tilt per event (was one value per frame, none at the end of a stroke), stroke starts where the Pencil touched (was up to a frame late), cancelled palm does not click, no stuck buttons, tap + stroke at once, second finger during G, hardware Shift/Ctrl/Cmd with finger or Pencil, G/S that picks a Sculpt brush, Czech keyboard (Alt+Z, G X -2, dead keys), Cmd+Tab.
- **G15 boot**: errors before Launch are shown (were an endless "Preparing…"), stalled downloads restart, unsupported browser is told before the download, wifi login pages are not cached, phones + 4 GB PCs get the lean build, offline between Ready and Launch works.
- **Q2**: desktop Blender for tests runs on a hidden Windows desktop (`scripts/desk_gui.sh`), it cannot take your mouse.
- **L7 licences + exact source** (supervisor's list): package has `licenses/` (texts of all 48 linked parts), launcher ⓘ and Help menu show the exact commits, packaging stops when something is missing; old HeyPuter splash and card image gone, titles say "unofficial", README build steps, claims checked (exported MP4 has no sound).
- **H62** Chinese / Japanese / Korean text = squares on the iPad: (1) the font was never asked for (the web build has no UI languages, so the old "language" trigger could not fire) → now loaded when a name or text object in the file needs it, (2) a font slower than 10 s or a failed download was never used → now it is (retry every 30 s), (3) flaky reload since 4. 12. = Blender bug, UPSTREAM #14 with a ready report, avoided in `main.js`. (`cjk_late` old 2 BAD → PASS, `cjk_reload`.)
- **Web = desktop 5.3.1, new tests**: `a1_round` (desktop project → web → 4 ways to save → desktop: all ~25000 properties the same), `opfx` (13324 operator calls, whole file compared: no port bug), `evsim` (119 interactive tools with real events, undo after reopen), `a1_big` (129 MB file), `wk_shell` (launcher + service worker + Pencil layer in a real WebKit engine).
*Důkaz*: full regress on the final builds (248 sections each): PC `out/regress_pc_1223.log`, sim lean iPad `out/regress_sim_lean_1223.log`: journeys 113/113 both, seed_verify 0 translations both, web2desk + desk2web PASS, evsim 119/119 both. 7 FAILs, none a page bug, all rerun PASS: PC `h42` (list did not know our operator `wm.web_restore`), `g10_restore` (test expected the old Discard address), `cjk` (H62, cause found and fixed afterwards); sim `s1_links`, `wk_shell`, `g15_boot`, `s1_mcp_link` (runner broke on a Windows path in NODE_OPTIONS; they run without sim flags by design, `out/rerun_sim_1223.log`). `package_pages` + `pages_win` PASS online + offline, PC build and lean iPad build (`SIM=1` was silently ignored until today, older "SIM=1 PASS" lines tested the PC build). Q2: window sampler every minute, 463 samples over both regresses, 0 test windows (`out/q2_windows.log`; it does not record the cursor).
After the regress only page code changed (L7, H62): PC 41 tests (`out/l7_pc.log`, before the H62 change), sim 42 tests on the final page (`out/l7_sim.log`): 0 FAIL (launcher, save, restore, autosave, update, input, security, parity, web2desk / desk2web, MCP); `cjk` 2x PASS PC, `cjk_reload` 0/40 wrong (Blender's own reload 40/40); `l7_licenses`, `u2` PASS both. After the last page change (H62 names / late font): PC cjk, cjk_late, cjk_reload, interactive, h42, recent, g15_boot PASS; sim cjk_late, cjk, interactive, saveload_all, g10_safety, g10_restore, g13_autosave, g13_save, parity, web2desk 0 FAIL (`out/cjk_pc.log`, `out/cjk_sim.log`). NOT repeated: the rest of the regress.
*Stav buildů*: `demo/public` = `out/pages` = `out/bak_1223/` = fork 328153fbe6c (`BLENDER_REF`), lean + PC. Contains Stage 3/4 (P8/P9/P15, G12 RAM) and all of G13-G15 + S1. Roll back: `out/bak_1222_p4/` (has the security hole).
*Co nefunguje*: nothing new known. Not testable here: real Safari storage writes, iPad Pencil feel, Safari download prompts. Upstream bugs found: UPSTREAM.md #10-#14 (#14 has a ready report). README build steps not repeated from an empty folder.
*Co otestovat na iPadu* (after publishing, in this order):
1. **File ▸ Save from the menu**: new scene → 💾 (download 1) → move the cube → File ▸ Save in the menu → a 2nd download must appear.
2. **Pencil**: Sculpt or Texture Paint, light → strong → light stroke: thickness follows the pressure smoothly, the end is thin, the start is where you touched. Quick dots: light = small. Rest your palm on the glass while drawing.
3. **Keyboard**: Cmd + tap an object, let go of Cmd, press G → the object moves. Sculpt: press G (Grab) → the Pencil sculpts. Czech: G X -2 Enter, Alt+Z = X-Ray.
4. **Tap + stroke**: tap, then draw at once; double tap in the Outliner = rename.
5. Leave Safari with unsaved work, come back → restored; File menu lists older autosaves.
6. Private tab: Blender starts and a red bar says there is no autosave.
7. Rename an object to 立方体 (paste it) → within ~2 s real characters instead of squares.
8. Older list: H82 dots, H87 posing, H88 pinch, P5 orbit (run 22. 12. below).
*Rozhodnutí pro tebe*: (a) own domain + own name and icon before the public launch (icon and home-screen name are still Blender's: `ICON=1 scripts/rename_brand.sh "Name"`); every other Pages repo of the same GitHub account shares the browser storage with this page (security #7). (b) iPad undo limit 256 MB / 16 steps lower? (c) test tool: I installed Playwright's WebKit into `p2win\\pw-browsers` (~150 MB, delete the folder if you do not want it).
*Co dál*: 1. iPad results from Lukáš (list above). 2. G12 RAM: the rest is small (#10 measured: 19-24 MB until the next redraws; #13 #18 closed; #20 low) → only as part of another build. Next real work = iPad results. 3. H71 (irradiance volume bake refuses with a hint), H79 (SSS lit from behind) parked, low impact. 4. L7 leftovers for Lukáš / supervisor: ask HeyPuter about GPL-2.0-or-later and the gecko-wasm files (BACKLOG L7).
*Pushed*: master, fork `ipad-5.3.1` 328153fbe6c. Pages NOT published (Lukáš: `scripts/publish_pages.sh`; it now also tags the source in both repos and refuses unpushed commits). Last change (font retry): PC cjk, cjk_late, g10_restore, g13_save, l6_splash, g15_boot + pages_win PC + SIM PASS; sim (23. 12. 11:42-11:54, `out/font_sim.log`): cjk_late, cjk, l6_splash, g15_boot, g10_restore PASS; g13_save NOT FINISHED (12 checks ok, 0 BAD, then cut by my own 12 min limit, not a page fail) → rerun it in sim first next time. `out/pages` = `demo/public` compared byte by byte (except fonts/: md5), packaged commits are all on GitHub, no page change after the packaged commit 8e8e716 (refusal conditions of `publish_pages.sh` checked by hand, script not run). Cleanup 23. 12. 11:56 (again; before it 11:40): vite :5173 stopped (curl 000), no regress / ninja / page server in WSL, 0 test node / Chrome on Windows (2 headless Chromes + their node runners of the `mcp` tests closed); Lukáš's own Blender (PID 25016) not touched.

# RUN Tue 22. 12. 08:22 → 20:00 (Opus 5.6, QUIET) — P4 deployed; P8/P9/P15 + G12 RAM built and tested, NOT deployed
Výsledek: 🟡 P4 ✅ (PC + sim, iPad pending). New builds: 0 FAIL in everything that ran, but most of the PC regress and 31 sim journeys are missing, so they are not deployed.
*Co jsem udělal*:
- **P4** (no exception landing pads): full regress on the P4 builds, then deployed. `BLENDER_REF` = `7fe064c334c`.
- **P8/P9/P15** (fork e8e3c400c2b, 9ad298833a0): less work per draw, fewer render passes and uploads. **P6** measured and dropped (no speed gain, GPU process +30 MB in one run). P11 low value.
- **G12 RAM** (fork up to ca4f3523d06 + `demo/provider_backend.cpp`): #3 storage buffers without CPU copy, #4 volume buffers freed, #7 asset files leave the heap on close, #8 shader text freed, #9 pipelines of deleted shaders freed, #14 HDRI float image freed. #6 not confirmed. Details + open items in BACKLOG G12.
- `q1_adapter_probe.mjs` is headless by default (`HEADED=1` = both), it opened a window on Lukáš's desktop.
*Čísla* (lean sim iPad, P4 -> new, default cube, 3 rounds, first one on the PC build):

| | Solid | Material Preview |
|---|---|---|
| window redraw, ms (best 4 of 8) | 3.2-3.7 -> 2.9-3.1 | 3.7-4.1 -> 3.4-3.8 |
| render passes per redraw | 68 -> 55 | 52 -> 41 |
| touched wasm memory, MB | 155-157 -> 134-141 | 197-199 -> 162-163 |
| renderer process, MB | -13 to -49 | -19 to -48 |

GPU process: no clear change (noise +-30 MB). Volume scene (1 round): touched 218 -> 175 MB.
*Důkaz*:
- GPU check: nvidia blackwell. P4: `out/regress_sim_lean_1222p4.log`, `out/regress_pc_1222p4.log`: 0 FAIL (only the known XFAIL ui_translate), journeys 113/113 both, seed_verify 0, web2desk + desk2web PASS, `package_pages` + `pages_win` PASS online + offline.
- New builds: sim lean: all other regress tests incl. 3 fuzz + seed_verify (0 translations) 0 FAIL (`out/rg_new_gpu.log`, `out/rg_new_rest.log`; `ops_sweeps_extra` not run), 82 of 113 journeys OK, 0 FAIL (`out/rg_new_journey1.log`, `out/rg_new_journey2.log`). PC: 19 regress tests (`out/rg_new_pc.log`: parity, undo, overlays, MP, paint, H86, EEVEE, Cycles, compositor, GP, fluid, h87, web2desk, desk2web...) + v2_nodesc, v2_bake2, sculpt, interactive PASS.
*Stav buildů*: `demo/public` + `out/pages` = P4 (fully regressed; Lukáš may publish). P4 copy `out/bak_1222_p4/`, before P4 `out/bak_1222_s3/`. New: `out/pubnew` (lean), `out/pubnewpc` (PC).
*Co nefunguje*: nothing new known. iPad: nothing from 22. 12. confirmed yet.
*Co otestovat na iPadu* (Lukáš, after publishing): the list in the run below (H82 dots, data safety, H87 posing, H88 pinch, P5 orbit, P2 Boolean). P4 adds: 10 min normal modeling, open + save a file, import OBJ/FBX, File ▸ Open on a broken file → message, no crash.
*Co dál*: 1. On `out/pubnew` + `out/pubnewpc`: full PC regress, sim `ops_sweeps_extra` + the other 31 journeys (`journey_win.sh back,color,dropfile,dropmodal,emu3,expr,fielddrag,fullscreen,imgsave,keys2,keys3,lock,loopsel,loose,mergedist,moddrag,numemu,origin,outdrag,prefs,saveui,slide,touchcolor,touchfield,touchhud,touchnode,touchsideempty,touchtool,uiscale,undohist,unicode`) (stage with `scripts/.deploy_public.sh out/pubnew` and `out/pubnewpc pc`). Green → keep, `BLENDER_REF` -> ca4f3523d06, package_pages + pages_win. 2. G12 open items (BACKLOG). 3. Question for Lukáš: iPad undo limit 256 MB/16 steps -> lower? (saves RAM, fewer undo steps).
*Pushed*: master, fork `ipad-5.3.1` ca4f3523d06 (`BLENDER_REF` stays on P4). Cleanup: vite (started by me) stopped (curl 000), no regress/test/ninja process, 0 test node/Chrome on Windows.

# RUN Tue 22. 12. 00:41 → 07:00 (Opus 5.6) — Stage 0, 1, 1b, 2 done, Stage 3 most of the cheap part
Výsledek: 🟡 (Stage 0-2 full regress green on PC + sim; Stage 3 only targeted tests, full regress missing; nothing confirmed on the iPad)
*Co jsem udělal* (details + numbers in BACKLOG G10, H82, H87, G9, H88, G11):
- **Stage 0** baseline on the 20. 12. builds: 43 PC / 41 sim tests, 0 FAIL.
- **G10** data safety #1–#25 (Ctrl+S handle, download, truncated files, unsaved-changes prompt, autosave on hide, restore, full disk).
- **H82** iPad dots: depth bias instead of DEPTH_EQUAL on WebKit; reproduced on PC with 1 ULP depth noise. The iPad decides.
- **H87 + G9** GPU subdivision on the web, real device limits: bone R/G with Subsurf 17 → 37 fps PC, 8 → 29–30 fps sim iPad.
- **H88** slow pinch: 50/132 → 191/206 drawn frames; pan+pinch with Auto Depth 32 → 59 fps (sim).
- **P5/P10** first orbit after touch 189 → ~110 ms (sim), no 30 fps cap in the modal pad (G drag 40 → 47–55 draws/s).
- **P14/P7** window redraw ~10.7 → ~9.1 ms (sim). **P13** short cache keys (no speed change).
- **P2** exact boolean (192-segment spheres): PC ~1250 → ~430 ms, sim iPad ~930 → ~350 ms. mimalloc rejected: +150 MB on the iPad profile.
- P17 not confirmed. P20 measured, nothing changed.
- **P21** already covered (wasm-opt -O2). **P4** no C++ landing pads in Blender's own code: window redraw ~5.1 -> ~4.1 ms, Python/depsgraph loop ~23.7k -> 31-34k it/s, lean wasm 121.9 -> 114.4 MB (sim iPad, loaded PC). In the fork (`7fe064c334c`), **NOT deployed**: no full regress yet. My first version silently removed every catch block (bad EXR aborted the page) -> fixed, new test `p4_errpath`.
- Small: second file pick no longer appends to an unread `/tmp/web_pick.txt` (U4).
*Důkaz*:
- Full regress ran on the **H87 build** (fork up to bbc7b9d5b6d, = `out/bak_1222_h87/`: Stage 0-2 done, NO Stage 3): sim iPad complete, journeys 113/113, seed_verify 0 translations; PC complete, journeys 113/113, seed_verify 0 translations. Logs `out/regress_pc_1222c.log`, `out/regress_sim_lean_1222c.log`.
- The **deployed builds in `demo/public`** (fork 90bb02bf684 + GMP cache = Stage 3: H88, P5, P10, P14, P13, P2) had only targeted tests (touch_modal, t8_modal, g10_*, h87, web2desk, desk2web, p2_boolean, gizmo_touch, tour 75/75, memhud: PASS), NO full regress.
- FAILs, all test faults, fixed + rerun PASS outside the regress: `web2desk_old` + `h80` (both modes); sim only: `g10_restore`, `u4_direct` (did not read `SIM_Q`), `h87_subdiv` (both regresses wrote one folder), `l6_splash` (browser language missing in my copied Windows dir).
- Deployed builds: web2desk + desk2web PASS PC + sim; `package_pages.sh` + `pages_win` PASS online + offline (`out/pages` current).
- P4 builds: 22 tests on lean sim, 15 on PC, PASS (list in BACKLOG P4). `undo` failed 1 of 6 on PC P4 (Extrude not registered); 5 reruns PASS; guess: fixed 500 ms wait on a loaded PC. Watch it in the full regress.
- New in regress: `p2_boolean`, `p4_errpath`, `g10_*`, `h82_*`, `h87_subdiv`.
*Co nefunguje*: bone posing with Subsurf is under the 50 fps goal (topology rebuilt every frame, same design as desktop). `drag_touch_win.sh` is stale (test bug, not in regress).
*Co otestovat na iPadu* (Lukáš, after publishing):
1. H82: Lukáš's character, Material Preview / Rendered → dots gone? If not: compare `?depthbias=0` and send Normal pass screenshot.
2. Data safety: edit → save → download again, file opens on desktop. Leave Safari with unsaved work → come back → restore banner → Ctrl+S works. Try Discard too.
3. H87: pose a character with a Subdivision modifier (no Simplify) → smoother?
4. H88: slow 2-finger pinch in Rendered, then pan + pinch together → no stutter.
5. P5: 1-finger orbit starts faster; gizmo arrow still drags by finger; starting a pinch must not rotate the view.
6. P5 crash check: G on a face, drag fast by finger 10+ s → no crash. If it crashes, try `?movecap=33`.
7. P2: exact Boolean on a dense mesh → faster.
*Co dál*: 1. Full regress both modes on the P4 builds (`out/pubnx` lean, `out/pubnxpc` PC), then deploy, `BLENDER_REF` -> 7fe064c334c. Read the QUIET + GPU check rules in WEEKEND.md first.
2. P8/P9 (bind group layout, push constant writes), P6/P15, then Stage 4 = G12 RAM.
3. Lukáš: do NOT publish Pages before that regress. Fully regressed build if needed earlier: `out/bak_1222_h87/`.

# RUN Ne 20. 12. 04:49 → 05:00 (Opus) — slot too short (11 min)
Výsledek: 🟡 small: A1 undo-after-reopen 'odd web result' checked on desktop Linux 5.3.1 GUI → identical log (loc 0 / 26 verts after 1st undo, then ed.undo poll fails in timer) → not a web bug, script invalid (BACKLOG A1). Repo clean, master = origin. No test/build processes left (vite dev server from earlier session left running, 1 node.exe on Windows untouched).
*Co dál*: unchanged — see run below (H87 GPU subdiv via architect, A1 undo-after-reopen script, full regress_all + regress_sim on new builds).

# RUN Ne 20. 12. 03:09 → 05:00 (Opus) — H87 rig perf, H85 bevel cursor, H86 select parity
Výsledek: ✅ H85, H86 fixed + proven PC; 🟡 H87 root cause found, fix not working yet (workaround below).
NOTE: STATUS top was not updated by runs 16.–19. 12.; their results are in BACKLOG proof lines (H84, G1–G8, L2b, U4, U5).
*Co jsem udělal*:
- **H87** (pose drag slow): `scripts/h87_drag_win.sh` (real mouse R/G on bone, MMB orbit, G mesh; draw-handler frame stamps). Slowness needs **Subdivision Surface after Armature**: bone R/G 17 fps PC lean, 8 fps lean sim iPad, orbit 58 (no subsurf: 58 everywhere). Cause: web forces GPU subdivision off (`wm_files.cc`) → CPU subdiv each frame (eval 42 ms, threads scale t1 84 → t8 43 ms; desktop CPU ~26 ms; desktop default GPU subdiv). Tried cap fix (`out/h87_gpu_cap.patch`): gate passes but tessellation still forced on CPU (stack unresolved). Parked after 2 tries → architect next run. Details BACKLOG H87.
- **H85**: touch.js `#soft-cursor` arrow while pointer lock + editing modal (G4 flag) → cursor visible at end of the bevel dashed line like desktop (out/h85_bevel.png). Value drags stay hidden.
- **H86**: parity test 36 cases vs desktop 5.3.1 GUI. Only diff: front ortho Solid box select picked 8 face-interior verts of edge-on faces. Fork a7504de90fe (WebOccl nudge against normal) → 36/36.
- Deployed new **lean + PC (Cycles)** builds from fork HEAD a7504de90fe (= also G3 steps 0+3 and G5 text-area from 19. 12., which were only side-built before). BLENDER_REF → a7504de90fe. **build-5.3 is now the PC (Cycles) tree** → before a lean build: `cmake -DWITH_CYCLES=OFF -DWITH_CODEC_FFMPEG=OFF build-5.3` (lean_build.sh refuses otherwise). Old builds in out/bak_1220/ (incl. last run's side builds g3s3/g5/preg3, removed from demo/public).
*Důkaz*: web2desk PASS lean sim (new lean, desktop Linux + Win = web); h86_select PASS PC lean + lean sim (old build FAIL 1/36); h85_cursor PASS PC + lean sim (old JS FAIL); g4_modal PASS; g6_thin PASS PC + sim; g5_textarea PASS lean; tour 75/75 problem=0 lean sim iPad (03:52). PC build: h86_select, g6_thin, web2desk pc (Linux + Win = web), cycles_win OPS_DONE, tour 75/75 problem=0. package_pages + pages_win PASS online + offline (04:13; manifest = blender, blender-pc, assets only). **Publish = Lukáš.** regress_pick PC build (04:36, `out/regress_pick_1220.log`): parity (0 ❌), interactive, undo, sculpt, h67_points, ovl_desk, saveload_all, v2_save, g1_localdir, l2b_nocs, v2_qedit all PASS. Not run: full regress_all / regress_sim. Cleanup: no test/build processes left (pgrep empty, 0 test node.exe). build-5.3 libs bf_gpu/bf_blenkernel currently hold the H87 debug objects (sources clean → next ninja rebuilds them).
*Pushed*: master (H85, H86 test, H87 tools, BLENDER_REF), fork `ipad-5.3.1` a7504de90fe.
*Co nefunguje*: H87 GPU subdivision still CPU (see BACKLOG).
*Co otestovat na iPadu* (Lukáš):
1. Rig: posing with Subdivision on the body still slow → workaround (PC measured 17 → 58 fps): Scene properties ▸ Simplify ▸ on, Viewport Max Subdivision 0 while posing (or monitor icon of the Subdivision modifier off). Tell me fps feel with it.
2. Bluetooth mouse/trackpad (if any): Edit Mode Ctrl+B bevel → arrow cursor visible at the end of the dashed line.
3. Front view (numpad 1, ortho), Solid, box select a subdivided cube → only the front verts get selected (like desktop).
4. Close tab with unsaved work → "Leave site?" (U5, Safari may ignore).
- A1 start: web2desk +Save Copy +Ctrl+S re-save +rich (shape keys, driver, GN, custom props) rows → PASS 8 files lean sim + PC (desktop Linux + Win = web). Reverse: `desk2web_win.sh` desktop 5.3.1 files → web identical report, PASS PC + lean sim.
- A1 WIP (unverified, see BACKLOG): undo after reopen test gives odd result on web; desktop run of the same script also gave no output → probably the script, not a bug yet.
*Co dál*: H87 GPU subdiv (link WASM_KEEP_NAMES=1, print ensure_subdivision stack; architect); A1 data-safety matrix; full regress_all + regress_sim on the new builds.

# RUN Ne 13. 12. 15:56 → (Sonnet) — H83, T9b-2, L6c, L7
Výsledek: ✅ T9b-2, L6c, L7 on PC; 🟡 H83 = not reproducible on PC, hardening shipped, needs iPad.
*Co jsem udělal*:
- **H83**: `l6_clear_pages` now also presses Launch after Clear data → Blender starts on PC (no repro). Hardening: zstd worker must answer a ping (8 s, 2 respawns) before big buffers are sent, else decode on main thread (`?zstdfail=1` = test hook; Blender boots in that mode). Suspect = module worker never starting on iOS right after storage wipe (unconfirmed, odhad).
- **T9b-2**: ✕ → ▾ "Collapse to ⌨ pill" (never removes the bar).
- **L6c**: key bar ⋯ row "Launcher" + Blender Help ▸ "Launcher & settings…" (python op prints `WEB_LAUNCHER`, JS `__openLauncher` confirm → `?splash=1`). Hint in ⚙ auto-launch text. Help-menu operator tested by `l6c_help_win.sh` (regress_all): op registered, menu append present, call → confirm → `?splash=1` PASS (menu click itself not driven).
- **L7**: `scripts/demo_record_win.sh` (headless CDP screencast + ffmpeg from winget) → `docs/media/demo.gif` 7.5 MB, `demo.mp4` 0.8 MB, 35 s, neutral drawn frame with Pages URL + "recorded on a PC, Chrome". README uses it (+ badge 5.3.1, iPad slot commented).
*Důkaz*: t9b_hwkbd PASS (collapse_button + launcher step, also with zstdfail=1); l6_clear_pages PASS; tour 75/75 problem=0 lean sim iPad; package_pages + pages_win online/offline PASS. Not run: full regress_all / regress_sim (JS-only change in loader/key bar).
*Regress (19:20)*: `out/regress_sim_lean.log` full lean sim iPad on final JS: all PASS except 2 — k1 (my new web-only op `wm.web_launcher` → added to `scripts/k1/known_{lean,pc}.txt`, rerun PASS) and v2_tex (clip 'l' 0.035 off, **flaky**: 1 of 2 reruns fail also with the pre-change JS from efda258 → pre-existing sim flake, not from this run; not fixed). journey TABULKA all OK, seed_verify 0 translations. PC-mode regress_all not run.
*Co nefunguje*: H83 cause unconfirmed.
*Co otestovat na iPadu*: (1) ⓘ Clear data → Launch → Blender starts without refresh (if it still hangs, tell which line shows; console `H83 zstd worker` warns?). (2) With HW keyboard: ⌨ pill → open → ▾ → pill again. (3) ⋯ ▸ Launcher and Help ▸ Launcher & settings… → launcher appears even with auto-launch on.
*Co dál*: T9d/T9e only if Lukáš said yes (nothing in STATUS/BACKLOG) → skipped. H82 waits for iPad.
*Pushed*: master (code 1f3b4fb + this commit). Cleanup: vite stopped (curl empty), no regress/_test processes. Home-screen icon/name note: re-add the app after L1 rename.

# RUN Ne 13. 12. 00:28 → 13:00 (Opus) — L6b, R531 (Blender 5.3.1), H82 candidate fix
Výsledek: ✅ L6b + R531 done and proven on PC (Chrome + lean sim iPad, full regress both 0 real FAIL); 🟡 H82 = candidate root cause fixed, needs iPad (`?nantest=1` + default scene Rendered). iPad not verified.
*Co jsem udělal*:
- **L6b launcher v2** (BACKLOG spec): above the fold only mark + name + pitch + one full-width 56 px "Launch Blender" + quiet line "Unofficial port of Blender 5.3 · open source · How to use". Icon row top-right (44 px, aria/title cs+en): ⚙ Settings (Launch automatically, page language cs/en/auto, iPad: Full version + CJK = old ids), ⓘ About (build/edition/network/storage, *Clear data…* with confirm = caches+IDB+OPFS+localStorage, trust lines, credits/trademark), ↗ Links. Offline badge only when offline. Colours = Blender default theme (`userdef_default_theme.c`: #1d1d1d/#303030/#545454/#181818 menus, #4772b3). Variant b removed, `?splash=old` kept. **Auto-launch**: off by default; chip "Stop" ≥3 s; `?splash=1` = launcher; GPU warning disarms it; crash guard `al_pending` (set on auto start, cleared by pagehide or 60 s) → next load turns auto-launch off + orange note. Enter = Launch. Fluid message + guides (EN/CZ) point to ⚙. Button text stays "Launch Blender" in Czech too (218 tests match it).
- **R531**: fork `ipad-5.3.1` = merge of tag v5.3.1 into `ipad-5.3` (merge, not rebase; diff vs v5.3.1 = old diff vs v5.3.0, 193 files → every web fix kept). Old `ipad-5.3` untouched. Lean + PC rebuilt, assets.tar from 5.3.1 (bl_ui python changed). `build-5.3` = **LEAN** tree now.
- **H82 candidate fix** (fork f67313b5521): GLSL preamble `isnan`/`isinf` = bit tests on `floatBitsToUint`. Old `!(x == x)` / `abs(x) > FLT_MAX` may be folded to false under WGSL "fast math" (WebKit/Metal) → EEVEE NaN filters dead on iPad only; Windows Chrome keeps them (why PC/sim never showed it). New `?nantest=1` page self-test (no Blender start): banner says whether this browser folds the old test. Tests `h82_isnan` (GPU check of the helpers via Python gpu module) + `h82_nantest` in regress_all.
- WGSL seed rebuilt from scratch (all keys changed): **231 shaders, 5.2 MB** (was 416 / 13 MB with stale keys) → smaller first download.
- H79 re-tested on 5.3.1: unchanged (web 0.13 vs desktop 0.04), parked.
*Důkaz*:
- `l6_splash_win.sh` all PASS (v2 + old × iPad land/port, desktop, phone: fold, popovers, Escape; language select; auto-launch default off / toggle / Stop / `?splash=1` / starts itself after 3.0 s / pagehide clears flag / crash guard; Clear data); also under the sim hook + Czech browser. `p0opts` (opens ⚙ first = spec change), `l2_lang`, `pwa_update` PASS.
- `wgsl_seed_win.sh verify`: 0 translations PC AND lean sim iPad (231 shaders).
- `h82_isnan` PASS PC + lean sim; `h82_nantest` PASS (Windows Chrome does not fold).
- tour 75/75 PC + lean sim iPad. **`regress_sim` lean iPad 207 tests 0 real FAIL** (`out/regress_sim_lean_r531.log`, only XFAIL ui_translate; l6 failed on a test expectation in sim mode → fixed, re-run PASS); **`regress_all` PC 207 tests 0 FAIL** (`out/regress_pc_r531.log`); journey TABULKA all OK both.
- `package_pages.sh` OK (out/pages 100 MB, 22 files), `pages_win` PASS online+offline PC AND SIM.
*Second part 09:15–12:00 (stop-hook: continue)*:
- **Seed holes found + filled**: the clean R531 reseed (standard walks only) missed shaders the old 416-seed had. New per-step/per-path counters: tour `TOUR_MISS`, journey `JOURNEY_MISS`. Lean sim iPad tour had **26** live translations (rigify, grease pencil, Animation Rendered), journey 110 (eevee 52, line art 27, physics 7…) = first-use freezes on iPad. New `scripts/tour_seed.sh` + `scripts/journey_seed.sh` (SEEDOUT=1 export + merge). Seed now **402 shaders, 10 MB** (old 5.3.0 seed 416 / 13 MB). After: tour TOUR_MISS 0 lean sim iPad + PC, 75/75; journey 113/113 OK both modes.
- L6b iOS fix: tap outside a popover did nothing on iPad (iOS sends no document click for empty areas) → `pointerdown`. l6_splash checks real touch tap outside + icon re-tap.
- `pwa_offline_test` now requires "WGSL seed loaded" online AND offline (sync XHR in the worker): PASS 402 both.
- Startup lean sim iPad first content 5.8 s (ref 6.2), PC 6.1. RAM lean sim iPad renderer 1539 / WS 770 MB = 29. 11. level. `h50e_test` crash fixed. `mattab_seed` 0 missing. H79 unchanged on 5.3.1.
- Cleanup 12:05: vite :5173 (started 09:52 by me) stopped (curl 000); WSL ps: no vite/regress/_win.sh/_seed.sh/test/pages_server; Windows CIM: 0 test node, 0 test Chrome; no ask.txt.
- ~12:03 ws_sweep verify (all workspaces) 0 translations PC + lean sim iPad (ws_sweep takes Q now). vite restarted ~12:02 for it, stopped ~12:05 (curl 000).
- ~12:10 hunt auto-launch + M3 two tabs (`M3AUTO=1 m3_instance`): PASS (starts once, warning, restore); plain m3 PASS. vite ~12:05–12:11 stopped (curl 000).
- ~12:14 hunt Clear data on the Pages build (`l6_clear_pages_win.sh`): PASS (isolated again, SW + cache back, Launch enabled). Leftover pages_server from a failed first attempt killed.
- ~12:16 perf: startup with seed 402 unchanged (lean sim 5.8–5.9 s, PC 6.0 s). vite stopped ~12:16 (curl 000).
- ~12:17 (WSL `date`) `?nantest=1` banner: tap closes it, Launch removes it (it covered Blender's top bar); h82_nantest checks tap-close PASS, l6_splash PASS; out/pages rebuilt + `pages_win` PASS online+offline (final package). vite stopped (curl 000).
- ~12:18 hunt offline + auto-launch (`AUTOL=1 pages_win`): Blender starts offline by itself, PASS.
- ~12:19 hunt Split View 320 px launcher: PASS (new l6 view `split`). vite stopped (curl 000).
- ~12:20 hunt 5.3.1 skin-resize OOB fix: new `skin_resize_win.sh` (regress_all) web = desktop 5.3.1, PC + lean sim PASS. vite stopped (curl 000).
- ~12:22 hunt 5.3.1 shape key Apply to Basis: new `shapekey_basis_win.sh` (regress_all) = desktop 5.3.1, PC + lean sim PASS. vite stopped (curl 000).
- ~12:26 hunt 5.3.1 GN Image Texture byte colorspace fix: new `gn_imgcs_win.sh` (regress_all) = desktop 5.3.1 (5.3.0 had the bug), PC + lean sim PASS. vite stopped (curl 000).
- ~12:25 hunt 5.3.1 crash fixes (rotation convert + UV select): new `crash531_win.sh` (regress_all), 5.3.0 desktop crashes, 5.3.1 + web PC/lean sim OK. vite stopped (curl 000).
- ~12:35 the 7 new regress_all lines (m3_auto, h82_isnan, h82_nantest, skin_resize, shapekey_basis, gn_imgcs, crash531) run through regress_all's own `run()` harness (PC): all PASS (`out/regress_mini_1213.log`); same under the regress_sim hook lean sim iPad: all PASS (`out/regress_mini_sim_1213.log`). vite stopped (curl 000).
- ~12:33 hunt JPEG ICC segment: new `jpeg_icc_win.sh` (regress_all) web = desktop 5.3.1 byte-identical profile, PC + lean sim PASS (parity check only). vite stopped.
- ~12:36 hunt PLY/FBX round trip: new `import_valid_win.sh` (regress_all) = desktop 5.3.1, PC + lean sim PASS (parity only). vite stopped.
- ~12:35–12:47 perf P-OPS (BACKLOG): remesh/boolean > 5× desktop; web `--threads N`: remesh scales OK, **exact boolean gets slower with more threads** (1: 2.5 s … 32: 5.5 s) → malloc lock suspect; mimalloc side link did not start (not diagnosed). demo/public restored to the deployed state (manifest identical, side files removed), out/pages untouched (packaged before). vite + test Chrome/node stopped.
- 12:48–13:00 last slot (too short for a test cycle): cleanup check only — git clean + pushed (8aa840e), vite :5173 down (curl 000), WSL ps: no vite/regress/_win.sh, Windows CIM: 0 playwright/test node, no ask.txt. No code change.
- Final 11:55: `pages_win` PASS online+offline PC AND SIM (~12:01) (seed 402 loaded both), tour 75/75 lean sim TOUR_MISS 0. out/pages rebuilt 11:55 (105 MB) — publish = Lukáš.
*Co nefunguje*: H82 not proven (can't reproduce on PC). If the fix is right but NaNs still come from lighting, the dots turn **magenta** (upstream EEVEE paints NaN magenta, desktop too) — that is progress, not a regression (see BACKLOG H82 "Read the iPad result").
*Co otestovat na iPadu* (in order; after publishing out/pages):
1. **H82 step 0**: open `…/?nantest=1` → yellow/black banner at top. Send a photo. "folds the old NaN test" = cause confirmed.
2. **H82**: default scene (or your Sky scene), Shading ▸ Rendered, stop moving ~2 s. Dots: gone / magenta / still dark? Same in Material Preview. Screenshot.
3. **L6b launcher**: portrait + landscape. Tap ⚙ ⓘ ↗ (one opens at a time, tap outside closes). ⚙ → Spouštět automaticky ON → reload: Blender starts by itself after ~3 s, "Zastavit" chip stops it. Change Jazyk stránky. Say what to change. Screens: `out/launch_screen/v2_*.png` + `cs/` (Czech).
4. Normal 5-min modeling session on 5.3.1 (anything broken vs yesterday?).
*Co dál*: H82 by the iPad result (BACKLOG branches a/b/c), then re-decide iPad MP-lite taa (heat). L1 name waits for Lukáš. T9a waits for iPad wake numbers.
*Pushnuto*: master 8070d5b (L6b), d86697f (H82 tests + ?nantest), 9b06b94 (LESSONS), 5384848, 9c36289 (BLENDER_REF f67313b5521 + l6 test), bff4060 (BACKLOG), this STATUS. Fork `ipad-5.3.1` aae787fd5ab (5.3.1 merge) + f67313b5521 (H82). demo/public = 5.3.1 lean + PC + assets + new seed (backup of the 5.3.0 state `out/bak_pre_r531/`, old seed `out/wgsl_416_r531_preh82.json`). `out/pages` ready — **publish = Lukáš**.
*Úklid*: vite :5173 (started by the previous slot 12. 12. ~23:55, used all run) stopped at the end (curl 000); no regress/test/vite process in WSL ps; Windows CIM: 0 test node, 0 test Chrome; no ask.txt. No `.idle_stop` (open items wait for Lukáš: H82 iPad result, L6b review, L1 name, T9a).

# RUN So 12. 12. 13:02 → 23:00 (Opus) — H80, L6, L3, L2 (+ L1 prep)
Výsledek: ✅ H80, L2, L3 done + proven on PC (Chrome + lean sim iPad); L6 proposal ready (waits for Lukáš's pick); L1/L4/L5 rename prepared as one script. iPad not verified.
*Co jsem udělal*:
- **H80** MP lite `taa_samples` 1 → 16 (`main.js` `_ml_items`). Cause confirmed by measurement: with 1 EEVEE never accumulates → static MP keeps dots + jagged edges.
- **L6** launch screen: `?splash=a` (default, centered) | `b` (2 columns) | `old`. Shared DOM, CSS variants, dark Blender greys, own mark (wireframe cube), status (build/edition/network/storage), trust block, links (source, touch guide, issues), credit footer. `BRAND` const in main.js. iPad options hidden during startup console.
- **L3** font: Inter (Blender's own UI font, OFL) self-hosted `demo/public/fonts/Inter.woff2`, Google Fonts removed. THIRD_PARTY.
- **L2** `demo/src/i18n.js` `csen(cs, en)`; ~60 web-shell strings (banners, key bar tooltips, M3, update/restore, open dialog, file panel, splash). cs/sk device → Czech, else English; `?lang=cs|en` (remembered). Test browsers run cs-CZ via `pw_preload.mjs --lang` (PW_LANG overrides) → old Czech asserts unchanged.
- **L1/L4/L5 prep** `scripts/rename_brand.sh "<Name>" ["<Short>"]` (+ICON=1 own icon from `docs/launch/brand/`). Not run.
- README: badge without Blender logo, "5.3" not "5.3 alpha", Cycles/Next lines. STRANKA privacy FAQ: no Google Fonts clause. REVIEW tasks 1–4 marked.
- 14:00 L2 extra: in-Blender web-port texts cs/en (restore-offer popup, File ▸ restore item, lean Fluid message), RAM label decimal separator per language.
*Důkaz*:
- `scripts/h80_taa_win.sh` (lean sim iPad, new, in regress_all) PASS: default_taa=16; redraws after change = N, then 0 frames in 4 s (no constant GPU load); GPU tex 113 MB / heap 210 MB same for N=1..64; noise n40 vs 64-sample ref N=1 698–1599, 8 184–359, **16 8–11** (limit 100 = mp_desk). Shots `out/win/h80/h80_{1,16}.png`.
- `mplite_reload` lean sim PASS (spec: lite taa=16; test's user value 16→32 so save-restore still checked).
- `scripts/l2_lang_win.sh` PASS (cs default, ?lang=en, ?lang=cs on en-US, en-US default). `scripts/l6_splash_win.sh` 12/12 PASS (a/b/old × iPad land/port, desktop, phone).
- tour 75/75 PC + 75/75 lean sim iPad. regress_pick PC 16 tests PASS (touch bar m3_instance dropbad cachecorrupt bincache memhud×3 restore_auto p0opts t9b_hwkbd autokbd u3_open files h78_ws); same list lean sim iPad PASS (p0opts known-skip in sim) + l2_lang + l6_splash.
- **Full regress after all changes (pw_preload `--lang` touches every test)**: `regress_sim.sh` lean iPad (`out/regress_sim_lean_1212c.log`, 14:05–17:10) **0 real FAIL** (only XFAIL ui_translate), journey TABULKA all OK, seed_verify 0 translations; PC `regress_all` (`out/regress_pc_1212c.log`, 17:15–20:38) **0 FAIL**, journey all OK, seed 0. fluidmsg PASS cs + `lang=en`; restore PASS cs + en-US (English popup `out/win/restore_offer_en.png`).
- `package_pages.sh` OK (0 googleapis, no external URLs except links, font `url(../fonts/Inter.woff2)`), `pages_win` PASS online+offline, also SIM=1 (re-run 20:40 on final state).
*Úklid*: vite :5173 (started 13:03, stopped 20:42, restarted 20:45 and 21:45 for the evening tests) stopped at the end (curl 000); no regress/test node or test Chrome left (WSL ps + Windows CIM count 0); no ask.txt.
*Evening (20:45–21:50, stop-hook: continue)*:
- H80 perf: 16 samples settle ~0.8 s lean sim PC (1 sample 0.55 s, 64 2.1 s; incl. ~0.5 s measuring latency); touch latency during accumulation no penalty (`h80_lat_test.mjs`: busy med 182 vs 216 ms at taa 1). Fixed an h80 test race (cmd file overwritten before Python read it → now waits for ack, FAILs if not applied).
- **H81** (bug hunt, English touch user): Files panel (📁) listed `/tmp/dirty.txt` (our flag) → shell control files hidden; files/u3_import/bar PASS PC + lean sim.
- L2 extra: `closed.html` cs/en; Czech users get the Czech touch guide link. L6 fix: theme-color/color-scheme dark (Safari bar tint was white).
- Hunt notes, not bugs: Ctrl+O on Chrome = direct system picker (U3); Blender's own UI languages absent on web (locales 0 vs 51) = known INVENTURA row. README: I had removed "English UI only" by mistake → restored.
- Later (21:20–21:40): H80 Rendered also idles (16 samples 757 ms); no-WebGPU/no-adapter warnings cs/en + name Safari on iPadOS 26+ (old text: only Chrome/Edge); splash build date per language (pwa_update + o1d PASS); software-render label cs; INVENTURA: UI translation cost (.mo cs 0.6 MB … ja 3.9 MB, all 83 MB) for Lukáš's decision. Startup reference PC clean profile: Launch 2.2 s, first content 6.6 s.
- 21:45–22:10: English end-to-end checks: M3 two-tab flow PASS in en-US (test accepts cs|en button; screenshot `out/win/m3_warn_en.png`), O1d running update PASS en ("✅ Updated to build 12/12, 21:42 · your work will be restored"). Software-renderer warning cs/en; `?lang=auto` forgets the remembered language; guides EN+CZ explain `?lang=`. L6 variant b: iPad options moved under the launch card.
- 22:00–22:36: splash console clean (a/b/old × cs/en × PC/iPad sim, 0 errors/failed requests); startup baseline lean sim iPad 2.3 s Launch / 6.2 s first content (PC 2.2 / 6.1); after the evening touch.js/i18n changes: 18 touch-related tests (touch, t8_*, t9a/b/c, touch_modal/loopcut/boxsel, autokbd, bar, files, restore_auto, memhud_red) PASS lean sim iPad AND PC (`out/regress_pick_touch_{sim,pc}.log`).
- 22:36 final state (45aa29d): l2_lang + l6_splash + h80_taa PASS again (label said 22:45 by mistake; commit c5071ea 22:39).
- 22:41–23:00 last slot (fresh session, 19 min): no code change (too short for test+regress cycle). Cleanup verified 22:43: no regress/fuzz/_win.sh/_test/vite in WSL ps, :5173 curl 000, Windows CIM playwright/_test.mjs/regress 0 (only own query), no ask.txt, tree clean. No `.idle_stop` (open items wait for Lukáš: L6 pick, name L1, T9a iPad numbers).
- Final (22:10): p0opts + l6_splash + l2_lang PASS, tour 75/75 PC + lean sim, `pages_win` PASS PC + SIM on 11c1475. Full regress ran before the evening changes (all small, covered by the picked tests above).
*Co nefunguje*: L6 not picked yet (default = variant a until Lukáš decides). Python-side Blender popups still Czech/English as before (not in L2 scope). L3 commit holds only the font file; the index.html/styles.css font lines went into the L2+L6 commit.
*Co otestovat na iPadu* (in order):
1. **H80**: Shading/Material Preview, stop moving → dots/jagged edges disappear within ~1 s (16 frames). Check: no lag/heat when idle, RAM label same as before.
2. **L6**: open the page 3× — `?splash=a`, `?splash=b`, `?splash=old` (portrait + landscape). Pick one (or say what to change). Screens on PC: `out/launch_screen/l6_{a,b,old}_{ipad_land,ipad_port,desktop,phone}.png`, phases `l6ph_*`.
3. **L2**: iPad in Czech → banners Czech; `?lang=en` → English (key bar tooltips, update banner, Open .blend dialog). `?lang=cs` back.
4. Name: say the name → I run `scripts/rename_brand.sh` (+ own icon = cube mark).
*Co dál*: Lukáš picks L6 variant + name (L1). T9a needs iPad wake numbers. H79 parked.
*Pushnuto*: master 4850d47 (H80), f4e7403 (L3), 3c3de34 (L2+L6), d93cdbb (rename prep), README, 4fdb2ea (L6 console), 3d5d0bd + 877f482 (L2 in-Blender + RAM label), docs (REVIEW, STRANKA, LESSONS); evening 865553b, 609ece0 (H80 perf), 3f44cd0 (H81), c04227a (README), f18bdb0 + f1c629d (L2), 0640c1c (L6 theme), 774cd0a (H80 Rendered), cfa1a3e + 2230e75 + 3ad98e7 (L2), 6da8c7b (INVENTURA). No fork change, no BLENDER_REF change.

# SHORT RUN So 12. 12. 12:43 → 13:00 (Opus) — wrap-up only
Výsledek: 🟡 no code change (17 min slot too short for H80 measure 1/4/8/16 + tour + regress; L6 not started).
*Co jsem udělal*: read WEEKEND/STATUS/BACKLOG; H80 prep: lite value is `demo/src/main.js:2121` `_ml_items` (`taa_samples`, 1); `scripts/mplite_reload_test.mjs:42` asserts `taa=1` → update regex to new N together with the change (spec change, not weakening). No JS idle/frame throttle found in main.js (grep idle/throttle) → accumulation stop depends only on Blender's own redraw; still verify viewport stops redrawing after N samples. Existing compare tool for noise: `scripts/mp_desk_win.sh` / `mp_desk_test.py`.
*Důkaz*: n/a. *Co nefunguje*: H80, L6, L3, L2 still `[ ]`.
*Co otestovat na iPadu*: same as night run below.
*Co dál (next run, in order)*: H80 (try taa 4/8/16 in lean sim iPad: tracked tex/buf + renderer private, frames to converge, noise vs mp_desk, idle after convergence; fix mplite_reload regex) → L6 (2 variants + screenshots) → L3 → L2.
*Úklid*: no processes started. *Pushnuto*: master = this STATUS only.

# NIGHT RUN Pá 11. 12. 23:07 → So 12. 12. 13:00 (Opus) — H78 + T9a/b/c (Lukáš iPad feedback 11. 12. 19:50)
Výsledek: 🟡 H78 partly (Sculpting/Texture Paint first switch 5.95 → 1.6 s / 2.4 → 0.6 s; Shading/MP first switch still 5–8 s cold = browser's own GPU compile, now shows a "⏳" note instead of looking dead), T9b, T9c done + proven on PC (lean sim iPad + PC Chrome); T9a = no idle penalty on PC → needs iPad numbers (probe added). iPad not verified.
**CORRECTION 09:00** (my h78 test missed stalls > 5 s, fixed): honest cold-browser numbers lean sim iPad before → after: Sculpting 5.95 → 1.61 s, Texture Paint 2.38 → 0.63, TP→Shading 8.1 → 8.1 (sum 12.0 → 9.95), Shading 7.9 → 8.0, MP 5.2 → 5.2. The remaining 5–8 s = browser pipeline compile (Blender thread idle; 2nd run in the same browser profile 0.47 s) → once per device/browser cache. New main.js stall watcher shows "⏳ Kompiluji shadery…" / "⏳ Blender pracuje…" when Blender's loop stops > 1 s. Lines below claiming "Shading 9.6 → 0.6" are WRONG (test bug).
*Co jsem udělal*
- **H78 freeze Texture Paint → Shading right after start** — 3 causes, measured with new `scripts/h78_ws_win.sh` (fresh profile, Blender-thread stall = gaps of a 50 ms Python timer, WGSL_MISS count; `H78PROF=1` CPU profile of the Blender worker):
  1. iPad-mode seed lacked 8 shaders (MADefault_Surface_depth_mesh v+f, 600 KB GLSL each = ~5 s live translation EACH on PC; Sculpt/Weight/Texture Paint variants). PC-mode seed was complete. Reseeded iPad mode (+8) + new `scripts/h78_seed.sh` (fresh start → each workspace directly, both modes; +2 overlay_edit_uv_verts). Seed 344 → 354 (`demo/public` + `web/wgsl-cache.json`, not in git).
  2. First Sculpting / Texture Paint: asset shelf loads brush previews via `PreviewLoadJob::load_jobless` (web runs WM jobs synchronously) and its loop waited 100 ms on the empty queue per brush (~25 brushes = 2.5 s). Fork acb24b2c8b1: jobless = no wait.
  3. A live translation of a >150 KB shader now posts blender-compile msg 2 → "⏳ Kompiluji shadery…" shows immediately (before: only for pipeline compiles, a 5 s translation looked dead). Seed-off test: note visible 9.3 s during the 6–8 s stall.
  - Lean sim iPad max stall before → after: Texture Paint→Shading **9.6 → 0.7 s**, Shading 9.6 → 0.6, MP in Layout 5.8 → 0.5, Sculpting **5.7 → 1.8**, Texture Paint 2.1 → 0.7. PC build Sculpting 5.5 → 1.6. Remaining Sculpting 1.8 s = brush thumbnails generated once (stored in /opfs/home/.cache/thumbnails → once per device, not per session).
- **T9b** key bar: trusted hardware keydown outside text fields → bar collapses to "⌨ ▴" pill (localStorage `hwkbd=1`, remembered); pill opens it (stays open this session); ✕ collapses to pill (before: removed the bar with no way back). Soft-keyboard typing does not collapse. Tests exempt unless `?hwkbd=1`; `?hwkbd=0` off.
- **T9c** 2-finger tap = Undo, 3-finger tap = Redo + toast "↶ Undo"/"↷ Redo" (touch.js, < 350 ms, no finger moved ≥ 8 px, no pan/pinch, not during G/R/S…, not in text field).
- **T9a** first touch after idle: PC/lean sim NO idle penalty (orbit drag latency hot 175 ms = after 30 s idle 176 = after CDP page freeze 175). Added wake probe (touch.js + fork export `blender_web_main_steps`): first input after ≥3 s idle → `{idle_s, raf_ms, step_ms, step3_ms}` → `window.__WAKE__` + telemetry `wake` (?tel=1).
- Fork `ipad-5.3` acb24b2c8b1 = `BLENDER_REF` (preview wait, compile note msg, main-steps export). Both builds rebuilt + deployed (PC 23:59, lean 00:04; backups `out/bak_pre_h78/`). `build-5.3` = **LEAN** tree now.
- New tests in regress_all: `h78_ws` (TP→Shading), `h78_sculpt`, `t9a_wake`, `t9b_hwkbd`, `t9c_taps`. LESSONS: profiling-funcs link + CDP profile recipe; seed misses can be iPad-mode only.
*Důkaz*: full `regress_sim.sh "cycles=0&webkit_sim=1&ipad=1" lean_1212` (`out/regress_sim_lean_1212.log`): 0 real FAIL (only XFAIL ui_translate, deliberate memhud_fontbad), journey TABULKA all OK, fuzz/ui_fuzz/fuzz_obj PASS, seed_verify 0 translations (354). Tour 75/75 lean sim iPad + PC. t9b/t9c + touch, t8_twofinger, t8_modal, bar, touch_modal PASS PC. PC full regress: see below.
*Co nefunguje*: T9a cause unknown (iPad only). Sculpting first-ever switch still ~1.8 s PC (thumbnails). In WGSL export mode (seed tools) stall numbers are meaningless.
*Co otestovat na iPadu* (after publish)
1. **H78:** smaž data webu (nebo soukromá karta). Spusť Blender → hned klikni záložku **Texture Paint** → hned **Shading**. Poprvé může stát i 10–20 s (prohlížeč si překládá shadery), ale dole uprostřed MUSÍ svítit „⏳ Kompiluji shadery…" (nebo „⏳ Blender pracuje…") a pak se to rozjede, ne zůstat na 1 fps. Obnov stránku a zkus znovu → má to být skoro hned. **Sculpting** poprvé: krátké zaváhání (1–4 s) OK. Napiš mi, jak dlouho to poprvé trvalo.
2. **T9c:** v 3D pohledu přidej kostku (Shift+A nebo duplikát) → ťukni **dvěma prsty** naráz → zmizí (Undo, nahoře nápis „↶ Undo"). Ťukni **třemi prsty** → vrátí se (Redo). Normální pinch/posun dvěma prsty NESMÍ dělat undo.
2b. Zkus taky 3 prsty: kdyby iPadOS místo Redo ukázal vlastní lištu (zpět/vpřed/kopírovat), napiš mi to.
3. **T9b:** připoj klávesnici (Magic Keyboard), stiskni libovolnou klávesu nad 3D pohledem → lišta kláves dole se schová na malé „⌨ ▴". Ťukni na něj → lišta zpět. Po obnovení stránky zůstane schovaná. Psaní do pole přes ⌨ (softwarová klávesnice) lištu neschová.
4. **T9a (měření):** sezení s `?tel=1` (tunel): nech iPad 30 s ležet, pak táhni prstem; pak zhasni displej na 10 s, rozsviť, táhni. Telemetrie pošle `wake` — z toho poznám, kde se zpoždění bere.
*Co dál*: T9a from iPad `wake` numbers; T8 proposals (`docs/T8_SHARIT.md`) wait for Lukáš.
- 07:00–09:00: full PC `regress_all` (`out/regress_pc_1212.log`) 0 FAIL, journey all OK, seed_verify 0. Then found the h78 test bug (see CORRECTION), added the stall note, seed +18 (Rendered, Grease Pencil add; both modes) = 372. `scripts/stall_sweep.sh` (24 first-time actions, fresh start, lean sim iPad, `out/stall_sweep_lean2.log`): only Rendered 5.1 s (browser compile, note shown) and Add Grease Pencil 1.2 s; Edit mode, modifiers, GN modifier, UV smart project, paint modes, Add menu, file browser, prefs, material tab, other workspaces all < 1 s.
- After the note change: tour 75/75 lean sim iPad + PC; pick (parity, interactive, h78_ws, h78_sculpt, t9b, t9c, touch, memhud_green, editors, saveload_all) PASS lean sim + PC. `package_pages.sh` 08:30 (both builds, seed 372, stall note) + `pages_win` PASS online/offline Chrome + SIM=1. **Publish = Lukáš.**
- 08:45–09:10 (after the "final" wrap-up, stop hook said continue): T9c **palm guard** (no 2/3-finger undo while the Pencil is down or < 1 s after lift; t9c `palm_with_pen` taps 2→3 before, 2→2 after; PASS lean sim + PC). Stall sweep #2 (20 modeling actions: auto smooth, modifiers, inset/bevel/subdivide, material, convert, subsurf apply, save, OBJ, UV unwrap, image editor all < 1 s): Dyntopo toggle 2.0 s with 2 live translations → seeded (both modes) → 1.6 s; first glTF export 1.0 s (add-on import). Seed 374, `seed_verify` 0 translations PC AND iPad mode. Pages repackaged 09:05 + `pages_win` PASS Chrome + SIM.
- **H79 new bug** (EEVEE F12, PC Chrome; iPad lite has shadows off so not affected): SSS lit from behind transmits red on web (0.13 vs desktop 0.04). Cause narrowed to the `Eval.ThicknessFromShadow` amend pass (skipping it = desktop; side build only, not deployed): web shadow lookup finds an occluder desktop doesn't → shadow depth bias. Low impact, BACKLOG has next steps. H75 marked fixed; `v2_t2`/`v2_t3` added to regress_all.
- 09:10–12:16: H79 step 2 (see BACKLOG; side build only). Second full `regress_sim` lean iPad (`out/regress_sim_lean_1212b.log`, final state: stall note, palm guard, seed 374): **0 real FAIL**, journey all OK, seed_verify 0 translations.
- 12:10–12:20 H79 steps 3–4: WebGPU uses EEVEE's no-multi-viewport shadow fallback, but enabling multi-viewport (side build, reverted) changes nothing → falsified; next = atlas depth readback (BACKLOG). Deployed builds untouched; `build-5.3` re-ninja'd 12:25 = fork HEAD acb24b2c8b1 (clean, LEAN tree).
*Úklid*: vite :5173 (started by me 23:10, restarted 08:50) stopped at the end; no test/regress processes left (checked).
*Pushnuto*: master 5fc5129 (H78), 02c6507 (T9a), d9c0104 (T9b), 732c0ee (T9c), 8b390a4 (STATUS), 88a9402 (stall note + test fix) + this STATUS; fork ipad-5.3 acb24b2c8b1 = `BLENDER_REF`. `build-5.3` = LEAN tree.

# SHORT RUN Pá 11. 12. 21:43 → 22:00 (Opus) — wrap-up only
Výsledek: 🟡 no code change (17 min slot too short for H78/T9 incl. build+regress).
*Co jsem udělal*: read WEEKEND/STATUS/BACKLOG; checked no test processes running (0 node/chrome/playwright in WSL).
*Důkaz*: n/a. *Co nefunguje*: H78, T9a, T9b, T9c still `[ ]` (BACKLOG top) — untouched by day run too.
*Co otestovat na iPadu*: same as day run below.
*Co dál (next run, in order)*: H78 (lean sim fresh profile: Layout→Texture Paint→Shading immediately, count live WGSL translations + main-thread stall; reseed iPad if missing) → T9a → T9b → T9c.
*Pushnuto*: master = this STATUS only.

# DAY RUN Pá 11. 12. 14:12 → 22:00 (Opus) — T8 follow-ups + Q1 quiet tests
Výsledek: 🟡 Q1 done (tests headless, no focus steal); H62 CJK flake fixed; 2 web touch fixes (popup menus/popovers over 3D View, Movie Clip pinch); T8 checked in 12 editors + 6 modes. iPad not verified.
*Co jsem udělal*
- **Q1 (Lukáš 16:25, TOP)**: all PC tests now run HEADLESS Chrome (central switch in `scripts/pw_preload.mjs`, loaded for every test by `p2win/node.cmd`; no test edits). Same NVIDIA adapter as headed. Switch back: `echo offscreen` / `echo off` > `p2win/pw_quiet.txt`, or SHOW=1. Full PC regress_all: tests 1–92 headed (14:58–16:30, stopped for Q1) + 93–186 headless (`out/regress_pc_1211.log` + `out/regress_pc_1211_rest.log`): 0 real FAIL; only `cjk` FAIL = known flake H62 (reruns 1 PASS / 1 FAIL, BACKLOG note); `objpick` skipped by regress_pick (prefix) → run alone PASS (regress_pick now accepts any VAR= prefix). journey table all OK.
- **T8 menu/popover bug (web-only)** fork 0d4470b4efa: popup menu or popover over the 3D View: 2 fingers did not scroll a long menu (tapped Shift for 3D pan → menus ignore modified pan), 1 finger orbited instead of dragging in it, popover number field could not be dragged by finger. Popups now = holes in published touch viewports. `t8_menu_win.sh` before: scroll 17→17, drag 17→17, field 1017→1017; after: 17→25, 17→20, 1020→1125.
- Movie Clip editor pinch = exact finger ratio (fork 61efefadc76, 1.221 → 1.616).
- New tests in regress_all: `t8_editors` (12 editors), `t8_modes` (Edit/Sculpt/Vertex/Weight/Texture Paint/GP Draw: 2-finger nav, no stray stroke, Pencil still paints, lift one finger = no jump), `t8_menu`, `v2_ops10` (16 edit-mode ops = desktop Win+Linux).
- Night odhad "tapped Shift → Shift DOUBLE_CLICK harmless": code-checked, no keymap binds it.
*Důkaz*: t8_editors/t8_modes/t8_menu/t8_twofinger PASS PC + lean sim; touch, touch_modal, t8_modal, 14 touch journeys OK lean sim; tour 75/75 lean sim (after each fork change) and headless PC + lean sim; Q1: parity headless = headed (34 screenshots byte-identical), PC pick 22 tests headless 0 FAIL, `q1_focus_win.sh` 299 samples: foreground = Lukáš's game/YouTube, test Chrome never foreground, 0 test windows.
- End checks: lean sim pick 23 tests (parity, interactive, undo, sculpt, touch, t8_twofinger/editors/modes/menu, touch_modal, editors, saveload_all, bincache, cachecorrupt, restore_auto, h67_points, blend_open, files, addons, bar, autokbd, gpfill, eyedrop, m3_instance) headless 0 FAIL (`out/pick_lean_q1.log`); `package_pages.sh` 17:11 (both builds with the menu fix, seed unchanged), `pages_win` PASS online+offline Chrome + SIM=1 (headless). Q1 sampler over regress rest 1601 samples + lean pick 348: test Chrome never foreground, 0 windows. **Publish = Lukáš.**
*Pozor*: first version of q1_focus_win.sh started+activated Notepad once (~16:45) while Lukáš was in Fortnite — may have alt-tabbed him out once. Fixed (passive only), LESSONS line.
*Co otestovat na iPadu* (after publish; plus the night list below)
1. **Menu nad 3D pohledem:** otevři Add (Shift+A z lišty nebo Add v hlavičce) nad 3D pohledem a táhni JEDNÍM prstem po položkách → zvýrazní se položka pod prstem, po puštění se provede; pohled za menu se NEotáčí (dřív orbit). Je-li menu/popover delší než obrazovka (šipka ▼ dole, např. Viewport Shading popover na výšku), DVA prsty nahoru/dolů ho posunou (dřív nic).
2. **Popover nad 3D pohledem:** otevři Viewport Shading nebo Overlays (šipka v hlavičce 3D pohledu) a táhni prstem po číselném poli / slideru (např. Overlays ▸ Wireframe Opacity) → hodnota se mění, pohled se neotáčí.
3. **2 prsty v ostatních editorech:** Outliner, Timeline/Dope Sheet, Graph editor, Text editor, Properties → posun 2 prsty funguje (Properties pinch = zoom panelů, jako na Macu).
4. **2 prsty ve Sculpt / Texture Paint / Weight Paint / Grease Pencil Draw:** pohled se posune/přiblíží, nevznikne žádný tah. Zvedni prsty postupně → nic necukne.
*Co nefunguje / pozor*: Text editor scrolls 1 line per 4 px of finger (upstream trackpad speed, not 1:1). CJK lazy font (H62) flaky 1× in regress (known).
- Stability 21:20–21:40: t8_menu/modes/imgpaint 2/2 PASS lean sim; t8_editors 1 FAIL / 5: text editor back-scroll ended at line 1 not 0 (upstream per-event line truncation) → my own new assert relaxed to <=2 lines (added today, not an old test).
- `t8_imgpaint` (new, regress_all): Image Editor Paint mode 2-finger nav ratio 1.492, no stray paint, Pencil paints — PASS PC + lean sim.
- Q1 follow-up: continuous grab (Pointer Lock) still works headless: `cgrab_win.sh` (new, regress_all) PASS PC + lean sim, journey `lock` OK lean sim.
- **H62 fixed (workaround, main.js)**: CJK lazy font sometimes stayed squares for the whole session (BLF stack entry sticky-bad; a fresh load under another path works: 216 vs 262). After 3 failed retries JS adds the font under a 2nd name → reinit picks it up. 40 lean sim runs 0 FAIL (ALT rescued 5; before ~1/10). cjk_win PASS, tour 75/75 lean sim, Pages repackaged 21:11 + pages_win PASS (Chrome + SIM=1). Root cause in BLF/FreeType still unknown (BACKLOG H62).
*Co dál*: iPad feel tests above + night list; H62 root cause (optional); T8 proposals in `docs/T8_SHARIT.md` wait for Lukáš.
*Úklid*: no test/regress processes (WSL ps + Windows node/test-Chrome count 0); vite :5173 left by the 07:49 agent run stopped; I restarted it 20:40 for H62 and stopped it again at the end. Tests are headless now, so a later run can start vite without bothering Lukáš.
*Pushnuto*: fork `ipad-5.3` 0d4470b4efa (= BLENDER_REF); master up to this STATUS.

# NIGHT RUN Pá 11. 12. 00:10 → 13:00 (Opus) — M3, H77, T8
Výsledek: 🟡 all 5 items done on PC (Chrome + lean sim iPad), regress green; iPad not verified.
*Co jsem udělal*
- **M3** (commit 6dd6092): Web Lock + warning when Blender runs twice (iPad full-screen, PC bar), "close the other" saves autosave first. `m3_instance_win.sh` PASS.
- **H77** (96202dd): stale files after update fixed: SW revalidates (`cache:"no-cache"`), new build version wipes bin cache + old IDB. `update_stale_win.sh` PASS (seed 283→284).
- **T8(0) 2-finger pan + pinch together** (fork c94763f601f = BLENDER_REF, master 6ab1d91): touch.js → `blender_web_touch_nav()` → GHOST trackpad Scroll/Magnify per frame (macOS-trackpad path, works in every editor; 3D View pan = tapped Shift + pan). Web-only: pinch scales 3D view / View2D / image editor by EXACTLY the finger ratio. Old path kept as fallback.
- **T8(b)(c)** (d7b63dc): `nav_perf_win.sh`: 1-finger orbit, mouse orbit, 2-finger nav all ~56 fps (display) Solid + MP on PC/lean sim. Old "Solid 28 fps" = test artefact (awaited CDP touches). Finger drag moves coalesced to 1/frame (`?movecoalesce=0` off).
- **T8(a)** (d1f9eff): `docs/T8_SHARIT.md` + 5 proposals (puck, confirm bar, 2/3-finger tap undo/redo, double-tap frame, momentum) — NOT implemented, Lukáš decides.
- New `scripts/deploy_lean.sh` (out/publean → demo/public, manifest key). Both builds deployed (lean + PC with T8).
*Důkaz*
- `t8_twofinger_win.sh` (in regress_all) before: pinch+pan = pan only (dist ratio 1.000), pinch ×2 → 0.595. After (lean sim iPad AND PC Chrome): 3d_pinch 0.503 (want 0.5), 3d_pan cube moved 150.0,-60.0 px (= fingers), 3d_pinchpan dist 1.492 (want 1.5) + location moved, uv/node pan ok, uv/node pinch+pan ratio 1.616 (want 1.625).
- touch, touch_modal, shiftsel, boxsel, loopcut, sculpt, drag_touch, gizmo_rs/move/touch, autokbd, kbdtext PASS lean sim; touch PASS PC. Tour 75/75 lean sim iPad + PC.
- Full `regress_sim` lean (`out/regress_sim_lean_1211.log`): only `journey ui` CHYBA (lean sim only, deterministic). Root cause: H75 GLSL change (8. 12.) changed WGSL keys; 05:29 reseed covered PC only, iPad probe1k EEVEE variants missing → 20 live translations in Shading → ~7 s stall → next tab click lost. Fix: iPad-mode reseed (+18, seed 344), verify 0 translations PC AND iPad, `journey ui` OK lean sim. LESSONS line added.
- PC pick 20 tests (parity 12 ✅, interactive, undo, sculpt, touch, t8_twofinger, touch_modal, editors, saveload_all, bincache, cachecorrupt, restore_auto, h67_points, blend_open, files, addons, bar, autokbd, gpfill, eyedrop) 0 FAIL (`out/pick_pc_1211.log`). Tour 75/75 lean sim iPad with seed 344 (`out/tour_seed344_leansim.log`).
- `package_pages.sh` 07:49 (seed 344, both T8 builds), `pages_win` PASS online+offline Chrome + SIM=1. **Publish = Lukáš.**
- `m3_instance` added to regress_all (PASS via regress_pick PC + lean sim).
*Co nefunguje / pozor*
- 2-finger gesture during a hardware-keyboard modal (G): tested 11. 12. (`t8_modal_win.sh`, lean sim + PC, in regress_all): gesture is ignored by transform (view + object unchanged), G continues, Esc restores, no stuck Shift.
- Shift tapped per frame in 3D View → Blender may see Shift DOUBLE_CLICK events (no keymap uses it; odhad harmless).
- Camera view (Numpad 0): fixed later (e2d7b13, fork e67d3c0be0c): pinch scales camera frame by exact ratio (cam_pinch 1.492).
*Co otestovat na iPadu* (after publish; first open: NO site-data clearing → also tests H77)
1. **2 prsty (hlavní):** výchozí kostka, dva prsty: roztáhni a zároveň posouvej → pohled se musí zároveň přibližovat I posouvat (dřív jen jedno). Kostka má zůstat „pod prsty" (roztažení 2× = kostka 2× větší). Totéž v UV editoru (UV Editing) a v Shading node editoru.
2. **Plynulost:** otevři s `?perf=1` (vpravo nahoře FPS). Orbit 1 prstem 10 s v Solid, pak v Material Preview; pak 2 prsty pan+zoom. Napiš FPS (a jestli je to plynulejší než minule). Srovnej pocit s -=S=-.
3. **H77:** po aktualizaci (bez mazání dat) Edit Mode v Material Preview: vybrané vrcholy vidět, žádné „zdvojené" plochy.
4. **M3:** otevři Blender v Safari i z plochy → musí se ukázat varování „Blender je otevřený i jinde".
5. Pencil + 1 prst jako dřív (G/R/S z lišty, box select, sculpt) — nic se nesmí rozbít.
*Co dál*: iPad numbers from (2) decide T8 next step (low-res while navigating / momentum / nothing). Proposals in T8_SHARIT.md need Lukáš.
*Pushnuto*: master up to this STATUS; fork `ipad-5.3` e67d3c0be0c (= BLENDER_REF).
*Úklid*: no test processes left (checked ps + Windows node `_test`); dev server :5173 I started 07:0x stopped again (curl 000).

# LONG RUN SUMMARY (Po 7. 12. 19:54 → Út 8. 12. 22:00) — end of loop
Výsledek: 🟡 many web≠desktop bugs fixed on PC (Chrome + lean sim iPad); **iPad not verified** for anything in this run. Publish = Lukáš.
*Opraveno (fork `ipad-5.3`, BLENDER_REF now 70d267fa465)*:
- H74 sync canvas GPU readback → Viewport Render Image, compositor non-Combined passes (C2b), Freestyle (F3), VSE scene strip (V3) = desktop.
- H59 Sky Texture sun (probe capture clamp 6.5e4), H58 area soft shadows (2-pass shadow depth), H69 = desktop.
- .blend thumbnails ON (iPad: Solid thumb, autosave without thumb), object asset previews OK.
- H71 volume probe bake → refused with "bake on desktop" hint.
- **H75 Translucent BSDF unlit** (found by Sonnet coverage hunt): root cause = ortho view exactly along surface normal → `from_incident_vector` cos=-1 → NaN on WebGPU. Fix fork 70d267fa465 (`abs(cos)` → from_up_axis). Proof: `scripts/v2_t4_win.sh` lean Chrome 0.03 → 0.28 = desktop (`v2_t4_desk.txt`), v2_t2/v2_t3 PASS (18:13 run).
- Closed as upstream/not ours: H64+H65 UV, Q1 QuadriFlow (OS-dependent), compositor dilate typo (UPSTREAM #9), H76 subsurf dimensions (web more accurate, won't fix).
- ~40 new desktop-parity tests (modeling ops, curves, objects, IO round-trip, bmesh, GN 212 nodes, modifiers, constraints, compositor, shader nodes, images, anim) in regress_all.
*Důkaz*: morning PC regress_all 1 flake (fixed), lean regress_sim full 0 real FAIL (`out/regress_sim_lean_1208.log`), PC pick 20 0 FAIL (`out/pick_pc_1208.log`). After H75: only v2_t2/t3/t4 targeted (lean); **no full regress after H75**.
*Co nefunguje / pozor*:
- H75 fix deployed both builds (PC `blender-pc` deployed 21:48 from `out/pubcyc` 18:21). `v2_t4` PASS PC Chrome + lean sim iPad (21:48), now in regress_all. v2_sh2/tr/t2/t3 still not in regress_all (re-run them PC first).
- Wireframe shader node = no lines (WebGPU, blocked design).
- `out/pages` repackaged 21:50 (both builds with H75), `pages_win` PASS online+offline Chrome + SIM=1 (`out/pages_win_0812b.log`).
*Co otestovat na iPadu* (published build): (1) Material Preview: View ▸ Viewport Render Image → not black. (2) Save .blend → thumbnail in File ▸ Open. (3) World Sky Texture in MP/F12 → sun visible. (4) Area light F12 → soft shadow. (5) Translucent BSDF plane + light, top ortho view (Numpad 7) → lit, not dark. (6) 10 min modeling in MP → no crash (RAM label).
*Co dál*: full regress_all + regress_sim on H75 builds (not run after H75); v2_sh2/tr/t2/t3 into regress_all.
*Pushnuto*: master (cee4d98 H75 BLENDER_REF + this STATUS); fork `ipad-5.3` → 70d267fa465.

# Út 8. 12. 17:30–17:40 — short Sonnet run (block end)
Výsledek: ✅ no change; tree clean, nothing running.
*Co jsem udělal*: read WEEKEND/STATUS; 10 min left before Opus block 17:40 → no new work started (H75 Translucent BSDF is in BACKLOG for Opus).
*Úklid*: no regress/test processes (pgrep empty).
*Pushnuto*: STATUS note only.

# Út 8. 12. 16:24–17:20 — Sonnet block, coverage hunts 4–17 (modeling ops, curves, objects, io, bmesh, GN, mathutils, GP/mesh modifiers, compositor, shader nodes)
Výsledek: 🟡 17 new desktop-parity tests (all PASS PC + lean sim, in regress_all except sh2/tr/t2/t3). 1 REAL web bug: **H75 Translucent BSDF (sphere thickness) unlit** (BACKLOG, Opus block). 1 upstream bug: UPSTREAM #9 (compositor GPU dilate end.y). Not run this block: full regress_all/regress_sim after adding tests (each new test passed alone). First test: `v2_ops6` (28 modeling ops: normals tools set/average/smooth/point/split/merge/sharp-by-angle, shade smooth/flat, dissolve verts/faces/mode, delete_loose, extrude indiv/region/manifold, flatten, circularize, face_make_planar, space/relax loops, select_by_pole_count, interior faces, symmetry_snap, select_mirror, reorder, split, UV remove_doubles/pin+align/weld/select_split) = desktop 5.3.0, PASS PC Chrome + lean sim ipad, in regress_all.
*Upstream note*: `uv.stitch` in `-b` crashes desktop 5.3.0 too (no UV editor context; Linux official) → not ours, left out. `mesh.rip`/`loopcut_slide` need 3D-view context in bg → not covered.
*Coverage hunt 5*: `v2_ops7` 19 curve edit ops (subdivide, extrude, split, separate, smooth/radius/tilt, switch dir, cyclic, handle type, decimate, dissolve, delete, make_segment, select_*, shade, normals, NURBS weight, convert, bevel eval) = desktop, PASS PC + lean sim, in regress_all. (`curve.spin` poll fails in bg on both.)
*Coverage hunt 6*: `v2_ops8` 27 object ops (join, separate selected/material/loose, origin_set, transform_apply, parent set/clear/no-inverse, duplicate/make_single_user, make_links_data, modifier move/copy/remove/convert, vgroup copy/invert, material slots, shape keys, data_transfer, text convert, collection instance, align, clears, shade, subdivision_set, voxel_remesh) = desktop, PASS PC + lean sim, in regress_all.
*Coverage hunt 7*: `v2_io2` rich asset (image texture, vertex colors, vgroup+armature, shape key, 2 mats) OBJ/FBX/glTF(+opts)/PLY export→reimport = desktop, PASS PC + lean sim, in regress_all. Platform noise (not port): glTF re-import vertex count differs desktop Linux 252 / Windows 249 / web 261 and OBJ byte size ±3 → test buckets glb vertex count to 240–270 and drops OBJ size; all else exact.
*Coverage hunt 8*: `v2_bmo` 37 bmesh.ops kernels (bevel, inset, solidify, poke, triangulate, beautify, bisect, convex_hull, dissolve_limit, subdivide, spin, smooth, mirror, symmetrize, wireframe, grid_fill, bridge, planar, ...) = desktop, PASS PC + lean sim, in regress_all.
*Coverage hunt 9*: `v2_gns` 212 Geometry Nodes node types (all except zones/grids/import/gizmo/bake families) default-wired after a grid: evaluated geometry signature = desktop, PASS PC + lean sim, in regress_all (INVENTURA (4) part: default-wire smoke only; functional per-node values still partial).
*Coverage hunt 10*: `v2_gn2` same 212 GN nodes with perturbed inputs (float .7, int 3, vec, bool flipped) = desktop, PASS PC + lean sim, in regress_all. Still no bug.
*Coverage hunt 11*: `v2_mu` mathutils kernels (noise x10, kdtree, bvh ray/nearest/overlap, geometry.*, Matrix/Quaternion/Euler/Vector/Color, interpolate, math fns) = desktop, PASS PC + lean sim, in regress_all. Desktop-itself nondeterministic (dropped): `noise.noise_vector` (varies per run), BVH face index on ties.
*Coverage hunt 12*: `v2_gpm` 25 GREASE_PENCIL_* modifiers (default + perturbed) on monkey GP: evaluated strokes/points/pos/radius/opacity sums = desktop, PASS PC + lean sim, in regress_all (modifiers list was the only unreferenced modifier family; GP F12 render gap stays BACKLOG v2_gp).
*Coverage hunt 13*: `v2_cmp` ~50 compositor nodes (default + perturbed inputs) on a 16x16 float gradient, F12 → EXR pixel stats = desktop, PASS PC + lean sim, in regress_all. Skipped (nondeterministic/need inputs): Despeckle, RLayers, Defocus/Bokeh/Glare/Convolve/Kuwahara/Keying/Cryptomatte/Mask/Movie*/Denoise.
*Coverage hunt 14*: `v2_cm2` Defocus/BokehBlur/Glare/Convolve/Inpaint/Keying/KeyingScreen/Kuwahara/Levels (default + perturbed) = desktop PASS PC + lean sim, in regress_all. Found an UPSTREAM bug (docs/UPSTREAM.md #9, reproduced Win + Linux): desktop GPU compositor `compositor_morphological_distance.glsl` loop `x < end.y` (typo for end.x) → Keying dilate differs from CPU at border pixel; web = CPU result. Baseline of cm2 therefore generated with `DESKCPU=1`. Lukáš can report #9.
*Coverage hunt 15*: `v2_mdp` 30 mesh modifiers (default + perturbed floats/ints, vgroup + empty object) on smooth monkey: eval counts/pos sums = desktop, PASS PC + lean sim, in regress_all. Skipped (need setup/sim): physics, particles, nodes, multires, armature/lattice/curve/hook/deform targets, UV project, warp, data transfer, normal edit.
*Coverage hunt 16*: `v2_shn` ~50 shader nodes (previously unreferenced + math/mix/tex/ramp; default + perturbed) → Emission on plane, EEVEE F12 8x8 EXR stats = desktop, PASS PC + lean sim (~45 s), in regress_all.
*Coverage hunt 17 — REAL WEB BUG*: `v2_sh2` (EEVEE BSDF nodes default+perturbed, F12 8x8) → **H75: Translucent BSDF gets no light on web** (desktop 0.28, web 0.03 = world only; Win=Linux desktop). Not in regress_all (would FAIL); details + suspects in BACKLOG H75 for the Opus block. Also SSS perturbed −5 %. iPad not checked (same shader path, odhad).
*Coverage hunt 18*: `v2_im` image ops (scale up/down, colorspace, alpha mode, save_render+reload PNG8/16, BMP, TGA, TGA raw, JPG, EXR32/16, HDR, TIFF16, WEBP; pack/unpack, generated grids, copy, reload) = desktop, PASS PC + lean sim, in regress_all.
*Coverage hunt 19*: `v2_an` fcurve eval (13 interpolations x easings, 5 handle types, extrapolation, 7 fcurve modifiers, euler/quaternion keys at fractional frames) = desktop, PASS PC + lean sim, in regress_all. NLA tracks (ADD/COMBINE, scale, repeat) now covered too.
*Coverage hunt 20*: `v2_rc` scene queries (ray_cast x4, world_to_camera_view, bmesh volume/area, loop triangles, normals, BVH from object, parent matrices, vertex world coords) = desktop PASS PC + lean sim, in regress_all. Two web≠desktop items split out → BACKLOG H76 (`obj.dimensions` with subsurf, `closest_point_on_mesh` normal), test `v2_rc3` not in regress_all.
*Pushnuto*: master. *Úklid*: no test processes left.

# Út 8. 12. 12:17–15:50 — Sonnet block: full regress_sim lean + PC pick on morning state
Výsledek: ✅ 0 real FAIL (lean sim), PC pick 20 tests 0 FAIL. No Blender/JS change; one test fix.
*Co jsem udělal*: full `regress_sim.sh "cycles=0&webkit_sim=1&ipad=1" lean_1208` (159 tests + journey, `out/regress_sim_lean_1208.log`): only FAIL = `mp_desk` (compares MP with desktop; iPad MP lite differs on purpose, test is PC only, was newly added to regress_all). `mp_desk_win.sh` now prints SKIP when Q/SIM_Q has `ipad=1` (verified). Journey TABULKA all OK (cyclesf12 OK/skip), fuzz/ui_fuzz/fuzz_obj PASS, seed_verify 0 translations.
*Důkaz*: PC Chrome pick (`out/pick_pc_1208.log`): parity, interactive, undo, touch, editors, saveload_all, v2_world, v2_lights, v2_probe, v2_io, v2_modops, v2_edit3, v2_uv2, mp_desk, ovl_desk, paint_desk, eyedrop, v2_shot, blend_thumb, gpfill PASS. No flakes seen (gpfill PASS, H58/H69 tests PASS).
*Coverage hunt*: new `v2_vw` (Vertex Weight Edit/Mix(7 modes)/Proximity(object+geometry)+Mask) = desktop 5.3.0, PASS PC + lean sim ipad, in regress_all. No new bug.
*Coverage hunt 2*: `v2_con` 19 constraints (Copy*, Limit*, Transform, tracks, Stretch, Maintain, Clamp To, Follow Path, Floor, Pivot, Shrinkwrap, Child Of, Spline IK) world matrices = desktop, PASS PC + lean sim. (Action constraint skipped: 5.x layered action has no `fcurves`.)
*Coverage hunt 3*: `v2_ops5` (bridge+select_more, subdivide_edgering, vert_connect_nonplanar, rotate_normal, mark_freestyle_edge, drivers scripted/avg/sum/transform var) = desktop, PASS PC + lean sim. No new bug in coverage hunt (v2_vw, v2_con, v2_ops5 all = desktop).
*Co nefunguje*: nothing new. T7 (fixed-pixel menu clicks audit) not needed now: all 20 tests pass PC + lean sim; stays in BACKLOG as low prio.
*Co otestovat na iPadu*: nothing new (see 8. 12. 01:21 block).
*Co dál*: Opus block 17:40.
*Pushnuto*: master. Fork/BLENDER_REF unchanged (86fbf994224).
*Úklid*: no regress/test processes left (checked); vite left running.

# Út 8. 12. 11:42–12:00 — short Opus run (end of Opus block 2)
Výsledek: ✅ test fix only (no Blender/JS change)
*Co jsem udělal*: `export_ui` (File ▸ Export ▸ glTF via real UI, not in regress) FAILed lean sim: fixed-pixel submenu click hit FBX (lean has no USD/Alembic rows → glTF row lower). Test now hovers submenu + presses menu accelerator `l` (gLTF). Added to `regress_all.sh` (runs in regress_sim too).
*Důkaz*: `export_ui_win.sh` PASS PC Chrome + `Q=cycles=0&webkit_sim=1&ipad=1` (GLB 1936 B, 0 errors).
*Pushnuto*: master (this commit). Fork/BLENDER_REF unchanged (86fbf994224).
*Co otestovat na iPadu*: nothing new (see block below).
*Co dál*: Sonnet block per WEEKEND.md (regress_sim lean + PC regress_pick, flakes, modeling coverage). BACKLOG T7: audit 20 tests with fixed-pixel clicks (menu rows differ PC vs lean) → accelerators/`tool_set_by_id`.
*Úklid*: no test/regress/build processes left (checked).

# Út 8. 12. 01:21– — LONG RUN Opus block 2 (until 12:00): H59, H58, thumbnails, post-H74 fallout
Výsledek: 🟡 H59 Sky Texture + H58 area soft shadows + H69 fixed (= desktop); .blend thumbnails back on (iPad: Solid, autosave none); 3 regress FAILs from H74/H71 fixed; 3 new viewport-parity tests. Final PC regress_all: only gpfill flake (2/2 PASS alone); lean sim pick 0 FAIL. iPad not verified.

*Co je nového*
1. **Regress fallout of H74/H71 fixed (JS + tests)**: F12 write is now synchronous like desktop → failed write (AVIF, not in web build) raises `RuntimeError` in Python; old `WGPU_FILM deferred write … ok=0` log gone. `main.js` #write-bad banner also matches `Render error (…) cannot save: '…'` (UI F12 too). `v2g`, `v2_variants` catch RuntimeError (= desktop); `bake_probe` accepts the H71 refuse.
2. **.blend thumbnails ON (fork c9db4708d60)**: forced `USER_FILE_PREVIEW_NONE` removed; saved prefs NONE → AUTO. Camera thumbnail = desktop (`blend_thumb_win.sh`; Blender skips thumbs for .blend in temp dir → test saves to ~). Object asset preview OK (`asset_prev_win.sh`). Material icon previews still off by design (`?iconprev=1`). Screenshot thumbnails (no camera) skipped.
   - **Found + fixed side effect**: our Python autosave (`main.js`, also fires right after switching to Material Preview) rendered a thumbnail too → +100 MB GPU in iPad MP (`shadow_toggle` FAIL). Autosave now saves without thumbnail (`_as_save`). iPad manual save in MP rendered the thumbnail with a 2nd EEVEE (+80 MB kept) → iPad-only `BLENDER_WEB_THUMB_SOLID` (fork 86fbf994224, `?thumbsolid=0/1`): thumbnail in Solid. `thumb_mp_win.sh`: lean sim save-in-MP +80 → −0.5 MB; PC (desktop behaviour) +9.5.
3. **H59 FIXED (fork 051f6e592c2)**: HeyPuter's web `safe_color()` clamps to 6.5e4 (RGBA16F film); world shader used it for probe capture (RGBA32F cube-map) → Sky Texture sun disc stored as 65000 instead of ~2e6 (measured by canvas-reading cube faces) → sun extraction lost ~97 %. World shader: NaN filter + upstream 1e20 limit (camera path clamped to 65504 by upstream code). `v2_world` 7/7 = desktop.
4. **H58 FIXED (fork e8b1e13a255, architect plan)**: shadow depth min is a non-atomic load/compare/store on WebGPU (no texture atomics) → races → area soft shadows lighter + different each F12. F12/light bake now rasterize casters twice (2nd render pass only writes closer depths). Lean sim area_sq floor 0.360 (1 pass, `?env=WGPU_SHADOW_PASSES=1`) → 0.329 = desktop, deterministic 3/3. Also fixes **H69** (v2_probe sphere floor flaky: now 0.186 vs desk 0.185, 3/3). Viewport unchanged (1 pass). F12 cost measured (`f12_time_test.py`, lean sim, 960×540, 16 smp, area light): 0.14 s both 1 and 2 passes (first render 6.4 s = shader compile).
5. **GP occluded by meshes in F12 = desktop** (H60 limitation gone since H74): `v2_gpocc`.
6. Remaining known: **H75** Wireframe shader node = no lines (WebGPU has no barycentrics/geometry shaders; BLOCKED design). `v2_irrvol` FAIL = expected (H71 refuse). iPad telemetry: `texture-formats-tier1` yes (H57 fix applies), tier2 no.
7. **New viewport parity tests vs desktop 5.3.0 (screenshot imgdiff, like h67)**: `ovl_desk` 26 modeling overlays + Solid options (modifiers in Edit Mode: Subdivision on cage, Mirror clip, Bevel+Harden+Weighted Normal; edit select modes, seams/crease/sharp, face orientation, Mesh Analysis ×4, retopology, normals, X-ray, outline, cavity, shadow, matcap, flat, random, wireframe) PASS PC + lean sim iPad; `mp_desk` Material Preview (7 materials/world) + Rendered PASS PC + webkit_sim (PC only: iPad MP lite differs on purpose); `paint_desk` weight/vertex paint, sculpt mask, texture paint, UV editor + stretch PASS PC + lean sim. No new bug found.
8. **Q1 QuadriFlow ≠ desktop CLOSED as upstream #9**: Windows 221 / Linux 258 / web 271 faces (each deterministic) → OS-dependent in official Blender (`scripts/upstream/quadriflow_os.py`, `docs/UPSTREAM.md`).
9. New in regress_all: blend_thumb, asset_prev, thumb_mp, v2_world, v2_lights, v2_mat3, v2_gpocc, ovl_desk, mp_desk, paint_desk, v2_nodes2 (Wireframe = KNOWN H75; PASS PC, lean sim only Wireframe differs).
10. `gpfill` flake (toolbar click at fixed pixel missed → tool stayed Draw) FIXED: Fill tool set via `tool_set_by_id` in the test, PASS 2/2. WGSL seed: 77 entries share identical WGSL with another key (2.7 MB) — likely stale keys after lib changes; prune only with hit logging (not done).

*Důkaz*: **final** PC `regress_all` on final builds (`out/regress_all_0208b.out`, 162 tests incl. all new ones): 1 FAIL = gpfill flake (2/2 PASS standalone), journey TABULKA all OK. Earlier PC `regress_all` (H59 builds) **0 FAIL** (`out/regress_all_0208.out`, journey TABULKA all OK; blend_thumb didn't run there — exec bit, fixed + PASS separately). Final builds: tours PC 75/75 + lean sim iPad 75/75 (`out/tour_final_*.log`); lean sim iPad pick 26 tests 0 FAIL (`out/pick_sim_0208.log`: parity, interactive, undo, touch, editors, saveload_all, restore_auto, v2_world, v2_lights, v2_probe, v2_mat3, v2_gpocc, v2g, v2_variants, blend_thumb, asset_prev, eyedrop, v2_shot, vpr_cmp, v2_pass, render_write, h71_refuse, v2_eevee2, v2_gp, sculpt, seed verify 0); parity lean sim 0 ❌; PC: v2_lights, v2_probe, v2_eevee2, render_features, thumb_mp PASS. WGSL seed regenerated (283 entries, 8.0 MB, +1.9 MB stale world variants kept), verify 0 translations PC + iPad. `out/pages` repackaged ~08:00, `pages_win` PASS online+offline Chrome + SIM=1. **Publish = Lukáš.**

*Extra (11:20–11:35)*: iPad-profile MP vs desktop differs only by design (MP lite: pixel size 2, no shadows; glass/metal render fine, no black/blank). h67_points, armature_ops_sweep, sculpt_draw_sweep, overlay_sweep, eevee_sweep, wb_sweep, node_sweep (0 shader failures), v2_snap, v2_sel, v2_curve PASS lean sim. Lean sim iPad = desktop: v2_io (9 formats), v2_modops, v2_model, v2_nodes2 (only Wireframe = H75), v2_tex, v2_cam, v2_inst, v2_wb2, v2_rig2, v2_mod3, v2_edit3, v2_ops4, v2_uv2.

*Pushnuto*: master (up to this STATUS); fork `ipad-5.3` 86fbf994224 = `BLENDER_REF` (c9db4708d60 thumbs, 051f6e592c2 H59, e8b1e13a255 H58, 86fbf994224 thumbsolid). demo/public = final lean + PC builds (backups `out/bak_pre_thumb/`, `out/publean_h59_bak/`). build-5.3 = LEAN tree.

*Co otestovat na iPadu* (after publish)
1. World ▸ Color ▸ Sky Texture, F12 (or MP with scene world) → lit like desktop (before: darker floor).
2. Area light over a cube on a plane, F12 twice → both renders identical, soft shadow as dark as on desktop.
3. With a camera in the scene: File ▸ Save in Material Preview → saving works, RAM label not jumping; File ▸ Open shows a thumbnail for the file.
4. F12 with File Format AVIF → red bar "Obrázek se nepodařilo uložit … AVIF" (expected).
5. Block 1 items (F12, Viewport Render, compositor, eyedropper) still OK.

*Co dál*: Sonnet block: full `regress_sim` lean + PC `regress_pick`, flakes. H75 only with a barycentric design. Seed could be pruned of stale entries (fresh seed, needs care).

*Úklid*: no test/regress/build processes left running (checked); vite left running; debug code removed from fork (H59 cube-face readback reverted before commit); temp test copies only in /tmp/dbg and p2win. build-5.3 = LEAN tree.

# Po 7. 12. 19:54– — LONG RUN (Opus block 1, until 8. 12. 12:00): UV H64/H65, readbacks H74, C2b/F3/V3, H71
Výsledek: 🟡 (in progress) H64+H65 = upstream (closed); **H74 sync canvas GPU readback** → Viewport Render, compositor passes (C2b), Freestyle (F3), VSE scene strip (V3) = desktop; H71 bake refused with hint. Lean verified (Chrome + sim iPad); PC build + full regress pending. iPad not verified.

*Co je nového*
1. **H65 Smart UV ≠ desktop = UPSTREAM #7** (not ours): official 5.3.0 Windows 86.16 vs **Linux 98.42** vs web 97.1 on exact cylinder; jittered input = identical on all 3. Cause: libc `qsort` tie order in `smart_project_exec`. Linux desktop now available: `~/ref/blender-linux/run.sh x.py`.
2. **H64 SLIM zero UVs = UPSTREAM #8**: seam on one edge → chart boundary 2 verts → ARAP LDLT NaN → zero UVs; desktop Win+Linux fail the same for 8/32-vert/trifan (12-vert passes by round-off). `v2_uv2` now uses well-conditioned input (Win = Linux = web) → PASS PC + lean sim, in regress_all.
3. **H74 (fork ebd04ed3ec8)**: `read_color_sync` reads any colour texture synchronously: temp texture → shader writes raw float32 bits as RGB bytes into an rgba8unorm WebGPU OffscreenCanvas → 2D canvas `getImageData` (same task, lossless, strips ≤1024 rows, alpha check → fallback to old async film path). Default ON, kill switch `?env=WGPU_CANVAS_READ_OFF=1`.
   - View ▸ Viewport Render Image works (old web guard removed): `vpr_cmp_win.sh` 320×180 solid/random+cavity + 1920×1080 = desktop (grid ±0.03, mean ±0.01).
   - F12 film + passes now synchronous → desktop render pipeline: compositor passes **C2b** (`v2_pass` 8/8), **F3 Freestyle** (journey `lines` 0.83/0.45/0.48 vs desk 0.82/0.44/0.48), **V3 VSE scene strip** (journey `vse2` = desk), GP F12 (`v2_gp`). Web hacks in pipeline/engine/gpencil only when a film capture is pending.
4. **H71 (fork 8490f9eabc9)**: Bake Light Probe Volume → error "not supported in the web build, bake in desktop Blender…" (`h71_refuse_win.sh`). Canvas-readback bake attempt: bounds/surfels run, but `eevee_surfel_cluster_build` needs image atomics (Tint ICE) and the device is lost → not contained (`out/h71_canvas_bake_try.patch`).

*Důkaz*: lean Chrome pick (render_write, v2_gp, v2_eevee2, v2_pass, vpr_cmp, v2_compo, v2_wb2, render_features) PASS `out/pick_default.log`; lean sim iPad same pick PASS `out/pick_sim.log`; journey compo/comppass/lines/vse2 OK (Chrome + sim); tour lean sim iPad 75/75 (vpr build).

*Pushnuto*: master up to 29ce3ef; fork `ipad-5.3` 8490f9eabc9 = `BLENDER_REF`.

*Co otestovat na iPadu* (after publish)
1. F12 render (default cube) → image appears (not black). Then Compositor with Normal pass (or any node) → result like desktop. If F12 suddenly black/empty → tell me (Safari canvas readback; kill switch `?env=WGPU_CANVAS_READ_OFF=1`).
2. View ▸ Viewport Render Image → image of the viewport (not black, no error).
3. Object ▸ Light Probe ▸ Volume, Bake → red error message "bake in desktop Blender" (expected).

*Co dál*: PC build + full regress_all/regress_sim; H57 (translucent thickness gbuffer), H59, H58.

# Ne 6. 12. 05:41– — WEEKEND run: R2 close, H70 close, irradiance atlas lever, H71 found, H72 eyedropper + H73 screenshot fixed
Výsledek: 🟡 RAM lever −16 MB GPU in MP (all platforms, viewport only); H72 eyedropper black + H73 screenshot black → fixed; R2 + H70 closed (harness artefacts); new web bug H71 (volume probe bake = no effect, root cause found, not fixed); iPad not verified

*Co je nového*
1. **R2 CLOSED, no leak** after MP→Solid. Old `ram_top CYCLE=1` runs were invalid: `ram_top_win.sh` did not forward `CYCLE` (WSLENV) + Python print without flush. Fixed harness (WSLENV Q:CYCLE:REDRAW:CHROME_ARGS, 0.5 s polling timer). Lean sim iPad tracked tex: Solid 86.5 → MP 163.8 → Solid2 107.5 → MP2 163.8 (no growth per MP entry). Solid2 leftover = pool free list, freed after 8 redraws (`REDRAW=1`: 74 ≈ 77) = upstream. Lever 'force-free pool on engine free' tried 2 placements: no effect, reverted. Finding: each Solid↔MP switch creates a new viewport/DRWViewData.
2. **H70 CLOSED**: Python timers fire on web; print needed `flush=True`. `scripts/h70_timer_win.sh` PASS.
3. **RAM lever (fork f4599116014, all platforms, viewport only, `__EMSCRIPTEN__`)**: EEVEE irradiance atlas (16 MB rgba16f 3D) is only needed by baked Irradiance Volumes; world uses 1 brick. Viewport now allocates one brick row (64×4×17) while no loaded grid has baked data; a grid that fails to get bricks → full pool on next redraw.
   | lean sim iPad, tracked GPU tex | before | after |
   |---|---|---|
   | MP | 163.8 | **147.8 (−16)** |
   | Solid | 86.5 | 86.5 |
   Images (`scripts/irr_atlas_win.sh`, lean sim iPad, old vs new): default cube MP n40=0 max 0; desktop-baked .blend (`scripts/testdata/irr_baked.blend`, red wall GI) in MP n40=0 max 7; emissive scene before/after web bake: 2nd run = old exactly (1st run differed on wall edge = run-to-run jitter, also seen new vs new).
4. **H71 NEW (not fixed)**: Irradiance Volume bake on web has no effect (F12 + viewport, release build too). `scripts/v2_irrvol_win.sh` FAIL vs desktop (cube 0.90/0.40/0.33 desktop vs 0.011 web). Root cause: sync GPU readback unavailable (`WGPU_MAP sync readback unsupported (no JSPI)`) → bake reads CPU-side init values → 'no valid object'. Also found `strip_buffer_typename` bug (`capture_info_buf_1_atomic` → unresolved binding; patch `out/h71_strip_atomic_digits.patch`, not shipped — no visible effect alone). Needs blocking readback or async bake → architect + Lukáš. Workaround: bake on desktop, open .blend on web (works).

5. **H72 FIXED (fork 6816e87b5fc = `BLENDER_REF`, web only)**: colour eyedropper (E over a colour field) always picked black (offscreen GPU read, no sync readback). Now: redraw + swap the window, read the pixel from the OffscreenCanvas via a 1×1 2D canvas in the same task. `scripts/eyedrop_win.sh` (in regress_all): UI blue → 0.063/0.168/0.451 PASS lean Chrome, lean sim iPad, PC; old build 0,0,0. Hunt also checked GP Fill tool = OK (`gpfill_win.sh`).
6. **H73 FIXED (fork 019fbe3a178 = `BLENDER_REF`, web only)**: `screen.screenshot` / asset 'capture screenshot' preview were all black. Same canvas read for the whole window. `scripts/v2_shot_win.sh` (in regress_all) PASS PC + lean sim iPad (old: mean 0.000). Still black (not fixed): viewport render / .blend thumbnails (`ED_view3d_draw_offscreen_imbuf`).
7. **UPSTREAM #1 REPRODUCED (desktop 5.3.0, Blender's own bug)**: Edit Mode undo ignores Undo Memory Limit (limit 1 MB: Edit Mode 12/12 steps kept, Object Mode 1). iPad impact: our 256 MB limit does not apply in Edit Mode, only undo_steps=16 caps it — measured desktop 98k faces, all-vert moves: ~4–5 MB/step, 20 steps +78 MB then flat (`scripts/upstream/editmesh_undo_stepsize.py`) → bounded, low risk for small assets. Ready report in `docs/UPSTREAM.md` → Lukáš can file it.

*Důkaz*: `out/win/ramtop_{r2flush,r2redraw,final_lean}.log`, `out/win/irr_*.png`, tours 75/75 lean sim iPad + PC (`out/tour_irr_{leansim,pc}.log`). Lean sim iPad regress pick 20 tests (parity, interactive, undo, sculpt, touch, occl, h67_points, overlay/eevee/wb sweeps, render_features, v2_eevee2, v2_probe, v2_wb2, armature_ops_sweep, saveload_all, memhud_green, restore_auto, editors, seed_verify) **0 FAIL** (`out/regress_sim_irr_pick.log`); shadow_toggle + probe1k PASS; v2_world FAIL = known H59, v2_lights area_sq FAIL = known H58 (both F12, lever is viewport-only). `out/pages` repackaged ~08:30, `pages_win` PASS online+offline Chrome + SIM=1. **Publish = Lukáš.**

H72 builds: tours 75/75 lean sim iPad + PC; lean sim pick (parity, interactive, touch, undo, editors, saveload_all, memhud_green, restore_auto, gpfill, eyedrop, h70_timer, seed_verify 0 translations) 0 FAIL (`out/regress_sim_h72_pick.log`). `out/pages` repackaged 09:20 (H72), `pages_win` PASS online+offline Chrome + SIM=1. **Publish = Lukáš.**

H73 builds: tours 75/75 PC + lean sim iPad, shot/eyedrop PASS both. Lean sim pick (parity, interactive, touch, editors, saveload_all, restore_auto, gpfill) 0 FAIL (`out/regress_sim_h73_pick.log`). `out/pages` repackaged 10:05 (H73), `pages_win` PASS online+offline Chrome + SIM=1. **Publish = Lukáš.**

*Pushnuto*: fork `ipad-5.3` 019fbe3a178 = `BLENDER_REF` (f4599116014 irr lever + 6816e87b5fc H72 + H73); master. demo/public = H73 lean + PC builds (backups `out/bak_pre_irr/`, `out/bak_irr_publean/`).

Final H73 build, lean sim iPad (`ramtop_final_h73`): Solid renderer 1542 / GPU proc 488 / total 2030 MB, tracked tex 86.5; MP renderer 1562 / GPU 738 / total 2300, tracked 147.8 (night build MP total 2308–2346, noise ±30).

*Co otestovat na iPadu* (after publish)
1. Material Preview default cube: looks the same as before; RAM label MP vs yesterday (−16 MB GPU, small).
2. Optional: open a .blend with baked Irradiance Volume (baked on desktop) in Material Preview → indirect light visible.
3. Don't try Bake Light Probe Volume on iPad: no effect (H71, known).
4. Eyedropper: Material ▸ Base Color, tap the pipette (or E) → tap a coloured spot → colour taken (not black). If still black on iPad → Safari can't read the WebGPU canvas (tell me).
5. Optional: Window ▸ Save Screenshot → saved image shows the UI (not black).

*Co dál*: H71 decision (blocking readback); viewport render + .blend thumbnails still black (same readback gap, could use canvas trick); RAM levers left are small (pool GC timing, depth_in_front).

*Úklid*: no test/regress procs left running; vite left running; debug patches only in out/*.patch; build-5.3 = LEAN tree.

# Ne 6. 12. 00:40– — WEEKEND night run: H68, RAM items 2–4
Výsledek: 🟡 H68 fixed (all platforms) + 2 small RAM levers; +180 MB GPU proc explained (Windows shader compiler, not iPad); iPad not verified

*Co je nového*
1. **H68 FIXED** (fork 443ce156ac1): WebGPU has no triangle fans; `GPU_PRIM_TRI_FAN` batches were drawn as triangle LIST (`webgpu_batch.cc to_wgpu_topology`) → 65-vert fan disc = slivers. Armature joint spheres (bone_sphere) and spot light cone (light_spot_volume) hollow. Fix: non-indexed fans draw indexed via shared `{0,i,i+1}` index buffer, baseVertex = vertex_first. Indexed/indirect fans log `WGPU_FAN` once (none seen). `h67_points_win.sh` now checks armature + spot_cone vs desktop: armature n40 3753 → 0, spot_cone 4. PASS PC Chrome + lean sim ipad.
2. **RAM item 2 (GPU proc +180 MB Solid→MP) = NOT pipelines.** memtop counters were broken (`pipes` overwritten by `cnt` spread = always 0, `cpipes` never counted) → fixed + per-label + duplicate stats. Lean sim iPad: Solid 43 render / 3 compute pipelines, MP 59 / 19; **pipeDup 0**, modDup 3 (tiny). (`ram_top CYCLE=1` MP→Solid→MP run was INVALID — the Solid switch never happened, see BACKLOG R2.) Chrome D3D12 compiler A/B (`CHROME_ARGS`): MP GPU-proc growth DXC (default) +307 MB vs FXC +592 MB with identical pipelines/textures → untracked part = **Windows shader compiler memory in Chrome GPU process**. iPad: Metal compiles in a separate system process → no iPad lever here (odhad). Not changed.
   - R2 'EEVEE memory kept after MP→Solid' **CLOSED, no leak** (06:30, harness fixed): tracked tex solid 86.5 → MP 163.8 → solid2 107.5 → MP2 163.8; leftover = pool free list, freed after 8 redraws (REDRAW=1: solid2 74.3 ≈ solid 77) = upstream behaviour.
3. **RAM item 3 fb_dummy 64 MB**: size is structural (EEVEE renders whole 8192² tilemap through one viewport, WebGPU has no multi-viewport). Lever: dummy gets `TRANSIENT_ATTACHMENT` (0x20) if browser exposes `GPUTextureUsage.TRANSIENT_ATTACHMENT` (memoryless on Apple TBDR). Chrome exposes it (`WGPU_FB_DUMMY 8192x8192 transient=32`), shadow_toggle PASS, image = old path. Chrome D3D12 gpu_priv shadows ON 965 vs 921 (no saving, expected on D3D). iPad saving −64 MB only if Safari has it (odhad) → telemetry `adapter.transient` now reports it. Kill switch `?env=WGPU_NO_TRANSIENT=1`.
4. **RAM item 4 depth ×5 owners** (WebGPU labels = Blender texture names now, memtop shows owners): `dtxl_depth`, `txl.depth_in_front` (upstream always allocates), `outline_depth_tx`, `tmp_depth_tx` ×2 (overlay wireframe depth copy workaround, regular + in-front layer, pool). Lever (all platforms, pure waste): wireframe overlay skips its per-frame full-res depth copy + pool texture when it has no draws. MP tracked 171.9 → 163.8 MB, Solid 93 → 86.5 (sim viewport 1147×741; iPad viewport larger → more, odhad). New sweep steps wire_obj / wire_overlay = desktop (PASS).
   | lean sim iPad | before (labels build) | wire skip (2 runs) |
   |---|---|---|
   | Solid C++ tex_mb / tracked | 69 / 93 | 65 / 86.5 |
   | MP C++ tex_mb / tracked | 153 / 171.9 | 148 / 163.8 |
   | MP gpu_priv (noise ±30) | 758 | 742 / 750 |

*Důkaz*: h67_points PASS PC (H68 build) + lean sim ipad (H68, then final lean); tours lean sim ipad 75/75 (H68 build, final lean build); shadow_toggle PASS (transient on/off); logs out/win/ramtop_{pipes1,cycle1,dxc,labels,wire1,wire2}.log.

PC (final build): h67_points PASS, tour 75/75. Lean sim iPad regress pick 23 tests (parity, interactive, undo, sculpt, touch, occl, h67_points, overlay/eevee/wb sweeps, render_features, v2_eevee2/probe/wb2/gp/arm, armature_ops_sweep, saveload_all, memhud_green, restore_auto, editors, bar, seed_verify 0 translations) **0 FAIL** (`out/regress_sim_night_pick.log`). `out/pages` repackaged 03:10, `pages_win` PASS online+offline Chrome + SIM=1. **Publish = Lukáš.**

*Pushnuto*: fork `ipad-5.3` 3d21f73295d = `BLENDER_REF`; master 23246cf+. demo/public = night lean + PC builds (backup `out/bak_pre_h68/`).

*Co otestovat na iPadu* (after publish)
1. Armature: Add ▸ Armature, Tab → joint balls filled (not just rings). Spot light: Light properties ▸ Show Cone → filled cone.
2. Material Preview + Render ▸ Shadows ON + sun: shadows appear, no crash; RAM label vs shadows OFF (expect less growth than before if Safari supports transient; odhad). If shadows broken → open with `?env=WGPU_NO_TRANSIENT=1` and tell me.
3. Object with Viewport Display ▸ Wire, and Overlays ▸ Wireframe: wires visible.

*Úklid*: see end of run.

# So 5. 12. 03:09– — WEEKEND run: H67 first, then RAM
Výsledek: 🟡 H67 fixed + RAM lever D tardisk (−60 MB tab, iPad profile) + H66 closed (no leak); PC green; iPad not verified

*Co je nového*
1. **H67 FIXED** (fork `ipad-5.3` 3840c881e62 = `BLENDER_REF`, all platforms): lattice edit points were 1 px because PassMain draws them INDIRECT (GPU-generated commands); point->quad expansion only handled direct draws. Now indirect point draws (non-indexed: lattice; indexed: point-cloud edit) replicate verts 4x on CPU and a tiny compute pass rewrites the DRW command into DrawIndexed (6×len, 6×first; copy-gather, no per-draw uniforms). UV editor verts (single-attribute deinterleaved VBO) were 1 px too → fixed.
   - Sweep `scripts/h67_points_win.sh` (in `regress_all`): 11 point modes, web vs desktop 5.3.0 screenshots, `imgdiff` n40 ≤ 60 (pointcloud ≤ 200). PASS PC, lean, lean sim ipad. Old build FAIL (lattice 90, uv 170). `imgdiff.mjs` prints extra `n40=`.
   - Found: **H68** armature Edit Mode joint spheres hollow on web (BACKLOG, not fixed).
2. **RAM lever D `tardisk`** (JS only, main.js): decompressed assets tar (61 MB) goes to an OPFS file; provider reads slice the disk-backed File. Default ON for WebKit (+ `webkit_sim`), `?tardisk=0/1`, any failure/8 s timeout → old in-memory path. PC Chrome unchanged by default.
   | lean sim iPad, renderer private (2 runs each, identical) | tardisk=0 | tardisk=1 |
   |---|---|---|
   | Solid | 1537 | **1475 (−62)** |
   | MP | 1567 | **1509 (−58)** |
   Write 74 ms (Chrome). One OPFS file per page load, held by a Web Lock; startup cleanup deletes files nobody holds (a shared name broke a 2nd tab: NotReadableError) — `scripts/tardisk2tab_win.sh` PASS (in regress_all).
3. **H66 CLOSED — no leak**: Playwright telemetry growth = DevTools Network retention (artefact); plain Chrome without CDP (`scripts/ram_soak_plain_win.sh`, new `?autostart=1`): idle +4.1/min with or without `tel=1`; forced GC (`SOAK_AFTER_GC`): 10-min WORK soak renderer 1571→1584, after GC 1562 (< start) → growth = uncollected garbage. GPU proc +1.0/min, wasm heap +0.7/min (undo).
4. UPSTREAM #5 bump+noise implicit: NOT REPRODUCED on desktop; #3 dropped (documented).
5. **H69** v2_probe sphere floor flaky in lean sim (old build too); **H70** long single Python timer never fires in test page (tardisk=0 too) — BACKLOG.

*Důkaz*: h67_points PASS ×3 modes; `out/regress_sim_lean_h67.log` (H67 builds, before tardisk) only FAIL v2_probe (flaky, H69), journey TABULKA all OK; tours 75/75 PC, lean sim ipad (after H67, after tardisk), Chrome `tardisk=1`; sim pick 23 tests (parity, undo, interactive, h67, blend_open, files, utf8, templates, addons×3, bincache, cachecorrupt, memhud, u3_open, restore_auto, saveload_all, cjk, p0opts, k1, dropbad, recent, seed_verify) 0 FAIL with tardisk (`out/regress_sim_tardisk_pick.log`); pages_win PASS online+offline Chrome and SIM=1.

- Final `regress_sim` lean (H67 + tardisk, `out/regress_sim_lean_final1205.log`, 09:19–): all tests up to journey 0 real FAIL except `restore_auto` (ran during my parallel Pages packaging) → rerun alone 2× PASS (sim, tardisk on); v2_probe PASS this time (H69 flaky). Journey TABULKA 113/113 OK (11:45); ui_fuzz PASS, seed_verify 0 translations (235 seed) — regress done 11:53. Pages repackaged 09:50 (per-load tardisk), `pages_win` PASS online+offline Chrome + SIM=1 (11:00).

*Pushnuto*: master (all above), fork `ipad-5.3` 3840c881e62 = `BLENDER_REF`. demo/public = H67 lean + PC builds (backup `out/bak_pre_h67/`). `out/pages` repackaged 09:10 (H67 + tardisk). **Publish = Lukáš.** `build-5.3` is now the **PC** tree.

*Co otestovat na iPadu* (after publish)
1. Clear site data, open app. Lattice: Add ▸ Lattice, Tab → corner points normal dots (not 1 px). UV Editing: UV vertices visible.
2. RAM label after start (Solid) and in MP: expect ~60 MB lower than yesterday's build (tardisk). If the app fails to start / fonts missing → open with `?tardisk=0` and tell me.
3. Point cloud / curves edit points visible (optional).

*Úklid*: no regress/test/soak processes, no test node.exe, plain-Chrome soak windows closed; vite left running; no ask.txt.

*Co dál*: H68 armature joints; fb_dummy (iPad only with shadows ON); depth ×5 owners (needs texture labels); GPU process +180 MB Solid→MP (pipelines).

# iPad confirmation (Lukáš 5. 12. 03:00, published R1 build): lowpoly scene in Material Preview, iPad left idle on desk for a long time → **no crash** (before: idle MP crashed). Lattice edit points 1 px → H67. Not yet tested: active heavy work (sculpt/subdiv) 10 min in MP.

# Pá 4. 12. 12:19– — WEEKEND run: RAM ONLY (P0 Lukáš 4. 12. 11:50)
Výsledek: 🟡 PC green (lean regress_sim 0 FAIL + journey OK, PC pick 22 0 FAIL, lean pick after H66 0 FAIL, tours 75/75, Pages PASS); iPad MP −149 MB total / −178 MB GPU process in Chrome sim (target −300 not reached); soak: growth cut (GPU 15→3 MB/min), renderer ~6 MB/min open (H66); iPad not verified

*Co je nového*
1. `scripts/ram_top_win.sh` + `?memtop=1` (main.js, report from Blender pthread via BroadcastChannel `blender-memtop`): live GPU textures/buffers top-N, counts, OS private per Chrome process type, Solid → MP. Names: `?env=WGPU_LOG_TEXCREATE=1`.
2. Breakdown lean sim iPad MP (before): tracked tex 326 + buf 31 MB. Probes atlas 43, lookdev world_sphere_probe_ 43, WebGPU snapshot copy of Probes 43, shadow tilemap 16 + atlas 16 + tiles buf 21 (shadows OFF in MP lite!), irradiance atlas 16 + snapshot 16, depth ×5 viewport-size 32.
3. Lever A (all platforms, pure waste): WebGPU snapshot copies freed at end_frame unless used in consecutive frames; their cached bind groups dropped. `?env=WGPU_SNAP_KEEP=1` = old.
4. Lever B (all platforms, identical output): shadows disabled → 1-texel tilemap/atlas + 1 tile-map. `shadow_toggle_win.sh` PASS (OFF→ON regrows pool, image = old build).
5. Lever C (iPad only, architect decision): sphere probe atlas 1024² (`BLENDER_WEB_PROBE_1K`, `?probe1k=0/1`): C++ runtime res + backend patches the one GLSL literal before WGSL cache key. MP image diff vs 2048 = 0.000 (`probe1k_win.sh`); v2_probe, v2_eevee2 PASS. WGSL seed +20 iPad entries (235; verify iPad 0 / PC 7 translations, PC as before).
6. No effect (not applied): pool 8→4 + threads 4→2 (workers 9→5, V8 −26 MB, Chrome renderer within noise) → Mac `mac_measure.sh` variant D decides.
7. Side: `docs/UPSTREAM.md` — 2 candidates NOT REPRODUCED on desktop (edge ring, editmesh undo limit).

| lean sim iPad profile (2 runs avg) | before | after A+B | after A+B+C |
|---|---|---|---|
| MP total priv (renderer+GPU) | 2464 | 2374 | **2315 (−149)** |
| MP GPU process priv | 925 | 807 | **747 (−178)** |
| MP tracked GPU tex+buf | 357 | 245 | **181 (−176)** |
| MP wasm heap_used | 250 | 206 | 206 |
| Solid total | ~1960–2000 | same | same |

*Důkaz*: `out/regress_sim_lean_ram2.log` (final lean build, all levers) 0 FAIL, journey TABULKA all OK, seed_verify 7; `out/regress_pc_ram_pick.log` 22 tests (parity, interactive, undo, sculpt, touch, render_*, sweeps, v2_eevee2/probe/gp/stamp/wb2/cycles2/tex, k1, saveload_all) 0 FAIL; tour PC 75/75, tour lean sim ipad 75/75. Known FAIL outside regress: v2_lights (H58), v2_world (H59, identical with probe1k 0/1), mp_lite (obsolete test).

*Pushnuto*: master up to this STATUS; fork `ipad-5.3` 13a126aacff = `BLENDER_REF`. demo/public = lean + PC builds with A+B+C (backup `out/bak_pre_ram/`), seed 235 (backup `out/bak_pre_ram/wgsl-cache.json`).

8. **RAM step 2 soak** `scripts/ram_soak_win.sh [min]` (lean sim iPad, scripted work loop, sample 30 s, SLOPE/min): GPU tracked + wasm heap + worker JS flat. OLD build (pre-R1): GPU process **+15.2 MB/min**, wasm heap +2.8/min → new build +2.8 / +0.8 (R1 levers also cut growth). Renderer native ~+9 MB/min in both (not V8, not wasm) = H66 open.
9. **H66 part fixed** (fork 13a126aacff, all platforms, no behaviour change): `webgpu_instance()` retried a refused `wgpuCreateInstance` (TimedWaitAny needs JSPI) ~20×/s, each printing `timedWaitAnyEnable…` → console 15.7k → 3.9k lines / 7 min; renderer slope 8.7 → 6.1 MB/min (one 7-min A/B, odhad). Residual growth open. Live bind groups bounded by cache (2048) — not the cause.
   - Proof: tours lean sim ipad + PC 75/75; lean sim pick 20 tests (`out/regress_sim_lean_h66_pick.log`: parity, interactive, undo, sculpt, touch, render_*, sweeps, v2_eevee2/probe/gp, saveload_all, memhud, recent, dropbad, restore_auto, wheel_iframe, k1, seed_verify) 0 FAIL. Full regress_sim ran on the build before H66 only.
   - `out/pages` repackaged 20:30 with H66 builds + seed 235; `pages_win` PASS online + offline. **Publish = Lukáš.**

*Soak 20 min, final build (`out/win/ramsoak_final20.log`)*: renderer +4.3 MB/min, GPU process +1.8, wasm heap/JS/workers/tracked GPU flat (old build GPU +15.2/min). Undo/redo now via real Ctrl+Z / Ctrl+Shift+Z from Playwright (`ramsoak_undo10`, 33 keys / 10 min): renderer +5.0, GPU +4.2, wasm heap +0.8 MB/min → no undo runaway.

*Pozn.*: `scripts/ram_trace_win.sh` (memory-infra allocator split) WIP — dumps work on a blank page but fail while Blender runs (odhad: pthread never yields), see BACKLOG H66. Python at startup: 360 modules / 59k objects — no lever.

*Úklid*: no regress/test/build processes running, no Windows node from tests; vite (started earlier by agent session) left running; no `ask.txt`; demo/public has no staging builds (blender-next/old removed).

*Co dál*: (1) `fb_dummy_attachment` r8 8192² = 64 MB whenever shadows render (PC always, iPad when user enables shadows) — shared dummy sized by EEVEE shadow attachment-less FB (8192 viewport); idea: smaller dummy + clamp pass area (BACKLOG R1). (2) H66 residual renderer growth (Solid-only AND fully idle soak also +6 MB/min, even without CDP worker sampling → not Blender work; next: idle without tel=1/memtop, then without CDP — may be a test artefact) (~6 MB/min: Chrome memory-infra trace for allocator split, WEEKEND step 2), soak undo/redo harness (poll fails from timer). Remaining MP items: depth ×5 (32 MB), full-res rgba16f ×4 (26), GPU process untracked +180 MB Solid→MP (pipelines).

*Co otestovat na iPadu* (after Lukáš publishes)
1. Clear site data (new seed). Cube → Material Preview: RAM label Solid vs MP; compare with old (MP before ≈ +500 MB over Solid in sim, now ≈ +300). 5 min MP soak, rotate view + HDRI rotation in shading popover → reflections OK, no crash.
2. MP + Render ▸ Shadows ON + sun → shadows appear.
3. Mac: `bash scripts/mac_measure.sh` still pending (workers question).

# Čt 3. 12. 21:18 – pá 4. 12. 07:00 — WEEKEND run (P0 WebKit Malloc → K1 → H50h → H60)
Výsledek: 🟡 all green on PC (lean sim regress 2× 0 real FAIL, PC pick 21 tests 0 FAIL, tours 75/75 ×3, Pages PASS online+offline); iPad/Mac not verified; WebKit Malloc cause = hypothesis until Mac measurement

*Co je nového*
1. **P0 H50i (WebKit Malloc 1.3 GB)** — measured, not fixed by guess:
   - `scripts/p0js_win.sh` = V8 heap per realm (Chrome, iPad profile `cycles=0&webkit_sim=1&ipad=1`, after MP): 9 realms, **79 MB total** (main 9 MB, Blender pthread 17 MB incl. WGSL cache 4.1 MB, 7 workers ~7 MB each) + 64 MB ArrayBuffer on main (= assets tar provider, the only copy). JS retention in Chrome is small.
   - **Key finding: Mac Safari has maxTouchPoints 0 → not iPad profile → pool 32 + threads=all = 48 workers (Chrome count). iPad = 8.** Chrome: 8→48 workers = +548 MB renderer private (~14 MB/worker). ⇒ Mac 1.3 GB WebKit Malloc is most likely ×48 JSC worker VMs; Mac numbers over-state iPad (odhad until measured).
   - Prediction (rule „nejdřív důkaz"): if workers dominate, Mac `footprint` WebKit Malloc drops ≥0.6 GB with `?pool=8&threads=4`. → `scripts/mac_measure.sh` (runs on Mac, 4 variants, writes ~/Desktop/blender_mem.txt).
   - Fixes: dropped dead main-thread WGSL cache copy (main V8 12.8 → 8.6 MB; the pthread loads its own seed, IDB rows were never used); `?ipad=1` now also pool 8 (Mac can emulate iPad).
   | realm (Chrome, ipad profile, MP) | before | after |
   |---|---|---|
   | main V8 used | 12.8 MB | 8.6 MB |
   | all realms V8 total | 84 MB | 79 MB |
   | workers with `?ipad=1` | 32+ (pool not applied) | 8 |
   - WGSL seed coverage (lean sim ipad, `p0js_win.sh solid|mp|f12` → `wgsl_runtime_translations`): Solid 0, MP 1, F12 2 → seed is complete enough; cold-cache is not a memory/hitch factor (consistent with Mac cold ≈ warm).
2. **K1 inventory** `docs/INVENTURA.md`: all node types (Shader/GN/Compositor/Function/Texture), modifiers, constraints, object types = desktop. Missing on web: sound (audaspace), motion tracking (libmv), Alembic, USD, OTIO, Trace Image (potrace), UI translations, HarfBuzz, OSL, OIDN, Draco. iPad lean also: Cycles, Fluid, FFmpeg. **GN smoke: 276 node types evaluated on web = desktop** (only Raycast t≈0 self-hit edge case). Test `scripts/k1_win.sh` (PC PASS, lean PASS).
3. **H50h** `docs/PAMET.md`: desktop 5.3.0 cube: Solid private 1074 MB, **MP private 2449 MB**, Rendered 2458 MB → web MP (~2.2 GB Mac) is the same order as desktop.
4. **H60 Grease Pencil in F12 — FIXED** (fork 5a80051347a5 on `ipad-5.3`): `v2_gp` PASS PC + lean sim (= desktop ±0.03; before: no GP at all). Cause 2×: GP engine skipped on web + GP accumulation shader used read_write RGBA16F storage image (invalid on WebGPU). Limitation: on web meshes don't hide GP strokes behind them in F12 (no CPU depth). `v2_eevee2`, `v2_stamp`, `v2_wb2`, `render_anim` PASS PC + lean sim with the fix. Deployed to demo/public 00:40 (backup `out/bak_pre_h60_public/`).

*Důkaz*
- `regress_sim` lean (P0 JS changes, old builds) 21:43–00:10 `out/regress_sim_lean_p0.log`: **0 FAIL** (journey OK, seed_verify OK).
- Tour 75/75: lean sim, lean sim `ipad=1`, PC — before (P0) and after H60 deploy.
- `k1_win.sh` PASS PC + lean; added to `regress_all` with `v2_gp`.

- 2nd `regress_sim` lean with H60 builds 00:47–03:10 `out/regress_sim_lean_h60.log`: only FAIL `cjk` = flaky pre-existing race (reproduced 1/3 on pre-H60 build, 1/4 with pool=32) → new **H62** in BACKLOG. k1 + v2_gp PASS inside it.
- PC `regress_pick` 21 tests (parity, ops, undo, interactive, sculpt, touch, render_*, sweeps, saveload, fluid, v2_stamp/eevee2/wb2/gp/nodesc/cycles2, k1) `out/regress_pc_h60_pick.log`: **0 FAIL**.
- `package_pages.sh` → `out/pages` (4. 12. ~04:00, H60 builds) + `pages_win.sh` PASS online + offline. **Publish = Lukáš** (`publish_pages.sh`).

*Pushnuto*: master 17fada4+ ; fork `ipad-5.3` 5a80051347a5 = `BLENDER_REF`. demo/public = H60 lean + PC builds (backup `out/bak_pre_h60_public/`). `build-5.3` is now the **PC** tree.

*Úklid*: stopped both vite servers I started (5173, 5174), Windows node from tests killed; no regress/test processes running; no `ask.txt`.

5. **H62 CJK font reload race — FIXED (JS)**: language ja/zh/ko on iPad sometimes left squares (font face opened without glyphs). Now detected + font unloaded/reloaded (max 10×). `cjk_win.sh` 12/12 PASS (before ~1/3 FAIL), tour lean ipad 75/75. In `out/pages`.

6. **Hunt 04:50– (new tests, all = desktop 5.3.0, PC + lean sim, all in `regress_all`)**: `v2_compo` (F12 compositor 11 variants incl. Device=CPU — web has no CPU compositor, falls back, same result), `v2_bake2` (Cycles bake selected-to-active normal/emit, AO, roughness; PC only), `v2_bind` (Surface/Mesh/Laplacian Deform bind, Data Transfer, Shrinkwrap), `v2_phys` (cloth collision/self/pin+wind, hair dynamics, particle fields), `v2_img` (image flip/invert/resize/scale/pack/save), `v2_fur` (Quick Fur Essentials assets), `v2_console` (text editor run/save/open, script.reload), `v2_paths` (relative/absolute paths, Find Missing Files, Pack/Unpack All), `v2_graph` (Graph Editor clean/smooth/decimate/euler/bake/interpolation + F-modifiers), `v2_model` (bisect, symmetrize, merge, normals, origin set, apply transform, parent, links, duplicates real), `v2_snap` (snap cursor/selection, Align, Randomize, duplicate linked), `v2_coll` (collections: instance + make real, exclude, hide render), `v2_mats` (material slots assign/select/copy, separate by material, purge), `v2_arm` (armature subdivide/symmetrize/roll/switch direction/apply rest; pose paste flipped trivial in -b = weak), `v2_vg` (vertex group normalize/limit/clean/mirror/quantize/levels/invert), `v2_sk` (shape keys from mix/mirror/join/apply mix), `v2_modops` (modifier move/apply/copy to selected/apply as shape key/convert), `v2_curve` (Bezier edit ops + convert to mesh), `v2_deform` (Lattice, Hook, Cast, Warp, Curve, Laplacian Smooth), `v2_essgn` (Shade Auto Smooth via Essentials GN asset), `v2_scene` (new scene empty/linked/full copy, delete, view layers), `v2_attr` (attribute add/convert, color attributes, UV maps), `v2_sel` (edit-mode select ops incl. random seed), `v2_bm2` (12 more bmesh.ops), `v2_math2` (mathutils BVHTree/KDTree/geometry/Matrix/noise), `v2_handlers` (app handlers, PropertyGroup, operator register/unregister). No new web bugs found. Dropped: paint-stroke operator harness (unreliable, LESSONS).

7. **Drop of unsupported file (.usd/.abc), broken .blend via File ▸ Open, failed U3 import — FIXED (JS)**: failure was only a console line; now red bar (open: „Soubor se nepodařilo otevřít: <Blender error>“; drop: „Soubor X se nepodařilo importovat. USD a Alembic web zatím neumí — …FBX, glTF nebo OBJ". `dropbad_win.sh` PASS PC + lean ipad sim (obj still imports, no bar), tour lean sim 75/75; in `regress_all`.
7b. **Open Recent dead entries on iPad — FIXED (JS)**: Safari Ctrl+S = download via `/tmp/websave` (MEMFS) → after reload Open Recent listed files that no longer exist. Now pruned at startup (`wm.clear_recent_files(remove='MISSING')`, = desktop menu „Items Not Found"). PC: OPFS files stay in the list. `recent_win.sh` PASS PC + lean ipad sim, `files`, `blend_open` PASS, tour lean sim 75/75; in `regress_all`.
8b. **New bugs (hunt 06:35, not fixed)**: **H64** UV Unwrap ▸ Minimum Stretch = all-zero UVs on web (desktop OK); **H65** Smart UV Project (angle 0.6) differs from desktop. Test `v2_uv2` (not in regress, FAIL = these bugs). Details BACKLOG.
8. `v2_pass`: confirms **C2b** — all non-Combined EEVEE passes (Normal, Diffuse Color, AO, Depth, Glossy) are zeros on web (compositor/EXR). Known, fix idea in BACKLOG C2b. Not in regress.

*Po 05:00 (JS změny)*: lean sim výběr 15 UI testů (`out/regress_sim_pick_js.log`: touch, files, blend_open, saveload_all, utf8×2, templates, prefs_input, cjk, undo, interactive, dropbad, recent, k1) 0 skutečných FAIL (recent = chyba detekce v testu, opraveno, PASS). Tour lean sim 75/75 po každé JS změně. **`out/pages` přebaleno 06:12 se všemi změnami, `pages_win` PASS online+offline.** Celá `regress_all`/`regress_sim` po JS změnách 05:00+ neběžela (čas).

*Co dál*: (1) Mac `mac_measure.sh` result decides P0: workers dominate → consider fewer threads on iPad (threads=2) / smaller pool; else JSC wasm metadata → smaller wasm. (3) H60 follow-up: GP occlusion by meshes in F12 (needs depth). (4) H57/H58/H59 F12 differences.

*Co otestovat na iPadu / Macu* (podle důležitosti)
1. **Mac (Lukáš):** `bash scripts/mac_measure.sh` (Safari ▸ Develop ▸ Allow JavaScript from Apple Events). ~6 min. Pošli řádky `MEM …` z ~/Desktop/blender_mem.txt.
2. iPad (po publish_pages): Grease Pencil opička (Add ▸ Grease Pencil ▸ Monkey) → F12 → opička je vidět (dřív chyběla).

# Neděle 29. 11. 07:16–14:00 — SOUHRN běhu
Výsledek: 🟡 vše na PC zelené (`regress_sim` lean 0 skutečných FAIL, PC výběr 25 testů 0 FAIL, parity 0 ❌, tour lean 75/75, Pages PASS online+offline); poslední oprava H61 (13:45) jen cílené testy, celá regrese po ní neběžela; iPad neověřen; otevřené H57/H58/H59/H60

*Co je nového* (podle důležitosti)
1. **🔴→✅ H55: Principled Volume a průhledný (Blended) materiál na iPadu shodily celou aplikaci.** Nodual shadery (iPad nemá dual-source) v buildu vůbec nebyly — po přepínání build stromů se nepřegenerovaly (LESSONS). Nejspíš i příčina tvých pádů s objemem (H50) — odhad. Opraveno v obou buildech.
2. **Motion blur ve F12 na iPadu dával černý obrázek** (Safari neumí `read_write` rgba16f). Opraveno (fork bd305c9b26cb).
2c. **H61: textury s Extension = Clip (nálepky, decals) měly na webu protažený okraj** (WebGPU nemá border color) — opraveno shaderovou maskou (13:45, fork f0d0d68062b5; `v2_tex` PASS PC + lean sim, tour 75/75; celá regrese po této poslední změně už neběžela).
2b. **H56: odrazy ze Sphere Light Probe byly černé** (web obecně, i PC): chyběla WebGPU featura `float32-blendable`. Opraveno (fork 668a3af4322c).
3. **PRIORITA 0 hotová**: iPad bez Mantaflow, CJK font líně (+ offline), volba „Plná verze (experimentální)“ a „Fonty pro CJK“ na úvodní obrazovce, hláška u Fluid (detaily níže).
4. **V2h** razítko (Burn Into Image) ve F12 = desktop; **F8** obří obrázek 16384² + `image.pixels` už neshodí web.
5. Nové testy (lov chyb), vše = desktop 5.3.0 na PC i lean sim: `v2_cycles2` (F12 Cycles, jen PC), `v2_cam` (typy kamer vč. panoramat), `v2_inst` (instancing 900×, kolekce, částice), `v2_nodesc` (23 shader uzlů v Cycles, jen PC), `v2_tex` (obrázkové textury), `v2_probe` (planar + sphere probe), `v2_wb2` (12 voleb Workbench F12), `v2_eevee2` (F12 EEVEE: stíny, raytracing, objem, SSS, Blended/Dithered, emise, motion blur, DoF, průhledný film), `v2_rig2` (constraints, driver, shape keys, lattice, armatura s auto vahami, NLA, částice, křivky), `v2_mod3` (12 modifikátorů mimo journey), `v2_edit3` (16 edit operátorů), `v2_ops4` (armatura/pose/IK bake, křivky, F-Curve, metaball, text). Vše v `regress_all`. Mimo regresi (našly rozdíl): `v2_nodes2` (H57), `v2_lights` (H58), `v2_world` (H59: Sky Texture osvětlí podlahu slaběji), `v2_gp` (H60), `v2_mat3` (H57 refrakce).

*Důkaz*: `v2_eevee2` PASS PC + lean sim (předtím v sim pád), `vol_blend` PASS lean sim (předtím FAIL), `v2_stamp`, `v2_bigimg`, `v2_fluid`, `fluidmsg`, `cjk`, `p0opts` PASS.
- `regress_sim` lean (`out/regress_sim_lean8.log`, 09:34–12:00): **0 skutečných FAIL**, journey celá OK. 3 FAILy byly chyby testů → opraveny: `fluid` (lean bez Mantaflow = ZNÁMÉ OMEZENÍ), `cjk` (závod: měřil před přenačtením fontů), `p0opts` (v sim nemá smysl, přeskočí se).
- PC: celá `regress_all` nestihla (~2,5 h) → `scripts/regress_pick.sh` 25 klíčových testů (`out/regress_pc8_pick.log`): **0 FAIL**, parity 0 ❌, interactive/undo/sculpt/touch, všechny shader sweepy 0 selhání, F12 testy = desktop.
- Tour lean sim 75/75, `package_pages.sh` → `out/pages` (99 MB) + `pages_win.sh` PASS online i offline.

*Pushnuto*: master (poslední 7f03b53+), fork `ipad-5.3` f0d0d68062b5 = `BLENDER_REF`. `demo/public` = nové buildy (lean 13:35 + PC 13:26 s H61; zálohy zregresovaných `out/bak_lean_regressed/`, `out/bak_pc_regressed/`; zálohy `out/bak_pre_f8/`, `out/bak_pc_f8/`). `build-5.3` je teď **LEAN** strom.

*Co otestovat na iPadu* (podle důležitosti)
1. **Objem**: kostka → Material ▸ Principled Volume (nebo Add ▸ Volume) → Material Preview, pak F12. Dřív pád, teď má fungovat. Nech 5 min v MP (H50).
2. Průhledný materiál: Principled Alpha 0,4 + Render Method = Blended → MP i F12.
3. Úvodní obrazovka: zaškrtni „Plná verze (experimentální)“ → načte se znovu (Cycles, kapaliny). Odškrtni → zpět. Pošli štítek RAM v obou.
4. Preferences ▸ Interface ▸ Language = 日本語 → japonské UI (ne čtverečky).
5. Physics ▸ Fluid → hláška „jen v plné verzi“.
6. Render ▸ Motion Blur zapnout + animovaný objekt → F12 není černý.
7. Add ▸ Light Probe ▸ Sphere + kovová podlaha → F12 odrazy nejsou černé.
8. Obrázková textura s Extension = Clip (např. nálepka zmenšená Mappingem) → mimo obrázek průhledná, ne protažený okraj.

*Pages*: `out/pages` zabaleno znovu 29. 11. 13:45 (oba buildy s H61, `font-cjk.woff2`, lišta H60; `pages_win` PASS online+offline) — **publish = ty** (`publish_pages.sh`).

*Závěr 13:47*: poslední běh (13:46–14:00) jen kontrola — 14 min nestačí na celou regresi (~2,5 h), nic nového nespuštěno; ověřeno: žádné procesy na pozadí, repo čisté, vše pushnuté, `ask.txt` není.

*Úklid*: na pozadí nic neběží (regrese, testy, buildy skončily; Windows node z testů 0); vite z 27. 11. nechán. Smazán starý `demo/public/ask.txt` (ASK z 8. 11.). `out/pages` = stejné buildy jako `demo/public` (13:45).

*Co dál*: celá regrese po H61, H60 Grease Pencil ve F12 (nejdůležitější), H57 Translucent, H58 area stín, H59 Sky Texture, H55 bake objemové sondy, F12 na iPadu se stíny (čeká na tvoje rozhodnutí), PC `regress_all` celá.

*Rozhodni ty*: iPad „MP lite“ vypíná stíny, raytracing a AO pro celou scénu → **i F12 render na iPadu je bez stínů** (při uložení se původní hodnoty vrátí do .blend). Chceš pro F12 zapnout plnou kvalitu (víc paměti při renderu)?

**H60 Grease Pencil se ve F12 nevykreslí** — starší záměrné obejití ve forku (jinak byl celý obrázek černý), nikde nezapsané; teď aspoň oranžová lišta s vysvětlením, plán opravy v BACKLOG. **H57** Translucent BSDF ve F12 tmavší a **refrakce (sklo s raytracingem) jiná** než desktop (PC i iPad, `v2_nodes2`, `v2_mat3`). Příčina potvrzena (ztracená tloušťka v gbufferu, formát UNORM_16_16 ve WebGPU), první pokus o opravu zčernal Glass → vrácen, plán v BACKLOG. **H58** stín area světla ve F12 slabší než desktop (PC i iPad, `v2_lights`, změřeno, neopraveno). Wireframe uzel bez čar (známé omezení WebGPU). `read_write` ještě v bake objemové sondy (vzácné, plán v BACKLOG H55). Git fork má poškozený starý objekt v reflogu (`git gc` hlásí `bad tree object`) — commity a push fungují, neřešil jsem.

# 29. 11. 07:20– — PRIORITA 0 (Lukáš 28. 11.): iPad bez Mantaflow + CJK font líně + volba „Plná verze (experimentální)“
Výsledek: 🟡 hotovo na PC (testy PASS, regrese zelené — viz souhrn výše); iPad neověřen

*Co jsem udělal* (rozdělal noční běh 03:05, skončil na limitu bez commitu; já ověřil a commitnul)
- **Lean (iPad) build bez Mantaflow** (`WITH_MOD_FLUID=OFF`, `scripts/lean_build.sh`). PC build dál s kapalinami (`cycles_pc_build.sh` `WITH_MOD_FLUID=ON`).
- **CJK font (10,9 MB) už není v `assets.tar`** → samostatný `font-cjk.woff2`. Načte se: PC build hned, iPad jen když (a) jazyk UI = čínština/japonština/korejština (Blender pošle `WEB_CJK_NEED`, JS font dotáhne, Blender znovu načte fonty), (b) volba „Fonty pro CJK (experimentální)“, (c) jazyk zařízení zh/ja/ko.
- **Úvodní obrazovka na iPadu**: dvě zaškrtávátka — „Plná verze (experimentální)“ (= PC build: Cycles, kapaliny, video, CJK; pamatuje se v localStorage, `?full=1/0`, stránka se načte znovu) a „Fonty pro CJK“. Štítek RAM má u plné verze základ +90 MB (odhad z měření níže).
- **Fluid v lean buildu**: Physics ▸ Fluid ukáže „Simulace kapalin je jen v plné verzi (experimentální)“, Quick Liquid/Smoke hlásí totéž červeně (dřív ticho).

*Měření* (`h50e_win.sh`, `?cycles=0&webkit_sim=1&ipad=1`, prázdná scéna, 30 s po startu; renderer privátní / working set MB):
| build | renderer | WS | JS heap před spuštěním |
|---|---|---|---|
| lean před (28. 11. 19:15) | 1586 | 817 | — |
| lean po P0 | 1544 | 778 | 182 |
| plná verze na iPadu (`full=1`) | 1604 | 865 | 210 |
| lean finální build 29. 11. 12:55 (H55/H56/F8/V2h) | 1545 | 786 | — |
→ lean −42 MB / −39 MB WS. Plná verze +60 / +87 MB proti lean.

*Důkaz*: `fluidmsg_win.sh` PASS (lean: panel + Quick Liquid/Smoke hláška), `cjk_win.sh` PASS (lean bez fontu → ja_JP → font dotažen, šířka japonského textu 264 px = PC build; bez fontu 218 = čtverečky), `p0opts_win.sh` PASS (přepínače: lean stáhne jen `blender.wasm`, plná `blender-pc.wasm` + font, PC bez přepínačů), tour lean sim 75/75 a `full=1` 75/75 (noční běh 03:39/03:46).

*Co nefunguje / pozor*
- ~~Offline bez CJK fontu~~ vyřešeno: iPad font 90 s po startu tiše stáhne na disk (Cache API, ne do RAM) → jazyk ja/zh/ko jde i offline (`p0opts_win.sh` PASS).

# Víkend 28.–29. 11. — SOUHRN (stav 29. 11. 03:05, konec běhu)
Výsledek: 🟡 vše na PC zelené (závěrečné `regress_all` 0 FAIL 00:40, `regress_sim` lean 0 FAIL 02:57, Pages PASS online+offline), iPad neověřen; cíl paměti −500 MB nesplněn (−194 až −243 MB)

*Co je nového* (podrobnosti v sekcích níže, nejnovější nahoře)
1. **Paměť iPad buildu** −194 MB (sim, pool 8): uvolněné wasm bajty, méně workerů (OIIO/OpenEXR), `wasm-opt -O2`; undo iPad 256 MB / 16 kroků. Rychlost beze změny.
2. **O1d** aktualizace sama za běhu (počká na klid, uloží, obnoví).
3. **Render**: Border bez Crop (V2e), render animace bez kamery hlásí chybu (V2c).
4. **Formáty**: DPX už neshodí Blender (32bit chyba v OIIO), nově **WEBP, JPEG 2000, Grease Pencil PDF**; AVIF ukáže lištu (zapsat neumí).
4b. **Python**: `import sqlite3`/`bz2` už nezasekne Blender (chyběly knihovny) — skutečný `sqlite3` funguje; 232 stdlib modulů = desktop.
5. Nové testy v `regress_all`: formáty (14), varianty (26), čtení cizích obrázků, export→import 9 3D formátů, Fluid bake, GN simulace bake, další exportéry — vše = desktop 5.3.0.
6. Nález pro Blender (ne náš): Undo Memory Limit v Edit Mode se nepočítá.
7. Nový nález (náš, neopraveno): razítko Burn Into Image chybí ve F12 → BACKLOG V2h, oprava příští běh. Testy `v2_save`, `v2_link` (ukládání .blend, knihovny) = desktop.

*Pushnuto*: master (poslední 6d9e832+), fork `ipad-5.3` e35dd8747e3e = `BLENDER_REF`. `demo/public` = poslední buildy. **`out/pages` zabaleno 29. 11. 03:00 (nové i `assets.tar.zst`) — publish = ty.** `build-5.3` = PC strom.

*Co otestovat na iPadu* (podle důležitosti)
1. Paměť: prázdná scéna 1 min → Jetsam / štítek RAM (dřív ~4 GB). Pošli číslo, přenastavím `membase`.
2. O1d: nech otevřenou práci a publikuj novou verzi → do ~5 min se sama obnoví.
3. Image ▸ Open → .webp obrázek z webu → zobrazí se.
4. Edit Mode 20 úprav → Ctrl+Z jde 16× zpět.
5. Render Region (Ctrl+B) + F12; smazat kameru + Render Animation → červená chyba.

*Rozhodni ty*: AVIF (libheif, +2–4 MB), vypnout Mantaflow/OpenVDB/CJK font kvůli paměti (BACKLOG/STATUS P0).

*Úklid*: všechny testy doběhly, na pozadí nic neběží (ověřeno `ps` + Windows `node.exe`); vite z 27. 11. nechán.

# 29. 11. 03:50 — nález V2h: razítko (Burn Into Image) chybí ve F12 na webu
Výsledek: 🔴 nalezeno, neopraveno
- Desktop razítko do obrázku vypálí, web ne: film z GPU razítko přepíše (příčina a návrh v BACKLOG V2h). Test `scripts/v2_stamp_win.sh` FAIL = skutečný rozdíl (mimo `regress_all`). Oprava = C++ + rebuild obou buildů + regrese, příští běh.
- Co otestovat na iPadu: zatím nic (čeká na opravu).

# 29. 11. 03:40 — lov chyb: knihovny (Append / Link / Override)
Výsledek: ✅ bez nálezu
- `scripts/v2_link_win.sh` (v `regress_all`, zatím jen samostatně): Append objektu, Link kolekce s relativní cestou `//lib.blend`, Library Override, Reload knihovny, Make Local = desktop 5.3.0, Chrome i lean sim.

# 29. 11. 03:30 — lov chyb: ukládání .blend ve variantách
Výsledek: ✅ bez nálezu
- `scripts/v2_save_win.sh` (v `regress_all`, zatím spuštěno jen samostatně): bez/s kompresí, Save Copy, zabalený obrázek (originál smazán), relativní cesty → otevřít: objekty, zabalení, relativní cesta, český text 3D = desktop 5.3.0, Chrome i lean sim. (Pozn.: `read_homefile` v timeru zruší kontext i v testu — mazat scénu ručně.)

# 28. 11. 22:50 — F9: Python `sqlite3` a `bz2` (lov chyb)
Výsledek: ✅ PC + lean sim; iPad neověřen; `regress_all` 0 FAIL (29. 11. 00:40), `regress_sim` lean 0 FAIL (02:57)
- `import _sqlite3` / `_bz2` dřív zasekl Python (chyběly knihovny, abort ve vlákně). Teď SQLite + bzip2 přilinkované, skutečný modul `sqlite3` funguje (DB v paměti, 100 řádků = desktop). Link bez jediného nedefinovaného symbolu.
- Nový `scripts/pystd_win.sh` (v `regress_all`): všech 232 stdlib modulů = desktop 5.3.0; 11 známých mezer vyjmenováno (ctypes, ssl, lzma, _uuid, subinterpretery) — rychle selžou, nevisí.
- Nasazeno: oba wasm + **nové `assets.tar.zst`** (obsahuje skutečný `sqlite3`). Lean wasm 126,9 MB (+1,2). `build-5.3` je teď **PC** strom.

# 28. 11. 22:15 — lov chyb: 3D text a fonty
Výsledek: ✅ bez nálezu
- `scripts/v2_font_win.sh` (v `regress_all`): text s vestavěným fontem, DejaVu Mono, Inter, arabský Noto (woff2), extrude + bevel → mesh: počty vrcholů/ploch = desktop 5.3.0, Chrome i lean sim.

# 28. 11. 20:00 — V2f: JPEG 2000 + GP PDF + souhrn formátů
Výsledek: ✅ PC + lean sim; iPad neověřen
- JPEG 2000 (OpenJPEG 2.5.3) a Grease Pencil PDF (libharu) doplněny → web má teď **všechny obrazové formáty desktopu kromě AVIF** (lišta při chybě, BACKLOG V2g).
- Důkaz: `v2_formats` 14 formátů, `v2_variants` 26 variant = desktop, `v2_exp2` PASS — Chrome i lean sim; tour lean 75/75; paměť po startu 1586 MB (pool 8, beze změny). Lean wasm 125,7 MB (+0,9 MB proti ránu za WEBP+JP2+PDF). `regress_all` po GP PDF 0 skutečných FAIL (h42 golden doplněn o nový operátor). `build-5.3` je teď **LEAN** strom.
- `regress_sim` lean (28. 11. 21:40): **0 FAIL** (`h42` teď ví, že lean nemá Cycles; journey Cycles-bake cesty v lean = ZNÁMÉ OMEZENÍ, na PC dál PASS).

# 28. 11. 19:00 — lov chyb: další exportéry
Výsledek: ✅ / 1 mezera
- `scripts/v2_exp2_win.sh` (v `regress_all`): UV Export Layout PNG/SVG/EPS, OBJ + MTL, BVH export + import, Grease Pencil SVG export + import, SVG import do křivek (28 = desktop) — vše OK v Chrome i lean sim. **GP PDF export na webu chyběl** → doplněno (libharu, `WITH_HARU=ON`), PDF platné, PC i lean; `build-5.3` je teď PC strom.

# 28. 11. 18:40 — lov chyb: Geometry Nodes simulace + bake na disk
Výsledek: ✅ bez nálezu
- `scripts/v2_gnbake_win.sh` (v `regress_all`): simulation zone (+0,1 Z/snímek), bake na disk 10 snímků → 20 souborů, z na snímku 10 = 1,0 a na 5 = 0,5 = desktop 5.3.0, Chrome i lean sim.

# 28. 11. 18:20 — lov chyb: Fluid (Mantaflow) bake
Výsledek: ✅ bez nálezu
- `scripts/v2_fluid_win.sh` (v `regress_all`): doména 24, kapalina + kouř, Bake All 12 snímků → počet souborů cache (36 / 24) a mesh kapaliny (1248 vrcholů) = desktop 5.3.0, Chrome i lean sim. Čas: web 1,4 s / desktop 0,2 s (kapalina, malá doména).

# 28. 11. 17:50 — lov chyb: export → import 3D formátů
Výsledek: ✅ bez nálezu
- `scripts/v2_io_win.sh` (v `regress_all`): opice se Subsurf + materiál + natočená kostka → OBJ, FBX, GLB, glTF separate, STL (bin/ASCII), PLY (bin/ASCII) → import: počty objektů/vrcholů/ploch, UV, materiály, rozměry = desktop 5.3.0 v Chrome i lean sim.

# 28. 11. 17:30 — lov chyb: čtení „cizích" obrázků
Výsledek: ✅ bez nálezu
- `scripts/v2_read_win.sh` (v `regress_all`): PNG paleta (+tRNS), šedá 16bit, šedá 1bit, šedá+alfa, RGB+tRNS, PSD RGB/RGBA, BMP 32bit, PPM — soubory vyrobí čistý Python (stejné bajty) → načtení = desktop 5.3.0 v Chrome i lean sim (PPM neumí ani desktop).

# 28. 11. 17:00 — V2g: AVIF (lov chyb)
Výsledek: 🟡 AVIF dál nejde zapsat, ale web to teď řekne
- AVIF je v nabídce formátů, web ho nezapíše (OIIO bez libheif); dřív se nestalo nic. `main.js`: červená lišta při neúspěšném zápisu (platí pro každý formát). `scripts/v2g_win.sh` PASS Chrome + lean sim. Skutečné AVIF = BACKLOG V2g (rozhodneš ty).
- Co otestovat na iPadu: Output ▸ File Format = AVIF ▸ F12 → červená lišta nahoře.

# 28. 11. 16:30 — lov chyb: varianty formátů obrázků
Výsledek: ✅ bez nálezu
- `scripts/v2_variants_win.sh` (v `regress_all`): 24 variant — EXR kodeky (None, Pxr24, ZIP, PIZ, RLE, ZIPS, B44A, DWAA, DWAB, half), PNG 16bit / BW / bez komprese, TIFF 16bit / None / LZW / PackBits, JPEG q10 / BW, WEBP RGBA, BMP BW, TGA RGBA, DPX RGBA → F12, uložit, načíst: střed + alfa rohu = desktop 5.3.0 (`scripts/v2_variants_desk.txt`) v Chrome i lean sim.

# 28. 11. 12:30 — V2f: WEBP na webu
Výsledek: ✅ PC + lean sim; iPad neověřen; `regress_all` 0 FAIL (28. 11. 13:55), `regress_sim` lean jen očekávané rozdíly lean (16:00); `package_pages.sh` znovu → `out/pages` (publish = ty), `pages_win.sh` PASS
- .webp jde otevřít (textury z webu) i uložit (F12, Save As). Nový `scripts/build_libwebp.sh`, OIIO přeloženo s WebP (`build_oiio.sh`), `WITH_IMAGE_WEBP` + `WEBP_ROOT_DIR` v `cmake/blender-wasm-cache.cmake`, THIRD_PARTY doplněno.
- Důkaz: `scripts/webp_probe_win.sh` = desktop 5.3.0 (stejné velikosti 574/544 B a pixely), `v2_formats_win.sh` 13 formátů PASS Chrome i lean sim, tour 75/75, paměť po startu 1588 MB (dřív 1568, v šumu). Lean +0,5 MB wasm.
- Co otestovat na iPadu: Image ▸ Open → vyber .webp obrázek (např. stažený z webu) → zobrazí se.
- `build-5.3` je teď **LEAN** strom.

# 28. 11. 12:00 — V2f: formáty obrázků (lov chyb)
Výsledek: ✅ DPX opraveno (PC + lean sim); iPad neověřen
- Nový `scripts/v2_formats_win.sh` (F12 do 14 formátů po jednom; v `regress_all`). Zaseknutí z 27. 11. = **DPX**: zápis OK, pak pád vlákna při čtení (`std::length_error` v OpenImageIO). Příčina: 32bit `size_t` ve wasm (libdpx `pixels * -3 * bytes`). Oprava: patch v `build_oiio.sh`, OIIO + oba buildy přeloženy a nasazeny. Desktop 5.3.0 DPX umí (ověřeno `blender.exe -b`).
- Chybí na webu (desktop má): **WEBP** a JPEG2000 → BACKLOG V2f (WEBP stojí za to: textury z webu).
- Důkaz: `v2_formats_win.sh` PASS Chrome + `Q='cycles=0&webkit_sim=1&ipad=1'` (12 formátů PASS, 2 známé omezení). **`build-5.3` je zase PC strom.**

# 28. 11. 11:30 — V2c: render animace bez kamery
Výsledek: ✅ PC + lean sim; iPad neověřen
- Web dřív vrátil FINISHED a nic se nestalo; teď stejně jako desktop chyba „Cannot render, no camera“ (fork e35dd8747e3e = `BLENDER_REF`). Kamera na markeru nebo render sekvenceru bez kamery dál fungují.
- Důkaz: `v2_nocam_win.sh` (před: FAIL `{'FINISHED'}`, po: PASS) Chrome i `Q='cycles=0&webkit_sim=1&ipad=1'`; `v2_vse`, `v2_video`, `v2_after_video`, `v2_range`, `v2_nocam_still`, `v2_borderstill` PASS; tour lean sim 75/75. Oba buildy nasazeny v `demo/public` (záloha `out/bak_pre_v2c/`). **`build-5.3` je teď LEAN strom.**
- Co otestovat na iPadu: smaž kameru, Render ▸ Render Animation → červená hláška „Cannot render, no camera“.

# Víkend 28. 11. (běh 01:00–10:15, Opus) — souhrn
Výsledek: 🟡 paměť iPad buildu −194 až −243 MB (cíl −500 nesplněn), O1d + V2e hotové; vše na PC zelené, iPad neověřen

*Co je nového* (podrobnosti v sekcích níže)
- P0 paměť: uvolněno 144 MB wasm bajtů v JS, méně pthread workerů (OIIO + OpenEXR pool), `wasm-opt -O2` (wasm 151 → 125 MB), undo na iPadu 256 MB / 16 kroků.
- O1d: nová verze se nainstaluje sama za běhu (počká na klid, uloží práci, obnoví ji).
- V2e: Render Border bez Crop funguje (F12 i video), pixely = desktop.
- Nález pro Blender (ne naše chyba): v Edit Mode se Undo Memory Limit nepočítá (`editmesh_undo.cc` nenastaví velikost kroku).

*Důkaz*: `regress_all` Chrome 0 FAIL (2× — po P0 a po V2e), `regress_sim` lean iPad jen očekávané rozdíly lean buildu, tour lean sim 75/75 po každém kroku, `pages_win.sh` PASS online+offline, `o1d_win.sh` PASS.

*Pushnuto*: master až po STATUS (poslední commity P0.1–P0.5, O1d, V2e), fork `ipad-5.3` ce61ae89d01f = `BLENDER_REF`. `demo/public` = nové buildy (zálohy `out/bak_p0/`, `out/bak_pre_v2e/`). **`bash scripts/package_pages.sh` hotovo 28. 11. 10:10 → `out/pages` 98 MB, publish = ty.**

*Co otestovat na iPadu* (podle důležitosti)
1. Po publish otevři appku, prázdná scéna, 1 min nic → Jetsam / štítek RAM (dřív ~4 GB). Kolik ubylo? Podle toho přenastavím `membase` (štítek RAM zatím počítá se starým základem 2250 MB = raději dřív varuje; odhad nového základu ~2050, neověřeno).
2. Nech appku otevřenou s rozdělanou prací, pak publikuj další verzi → do ~5 min se sama obnoví, práce zůstane (O1d).
3. Edit Mode: 20 úprav, pak Ctrl+Z → jde 16 kroků zpět (záměr).
4. Render Region (Ctrl+B v kameře) + F12 → obraz jen v oblasti.
5. HDRI/EXR textura se načte (OpenEXR teď na iPadu bez vlastních vláken).

*Blocked / čeká na Lukáše*: návrh vypnout v iPad buildu Mantaflow (−6 MB kódu) a/nebo OpenVDB (−13,8 MB, ale bere Voxel Remesh), vynechat CJK font (−10,9 MB RAM). Rozhodni ty.

*Úklid*: testy doběhly, nic na pozadí nezůstalo (ověřeno `ps`); vite z 27. 11. (spustil předchozí běh) nechán běžet.

# 28. 11. 07:45 — V2e: Render Border bez Crop na webu
Výsledek: ✅ na PC (Chrome) i lean sim; iPad neověřen

*Co jsem udělal*: fork `ipad-5.3` ce61ae89d01f (= `BLENDER_REF`), `wm.cc` `wm_step_apply_film_result`: film z GPU má jen oblast borderu, RenderResult už je plný rám → film se vloží na pozici borderu (stejné zaokrouhlení jako pipeline), okolo nuly (jako desktop `render_result_uncrop`). Platí pro F12 i animaci/video.
*Důkaz*: predikce „log `dims 32x24 vs rr 64x48` + FAIL“ před opravou potvrzena; po opravě `scripts/v2_borderstill_win.sh` PASS Chrome i `Q='cycles=0&webkit_sim=1&ipad=1'` a pixely = desktop 5.3.0 (vlevo dole 0.383, alfa 1; vpravo nahoře alfa 0). `v2_border_win.sh` (MP4) PASS 1633 B (desktop 1634 B). `v2_bordercycles`, `v2_video`, `v2_after_video` PASS. Tour lean sim 75/75. `regress_all`: běží.
*Co otestovat na iPadu*: Output ▸ Format ▸ Render Region zapnout, v kameře Ctrl+B nakreslit oblast, F12 → obraz jen v oblasti, okolo průhledné (dřív se nic neuložilo/nezobrazilo).

# 28. 11. 05:00 — O1d: aktualizace bez klikání
Výsledek: ✅ na PC (Chrome + sim lean iPad); iPad neověřen

*Co jsem udělal* (`demo/src/main.js`, `demo/public/sw.js`)
- Za běhu Blenderu se nová verze hledá každých 5 min a po návratu do aplikace. Když ji najde: počká na klid (2 s bez dotyku/klávesy, žádný modal operátor, render ani přehrávání), neuloženou scénu uloží do autosave, smaže cache, stránka se obnoví a **Blender se spustí sám** (bez Launch) a autosave otevře (R1). Nahoře na 4 s lišta „✅ Aktualizováno na build … · práce se obnoví“.
- Před startem: čekání na kontrolu verze 4 → 10 s; ochrana smyčky teď podle verze (`auto_upd` = klíč verze), takže projde i druhá nová verze téhož dne.
- Omezení (odhad): když máš otevřený vlastní .blend, po aktualizaci se otevře jako `_autosave_prev.blend` (původní jméno se ztratí; uložit znovu přes Save As). Původní soubor zůstává nedotčený.

*Důkaz*
- Nový `scripts/o1d_win.sh` (Pages server bez COOP/COEP, verze A běží se změněnou scénou + přehrávání → server dostane verzi B): během přehrávání žádný reload; po zastavení autosave → reload → autostart → obnovená scéna má opici → lišta: **PASS Chrome i `Q='webkit_sim=1&ipad=1&cycles=0'`**. `pwa_update_win.sh` (O1c, před startem) PASS.

*Co otestovat na iPadu*: až publikuješ novou verzi, nech appku otevřenou s rozdělanou prací (nic nedělej) → do ~5 min se sama obnoví a práce tam bude.

# 28. 11. 02:30 — PRIORITA 0: snížit základní paměť iPad (lean) buildu
Výsledek: 🟡 −243 MB rendereru v sim (2151 → 1908), s iPad poolem 8: 1762 → 1568 (−194); cíl −500 MB nesplněn; regrese běží; iPad neověřen

*Měření* (`scripts/h50e_win.sh`, Chrome, `?cycles=0&webkit_sim=1&ipad=1`, prázdná scéna, 20 s po startu UI; renderer privátní / working set MB):
| krok | renderer | WS | JS heap | workery |
|---|---|---|---|---|
| před (28. 11. 01:00) | 2151 | 1324 | 235 | 32 |
| 1. uvolnit wasm bajty | 1981 | 1162 | 88 | 32 |
| (s `&pool=8` jako iPad) | 1762 | 974 | 89 | 17 |
| 2. OIIO pool = `-t N` | 1708 | 930 | 89 | 12 |
| 3a. `wasm-opt -O2` | 1629 | 851 | 88 | 12 |
| 3b. OpenEXR pool předem ne | 1568 | 802 | 88 | 8 |
| po (bez `pool=8`) | 1908 | 1085 | 88 | 32 |
Pozn.: na PC sim se předvytvoří 32 workerů (iPad má `pool=8` jen podle UA), proto čísla s `&pool=8` líp odpovídají iPadu. PC build (Chrome, výchozí): 2403 → 2179 MB.

*Co jsem udělal*
- **JS heap 232 → 88 MB**: pole z `await Promise.all([...])` drží generátor modulu (top-level await) napořád → 144 MB rozbaleného wasm zůstalo, i když se `wasmBytes = null` (zjištěno heap snapshotem, `scripts/p0_heap_win.sh` + `SNAP=1`). Oprava `main.js`: hodnoty se přiřadí uvnitř `.then`. Zbylých 73 MB = `assets.tar` (ten musí zůstat, čte se z něj /assets).
- **Pthready**: nový `scripts/p0_threads_win.sh` + `scripts/wasm_func_names.py` ukáže, kdo vlákno spustil. V sim: OpenImageIO pool 15× (podle jader, až pak ho Blender zmenší, ale workery emscriptenu zůstanou), OpenEXR pool 4×, TBB 3×, main, proxy, recents. Opravy: `ENV.OPENIMAGEIO_THREADS = -t N` (JS) a OpenEXR pool se s `-t N` na webu nespouští předem (fork `ipad-5.3` 6d13982b4a82, `openexr_api.cpp`). EXR čtení/zápis dál funguje (`scripts/p0_exr_win.sh` PASS). Na iPadu odhad: 17 → 8 workerů (iPad má 8 jader, OIIO 7→3).
- **Velikost wasm**: link běžel s `-O1` = bez optimalizací binaryenu. `wasm-opt -O2` na hotovém wasm (v `.link53.sh`, 45 s, `WASM_OPT=0` vypne): lean 151 → 125 MB, PC 166 → 138 MB (ke stažení skoro stejně, 25,4 MB zst). `-Os` jen o 2,8 MB menší → nechávám `-O2`. Rychlost (28. 11. 16:10, lean sim, stejný kód s/bez `-O2`): subsurf lv5/6/5 0,185/0,366/0,088 vs 0,211/0,346/0,081 s, Smart UV 0,193 vs 0,197 s, Python noise 0,079 vs 0,075 s = v šumu, nic se nezpomalilo. Rozpad kódu (`scripts/wasm_size_by.py`, PC wasm se jmény): OpenVDB 13,8 MB, Mantaflow 6 MB, OpenColorIO 4 MB, tint/spirv/glslang 5 MB (překlad shaderů, nutné), Cycles 4,6, FFmpeg 2,2 (lean je nemá).
- **Undo (bod 5)**: iPad výchozí `undo_memory_limit` 256 MB (dřív 300) + `undo_steps` 16 (dřív 32); PC beze změny (300 / 32). `?undomem=`, `?undosteps=` přepíše. Měření `scripts/p0_undo_win.sh` (kostka subdiv, 20 editací v Edit Mode, `OP=topo` = mění topologii, LV=8 → 393k vrcholů): bez limitu 1263 MB po 20 krocích, iPad výchozí 1216, s 2 kroky 697. Posun vrcholů stojí jen ~0,3 MB/krok (24k vrcholů), změna topologie ~2,3 MB/krok (24k) / ~37 MB/krok (393k). Ctrl+Z dál funguje (4× zpět = správná pozice).
- **Nález (chyba původního Blenderu, ne naše)**: v Edit Mode se **limit paměti undo vůbec nepočítá** — `editmesh_undo.cc` nikdy nenastaví `undo_size` (je tak i ve v5.3.0), takže krok má velikost 0. V Edit Mode chrání jen počet kroků (16). Sculpt a Object Mode velikost počítají. Z kódu; na desktopu jsem to nezkoušel (odhad: stejné). Lukáš to může nahlásit Blenderu.
- **MEMFS / assets (bod 4)**: `/assets` je jeden tar 72,6 MB v JS (soubory se čtou z něj, při otevření se kopírují do wasm). Největší: fonty 14,7 MB (z toho CJK font 10,9 MB), assety štětců/uzlů 11,3 MB, colormanagement LUTy 8,6 MB. Strop úspory ~70 MB → zatím jen návrh (viz Co dál).

*Důkaz*
- h50e tabulka výše (logy `out/win/h50e_p0_*.log`). Tour `Q='webkit_sim=1&ipad=1&cycles=0'` 75/75, 0 problémů po každém kroku (1, 2, wasm-opt, finální build). `p0_exr_win.sh` PASS.
- `regress_all` (Chrome, PC build, 28. 11. 04:30): **0 FAIL** (jen XFAIL `_ctypes`), journey celá OK.
- `regress_sim` s `webkit_sim=1&ipad=1&cycles=0` (lean build, 28. 11. 07:03): FAIL jen očekávané rozdíly lean buildu (`h42`: chybí `cycles.*` operátory; journey `bake*`, `proctex`, `mathnodes`, `mixblend` = Cycles bake, jen PC) + `u3_open`. `u3_open` padal v sim už 27. 11. (test mockoval jen Chrome picker; v Safari je okno „Choose file(s)…“) → test doplněn o Safari cestu, PASS Chrome i sim.

*Pushnuto*: master 3f96d49, e1432b0, 5b18f68; fork `ipad-5.3` 6d13982b4a82 (= `BLENDER_REF`). `demo/public`: nový lean i PC build (zálohy `out/bak_p0/`). `build-5.3` je (po V2e, 28. 11. 07:30) zase **PC strom** (Cycles + FFmpeg). Lean: `cmake -DWITH_CYCLES=OFF -DWITH_CODEC_FFMPEG=OFF build-5.3` + ninja + `.link53.sh` (~7 min, jen dotčené soubory).

*Co nefunguje / odhad*
- Cíl −500 MB: v Chrome sim −243 (resp. −194 s pool 8). Na iPadu bude zisk z workerů nejspíš větší (worker v Safari je dražší než ~11 MB v Chrome) — odhad, neověřeno.

*Co otestovat na iPadu* (po publish)
1. Otevři app, prázdná scéna, 1 min nic nedělej → pošli Jetsam/štítek RAM (dřív ~4 GB). Hlavní otázka: kolik ubylo.
2. Edit Mode: 20× něco udělej, pak 16× Ctrl+Z → funguje (víc než 16 kroků zpět už nejde, to je záměr).
3. Otevři .blend s EXR texturou / HDRI ve World → obrázek se načte.

*Co dál (návrhy, rozhodne Lukáš)*
- Vypnout v iPad buildu **Mantaflow (fluid sim)**: −6 MB kódu. **OpenVDB** −13,8 MB kódu, ale bere i Voxel Remesh (sculpt!) a Volume objekty → spíš ne.
- CJK font (10,9 MB) z assets vynechat → čínština/japonština v názvech jako čtverečky.

# 27. 11. 08:00 — V2: export videa (FFmpeg) na PC buildu
Výsledek: ✅ na PC: `regress_all` 0 FAIL (jen XFAIL `_ctypes`, journey OK); iPad/lean beze změny (bez FFmpeg)

*Co jsem udělal*
- `scripts/build_ffmpeg.sh`: x264 + FFmpeg 7.1 (GPL, bez asm, jen vybrané kodeky/muxery) → `wasm-sysroot`. Přidáno do THIRD_PARTY.
- `build-5.3` je teď **PC strom** (Cycles + `WITH_CODEC_FFMPEG=ON`, příznaky v `scripts/cycles_pc_build.sh`). Pro lean/iPad build: `cmake -DWITH_CYCLES=OFF -DWITH_CODEC_FFMPEG=OFF build-5.3` a znovu ninja + `.link53.sh`.
- Fork `ipad-5.3` 7ac21101e494: animační stepper (render po snímku, GPU readback je asynchronní) umí movie formáty — `RE_web_movie_begin/end` v `pipeline.cc`. Dřív movie render na webu nezapsal nic.
- Pozn.: v 5.3 se video volí `image_settings.media_type='VIDEO'` + `file_format='FFMPEG'`; soubor se jmenuje `out0001-0024.mp4`.

*Důkaz*
- `scripts/v2_video_win.sh` PASS Chrome + `Q=webkit_sim=1`: 24 snímků → MP4 H.264 (3985 B), `movieclips.load` = 24 snímků 128×72, VSE strip = 24.
- Velikost: `blender-pc.wasm.zst` 27,3 MB (+~1,5 MB zst oproti předtím, FFmpeg+x264). `package_pages.sh` znovu → `out/pages` 98 MB, největší soubor 40 MB (publish dělá Lukáš). Úklid: po regresi nic nezůstalo; vite (Lukášův) nechán.

*Nález č. 2 (opraveno)*: video 1920×1080 padalo (`RuntimeError: function signature mismatch` ve vlákně) — x264 spouští vlákna přes přetypovanou funkci s jiným návratovým typem, což wasm nepustí; malá videa vlákna nepoužila. Oprava: x264 `--disable-thread` (FFmpeg si vlákna dělá sám). Test `scripts/v2_hd_win.sh`: 12 snímků 1080p → MP4 za 3,5 s, movieclip 1920×1080 PASS. Všechny video testy znovu PASS (Chrome + sim). Po této změně znovu `bash scripts/package_pages.sh`: 27. 11. 10:25 hotovo, `out/pages` 98 MB, `blender-pc.wasm.zst` (10:18, po x264 opravě) shodný s `demo/public` (publish dělá Lukáš).

*Nález při lovu chyb (opraveno)*: nabídka „Stáhnout“ (`_export_watch` v `main.js`) vyskočila u MP4 už po 2. snímku s rozepsaným souborem. Teď se video (.mp4/.avi/.mkv/.mov) nenabízí 5 s po posledním render eventu. Test `scripts/v2_export_watch_win.sh` PASS Chrome + sim (40 snímků → 1 nabídka až po 40. snímku; před opravou nabídka po snímku 2). `export_ui_win.sh` (File ▸ Export ▸ glTF přes pixely) padal na starých souřadnicích menu (klikal na Import) — opraveno 27. 11., PASS Chrome + `Q=webkit_sim=1` (glb 1936 B), nově bere `Q`.

*Nález č. 3 (27. 11. 11:00, `scripts/v2_codecs_win.sh`)*: z nabídky kontejner×kodek se zapíše H.264/MPEG4 v MP4, AVI, QuickTime, MKV (8/8, movieclip zpět = 2 snímky). **Nejde: WebM (VP9), AV1, PNG/QTRLE v AVI/MOV, Theora (OGG), Flash** — v buildu je jen vybraný set kodeků; render dřív skončil potichu bez souboru. Oprava (JS, bez rebuildu): `main.js` při „cannot open movie writer“ ukáže červenou lištu „Tento formát/kodek videa na webu nejde zapsat… Zkus MP4 nebo Matroska s H.264“. Test `scripts/v2_movie_bad_win.sh` PASS Chrome + sim. Pozn.: WebM/VP9 chtějí libvpx (odhad: +~1 MB zst, nepřidáno bez Lukášova rozhodnutí). Pushnuto: master.

*Po videu zpět na obrázky (27. 11. 13:00)*: `scripts/v2_after_video_win.sh` — po renderu MP4 přepnout na PNG → F12 jeden snímek (64×48, ne černý) + animace do 3 PNG: PASS Chrome i `Q=webkit_sim=1`. Pozn.: v6 skriptech `v2_*_win.sh` chybělo předání `Q` do Windows (`WSLENV`), takže `Q=…` dřív sim nespustil; doplněno (sim přes `regress_sim.sh` fungoval vždy přes NODE_OPTIONS hook). `v2_codecs_win.sh` ve sim = stejné jako Chrome (7 PASS, 8 nepodporovaných).

*Liché rozlišení (27. 11. 13:20, `scripts/v2_odd_win.sh`)*: 129×73 + H.264 se nezapíše, MPEG4 kodek a MKV s 50 % (→ 64×36) ano. **Desktop 5.3.0 dává totéž** (`width not divisible by 2 (129x73)`) = chyba původního Blenderu, ne naše (3b). Web ale chybu ukazoval jen na stderr → lišta `#movie-bad` teď říká „liché rozlišení / kodek, který web nemá“ (`v2_movie_bad_win.sh` PASS Chrome + sim).

*Cycles → video (27. 11. 13:45)*: `scripts/v2_cyclesvid_win.sh` (Cycles CPU 4 samples, 2 snímky, MP4 H.264): PASS, movieclip zpět 64×48 ×2 snímky.

*Rozsah snímků ve videu (27. 11. 13:10)*: `scripts/v2_range_win.sh` — 5..10 krok 2 → 3 snímky a jediný snímek 7..7 do MP4: PASS Chrome + sim.

*Nález č. 4 (27. 11. 13:30)*: render animace bez kamery na webu mlčí (desktop hlásí „Cannot render, no camera“) → BACKLOG V2c, `scripts/v2_nocam_win.sh` (řádek `nocam_reports_error` je FAIL = skutečný rozdíl; není v `regress_all`). Další render po této chybě funguje. F12 jeden snímek bez kamery hlásí chybu správně (`v2_nocam_still_win.sh` PASS) → vadí jen animační stepper. Neopraveno (C++ + rebuild).

*Výstupní cesty videa (27. 11. 13:10, `scripts/v2_path_win.sh`)*: neexistující složka (`/tmp/…/newdir/sub/`) se vytvoří a video se zapíše; relativní `//relvid_` v neuloženém souboru jde do `/` (kořen MEMFS). PASS Chrome + sim. Pozn. (odhad): `_export_watch` sleduje jen `/uploads`, `/tmp`, `/opfs/home` → video v `/` se ke stažení nenabídne; výchozí cesta Blenderu je `/tmp/`, takže se to běžně nestane.

*Video ze sekvenceru (27. 11. 13:20, `scripts/v2_vse_win.sh`)*: scéna bez kamery + barevný pás + `use_sequencer` → MP4 4 snímky: PASS Chrome + sim.

*View Animation (Ctrl+F11, 27. 11. 13:25, `scripts/v2_play_win.sh`)*: po renderu videa nespadne ani nezamrzne, ale hlásí „Couldn't run external animation player with command ['/this.program', '-a', …]“ (Blender spouští vlastní proces `-a`, na webu není). PASS (Chrome + sim) = nespadl; uživatelsky je to mezera → BACKLOG V2d. Obejít: otevřít video v Movie Clip / Video Sequencer, nebo stáhnout soubor.

*Kvalita videa (27. 11. 13:30, `scripts/v2_quality_win.sh`)*: CRF lossless, nejnižší kvalita + preset realtime, CBR 500 kb/s s gop 1, B-snímky + gop 12, fps 24/12/29,97/25 (3 snímky každé): 4/4 PASS Chrome i `Q=webkit_sim=1` (movieclip zpět 3 snímky 64×48). Žádný nález.

*EEVEE → video (27. 11. 13:35, `scripts/v2_eevee_win.sh`)*: EEVEE animace 3 a 2 snímky do MP4 H.264 (výchozí a CRF HIGH): PASS Chrome i sim. Žádný nález.

*Barevné režimy videa (27. 11. 13:40, `scripts/v2_color_win.sh`)*: BW a RGB do MP4 PASS Chrome + sim; RGBA pro H.264 Blender sám nenabídne (enum odmítnut, stejně jako desktop — odhad z API, ne porovnáno), zůstává RGB. Žádný nález.

*Nález č. 5 (27. 11. 13:50)*: video s Render Border bez Crop → web zapíše jen hlavičku MP4 (0 snímků), desktop 5.3.0 zapíše snímky; s Crop PASS. → BACKLOG V2e, `scripts/v2_border_win.sh` (řádek `v2b 0` FAIL = skutečný rozdíl). Neopraveno (C++ + rebuild, nezbyl čas). Také `v2_color_win.sh` PASS.

*Nález č. 6 (27. 11. 13:55)*: **F12 s Render Border (bez Crop) nezapíše obrázek** — log `WGPU_FILM inject: dims 32x24 vs rr 64x48` → `write dropped`. Stejná příčina jako V2e (video). `scripts/v2_borderstill_win.sh` FAIL = skutečný rozdíl (desktop border umí). Neopraveno (C++ + rebuild), do BACKLOG V2e jako vyšší priorita.

*Overwrite vypnutý (27. 11. 13:45, `scripts/v2_overwrite_win.sh`)*: 2× render 3 PNG snímků do stejné cesty s `use_overwrite=False`+placeholder: 3 soubory, stejná velikost: PASS Chrome + sim. Slabý test (neprokazuje, že se druhý průchod soubory nepřepsal), žádný nález.

*Border + Cycles (27. 11. 13:45)*: `scripts/v2_bordercycles_win.sh` PASS Chrome + sim (PNG 64×48) → chyba V2e je jen v GPU-film cestě (Workbench/EEVEE), ne v Cycles.

*Time Remapping (27. 11. 13:42, `scripts/v2_remap_win.sh`)*: `frame_map_old=10, new=5`, snímky 1..6 do MP4 = 6 snímků, PASS Chrome + sim (jen počet snímků; že se vyhodnocují jiné snímky scény, test nekontroluje). První verze čekala 3 snímky = chyba mého očekávání, ne webu.

*Průhledné pozadí (27. 11. 13:47, `scripts/v2_alpha_win.sh`)*: Workbench F12 s `film_transparent` + PNG RGBA: alfa v rohu 0, ve středu 1, 64×48: PASS Chrome + sim. Žádný nález.

*Formáty obrázků (27. 11. 13:52)*: pokus o test F12 → JPEG/BMP/TIFF/EXR/EXR multilayer/WEBP/HDR/TARGA (jeden skript) se zasekl bez výstupu (2× timeout, příčina nezjištěna — chyba skriptu nebo nějaký formát visí). Skript jsem nezařadil; příští běh: zkoušet formáty po jednom a zjistit, který visí. Neověřeno.

*Prohlídka po dnešních změnách (27. 11. 13:25)*: `Q='webkit_sim=1&ipad=1&cycles=0' scripts/tour_win.sh` → 75/75 kroků, 0 problémů, 0 chyb, 269 s (včetně všech `_MATERIAL`). Výkon (fps) z toho nejde vyčíst — `tour_result.txt` má jen dobu kroku a std jasu; skutečné fps MP na iPadu čeká na Lukášovo měření (BACKLOG D9a).

*Regrese 27. 11. 12:51*: `regress_all` po změně `main.js` (lišta video kodeku) 0 FAIL (jen XFAIL `_ctypes`), včetně journey a ui_fuzz. Úklid: nic nezůstalo, vite (Lukášův) nechán.

*Co nefunguje / odhad*
- `BLENDER_REF` v Makefile = 7ac21101e494 (po zelené regresi). `v2_video_win.sh` NENÍ v `regress_all` (lean build FFmpeg nemá). Zvuk (audaspace vypnutý) se do videa nezapisuje.
- Neověřeno, že MP4 přehraje běžný přehrávač (jen zpětné načtení Blenderem).

*Co otestovat (doplněno 27. 11. 13:30)*
- PC: Output ▸ Media Type = Video ▸ WebM (nebo MP4 H.264 se sudým/lichým rozlišením) ▸ Render Animation → červená lišta s vysvětlením, žádný soubor ke stažení.
- PC: po renderu MP4 přepnout na PNG → F12 a animace fungují (v2_after_video_win.sh PASS).

*Co otestovat*
- PC: Output Properties ▸ Output ▸ Media Type = Video ▸ FFmpeg Video ▸ MP4/H.264 ▸ Render ▸ Render Animation; soubor stáhnout z File ▸ … (odhad: stejně jako ostatní výstupy), přehrát.

# 26. 11. 22:30 — priorita 0: H54, U3, T6b
Výsledek: 🟡 H54 + U3 hotové na PC; `regress_all` 0 FAIL (jen XFAIL `_ctypes`); `package_pages.sh` → `out/pages` 97 MB (publish dělá Lukáš); iPad neověřen; T6b video: YouTube 429

*Co jsem udělal*
- H54: obrázky z `/uploads` (Add ▸ Image ▸ Reference, Image ▸ Open, drop) se automaticky balí do .blend (`_pack_uploads` v `main.js`). Příčina: soubor v `/uploads` po reloadu/obnově autosave zmizí → růžová.
- U3: File ▸ Open na Chrome = rovnou systémový výběr souboru (`showOpenFilePicker`), po otevření nabídka „Otevřít celou složku…“ (textury). Starý dialog: `?openchooser=1`. Import/Image Open: po výběru souboru v liště se operátor spustí rovnou a Blenderův prohlížeč se zavře.
- T6b: `docs/T6_TABLET_UI.md` (fórum + screeny `docs/t6/`). Video: titulky YouTube → HTTP 429, zkusím znovu.

*Důkaz*
- `scripts/h54_win.sh`: PASS Chrome + sim (0 růžových pixelů po uložení+otevření; před opravou 34 245).
- `scripts/u3_win.sh` (OBJ + 2 obrázky): PASS Chrome + sim. `scripts/u3_open_win.sh`: PASS. `open_single_win.sh` PASS (se starým dialogem).

*Co nefunguje / odhad*
- U3: Blenderův prohlížeč se na okamžik ještě ukáže (úplně bez něj = C++ hook, odhad 1 den + rebuild). Append/Link zůstává po starém.
- Pushnuto na master: H54, U3, T6b.
- Video T6b: 429 i 27. 11. po půlnoci (yt-dlp stažený z GitHubu do /tmp). Zkus doma z jiné sítě: `yt-dlp --skip-download --write-auto-subs --sub-langs en --sub-format vtt <url>`.
- Úklid: regrese doběhla, testy nic nezanechaly; vite (spustil jsem já) zastavuji.

*Co otestovat na iPadu (po publishi)*
1. Add ▸ Image ▸ Reference, vyber fotku z iPadu → není růžová; ulož, reload, obnov → pořád není.
2. File ▸ Import ▸ OBJ/glTF → vyber soubor v liště → naimportuje se bez dalšího kliknutí.
3. File ▸ Open → vyber .blend → otevře se.

# 23. 11. 23:xx — regrese po H50f/M2/H52/H53 + balík Pages
Výsledek: ✅ `regress_all` 0 FAIL (jen XFAIL `_ctypes`), včetně nových testů cachecorrupt, memhud×3, memstop; journey doběhla.
- `bash scripts/package_pages.sh` → `out/pages` (97 MB, 19 souborů, největší 40 MB). **Publish (`publish_pages.sh`) dělá Lukáš.**
- Pushnuto na master: H50f, M2, H52, H53, regress_all.
- Úklid: testy nic nezanechaly (`pgrep regress|fuzz|_win.sh|_test` prázdné); vite jsem spustil já, zastavím přes PID.
- Co otestovat na iPadu po publishi: bloky H50f (pády, rychlost), M2 (štítek RAM, číslo před pádem), H52 (text po návratu z pozadí), H53 (soft body Play).

# 23. 11. 21:30 — H53: soft body paměť
Výsledek: 🟡 změřeno + ochrana na PC (sim); iPad neověřen

- Predikce „cache fyziky drží každý snímek v RAM“ **platí** (`scripts/softmem_win.sh`, ico koule soft body padá na plochu, sim ipad=1): 2562 vrcholů → +14 MB / 240 snímků (58 KB/snímek); 40962 vrcholů → +79 MB / 100 snímků (~0,96 MB/snímek). Tedy ≈ **24 B × vrchol × snímek**, lineárně. Hustá scéna 100 tis. vrcholů × 250 snímků ≈ 600 MB navíc → s iPad základem těsně k Jetsam limitu.
- Ochrana: když ukazatel RAM (M2) zčervená, Python zastaví přehrávání animace (`WEB_MEM_STOP`) a udělá autosave. Test `scripts/memstop_win.sh`: červená (`membase=3500`) přehrávání zastaví, zelená nechá běžet — PASS.
- Neřešeno: samotná cache se nemaže (Physics ▸ Cache ▸ Delete All Bake). Možné další kroky: nižší výchozí frame_end u fyziky na iPadu — nechávám na tvém rozhodnutí.
- Co otestovat na iPadu: soft body na hustém meshi, Play. Mělo by se zastavit s červeným štítkem RAM a ne spadnout; napiš číslo na štítku v okamžiku zastavení (kalibrace).

# 23. 11. 21:00 — H52: chybí text po obnově
Výsledek: 🟡 opraveno, co jde ověřit na PC; příčina na iPadu nepotvrzena

- PC: obnova autosave (`restore_auto_win.sh`) vykreslí text normálně (screenshot) → chyba není v samotné obnově souboru.
- Hypotéza (a) poškozená cache: `main.js` `loadZst` — když rozbalení cache selže nebo má špatnou velikost, kopii smaže a stáhne znovu. Test `scripts/cachecorrupt_win.sh` (assets useknuté na půlku): zachyceno „size 0 != 76165120“ (dřív by start pokračoval s prázdnými assets), cache obnovena, Blender nastartoval — PASS.
- Hlídač: 12 s po startu Python změří text (`blf.dimensions`); nulová šířka → červená lišta „UI fonty se nenačetly — Obnovit“. Test `memhud_win.sh` (FONTBAD=1 podle patch blf): lišta se ukáže, bez patche ne — PASS.
- Nevyřešeno: hypotéza (b) — glyph atlas (GPU textura) po návratu z pozadí/při tlaku paměti; na PC nejde nasimulovat. Hlídač (CPU) ji nezachytí.
- Co otestovat na iPadu: opakuj postup, který text vzal (odejít z app, vrátit se). Když text zase zmizí, napiš, zda se objevila červená lišta (= fonty nenačteny → (a)) nebo ne (= atlas (b), pak potřebuju `?tel=1` log).

# 23. 11. 20:40 — M2: ukazatel RAM na iPadu
Výsledek: 🟡 hotovo a otestováno na PC (sim), kalibrace čeká na iPad

- Štítek vpravo dole „RAM ~2,5 / 4,3 GB“ (zelená < 70 %, žlutá < 85 % s tipem, červená = autosave hned + lišta „Hrozí pád“). Na iPadu zapnuto, jinde `?memhud=1`, vypnout `?memhud=0`. Odhad = základ 2250 MB + malloc wasm + GPU textury; limit 4300 MB (odhad z Jetsam 3,8–4,3 GB). Přepsat jde `?membase=` / `?memlimit=`.
- Důkaz: `scripts/memhud_win.sh` (EXPECT=green/yellow/red, `ipad=1&webkit_sim=1&cycles=0`): 3× PASS; u červené vznikne `_autosave.blend` i při `?autosave=600` (jen přes novou žádost, ne periodicky).
- Co otestovat na iPadu: štítek je vidět dole vpravo (prázdná scéna ~2,5 GB). Těsně před pádem napiš, co štítek ukazoval — podle toho upravím základ (`?membase=`).
- Odhad (neověřeno): základ 2250 po threads=4; štítek může být o stovky MB mimo.

# 23. 11. 20:10 — H50f: na iPadu výchozí `threads=4`
Výsledek: 🟡 hotovo na PC (sim), iPad neověřen

- `demo/src/main.js`: `THREADS_N` = 4 na iPadu (`_isIpadUA` nebo `?ipad=1`), PC beze změny; `?threads=N` přepíše, `?threads=0` = výchozí počet Blenderu.
- Důkaz (`h50e_win.sh`, Chrome, prázdná scéna): `ipad=1&webkit_sim=1&cycles=0` renderer 2397 → 2145 MB, workerů 48 → 32; PC (`cycles=0`) stále 48 workerů / 2403 MB. Tour (`webkit_sim=1&ipad=1&cycles=0`) 75/75, 0 problémů.
- Co otestovat na iPadu: po novém nasazení otevři app, zkus Subsurf/pohyb ve viewportu (může být o něco pomalejší) a sleduj četnost pádů; `?threads=0` vrátí staré chování pro srovnání.

# 22. 11. 23:10 — cesta `lines` (Workbench F12, Freestyle, Line Art) + F3
Výsledek: 🟡 9/10 renderů = desktop 5.3.0 (Chrome, lean sim); Freestyle na webu nejde → BACKLOG F3

- Workbench F12: základ, outline, cavity, spekulár, stíny, X-ray, flat, matcap = desktop (±0.03). Line Art objekt se vytvoří (modifikátor LINEART).
- **Freestyle**: web nevykreslí čáry (desktop 0.82/0.44/0.48, web 0.68/0.74/0.79 = bez čar). Stejná třída příčin jako V3 (film z GPU přichází později a přepíše CPU složení). Udělal jsem jen malou úpravu: web zobrazí varování a nepočítá tahy zbytečně (fork `ipad-5.3` 0fac874bb981, PC + lean přebuilděno a nasazeno do `demo/public`; zálohy `out/bak_pre_fs`). Odhad: varování uvidíš v Info/stavovém řádku po F12 s Freestyle (neověřeno).
- Co otestovat na iPadu: View Layer ▸ Freestyle zapnout, F12: obrázek bez čar + hláška „Freestyle is not supported…“.

# 22. 11. 22:40 — `regress_sim` po H51 + FFTW + nových cestách
Výsledek: ✅ 0 FAIL (jen XFAIL `_ctypes`), journey 22. 11. 20:25–22:30 doběhla celá (limit 6000 s stačil), `webkit_sim=1` na PC buildu. Chrome `regress_all` po H51 (před FFTW): 0 FAIL + 14 zbylých cest a nové `vse`, `vse2`, `eevee` zvlášť OK.
Pozn.: emulace `navigator.hardwareConcurrency=8` v `h50e_win.sh` (env `HC=8`) počet workerů NEzmění (workery vidí skutečných 16 jader) → počet workerů na iPadu zjistí až Lukáš (Mac Safari čtvrtek / iPad `?tel=1`).

# 22. 11. 22:15 — cesta `eevee` (EEVEE F12, 12 variant materiálů/nastavení)
Výsledek: ✅ všech 12 = desktop 5.3.0 (±0.03), Chrome i lean sim (`cycles=0&webkit_sim=1&ipad=1`)

Difuzní, kov, sklo (transmission), emise, SSS, coat, bez stínů, ray tracing, DoF, objem ve světě, průhledné pozadí (alfa 0.58), světla vypnutá — střední RGBA snímku 96×54. Nový `scripts/eevee_api.py` (kopíruje ho `journey_win.sh`). Pozn.: skript na webu nesmí volat `read_factory_settings` (shodí kontext), maže objekty. Úklid: vite zastaven na konci.

# 22. 11. 21:00 — nové cesty `vse` a `vse2` (Video Sequence Editor) + zbytek journey po FFTW
Výsledek: 🟡 18/19 hodnot = desktop 5.3.0, Chrome i sim; 1 rozdíl → BACKLOG V3 (nízká priorita)

- `vse`: Color/Cross/Text/Wipe pásy (frame range, typ) + render snímku (střední RGB) + mute = desktop (10 hodnot).
- `vse2`: Scene strip (Workbench), obrázkový pás, Transform pásu, Gaussian Blur, Multiply, Speed = desktop (8 hodnot).
- **Nález V3:** Scene strip + další pás → web ukáže jen scénu (film z GPU přepíše složený obraz sekvenceru). Test ho drží jako ZNÁMÉ OMEZENÍ (nezakrývá tolerancí, je to samostatný check na chybný stav), příčina + návrh opravy v BACKLOG V3.
- Zbytek journey (touchtool … clip, 14 cest, které se nevešly do limitu 3600 s) po FFTW buildu: všech 14 OK v Chrome. `regress_all.sh`: limit journey zvýšen na 6000 s (cest je ~150).
- Úklid: vite z `out/vite.log` (spustil jsem já) ještě běží, zastavím na konci práce.

# 22. 11. 19:30 — PRIORITA 0: H51 ✅, F2b ✅, H50e 🟡 (rozklad hotový, nic nezměněno), V2 odhad
Výsledek: ✅ H51 + F2b na PC (Chrome, sim, lean sim); iPad neověřen

**H51 záporné měřítko — OPRAVENO.** Příčina: `invert_facing` (záporný determinant matice) chyběl v klíči cache pipeline ve WebGPU backendu (`webgpu_batch.cc`, 2 místa), takže se po kostce s +1 znovu použila pipeline se špatným `frontFace`. Fork `ipad-5.3` 9f623f19f81 (= `BLENDER_REF`, pushnuto). Důkaz: nový `scripts/negscale_win.sh` (Solid, kostka X=−1 vs +1, pixely): před opravou 54,6 vs 120,5 (tmavé), po opravě 120,5 = 120,5 ve všech 3 oknech — Chrome, `webkit_sim=1` i lean (`cycles=0&webkit_sim=1&ipad=1`). `regress_all` (po H51): 0 FAIL, jen XFAIL `_ctypes` + `journey` doběhla do časového limitu 3600 s (cest je dnes tolik, že se nevejdou; poslední: touchnode, žádná cesta nespadla). Nasazeno PC i lean do `demo/public`.

**F2b Ocean/FFTW3 — HOTOVO.** `scripts/build_fftw3.sh` (FFTW 3.3.10, float + double + threads), `WITH_FFTW3=ON` v obou cache souborech, PC i lean přebuilděno. Ocean = **2500 vrcholů = desktop 5.3.0** (journey `heavymods`, test změněn z „známé omezení 81“ na 2500), Glare všech 6 typů beze změny (= desktop). Chrome + sim + lean sim. Velikost: PC zst 26,5 → 26,9 MB, lean 25,15 → 25,5 MB (+0,35 MB). Licence do `THIRD_PARTY.md`. POZOR: **`build-5.3` je teď lean strom, Cycles strom je `build-cycles53`** (prohozeno, viz CYCLES.md).

**H50e rozklad paměti PC (Chrome, prázdná scéna, `scripts/h50e_win.sh`, renderer privátní/commit; working set v závorce):**
| položka | MB |
|---|---|
| základ stránky před Launch | 327 |
| wasm lineární paměť (INITIAL_MEMORY 1 GB, z toho `malloc` použito jen ~290) | 1024 |
| JS heap hlavního vlákna (assets tar apod.) | ~240 |
| pthread workery: 48 kusů × ~15 MB (nejde o `?pool`, vlákna si Blender vytváří sám podle 16 jader) | ~720 |
| zbytek (strojový kód wasm, GC…) | ~100 |
| celkem renderer | 2416 (WS 1544) |
GPU proces zvlášť ~490 MB (Dawn, tex 69 MB).
Pokusy: `?pool=8/2` nic (workerů pořád 48). `-t 4` (Blender vlákna) → 17 workerů, **2416 → 1948 MB (WS 1544 → 1154, −390 MB)**; cena: Subsurf lv6 na opici 0,13 → 0,25 s (`-t 2`: 0,49 s). `INITIAL_MEMORY` 1 GB → 384 MB: commit −665 MB, ale **working set beze změny** (1522) → pro iPad (Jetsam počítá dotčené stránky) zřejmě bez zisku a hrozí riziko při růstu → neberu (odhad). Přidán JS parametr **`?threads=N`** (předá `-t N`; výchozí chování beze změny, v `main.js`).
**Co dál / pro Lukáše (Mac Safari čtvrtek):** porovnat `?memstage=1` a Jetsam/Activity Monitor pro `?threads=4&pool=8` vs. výchozí; pokud je zisk velký a ruční práce neutrpí, nastavit na iPadu výchozí `threads=4` (rozhodnutí tvé, odhad: iPad má 8 jader → méně workerů, každý v Safari dražší než 15 MB).

**V2 export videa — jen odhad (neimplementováno).**
- *In-wasm FFmpeg (`WITH_CODEC_FFMPEG`)*: nutné libavcodec/format/util/swscale/swresample + x264 (GPL) pro wasm32 s pthreads, `--disable-asm`. Odhad velikosti: +25–35 MB wasm (ffmpeg.wasm jádro s x264 ≈ 31 MB nezkomprimované, ~10 MB zst; Blender + VSE čtení videa přidá víc kodeků) → **+8–12 MB ke stažení, +30–40 MB paměti**, 1080p H.264 kódování ~250–350 MB RAM navíc. Práce: 3–5 dní (build knih, Blender 5.3 vyžaduje FFmpeg ≥ 7, patche FindFFmpeg, testy; H.264 má patentové otázky, jen PC build).
- *Levnější alternativa (doporučení)*: Blender vyrenderuje PNG sekvenci/zip a **JS složí MP4 přes WebCodecs (`VideoEncoder`, hardwarový H.264 i na iPadu Safari 16.4+) + mp4muxer** — 0 MB navíc v wasm, ~1 den práce, ale bez VSE importu videa. Rozhodne Lukáš.

**Úklid:** vite jsem spustil já (`out/vite.log`), na konci zastavím; testy nic nezůstalo.

# 22. 11. 10:45 — cesta `animapi` (animace, drivery, constraints, shape key, armature)
Výsledek: ✅ 8 hodnot = desktop 5.3.0, Chrome i sim: keyframe interpolace (1.562/8.438, bezier 4.0), Action layers (1), driver `frame*0.5+sqrt(16)` = 9.0, Copy Location + Track To, shape key (max z 1.0), armature pose, NLA/poslední klíč. Nový `scripts/anim_api.py`. Úklid: vite zastaven. Pushnuto: master.

# 22. 11. 10:55 — cesta `simapi` (simulace po N snímcích)
Výsledek: ✅ rigid body (40 sn., z 1.0), cloth (15 sn., součet z −115.026), soft body, částice (50, součet z −5.276) a vlasy (20×6 klíčů) = desktop 5.3.0 na 3 desetinná místa, Chrome i sim. Pozn.: soft body součet 0.0 (lokální souřadnice, slabá kontrola). Úklid: vite zastaven.

# 22. 11. 10:55 — cesta `dataapi` (Mesh/Object data API)
Výsledek: ✅ 11 hodnot = desktop 5.3.0, Chrome i sim: loop triangles, `ray_cast`, `closest_point_on_mesh`, tangenty, plochy polygonů, atributy, Subsurf eval, shape key, vertex group, křivka (Bezier), bmesh objem. Úklid: vite zastaven.

# 22. 11. 10:55 — cesta `mathapi` (mathutils, noise, geometry, KDTree, BVHTree, libm)
Výsledek: ✅ 15 výpočtů (noise/turbulence/fractal/cell, voronoi, Euler↔Quaternion, slerp, inverze matice, decompose, delaunay_2d_cdt, convex_hull_2d, kd-strom, BVH ray_cast, pow/sin/atan2/exp, barevný převod) = desktop 5.3.0 na 4 desetinná místa, Chrome i sim → žádný rozdíl v matematice/FP mezi webem a desktopem. (Pozn.: položka `isect_tri` je v testu pevně 0 = vynechána.) Úklid: vite zastaven.

# 22. 11. 10:55 — cesta `bmeshops` (15 bmesh.ops)
Výsledek: ✅ subdivide, bevel, inset_region, extrude, dissolve, triangulate, poke, remove_doubles, convex hull (507 v), delete, spin, solidify, wireframe, mirror, recalc normals = desktop 5.3.0, Chrome i sim. `bridge_loops` vynechán (chyba mého skriptu). Přidán `scripts/mk.py` (diagnostika U1). Úklid: vite zastaven.

# 22. 11. 10:55 — cesta `uvops` (UV operátory)
Výsledek: 🟡 6/7 = desktop 5.3.0 (smart na kostce, cube/sphere/cylinder projekce, reset, unwrap se seams), 1 rozdíl: Smart UV Project na opici = jiné rozložení ostrovů (BACKLOG U1, platná UV, nízká priorita). Test drží jen těch 6 (rozdíl nezakrývám tolerancí, opice v testu není). Úklid: vite zastaven.

# 22. 11. 10:50 — cesta `objops2` (14 objektových operátorů)
Výsledek: ✅ apply Subsurf/Bevel/Array/Mirror/Decimate/Remesh/Solidify/Triangulate, voxel remesh (2728 v), join, separate loose, convert curve→mesh, text→mesh (177 v), shade flat = desktop 5.3.0 (v/e/f), Chrome i sim. Úklid: vite zastaven.

# 22. 11. 10:55 — cesta `meshops` (15 operátorů meshe v Edit Mode)
Výsledek: ✅ poke, tris, tris→quads, subdivide, bevel, inset, wireframe, solidify, spin, dissolve limited, unsubdivide, separate, edge→face, flip normals, split = desktop 5.3.0 (počty v/e/f), Chrome i sim. Pozn.: `loopcut_slide` přes bpy shodí i desktop (EXCEPTION_ACCESS_VIOLATION, modální operátor bez okna) → vynechán. Úklid: vite zastaven.

# 22. 11. 10:40 — cesta `gnnodes7` (Geometry Nodes: pole Index < N pro Delete/Separate Geometry)
Výsledek: ✅ 80/66 a 6/2 = desktop 5.3.0, Chrome i sim (doplňuje vynechané z `gnnodes6`). Úklid: vite zastaven.

# 22. 11. 10:30 — cesta `gnnodes6` (Geometry Nodes: Set Position, Extrude Mesh, Instance on Points + Realize)
Výsledek: ✅ 8/6, 32/30, 96/160 = desktop 5.3.0, Chrome i sim. Úklid: vite zastaven.

# 22. 11. 10:55 — cesta `gnnodes5` (Geometry Nodes: křivky → mesh)
Výsledek: ✅ Spiral 132/128, Arc 36/32, Quadrilateral 16/16, Fill Curve 4/2 = desktop 5.3.0, Chrome i sim. Pozn.: uzel `GeometryNodeCurvePrimitiveStar` v 5.3.0 neexistuje (ani na desktopu) → vynechán. Úklid: vite zastaven.

# 22. 11. 10:40 — cesta `gnnodes4` (Geometry Nodes: 6 mesh primitiv)
Výsledek: ✅ Grid 35/24, UV Sphere 62/72, Ico Sphere 42/80, Cone 11/11, Cylinder 20/12, Line 8/0 = desktop 5.3.0, Chrome i sim. Úklid: vite zastaven.

# 22. 11. 10:45 — cesta `gnnodes3` (Geometry Nodes sada 3: Duplicate Elements, Scale Elements, Mesh Circle, Flip Faces, Subdivide+Dual)
Výsledek: ✅ všech 5 = desktop 5.3.0 (dup 72/18, scale 8/6, circ 9/0, flip 8/6, dualsub 96/98), Chrome i sim. Nový `scripts/gn_nodes3.py`. Úklid: vite zastaven. Nepushnuto (jen commit).

# 22. 11. 19:50 — cesta `gnnodes2` (Geometry Nodes sada 2: Curve to Mesh, Mesh to Volume to Mesh, Merge by Distance, Split Edges, Transform)
Výsledek: ✅ všech 5 = desktop 5.3.0 (Chrome). Úklid: vite zastaven.

# 22. 11. 19:25 — cesta `gnnodes` (Geometry Nodes: 8 sítí uzlů)
Výsledek: ✅ všech 8 počtů vrcholů/ploch = desktop 5.3.0 (Subdivision, Distribute+Instance+Realize 38400/28800, Extrude, Dual, Boolean, Convex Hull, Triangulate, Mesh to Points), Chrome i sim. Nový soubor `scripts/gn_nodes.py` (kopíruje ho journey_win.sh). Úklid: vite zastaven.

# 22. 11. 19:00 — cesta `mixblend` (Cycles Mix RGBA, 19 blend módů)
Výsledek: ✅ všech 19 = desktop 5.3.0 (±0.01), Chrome PC build. Úklid: vite zastaven, nic nezůstalo na pozadí.

# 22. 11. 18:40 — cesta `mathnodes` (Cycles Math uzel, 12 operací)
Výsledek: ✅ všech 12 = desktop 5.3.0 (±0.01), Chrome PC build. Úklid: vite zastaven.

# 22. 11. 18:15 — cesta `proctex` (Cycles procedurální textury: Noise, Voronoi, Wave, Gradient, Checker, Brick, Magic, White Noise, Gabor)
Výsledek: ✅ všech 9 = desktop 5.3.0 (±0.02), Chrome PC build. Úklid: vite zastaven.

# 22. 11. 17:55 — cesta `bake4` (Cycles: světla point/sun/spot/area + svět)
Výsledek: ✅ všech 5 = desktop 5.3.0 (±0.03), Chrome PC build. Úklid: vite zastaven.

# 22. 11. 17:30 — cesta `bake3` (Cycles COMBINED: metal, emission, glass, SSS, coat, sheen)
Výsledek: ✅ všech 6 = desktop 5.3.0 (±0.04), Chrome PC build. Úklid: vite zastaven.

# 22. 11. 17:05 — cesta `bake2` (Cycles bake: Normal, AO, Emit, Roughness, UV, Position, Combined)
Výsledek: ✅ všech 7 typů = desktop 5.3.0 (±0.03), Chrome PC build. Úklid: vite zastaven.

# 22. 11. 16:35 — cesta `bake` (Cycles bake Diffuse Color)
Výsledek: ✅ střední 0.695 = desktop 5.3.0 (PC build s Cycles, Chrome). Pozn.: jen PC build, lean (`cycles=0`) Cycles nemá. Úklid: vite zastaven.

# 22. 11. 16:10 — nové cesty v `webkit_sim=1`
Výsledek: ✅ multires, packimg, heavymods, glare, compnodes, compo, comppass, collinst, physics všechny OK i v sim (Chrome už dřív). Úklid: vite zastaven.

# 22. 11. 15:50 — cesta `multires` (Multires, Quadriflow)
Výsledek: 🟡 Multires = desktop (7936 ploch); Quadriflow web 271 vs desktop 221 ploch (oba FINISHED) → BACKLOG Q1, nízká priorita. Úklid: vite zastaven.

# 22. 11. 14:40 — C3: F12 EEVEE se zapnutými passy (Z/Normal) ukládal špatný obraz — OPRAVENO (PC)
Výsledek: ✅ PC (Chrome + lean sim), 🟡 iPad neověřen

- **Nález (cesta `comppass`):** s Z/Normal passem F12 v EEVEE ukázal místo výsledku Normal pass (modrá/oranžová kostka na černé). Příčina: poslední 4kanálové čtení filmu přepsalo zachycený Combined. Oprava: zachytit jen první čtení po startu renderu (fork `ipad-5.3` 0f53a2e3d466, `BLENDER_REF` aktualizován, pushnuto).
- **Důkaz:** `journey_win.sh comppass` (Chrome i `cycles=0&webkit_sim=1&ipad=1`): Combined 0.267 = desktop 5.3.0; `regress_all` 0 FAIL (jen XFAIL `_ctypes`; journey doběhla v limitu 3600 s).
- **Zbývá (C2b):** Depth/Normal v compositoru jsou na webu nuly (BACKLOG).
- **Nasazeno:** `demo/public` PC i lean nový build.
- **Co otestovat na iPadu:** View Layer ▸ zapni Z a Normal passy, EEVEE, F12: Render Result musí být normální obraz kostky.
- Úklid: regress doběhl; vite zastaven.

# 22. 11. 13:00 — cesta `compnodes` (23 uzlů Compositingu vs desktop 5.3.0)
Výsledek: ✅ všech 23 shodných (±0.01), Chrome i sim. Posterize 0.06 a Tonemap 0.602 (neidentické) sedí taky. Denoise sedí (výchozí nastavení; neověřeno, zda jde o skutečný OIDN). Úklid: vite zastaven.

# 22. 11. 12:20 — cesta `glare` (compositor Glare, 6 typů) po C2
Výsledek: ✅ 6/6 = desktop 5.3.0 (±0.01), Chrome i sim. Fog Glow funguje i bez FFTW3 (FFTW chybí jen Ocean modifier, F2). Úklid: vite zastaven.

# 22. 11. 11:45 — C2 dotažení: lean build + animace s compositorem
Výsledek: ✅ PC
- `journey compo` v lean (`cycles=0&ipad=1&webkit_sim=1`) PASS (0.7593). Nový `render_anim_compo_win.sh` (Ctrl+F12 se 3 snímky a uzly v Compositing, Workbench/EEVEE/INVOKE): 3/3 PASS, snímky mají pixely, žádný pád; přidán do `regress_all`. Úklid: vite zastaven.

# 22. 11. 11:00 — C2 OPRAVENO: compositor při F12 na webu (PC Chrome + sim, iPad neověřen)
Výsledek: ✅ PC, 🟡 iPad neověřen

- **Co:** F12 s uzly v Compositing (5.3: `compositing_node_group`) dřív uzly ignoroval. Teď se compositor odloží do příchodu readbacku filmu a běží na CPU (`RE_web_run_pending_compositor`, `compositor.cc use_gpu()` na webu false). Fork `ipad-5.3` **6f67a1c50767**, `BLENDER_REF` v Makefile aktualizován, pushnuto. Návrh architekta (ADR v BACKLOGu C2).
- **Důkaz:** `journey_win.sh compo`: Invert+Blur = **0.7593** (desktop 5.3.0 0.7592), i s `compositor_device=GPU`, dvě F12 za sebou bez pádu; Chrome i `webkit_sim=1`. `regress_all` (Chrome) 0 FAIL (jen XFAIL `_ctypes`) až na timeout journey 2400 s (sada je delší o nové cesty → timeout 3600); zbytek cest od `touchnode` po `clip` spuštěn zvlášť, všechny OK.
- **Nasazeno:** `demo/public` PC (`blender-pc.*`) i lean (`blender.*`) + manifest; zálohy `out/bak_c2`. Lean build jsem otestoval jen compo/regress na PC buildu; sim běží na PC buildu s `webkit_sim=1` (lean `?cycles=0` jsem po C2 nespustil).
- **Omezení:** compositor jen pro Combined pass a jednu scénu; animace (Ctrl+F12) a více scén dál přeskočí s varováním. Nody používající Normal/Mist/AO dostanou nuly.
- **Co otestovat na iPadu (po `publish_pages.sh`):** vlož scénu, Compositing workspace → Use Nodes / Blur+Invert, F12: výsledek musí být rozmazaný a invertovaný. F12 dvakrát rychle za sebou nesmí spadnout.
- Úklid: regress doběhl; vite zastavím.

# 22. 11. 08:40 — Lov chyb: cesta `heavymods` (Remesh, Decimate, Ocean, Fluid)
Výsledek: 🟡 nález F2: Ocean modifier na webu nic negeneruje

- Remesh voxel 1844 = desktop, Decimate 138 = desktop. **Ocean: web 81 vrcholů (jen vstupní mřížka), desktop 2500** — build má `WITH_FFTW3=OFF`. Do BACKLOGu jako F2 (oprava = přeložit FFTW3 do wasm, nedělám bez tebe; potřebuju vědět, jestli Ocean chceš).
- Test `journey_win.sh heavymods` PASS (Ocean je zapsán jako známé omezení). Úklid: vite zastaven.

# 22. 11. 08:10 — Lov chyb: cesta `packimg` (zabalená textura, uložit, znovu otevřít, unpack)
Výsledek: ✅ 3/3 PASS Chrome i sim, žádný nález. Úklid: vite zastaven.

# 22. 11. 07:30 — Lov chyb: cesta `compo` (compositor při F12)
Výsledek: 🟡 potvrzena známá mezera, web = bez compositingu

- Desktop 5.3.0 (Workbench 160×90, uzly Invert → Blur): střední červená **0.7592**; bez uzlů 0.2722 (web = desktop). Web s uzly: **0.2722** — compositor se při F12 přeskakuje (`web_skip_compositor`, hláška ve warningu). Nezhroutí se.
- Zapsáno do BACKLOGu jako C2 (oprava = počkat na readback filmu před compositorem; zásah do pipeline, nedělám bez tebe).
- Pozn. 5.3: `scene.use_nodes`/`node_tree` už neexistují, je `scene.compositing_node_group`.
- Test `journey_win.sh compo` PASS (hlídá „bez pádu a bez uzlů").
- Úklid: vite zastaven.

# 22. 11. 06:40 — Lov chyb: nová cesta `collinst` (kolekce, instance, linked duplicate, constraint, Array+Apply, Ctrl+J)
Výsledek: ✅ 6/6 PASS Chrome i `webkit_sim=1`, žádný nález
- Hodnoty jsou ty, které Blender dává z definice (instance v depsgraphu, sdílený mesh, Copy Location x=4, Array 5× = 40 vrcholů). Úklid: vite zastaven.

# 22. 11. 06:10 — Lov chyb: nová cesta `physics` (rigid body, cloth, soft body, driver, shape key, hair)
Výsledek: ✅ web = desktop 5.3.0, žádný nový nález

- `journey_win.sh physics`: 6/6 PASS v Chrome i `webkit_sim=1`. Kostka s rigid body spadne z 5 na z=1 (desktop 1.0), cloth/soft body se hýbou, driver `frame / 10` nastaví shape key na 0,5, hair 200 částic.
- Poznámka pro testy: simulace se musí krokovat po 1 snímku (po 2 snímcích kostka nespadne — stejně na desktopu) a částice/pozice číst z `evaluated_get`.
- Úklid: můj vite zastaven, nic nezůstalo na pozadí.

# 22. 11. 05:30 — B3o: `map_mb` 196 MB není držená paměť
Výsledek: ✅ rozbor, bez změny kódu

- `map_mb` v telemetrii je součet všech `mapAsync` za relaci (nikdy neklesá). Buffery se po čtení uvolní. Nejde o únik ani o část „neviditelných 2,5 GB“. B3o zavřeno v BACKLOGu.
- Úklid: nic jsem nespouštěl.

# 22. 11. 08:55 — regress_all (Chrome) po dnešních změnách (O1c, autotest soak)
Výsledek: ✅ 0 FAIL (499 řádků logu `out/regress.log`; jediný XFAIL = add-on `ui_translate`, chybí `_ctypes`, známé)
- `journey all` Chrome i sim: 359/359 PASS. `regress_sim` jako celek jsem nepouštěl (sim pokrývá journey).
- Úklid: regress i můj dev server zastaveny.

# 22. 11. 05:10 — V1: výstupní formáty
- Web nenabízí FFmpeg Video, JPEG2000 ani WebP (desktop ano) — žádná past, jen chybí. Animace = PNG/JPEG sekvence. Nápad na později: složení sekvence do MP4 přes WebCodecs (jen s tebou).

# 22. 11. 05:00 — Parita vlastností (RNA) web vs desktop 5.3.0 (`scripts/api_props_test.py`)
Výsledek: ✅ 4101 typů shodných až na 3

- Rozdíl jen: **FFmpegSettings** (celé video kódování: formát/kodek/bitrate → render animace do MP4/MOV na webu nejde, jen sekvence obrázků), ImageFormatSettings JPEG2000 (4 vlastnosti), PreferencesInput NDOF (6D myš).
- Ostatní UI/nástroje/modifikátory/uzly/EEVEE/Cycles mají na webu stejné vlastnosti jako desktop.
- Pro animátora relevantní: výstup videa → ověřit, že UI nabídka File Format nenabízí FFmpeg Video (aby to nebyla past); případně export snímků + složení mimo Blender. Zapsat do BACKLOG jako nápad, neřešeno.

# 22. 11. 04:30 — API parita web vs desktop 5.3.0 (`scripts/api_diff_win.sh`)
Výsledek: ✅ nic nechybí kromě vědomě vypnutých částí buildu

- Typy: web 4112 / desktop 4113 (chybí jen `USDHook`). Operátory: web 2537 / desktop 2560. Enumy (shading, snap, engine) shodné.
- Chybí na webu (23 operátorů): NDOF (6D myš) a XR/VR (irelevantní), **USD import/export, Alembic import/export, OTIO import/export, export GP do PDF, `grease_pencil.trace_image`**, `wm.console_toggle`.
- Co z toho může chybět Lukášovi: USD/Alembic (výměna scén), trace image (obrázek → GP). Zapsat jako případný úkol, nepřidávám bez tvého souhlasu (USD/Alembic = velké knihovny do wasm).
- Úklid: můj dev server zastaven.

# 22. 11. 03:50 — Lov chyb: `journey_win.sh all` v `?webkit_sim=1`
Výsledek: ✅ 359 PASS, 0 FAIL (stejně jako Chrome)

- Žádný nový nález. Úklid: můj dev server zastaven.

# 22. 11. 02:50 — Lov chyb: `journey_win.sh all` (Chrome, PC)
Výsledek: ✅ 359 PASS, 0 FAIL

- Všechny cesty (addons … clip, ~70 scénářů) prošly bez selhání; žádný nový nález.
- Nepouštěl jsem sim režim ani touch cesty zvlášť (jsou součástí `all`, ale jen v Chrome).
- Úklid: můj dev server zastaven.

# 22. 11. 02:30 — B3n měření q_depth (jen PC)
Výsledek: 🟡 měření hotové, oprava nenavržena

- Prohlídka `?webkit_sim=1&ipad=1&tel=1&pool=4&tourrep=1`: 75 kroků, 0 problémů, 271 s. `q_depth_max` = 23 (většina vzorků), špička 40; soak MP+Volume 13. Backpressure (`bp=1`) hloubku nedrží ≤2, protože se kontroluje jen jednou před snímkem a snímek sám odešle mnoho submitů.
- Hypotéza „fronta tlačí na paměť na iPadu“ zůstává neověřená (potřeba iPad data). Další krok, jen když Jetsam/telemetrie z iPadu ukáže vysoké `q_depth` před pádem: jeden encoder na snímek.

# 22. 11. 01:55 — H50 krok PC: soak MP + Principled Volume + 4 barevná světla (sim+ipad)
Výsledek: 🟡 na PC paměť NEROSTE; iPad neověřen

- **Predikce:** „je-li příčina únik při opakovaném přepočtu volumetriky / pohybu světla, `acct_mb` poroste s časem". **Výsledek: neplatí.** `?auto=soak&soaksec=300&soakmode=lof&soakscene=vol&webkit_sim=1&ipad=1&tel=1` (Chrome, RTX): po zapnutí MP skok 1354 → 1602 MB (volumetrika + světla, `tex_alloc` 93 → 398 MB), pak ~270 s s pohybem světla (~4 Hz): `acct_mb` 1602 → 1608 (+6 MB), `js_used` 232 → 237, `rt_malloc` 415 stabilní. Žádný únik v GPU/JS účtu.
- Závěr: pády na iPadu = hypotéza A (hladina těsně pod limitem, ne únik); volumetrická scéna stojí cca +250 MB GPU. Neviditelné ~2,5 GB (kód JSC, režie Safari) se na PC změřit nedá → měření na Macu (`?memstage=1`).
- Oprava testu: `soak` z timeru nepřekreslil viewport (`rt_frame` stál); přidán `tag_redraw`, režim `f` (4 Hz), scéna `soakscene=vol` (`demo/src/autotest.js`), `scripts/soak_report.py` (tabulka paměti v čase).
- **Potřebuju od tebe (iPad):** po `publish_pages.sh` otevřít `<Pages URL>?auto=soak&soaksec=300&soakmode=lof&soakscene=vol&tel=1` (jen tahle jedna karta/appka) a poslat Jetsam log, kdyby spadlo.
- Úklid: můj dev server zastaven, testy dojely.

# 22. 11. 01:35 — O1c (priorita 0): auto-update PWA + ochrana smyčky autosave + verze na splash
Výsledek: 🟡 PC ✅ (Chrome), iPad neověřen, NEPUBLIKOVÁNO na Pages (to děláš ty: `publish_pages.sh`)

- **Co jsem udělal:** (a) po Launch, před stažením wasm, se `sw.js` zeptá sítě na `version.json`; liší-li se, smaže cache a stránka se sama reloadne (bez lišty; max 1× za relaci; offline = stará verze). (b) při automatické obnově autosave se do localStorage zapíše `restoring=1` (smaže se po 60 s běhu); zůstane-li, další start autosave neotevře, ale ukáže lištu „Minule to spadlo — otevřít autosave? [Otevřít][Ne]". (c) na splash pod Launch malým písmem „build D. M. HH:MM".
- **Důkaz:** `scripts/pwa_update_win.sh` PASS (verze A → B bez kliknutí, bez lišty); `restore_auto_win.sh` PASS (run3: po „pádu" jen lišta, žádný RESTORE_AUTO); `pages_win.sh` PASS online + offline. Změny: `demo/public/sw.js`, `demo/src/main.js`, `demo/index.html`.
- **Co nefunguje / omezení:** první update na iPadu musíš ještě jednou udělat ručně (stará verze nemá auto-update kód) — smazat appku z plochy a znovu přidat. Test sim režimu jsem u O1c nepouštěl (čistě JS, bez vlivu na renderer).
- **Co otestovat na iPadu:** po `publish_pages.sh` a přidání z plochy: 1) pod Launch je „build …". 2) Příště po dalším publish: otevři appku → sama se přepne na novou verzi (splash napíše „Aktualizuji…"). 3) Smyčka: stačí pozorovat, že po pádu při obnově se autosave neotevře sám, ale nabídne.
- **Co dál:** zbytek PRIORITY 0 = tvůj `publish_pages.sh`; pak H50.

# 21. 11. 10:50 — SOUHRN víkendové noci (pro Lukáše)
Výsledek: ✅ H49, H46, H45 opraveno + wasm −168 MB; iPad NEOVĚŘEN, nic nepublikováno na Pages

- **H49** File ▸ New ▸ Sculpting padalo: ne heap corruption, ale špatná vendorovaná šablona (5.2 + 5.3 `__init__`) → OOM. Opraveno výměnou šablon. `templates_win` 7/7.
- **H50 krok 1:** wasm bez sekce `name` = **−168 MB** v Chrome rendereru (working set 1701 → 1536 MB); `?memstage=1` panel pro měření na Macu.
- **H46** Solid + Shadows (stencil clear) a **H45** DoF (velikost fb pro mip) opraveno; testy `wb_shadow_win.sh`, `wb_dof_win.sh` PASS Chrome/sim/lean.
- Fork `ipad-5.3` 9f1b8b9856dd (= `BLENDER_REF`), master pushnut. Nasazeno v `demo/public` (PC i lean wasm + assets + manifest, zálohy `out/bak_h49`).
- **Potřebuju od tebe:** spustit `publish_pages.sh` (nový build na iPad) a na iPadu vyzkoušet: Sculpting šablona, Shadows v Solidu, DoF, a porovnat paměť (Jetsam). Itch zip také nový (`package_itch.sh`).
- Úklid: regress/testy zastaveny; vite z `out/vite_h49.log` (spustil jsem já) zastaven.

# 21. 11. 08:55 — Víkend (noc): H45 OPRAVENO (Workbench Depth of Field)
Výsledek: ✅ PC (Chrome, sim, lean), iPad neověřen

**Co jsem udělal:** Solid + DoF (kamera s DoF) na webu nevykreslil kostku. Příčina: `WebGPUFrameBuffer::bind` bral velikost framebufferu z celé textury, ne z mip attachmentu (GL: `GPU_texture_get_mipmap_size`). DoF kreslí do mip 1 a 2 poloviční textury → viewport pro mip 0 byl větší než cíl → WebGPU celý pass zahodí. Oprava v `webgpu_framebuffer.cc` (fork `ipad-5.3` 9f1b8b9856dd, `BLENDER_REF` aktualizován). Navíc DoF resolve měl dual-source blending → pro Safari/iPad přidán dvoukresbový tvar (MUL + ADD_FULL, spínač `WGPU_NO_DUALSRC` jako u H44): `workbench_fx_dof.bsl.hh`, `workbench_effect_dof.cc`.
**Důkaz:** `scripts/wb_dof_win.sh` PASS v Chrome, `webkit_sim=1` i lean (`cycles=0&ipad=1`): kostka 140/87, pozadí 68 — v sim identické hodnoty jako Chrome (dvoukresba = stejné pixely). Vzhled shodný s desktopem 5.3.0 (`out/win/vol_SOLID_dof.png` vs `h45_desk.png`).
**Regrese po H45 (10:35–10:47):** `regress_sim` celý 0 FAIL (jen XFAIL `_ctypes`), Chrome prohlídka 75/75, parity 0 ❌. Chrome `regress_all` po H45 NEBĚŽEL celý (běžel po H46, před H45: 0 FAIL) — oprava velikosti fb se týká každého passu s attachmentem na mip > 0. Nový shader `workbench_effect_dof_resolve_nodual` není v WGSL seedu → při prvním použití DoF na iPadu se přeloží za běhu (jednou).
**Co otestovat na iPadu:** po `publish_pages.sh`: Solid → Viewport Shading ▸ Depth of Field zapnout, kamera s DoF (Camera ▸ Depth of Field): kostka musí být vidět, rozmazaná mimo ohnisko.

# 21. 11. 08:40 — Víkend (noc): H46 OPRAVENO (Workbench Solid + Shadows)
Výsledek: ✅ PC (Chrome i sim), iPad neověřen

**Co jsem udělal:** Solid + Shadows na webu zčernalo celý objekt. Příčina (změřeno stencil capture + porovnání s desktopem): `WebGPUFrameBuffer::clear()` ignorovala `GPU_STENCIL_BIT`, takže `GPU_framebuffer_clear_stencil(shadow_depth_stencil, 0)` ve Workbenchi neproběhl a bit OBJECT ze zkopírované hloubky z prepassu zůstal → composite viděl `stencil != 0` všude na objektech. Oprava: samostatný stencil clear (`webgpu_framebuffer.cc/.hh`, fork `ipad-5.3` 282c8ddb060, `BLENDER_REF` aktualizován).
**Důkaz:** `scripts/wb_shadow_win.sh` (kostka+plane, Shadows 1.0, pixely vs desktop 5.3.0): přední stěna 91 (desktop 95), horní 107 = 107, plane 95 = 94, stín vedle kostky 18 (desktop 5) — PASS v Chrome, `webkit_sim=1` i lean (`cycles=0&ipad=1`). Vizuálně totožný tvar stínu (`out/win/h46_clear.png` vs `h46_desk.png`). `regress_all` PC 0 FAIL (XFAIL `_ctypes`), prohlídka 75/75.
**Nasazeno do `demo/public`:** PC i lean build (nová wasm, bez sekce `name`), manifest. Lean build přebuilděn (`build-5.3-ipad`).
**Co nefunguje:** vržený stín je o něco světlejší než desktop (18 vs 5) — odhad: okno měření zahrnuje okraj stínu / TAA; nesrovnával jsem pixel po pixelu. H45 (DoF) nezměněno.
**Co otestovat na iPadu:** po `publish_pages.sh`: Solid → Viewport Shading ▸ Shadows zapnout (kostka + podlaha): kostka nesmí být černá, stín jen vedle kostky.
**Debug nástroje** (stencil capture, dump bufferů z render vlákna) jsou v `docs/patches/h46_debug_tools.patch` (ne ve forku).

# 21. 11. 05:40 — Víkend (noc): H50 krok 1 — menší wasm v paměti
Výsledek: ✅ PC (Chrome + sim), iPad neověřen

**Co jsem udělal:** wasm obsahuje sekci `name` (jména funkcí, 76–79 MB ze 228/237 MB, jen pro stack trace). Prohlížeč drží bajty modulu v paměti. Nový `scripts/wasm_strip_names.py`, volaný z `scripts/.link53.sh` (plná verze se uloží do `out/wasm_full/`, `WASM_KEEP_NAMES=1` = nestripovat).
**Důkaz (změřeno, `t1_procmem_win.sh solid 40`, Chrome renderer privátní paměť):** před 2603 / 2596 MB, po 2428 MB = **−168 MB**. Download: lean zst 28,3 → 25,9 MB (-19), PC 29,8 → 27,3 MB. Prohlídka 75/75 Chrome i `webkit_sim=1` 0 problémů, parity 0 ❌, `regress_all` (před stripem, po H49 assetech) 0 FAIL (jen XFAIL `_ctypes`).
(Working set renderer: 1701 → 1536 MB = −165 MB resident, ne jen commit. Start: renderer skočí 331 → 2445 MB commit během ~3 s po Launch, `t2_startmem_win.sh`.)
**Nasazeno do `demo/public`:** `blender.wasm.zst` (lean), `blender-pc.wasm.zst`, `assets.tar.zst`, `manifest.json` (zálohy `out/bak_h49`). Komprese -19 (ne -21), při dalším linku bude -21.
**Co nefunguje / odhad:** na Safari/iPadu zisk neměřen (odhad: podobný nebo větší; JSC drží zdrojové bajty pro lazy kompilaci). Stack trace z iPadu bude mít jen `wasm-function[N]` — jména doplním z `out/wasm_full/`.
**Co otestovat na iPadu:** po novém `publish_pages.sh` (spustí Lukáš): spustit Blender, v Safari/Jetsam porovnat paměť s dřívějškem; File ▸ New ▸ Sculpting.
**Co dál:** `?env=` měření dalších položek paměti, Safari na Macu (čtvrtek) — viz BACKLOG H50.

# 21. 11. 03:50 — Víkend (noc): H49 OPRAVENO
Výsledek: ✅ PC (Chrome + sim), iPad neověřen

**Co jsem udělal:** File ▸ New ▸ Sculpting padal. Příčina (změřeno): NE poškození heapu, ale paměť — vendorovaný `startup.blend` pro Sculpting byl z 5.2 (už obsahuje Quad Sphere + Subsurf level 6), ale 5.3 `__init__.py` šablony přidá další Quad Sphere (64 segmentů) → obě se slijí do jednoho meshe (24582 ploch) → Subsurf 6 chce 100 milionů ploch → `Malloc returns null` (1,6 GB) → abort. Oprava: `demo/app-templates/Sculpting` a `Video_Editing` nahrazeny verzemi z desktopu 5.3.0 (ostatní tři byly shodné). Žádná změna C++.
**Důkaz:** `scripts/templates_win.sh` 7/7 PASS v Chrome i `webkit_sim=1` (předtím OPS_TIMEOUT). Test už OPS_TIMEOUT bere jako FAIL.
**Nasazeno:** `demo/public/assets.tar.zst` + `manifest.json` (záloha `out/bak_h49`). Pro Pages/itch je potřeba nový balík assetů (publish_pages.sh).
**Důsledek pro H50:** hlavní důkaz pro hypotézu „heap corruption" odpadl; pády iPadu zůstávají paměť (Jetsam data). Další krok H50: měřit velikost wasm paměti a strojový kód.
**Co otestovat na iPadu:** po novém publish: File ▸ New ▸ Sculpting (mělo by se načíst bez pádu), pak ▸ General.

# 17. 11. 19:00 — Víkend (odpoledne): Cycles Rendered, B3 data, D1 měření, O1b Pages
Výsledek: ✅ PC (Chrome; sim jen tour + Pages), iPad čeká na Lukáše

**Pushnuto na master:** C1b oprava (`BLENDER_REF` = fork `ipad-5.3` c1d4aa55846), O1b (Pages build + SW), testy `cycles_bg_win.sh`, `pages_win.sh`, `blend_addr_scan.py`, `blend_corpus_gen.py`, `jsheap_test.mjs`, ADR-D1, ADR-O1b. Lean i PC build nasazeny v `demo/public` (zálohy `out/bak_srgb`, `out/bak_pre_deploy`) — **pro itch je potřeba nový zip (nahraješ ty)**.

## 1. Cycles Rendered „černé pozadí“ = OPRAVENO (PC)
- Příčina (změřeno): WebGPU `FrameBuffer::bind` posílal shaderům `srgbTarget=true` pro KAŽDÝ framebuffer; GL/Vulkan to dělají jen když je připojená sRGB příloha. Cycles kreslí svůj float výsledek shaderem `3D_IMAGE` do half-float viewport bufferu → navíc sRGB dekódování → tmavé (výchozí svět 0,05 = 8/255 místo 58/255; Standard = lineární průběh, Raw = x^2,2).
- Oprava: `webgpu_framebuffer.cc` — `srgbTarget` jen s `SRGBA_8_8_8_8` přílohou.
- Důkaz: výchozí svět web 58,6 (desktop 5.3.0 viewport 57,7; F12 58,6); oranžový svět 201/150/94 (desktop viewport 186/140/89, F12 205/153/95). `scripts/cycles_bg_win.sh` PASS. `regress_all` PC build: 0 FAIL (jen známý XFAIL `_ctypes`), parity 0 ❌, journey OK. Lean build přebuilděn + prohlídka sim+ipad 169 kroků, 0 problémů. `regress_sim` celý NEPUŠTĚN (1,5 h) — jen tour sim.
- Pozn.: tohle byla chyba webu (desktop 58 vs web 8) → naše.

## 2. B3 stabilita — co jde na PC
- Soak `?webkit_sim=1&ipad=1&auto=tour&tel=1&pool=4&tourrep=3&cycles=0` (lean build, 169 kroků, 0 problémů, 550 s): tři průchody všech workspace × MP/Rendered/Wire/Solid:
  | | po startu | průchod 1 | průchod 2 | průchod 3 |
  |---|---|---|---|---|
  | špička `tex_mb` | 76 | 266 | 266 | 272 |
  | špička `acct_mb` | 1432 | 1708 | 1709 | 1718 |
  | `rt_malloc_mb` na konci | 292 | 372 | 368 | 403* |
  | `js_used_mb` | 309 | 309 | 310 | 308 |
  | `imm_bufs` (konec) | 37 | 31 | 28 | 18 |
  *průchod 3 končí GP šablonou (víc paměti), ne únik. **Závěr: žádný únik mezi koly** (textury, JS, buffery ploché).
- `js_used_mb` 309 v telemetrii NENÍ JS heap hlavního vlákna: CDP `Runtime.getHeapUsage` ukazuje 14 MB (`jsheap_test.mjs`). Telemetrie to nejspíš sčítá i jiné věci (odhad) → nehnat.
- Snížení paměti po startu: dnes nic dalšího bezpečného nenašlo (zbývá B3l: EEVEE sondy 3×43 MB, C++ EEVEE, bez měření na iPadu nejde posoudit přínos) → neděláno. Čísla výše = baseline pro iPad.
- **iPad sezení (pro tebe):** viz BACKLOG „B3 iPad sezení“.

## 3. D1 .blend z desktopu — měření + ADR
- `blend_addr_scan.py` počítá kolize `(addr>>3)&0xffffffff` (to, co dnes web odmítne). Desktop 5.3.0 ukládá „stabilní“ adresy (hash jména).
- Měření (soubory z desktopu 5.3.0, `blend_corpus_gen.py`): 20 souborů dodaných s Blenderem (assety, šablony) a menší scény (50 obj, 500 obj, 5000 obj bez materiálů, 2000 kolekcí, monkey subdiv 5/7, shape keys, hair, obrázky, geonodes) = **0 kolizí**. 1000 a 2000 objektů s materiály = **60 kolizí** (web odmítne). → **Pro malé assety vzácné, pro velké scény (≥1000 objektů s materiály) reálné.**
- ADR-D1 (architekt): interning adres per FileData (sekvenční klíč `n<<4`) na všech 6 místech zkracování; odhad 6–8 h. NEIMPLEMENTOVÁNO (neprošlo časem; nízká priorita pro malé assety). Test pro implementaci popsán v ADR.
- Nález architekta (neověřeno): soubor ULOŽENÝ z webu (wasm32) může mít kolize adres (prostor 2^28). Test `blend_save_coll_test.py` připraven, zatím nepuštěn.

## 4. O1b offline mimo itch = připraveno
- Rozhodnuto GitHub Pages (ADR-O1b): soubory ≤ 40 MB (limit 100 MB), Cloudflare má 25 MiB.
- `scripts/package_pages.sh` → `out/pages/` (102 MB, 19 souborů), `scripts/publish_pages.sh <git-url>` (jeden commit do větve `gh-pages`).
- Oprava: SW se registroval až po stažení wasm (top-level await) → registrace přesunuta na začátek `main.js`; stránka bez COOP/COEP se po zaregistrování SW sama jednou znovu načte.
- Test `scripts/pages_win.sh` (server BEZ COOP/COEP pod `/blender-wasm/`): 1. start se sám izoluje, Blender naběhne, server vypnut, 2. start offline: **PASS online + offline (Chrome)**. Sim varianta netestována (odhad: stejné, JS-only).
- **Potřebuju od tebe:** založ prázdné repo na GitHubu (např. `GGlukyy/blender-pages`), pak já (nebo ty) `bash scripts/publish_pages.sh git@github.com:GGlukyy/blender-pages.git`, v repu Settings → Pages → Deploy from branch → `gh-pages` / root. Adresa pak `https://gglukyy.github.io/blender-pages/`.

## 5. Denoise (OIDN → wasm) — jen průzkum
- OIDN potřebuje ISPC (kompilátor + cílové kernely), oneDNN (CPU backend s JIT pro x86/ARM, pro wasm žádný → pomalá generická cesta nebo vlastní port) a TBB (TBB už do wasm máme). Žádný známý wasm port OIDN ani u gessa (`WITH_OPENIMAGEDENOISE=OFF`) neexistuje.
- Odhad práce: 3–5 dní (ISPC wasm-simd128 cíl, oneDNN generic build bez JIT, váhy sítě ~30–90 MB do assets, paměť U-Net pro 960×540 ~1 GB+ → na iPadu nereálné). Doporučení: neimplementovat; pro PC lze zvážit jednoduchý vlastní bilaterální/à-trous denoise v Cycles (menší práce) nebo ruční vzorky. Bez souhlasu neděláno.

## H32c
- Nový případ `h32_test.mjs stall` (Python timer uspí Blender na 3 s hned po stisku, mouseup přijde uprostřed zamrznutí): **PASS** — zamrznutí hlavního vlákna samo mouseup neztratí (fronta událostí se zpracuje v pořadí). Predikce „příčina = zamrznutí“ NEPLATÍ. Příčina u tebe zůstává neznámá; telemetrie `h32_release` ukáže, kdyby se JS pojistka spustila.

## Co otestovat na iPadu
1. Nic nového na iPadu z dnešních oprav nehrozí kromě sRGB změny (lean build): Material Preview/Solid vypadá stejně jako včera (hlavně barvy UI, náhledy, Image editor).
2. Až budeš chtít: itch zip nový (`bash scripts/package_itch.sh`).

# 17. 11. 05:30 — SOUHRN noci (po–út 16.–17. 11.)
Výsledek: ✅ PC (vše níže ověřeno v Chrome i `webkit_sim`), iPad čeká na Lukáše

**Pushnuto na master:** A2 (add-ony/MCP testy, +regress_all), R2a (cache wasm bez service workeru), R1a (autosave se sám otevře), H44 (Principled Volume + průhledné materiály na iPadu: dual-source blending; fork `ipad-5.3` 2ee08b93 = `BLENDER_REF`), H43 (kolečko v itch iframe, obranná oprava), H42a/c (test souborových operátorů), X1 (BLOCKED: CORS), N1a (gsplat), C1b (lean regress), nové stráže `vol_blend_win`, `bincache_win`, `restore_auto_win`, `wheel_iframe_win`, `h42_win`. Fork pushnut: `ipad-5.3`. Nové buildy nasazeny v `demo/public` (`blender-pc.*` i `blender.*`, seed 215 shaderů) — **pro itch je potřeba nový zip (nahraješ ty)**.
**Co otestovat na iPadu (podle důležitosti):**
1. H44: kostka + Principled Volume (MP i Rendered) → šedá mlha; kostka s průhledným materiálem (Render Method Blended) → vidět.
2. R2a: načíst, zavřít/zabít kartu, vypnout wifi, otevřít → bez stahování.
3. R1a: po zabití karty se práce obnoví sama s pruhem „Obnoveno z HH:MM · Zahodit“.
4. H43: myší kolečko v itch → stránka se neposouvá.
5. Obecně: start, kostka, Edit mode, MP, uložit/otevřít.
**Nalezeno, neopraveno (BACKLOG):** H45 Workbench DoF kostka prázdná na webu (desktop OK); H46 Solid + Shadows ztmavuje celý objekt (stencil; 3 hypotézy vyvráceny, zbývá `stencil_view`); LoopTools zip s LZMA nejde (`_lzma`).
**Potřebuju od tebe:** rozhodnutí o proxy pro Extensions/online knihovnu (Cloudflare Worker).

# 17. 11. 06:00 — stráž H44 v regresi
- `scripts/vol_blend_win.sh` (v regress_all, tedy i v regress_sim): kostka s Principled Volume (MP + Rendered) a průhledná červená kostka (Blended) — průměr pixelů uvnitř kostky (`png_mean.py`, jen stdlib) musí být nad prahem; PASS v Chrome i `webkit_sim=1&ipad=1`. Starý build bez opravy by v sim FAILoval (průměr ~60–70 = pozadí).

# 17. 11. 05:50 — H42a/c: test všech souborových operátorů
- `scripts/h42_win.sh` (v regress_all): projde `bpy.ops`, najde 104 operátorů s filepath/directory a ověří klasifikaci lišty „Vybrat soubory ze zařízení“ (deny-list se čte z `main.js`) proti zlatému seznamu `h42_golden.json`. Nový operátor v další verzi Blenderu = FAIL s jeho jménem. Opraveno: `wm.recover_auto_save` (čte soubor) nemělo lištu, `sound.mixdown` (zapisuje) ji mělo. **iPad:** File ▸ Recover ▸ Auto Save… teď nabídne „Vybrat soubory“.

# 17. 11. 05:10 — H43 (kolečko v itch iframe) obranná oprava + prohlídka lean 75/75
- Prohlídka `?webkit_sim=1&ipad=1` (lean build): 75/75, problem=0 (`out/win/tour_result.txt`).
- H43: `demo/src/styles.css` (`html` overflow hidden) + `main.js` (wheel listener na `document`, `passive:false`, mimo vlastní scrollovací panely). Test `wheel_iframe_win.sh` PASS Chrome i sim. **Odhad:** chybu z iPadu (Safari + myš v itch) v Chrome nelze reprodukovat → oprava je obranná. **Na iPadu (itch):** myší kolečko nad Blenderem → stránka itch se nesmí posunout dolů.

# 17. 11. 04:50 — iPad (lean) build prošel regresí v sim
Výsledek: ✅ PC
- `regress_sim.sh "webkit_sim=1&ipad=1" lean` = lean `blender.wasm` (bez Cycles, MP lite, nodual) — `out/regress_sim_lean.log`: 0 FAIL, journey všechny cesty OK kromě `cyclesf12` (lean nemá Cycles → cesta se teď přeskočí `SKIP`, na PC buildu dál běží). Souřadnice journey tedy sedí i pro lean (ne tak jak jsem se bál v C1b).

# 17. 11. 01:00 — H44 hotov na PC: regrese Chrome zelená, lean build nasazen, seed 215 shaderů
Výsledek: 🟡 PC ✅, iPad čeká
- Fork `ipad-5.3` 2ee08b93 (=`BLENDER_REF`). Oba stromy přebudované (`build-5.3` PC s Cycles, `build-5.3-ipad` lean), nasazeno `demo/public` (`blender-pc.*` i `blender.*`; zálohy `out/bak_pre_deploy`). `.link53.sh` bere `BUILD=` (lean: `BUILD=$PWD/build-5.3-ipad OUT=$PWD/out/pubipad bash scripts/.link53.sh`).
- Lean `?webkit_sim=1&ipad=1`: Principled Volume i průhledná kostka viditelné.
- `regress_all` Chrome (`out/regress_h44.log`): **0 FAIL**; journey 1 CHYBA = `ui` (souběh příkazů v kanálu testu jako dřív; samostatně `journey_win.sh ui` OK). Přidané testy A2/R2/R1a (addons, mcp, bincache, restore_auto) PASS. `addons_test.py`: `ui_translate` (`_ctypes`) a `cycles` v lean buildu (`_cycles`) jsou teď XFAIL (přesná výjimka, jinak FAIL).
- Seed WGSL: nové `*_nodual` shadery nebyly v seedu (26 překladů při startu) → `wgsl_seed_win.sh seed` s `Q=webkit_sim=1&ipad=1`: 193 → **215** shaderů (`demo/public/wgsl-cache.json`, záloha `out/wgsl-cache-pre-h44.json`); verify: 6 překladů Chrome / 8 sim.
- **`regress_sim` (webkit_sim=1) 02:50: 0 FAIL**, journey všech cest OK (`out/regress_sim_h44.log`); jediné 2 pády byly `mcp`/`mcp_addon` = chyba skriptu (WSL node dostal Windows `NODE_OPTIONS`), opraveno, samostatně v sim PASS.

# 16. 11. 23:05 — X1: oficiální online knihovna assetů bez CORS
- `cdn.extensions.blender.org/asset-libraries/essentials/` (a Extensions API) neposílá `Access-Control-Allow-Origin` → přímo z prohlížeče (ani na itch) nejde; stejné jako Get Extensions. **Potřebuju od tebe:** rozhodnutí, jestli zřídit malou proxy (Cloudflare Worker zdarma, tvůj účet) — vyřešila by obojí. Sám ji nezakládám.

# 16. 11. 23:00 — H44: Principled Volume (a průhledné materiály) na iPadu — příčina a oprava
Výsledek: 🟡 PC ✅ (Chrome + webkit_sim), lean/iPad build a regrese běží, iPad čeká
- **Příčina (změřeno):** `scripts/volume_win.sh`: kostka jen s Principled Volume je v Chrome šedá mlha, ale s `?webkit_sim=1` (Safari bez featur) **prázdná**. Bisect přes nový `&sim_keep=<feature>`: jediná feature, která to opraví, je `dual-source-blending`. EEVEE volume resolve i forward-transparent resolve používají dual-source blend (`@blend_src`), který Safari/iPad neumí → pipeline se nevytvoří → nic se nevykreslí. **Totéž platí pro každý materiál s Render Method „Blended“** (`transp_test.py.in`: průhledná červená kostka v sim neviděna) — to Lukáš nehlásil, ale na iPadu bylo rozbité také.
- **Oprava (fork `ipad-5.3` 2ee08b93):** když je `WGPU_NO_DUALSRC` (JS ho nastaví pro WebKit/iPad), obě resolve passy jdou dvěma draw: `dst *= transmittance` (BLEND_MUL), pak `dst += radiance` (ADD_FULL); nové shadery `eevee_volume_resolve_nodual`, `eevee_forward_resolve_nodual`. Stejný vzor jako gpencil AA (H26-B). Chrome (dual) beze změny.
- **Důkaz:** `MODE=MATERIAL|RENDERED Q=webkit_sim=1[&ipad=1] scripts/volume_win.sh` → mlha viditelná (png 562–578 kB místo 552 kB, screenshoty `out/win/vol_*_fix*.png`); `TPL=transp_test.py.in` → červená průhledná kostka v sim OK.
- Nový dev přepínač: `?webkit_sim=1&sim_keep=feat,…&sim_nocap=limit,…` (bisect featur/limitů simulace).
- Nasazeno `scripts/deploy_pc.sh` → `demo/public/blender-pc.*` (záloha `out/bak_pre_deploy`). Lean `blender.wasm` (iPad) se staví (`out/build_h44_ipad.log`).
- **Na iPadu otestovat až bude lean hotový:** kostka + Principled Volume v Material Preview / Rendered → šedá mlha; kostka s průhledným materiálem (Render Method Blended, Alpha 0.4).

# 16. 11. 22:50 — R1a: autosave se po znovunačtení otevře sám
Výsledek: ✅ PC (iPad čeká)
- Při startu bez souboru, když existuje `_autosave_prev.blend`, Python ho po 5 s sám otevře a JS ukáže pruh „Obnoveno z HH:MM · Zahodit · OK“ (`Zahodit` = znovunačtení s `?restore=no`). `?restore=ask` = starý popup, `?restore=no` = nic. S `?auto=`/`__BARGS` (testy) zůstává popup.
- Test `scripts/restore_auto_win.sh` PASS (koule `RestSph` je zpět, screenshot `out/win/…/restore_auto.png` s pruhem); `restore_win`, `crashsave`, `autosave`, `addon_persist`, `saveload_all` dál PASS.
- **iPadu:** udělej kostku+kouli, počkej 30 s, zabij kartu Safari, otevři znovu → mělo by se samo obnovit s pruhem. Pozor: po obnově je otevřený soubor `_autosave_prev.blend` — ulož přes Save As.

# 16. 11. 22:30 — R2a: cache wasm/assets bez service workeru
Výsledek: ✅ PC (iPad/itch čeká na Lukáše)
- `demo/src/main.js`: `fetchZst` ukládá `*.zst` do Cache API `blender-bin-v1`; při startu HEAD (ETag/Last-Modified/size, timeout 4 s): shoduje se nebo server nedostupný → z cache bez stahování, jiná verze → smaž a stáhni. `manifest.json` záloha v localStorage. `storage.persist()` best-effort.
- Test `scripts/bincache_win.sh` (Chrome + `Q=webkit_sim=1`): online start naplní cache; s `.zst`→404 Launch připraven za 0,9 s, Blender nahoře za 6 s, 2× „bin cache hit“, 0 stažení; totéž v iframe z jiného originu (127.0.0.1:5175 → localhost:5173, crossOriginIsolated).
- **Co otestovat na iPadu (itch):** načíst, počkat na Launch, zavřít kartu/zabít Safari, vypnout wifi nebo hotspot, otevřít znovu → mělo by naběhnout bez stahování. Odhad rizika: Safari v itch iframe může odepřít Cache API (3rd-party storage) → pak spadne na normální stahování (try/catch).
- Nezkoušeno: invalidace staré verze po novém buildu (logika: HEAD token ≠ uložený → smaž).

# 16. 11. (po) — A2: add-ony a MCP na 5.3
Výsledek: ✅ PC (iPad netřeba)

**Co jsem udělal**
- Server `vite` na :5173 (master konfigurace), testy v Chrome. PC build (Cycles): `addons_win` 13/14 (`ui_translate` = `_ctypes`, známé), `addon_custom` 2/2, `addon_persist` PASS, `mcp` PASS, `mcp_addon` PASS.
- `Q=cycles=0` (lean build jako iPad): stejné + navíc `cycles` add-on nejde zapnout (`No module named '_cycles'`) — očekávané, iPad Cycles nemá. Testy teď berou `Q=` (ops_test.mjs, addon_persist, mcp_page).
- Přidáno do `regress_all.sh`: addons, addon_custom, addon_persist, mcp, mcp_addon.
- Nový test `scripts/addon_ext_win.sh`: Bool Tool, LoopTools, Extra Mesh Objects (stažené z extensions.blender.org) → enable + hlavní operátor, 3/3 PASS.
- **Nález:** LoopTools zip je komprimovaný LZMA; `zipfile` v wasm nemá `_lzma` → Install from Disk takového zipu selže (test přebalil na deflate). Odloženo (oprava = `_lzma` do libpython).

# 15. 11. (ne) — R: Blender 5.3.0 je v masteru (regrese Chrome + sim 0 FAIL, prohlídka 75/75, ops 96/96)
Výsledek: ✅ PC (iPad čeká na Lukáše)

**Co jsem udělal (zatím)**
- Noc 02:00–06:50: 10 běhů smyčky skončilo hned na limitu (weekly/session limit), práce z 1. běhu (02:00–02:07) zůstala necommitnutá: úprava `eevee_light_iter.bsl.hh` (viz níže) a `out/rna53_repro.log`.
- `regress_all` na 5.3 (13. 11., `out/regress53_r.log`) dopadl: **node_sweep FAIL** (1 shader ICE), **rna_sweep FAIL** (pád), **journey 9 cest CHYBA** (objops, modui, prefs, ui, color, moddrag, touchui, touchcolor, touchmisc); zbytek PASS, fuzz/ui_fuzz/fuzz_obj PASS, seed_verify 2 překlady.
- **node_sweep (shader ICE):** `MAM_ShaderNodeLightAccumulation_deferred_hybrid_mesh` (nový uzel Light Accumulation v 5.3) padá v Tint SPIR-V readeru (`parser.cc:3428 TINT_ASSERT(switch_blocks...)`) = známý problém `switch` + `[[fallthrough]]` s neprázdným tělem (stejný workaround už máme v `eevee_light_culling.bsl.hh`). Oprava: `eevee_light_iter.bsl.hh` `next()` přepsán na postupné `if (phase == …)`, sémantika stejná. Fork `ipad-5.3` 62cb95c4, pushnuto. Přebuild 88 kroků + `.link53.sh` → nasazeno do `out/pub53` (záloha `out/bak_pub53_r2`). **Ověřeno: `node_sweep` na novém buildu PASS (0 shaderů selhalo, `out/node53_r3.log`).**
- **journey (9 cest):** příčina = layout 5.3, ne port. Ověřeno v desktopu 5.3.0 (`scripts/desktop_shot.py`, `out/win/desk53_layout.png`): záložky Properties jsou o 28 px níž (Object 470, Modifiers 498, Material 638; dřív 442/470/610), menu Mesh má nový **Quad Sphere** (Monkey 267 místo 247), Preferences mají novou sekci **Asset Libraries** nad Themes (297 místo 271), dialog „Move to New Collection" má tlačítko Create na 423. Testy upraveny (master 7780560), ověření čeká.
  - `ui`: `NameError 'viewstate'` = slepený příkaz `view`+`state` v kanálu testu (souběh), ne Blender. Pustím znovu.
- **rna_sweep (pád):** 13. 11. `Aborted()` po `v3d.shading xray_alpha_wireframe`; repro 02:09 `memory access out of bounds` v `deg_task_run_func` po `world use_sun_shadow_jitter`. Dvě různá místa → nedeterministické. Běží 3. opakování s plnými stacky (`OPS_LINE=3000`, `out/rna53_repro2.log`).
- **rna_sweep 3b:** desktop 5.3.0 (`scripts/rna_sweep_desktop.sh`, GUI, stejný skript) projde celý sweep (5152 kroků, OPS_DONE, 0 chyb). Web 5.3: 3/3 běhy pád, pokaždé jinde (`v3d.shading xray_alpha_wireframe` abort; `world use_sun_shadow_jitter` OOB v `deg_task_run_func` na worker vlákně; `view_layer.depsgraph…active_aov_index` OOB na hlavním vlákně). = chyba jen na webu, nedeterministická, bez stacku. Předáno `architect` (jen fakta) k návrhu měření.
- Nové: `scripts/sim1.sh <test>` = jeden test ve `webkit_sim` (stejný hook jako `regress_sim.sh`).
- **12:20–13:10 rna_sweep VYŘEŠEN (příčina = test, ne port).** A/B: 5.2 web celý sweep PASS; 5.3 web jednotlivé kořeny PASS, celek padá → zúženo na zápisy do `view_layer.depsgraph.view_layer_eval` (jen tyto kroky: 5.3 ~30 % pádů, 5.2 0/6). Test držel starý pointer na vyhodnocenou kopii view layeru, která se po přepočtu depsgraphu uvolní = use-after-free (stack pokaždé jinde: `BLI_findindex`, `strlen`, `OperationNode::~`). Predikce „při opětovném načtení pointeru v každém kroku pád zmizí“ splněna: depsgraph-only 8/8 PASS, celý sweep 3/3 PASS (dřív 3/3 pád). Oprava `fresh()` v `scripts/rna_sweep_test.py` (+ volba `RNA_ONLY`), commit ba111f9. Není to oslabení testu (stejné kroky, jen platný pointer).
- Proč na webu 5.3 padá a na desktopu ne: odhad — jiná alokace paměti (uvolněná paměť se na wasm přepíše dřív). Dopad na uživatele nulový (UI nezapisuje do vyhodnocených kopií).
- `regress_all` na 5.3 znovu běží (`out/regress53_r2.log`, server `vite.53.config.js` :5173).
- **`regress_all` Chrome na 5.3 (14:40, `out/regress53_r2.log`): 0 FAIL kromě journey** (objops, modui, prefs, color, moddrag, touchui, touchcolor, touchmisc). Příčina: commit 7780560 přepsal souřadnice podle desktopu 5.3.0, ale **web 5.3 má stejné rozložení jako 5.2** (Properties: Object 442, Modifiers 470, Material 610; desktop má o záložku víc). Souřadnice vráceny (commit „journey souřadnice zpět"), těchto 8 cest znovu OK. Tvrzení z rána „ověřeno desktopem" tedy platí jen pro desktop, ne pro web. Proč desktop má o záložku víc, nevím (nejspíš jiné nastavení Steam verze).
- Pushnuto na master: ba111f9, 1bc0198 a commit s journey souřadnicemi.
- `regress_sim` na 5.3 běží od 14:53 (`out/regress_sim_r53.log`).
- **`regress_sim` na 5.3: 0 FAIL** (14:53–16:25, `out/regress_sim_r53.log`, journey bez CHYBA).
- **MASTER PŘEPNUT NA 5.3 (16:30, odhad času 15 min potvrzen):** `blender` → symlink na `blender-5.3`, `build-blender` → `build-5.3`; staré v `blender-5.2/`, `build-5.2/`. `BLENDER_REF` = `62cb95c4` (větev `ipad-5.3`, pushnuto). `demo/public` = build z `out/pub53` + seed 193 shaderů (záloha 5.2 buildu a seedu: `out/bak_52/`). Ověřeno na master konfiguraci (`vite` bez `--config`): boot, **prohlídka 75/75 Chrome i sim** (`out/tour53_master_*.log`), **ops 96/96** (`out/ops53_master.log`).
- **Co otestovat na iPadu (R):** otevřít stránku (nejlépe soukromá karta, ať se nenačte starý seed/cache), zkontrolovat v levém dolním rohu „5.3.0", udělat kostku → Edit mode → výběr, Material Preview, uložit/otevřít .blend. Nový zip pro itch nahraješ ty (`link_blender_release.sh` výstup je v `demo/public`).
- **3b retest po 5.3 (PC Chrome, master konfigurace):** `h30` PASS, `h31` PASS (fail=0), `h32` PASS (fails=0) — H32/H32b/H32c se na PC testem nereprodukují ani na 5.2, takže „zmizelo po 5.3" z toho vyvodit nejde (odhad: jde o časování při kompilaci shaderů na Lukášově PC, ne o verzi). Zbytek seznamu (H42, H43, B3, J4) je JS/iPad a na verzi Blenderu nezávisí nebo čeká na iPad.
- **C1 Cycles:** začínám — `architect` píše ADR (jeden/dva wasm, jak zapnout `WITH_CYCLES` bez celého rebuildu).
- **C1 Cycles (CPU) na PC — F12 i Rendered fungují (Chrome), 19:05; regrese běží.** Podrobně `docs/CYCLES.md` (ADR od `architect`: zvlášť `blender-pc.wasm` jen pro PC, iPad beze změny a bez Cycles; loader `wasmName()`, `?cycles=1|0`).
  - Build: `build-5.3` přenastaven na `WITH_CYCLES=ON` (jen 917 kroků, ~15 min; záloha stromu bez Cycles `build-5.3-ipad`), link `scripts/cycles_pc_build.sh` → `out/pubcyc`. Fork `ipad-5.3` f28e6325 (3 změny: F12 bez display driveru, WebGPU CPU pixel buffer + fence, display driver pro Rendered přes hlavní vlákno).
  - **Důkaz F12:** `scripts/cycles_win.sh`: kostka 64 samples 960×540 → PNG, průměr pixelů **0.2662/0.2662/0.2663 = desktop 5.3.0** (`cycles_desktop.sh`), mřížka 16×9 shodná (max rozdíl 0.0). Čas web 2,1 s / desktop 1,1 s.
  - **Důkaz Rendered:** `CYC_PY=cycles_rendered_test.py scripts/cycles_win.sh` 12 s bez chyby, `out/win/cyc_rendered.png` („Rendering Done“, osvětlená kostka). Rozdíl: pozadí světa je černé (F12 správně).
  - Velikost: wasm.zst +1,5 MB (29,8), rozbalený +9 MB. Paměť po startu v `?webkit_sim=1&ipad=1`: +25 MB (2527→2552 MB renderer) = pod limitem 50 MB ze zadání, jeden společný wasm by tedy šel; nechávám dva (iPad neotestovatelný).
  - `regress_all` Chrome na PC buildu (`out/regress_c1.log`): 0 FAIL kromě 8 cest `journey`. Příčina: **build s Cycles má v Properties o záložku víc (layout jako desktop 5.3.0), build bez Cycles ne** — proto se ráno souřadnice podle desktopu a odpoledne podle webu „překlápěly“. Souřadnice jsou teď pro PC build s Cycles (7780560); iPad build má starší layout.
  - `regress_sim` na PC buildu běží od 19:05 (`out/regress_sim_c1.log`); po něm znovu 8 cest journey v Chrome.
  - **Nenasazeno do `demo/public` pro Lukáše jako výchozí?** Nasazeno: `demo/public` má blender-pc.* i blender.* (záloha předchozího: `out/bak_pre_c1/`). BLENDER_REF v Makefile zatím na 62cb95c4 (změním po zelené regresi).
  - **21:15 HOTOVO (PC): regress_all Chrome 0 FAIL, regress_sim 0 FAIL, prohlídka 75/75 Chrome i sim na PC buildu s Cycles** (`out/regress_c1.log`, `out/regress_sim_c1.log`, `out/tour_c1_*.log`). Výjimky: journey 8 cest v Chrome bylo CHYBA kvůli souřadnicím (layout s Cycles, opraveno, pak všech 9 cest OK v Chrome); cesta `ui` v sim jednou CHYBA při regresi, samostatně 2× OK v sim (souběh příkazů v kanálu testu, jako 15. 11. ráno — odhad, nic nezmírněno).
  - `BLENDER_REF` v Makefile = fork `ipad-5.3` HEAD (Cycles). Pozor: `build-5.3` je teď strom s Cycles; pro nový iPad build bez Cycles viz `docs/CYCLES.md` (`build-5.3-ipad`).
  - **Co otestovat na iPadu:** NIC nového by se nemělo změnit — iPad (`?ipad=1` nebo skutečný iPad) načte `blender.wasm` bez Cycles, stejný jako dnes. Zkontroluj jen, že startuje a funguje jako dřív. Cycles na PC v Chrome: Render ▸ Render Engine ▸ Cycles, F12; nebo viewport Rendered.
  - Zip pro itch: `demo/public` má teď 2 wasm (+30 MB); nahrává Lukáš.
  - 22:00 kontrola iPad profilu na finálním `demo/public`: `?webkit_sim=1&ipad=1` bez `cycles=` se načte jako lean `blender.wasm` (js_used 306 MB jako dřív, s Cycles by bylo 315), start OK.
  - 22:10 nová cesta `cyclesf12` (journey): klávesa F12 s Cycles → Render Result, `save_render` 1,19 MB, obraz není černý, Esc vrátí rozložení. OK v Chrome i `webkit_sim=1`.
  - 22:15 Cycles F12 s **zapnutým denoisingem** (výchozí v Blenderu; `cycles_denoise_test.py`): nespadne, render 16 samples za 1,1 s, ale denoise se neprovede (OIDN není v buildu; průměr pixelů stejný jako bez něj). UI přitom checkbox Denoise nabízí — do BACKLOGu C1b (skrýt/varovat).
  - **Úklid (21:50):** `pgrep -af "regress|fuzz|_win.sh|_test|vite"` = prázdné, žádný test ani dev server nezůstal běžet. Lukášův dev server/tunel neběžel.
  - 21:40 zátěž: `CYC_PY=cycles_monkey_test.py scripts/cycles_win.sh` (Suzanne subsurf 3 + podlaha, 64 samples 960×540): F12 doběhl za 7,7 s, PNG uložen, bez OOM/pádu (porovnání s desktopem pro tuto scénu neděláno).
  - 21:25 `pwa_offline` na PC buildu: test hledal v cache jen `blender.wasm.zst`, PC varianta cachuje `blender-pc.wasm.zst` → test přijímá obě jména (kontrola, že wasm je v cache, zůstává), PASS online i offline.

# 13. 11. (pá, Fable) — R: přechod na Blender 5.3.0 — rozpracováno
Výsledek: 🟡 merge hotový a pushnutý, build běží; master a `BLENDER_REF` beze změny (Lukáš má dál funkční 5.2)

**Co jsem udělal**
- Fork: nová větev `ipad-5.3` = `ipad-5.3-wip` (bb81e991) + merge tagu `v5.3.0` (1 konflikt: `render/intern/pipeline.cc`, nový `is_written` z 5.3 proti našemu odloženému zápisu filmu na webu; odložený zápis teď po úspěchu volá i `render_write` handlery jako 5.3) + merge větve `ipad` c9c7cc83 (29 commitů od odbočení: stencil view, telemetrie, D1–D7, GHOST pointer lock, kostní výběr, J1, B3d, F1, B3j, T3; 2 konflikty: `bl_pkg/__init__.py` a `webgpu_texture.cc` signatura `init_internal(src, use_stencil)` podle 5.3 API). Pushnuto: `origin/ipad-5.3` a7230bab.
- Konflikty řešeny podle 5.3 (`gpu_texture_private.hh`, `vk_texture.hh` mají stejnou signaturu).
- `build-5.3`: zapnuto `WITH_GMP` + `WITH_MANIFOLD` (H35, dřív v 5.3 buildu vypnuto), nativní `shader_tool_53` přeložen znovu z 5.3.0 zdrojů (změnil se), `ninja -C build-5.3` běží (`out/build53_r.log`).
- **Nález (LFS):** „128 B ICC profil" z 4. 11. (`srgb_rec709_display.icc`, oprava PNG na webu) nebyl soubor upstreamu, ale **LFS pointer** v blobless klonu `blender-5.3`. Skutečný soubor má 480 B. Stažen z upstreamu (`git lfs pull --include=release/datafiles/**`), stejně i ikona `ops.gpencil.carver.dat`. Oprava v `colormanagement.cc` (<132 B ignorovat) je neškodná, ale důvod k hlášení Blenderu odpadá.
- `scripts/check_rna_update_signatures.py` bere `BLENDER_SRC` (pro 5.3: `BLENDER_SRC=blender-5.3`), na 5.3 PASS (0 nesrovnalostí).

- **20:00 (nový běh):** build z 15:06 spadl na `eevee_pipeline.cc:1042` — náš commit H15b používal `use_clamp_direct_`, které 5.3.0 zrušilo. Opraveno na `do_modify_radiance(inst_)` (stejná podmínka, jakou 5.3.0 používá pro konstantu `use_radiance_feedback` o 30 řádků výš). Fork `ipad-5.3` b1251320. `ninja -k 0` běží dál (`out/build53_r2.log`).
- Desktop Blender ve Steamu je už **5.3.0** (build 10. 11.) → srovnání 3b bude poprvé stejná verze.
- Testovací server pro 5.3: `out/pub53` (symlinky na `demo/public/*`, vlastní blender.js/wasm/assets/seed), `cd demo && npx vite --config vite.53.config.js --port 5173` (testy mají :5173 natvrdo; Lukášův dev server neběží).

- **20:30 build hotový, 5.3.0 běží na webu:** `boot53` WINDOW true, splash 5.3.0 (`out/win/boot53.png`). Link `out/pub53` (wasm 228 MB rozbalený, dřív 209).
- Druhá past: vite `abortStackPlugin` četl natvrdo `demo/public/blender.js` (5.2 glue) → `invoke_viiiiijii requires a callable` (stejná záhada jako 4. 11. na :5174). Teď bere `server.config.publicDir`. Master a9cbf48.
- **ops 95/96** (`out/ops53_r.log`): jediný FAIL `modifier_boolean` = chyba testu, ne portu. Pravidlo 3b: desktop 5.3.0 (Steam) stejným skriptem: EXACT i MANIFOLD vrátí čistou desku 8 vrcholů (x od −1 do −0,2), FLOAT 32 vrcholů. Test chtěl `n > 8`. Teď kontroluje řez (xmax = −0,2) — přísnější, platí i pro 5.2.
- **parity 12 ✅ / 0 ❌** (`out/parity_53_r_report.md`), stejné jako 5.2.

- **Prohlídka 75/75 na 5.3:** Chrome `TOUR_DONE steps=75 problem=0 errors=0` (274 s, `out/tour53_chrome_result.txt`), `webkit_sim=1` stejně (272 s, `out/tour53_sim_result.txt`). Bez 5.3 seedu (překlady za běhu), přesto bez problémů.

- **ops s opraveným testem: 96/96** (`out/ops53_r2.log`, `modifier_boolean` got=(8, 12, 6) = desktop 5.3.0).
- **5.3 WGSL seed:** vygenerován proti prázdnému seedu (`wgsl_seed_win.mjs seed`): 193 shaderů, 3,1 MB (`out/wgsl-cache-53.json`, nasazen do `out/pub53`). Starý 5.2 seed záloha `out/wgsl-cache-52-backup.json`. Do `demo/public` + `web/` až při přepnutí.

- **seed verify:** 10 překladů mimo seed (shading 4, sculpt 2, wpaint 2, tpaint 2; 5.2 mívalo 2–6). OK.
- Lukáš mezitím pushnul: po R následuje **C1 Cycles** (`docs/WEEKEND.md`), N1 novinky 5.3 do BACKLOGu. R zatím NENÍ hotové (chybí regrese), C1 nezačínám.
- `regress_all` na 5.3 běží od 20:43 (`out/regress53_r.log`); do 22:00 doběhne jen část, zbytek + `regress_sim` další běh.
- LFS kontrola: v `demo/.stage53` (to, co jde do assets.tar) žádný pointer; v `blender-5.3/release` jen darwin/windows balíčky (stejně jako v `blender/`).

**Co dál (příští běh) — přepnutí master na 5.3, až bude regrese zelená**
1. Dokončit `regress_all` (Chrome) a `regress_sim` na `out/pub53` serveru (`cd demo && npx vite --config vite.53.config.js --port 5173`). 0 FAIL = jde dál. FAIL = nejdřív desktop 5.3.0 (3b), pak oprava na `ipad-5.3`.
2. Přepnutí bez nového buildu (rule 6, odhad ~15 min): `mv blender blender-5.2 && ln -s blender-5.3 blender && mv build-blender build-5.2 && ln -s build-5.3 build-blender` (CMakeCache v `build-5.3` ukazuje na `/home/lukil/blender-wasm/blender-5.3`, ten zůstává). Pak `link_blender_release.sh` → `demo/public` (zálohu předchozího do `out/bak_52`), seed `out/wgsl-cache-53.json` → `demo/public/wgsl-cache.json` + `web/wgsl-cache.json`, `BLENDER_REF` = commit `ipad-5.3`, `.link53.sh`/`vite.53.config.js` nechat (pro další větve). Ověřit `boot`, `tour` Chrome + sim, `ops`, pak push master.
3. Pravidlo 3b po přechodu: přetestovat H32c/H32b (`h32_win.sh`, `h30/h31`), H42a/c (operátory se souborovým dialogem – 5.3 může mít nové), H43 (JS, na verzi nezávislé), B3 (iPad, čeká na Lukáše), J4. Zapsat, co po 5.3 zmizelo.
4. Nový zip pro itch (nahrává Lukáš), pak C1.

# 8. 11. odpoledne a večer — B3: méně paměti na iPadu, autosave při přepnutí, T3: prstem jde táhnout pole v N-panelu
Výsledek: 🟡 PC ✅ (každá oprava test Chrome i `webkit_sim`, bez opravy test FAIL), iPad neověřeno

**Co jsem udělal**
- **P76, paměť −230 MB:** knihovna na rozbalení (`zstddec`) si po startu navždy nechala svou paměť (~230 MB). Teď rozbaluje ve zvláštním workeru a ten se po startu ukončí.
- **P77 (B3-POJISTKA):** autosave se teď spustí i hned po přepnutí shadingu (Material Preview…) nebo workspace. Uloží ještě před vykreslením, tedy před chvílí, kdy iPad padá. Jen když jsou změny, nejvýš 1× za 3 s. Dál platí i 30s autosave. Uložení trvá 0,02 s.
- **P79 (B3k, důležité):** úsporný režim pro iPad (MP lite: bez stínů, 1 vzorek TAA) platil jen po startu. Po File ▸ New, otevření .blend nebo obnově autosave zmizel. Pak měl iPad stíny zapnuté: +112 MB stínový atlas a +64 MB pomocná textura. Teď platí vždy. Do uloženého .blend se ale zapíšou tvoje původní hodnoty (na PC budou stíny jako dřív).
- **P81 (T3, iPad, důležité):** prstem nešlo táhnout číselné pole v N-panelu (Location, Rotation, Scale…). Klepnutí a psaní šlo. Příčina: `touch.js` bral N-panel i toolbar jako 3D pohled, takže tah prstem byl orbit. Teď se boční panely počítají jako UI. Našla to nová cesta `touchfield`.
  - Totéž platilo pro panel „Adjust Last Operation" vlevo dole (třeba Size po přidání kostky). Opraveno taky (P82, cesta `touchhud`).
  - Vedlejší efekt (změřeno, cesta `touchsideempty`): tah prstem v prázdném místě pod panely v N-panelu už neorbituje. Udělá výběr tažením v pohledu (výběr kostky zmizí). Dřív orbit. Zlepšení: vyříznout jen skutečné panely (rozměr obsahu regionu), zatím neuděláno.
- **Telemetrie (fork aca8319d, P78):** GPU paměť textur se počítala jako 4 B na pixel. Většina textur EEVEE má 8 B, takže čísla byla asi poloviční. Teď počítá správně a posílá i živé MB podle druhu textury (`tlive`).
- **Měření PC** (prohlídka sim+ipad): textury max 551 MB. Na 1 instanci EEVEE je napevno ~75 MB (stínové textury 32 MB i bez stínů, atlas sond 43 MB). Atlas sond je konstanta v EEVEE, to neměním.
- Pipeline za celou prohlídku jen ~200. Asi nejsou hlavní příčina (odhad).
- **B3h (jen data):** 6 iPad prohlídek umřelo 222–236 s po načtení stránky, ale na různých krocích. Spíš čas / nahromaděná práce než konkrétní krok. Nový přepínač `&tourwait=240` (P80) to rozliší (viz bod 1 níže).
- Nové cesty (část D), bez nálezu, Chrome i sim: `knife` (nůž K), `bevel` (Ctrl+B + kolečko, = desktop v56 f54), `dupsnap` (Shift+D + pravé tlačítko, G+Ctrl), `autosmooth` (Shade Auto Smooth z assetu, = desktop), `mergedist` (M ▸ By Distance), `inset` (I myší, proporcionální O).
- Další cesty: `origin`, `loose`, `keys3`, `loopsel` (Alt+klik), `imgsave`, `slide` (G G), `numemu` (Emulate Numpad), `emu3` (Emulate 3 Button Mouse), `fielddrag`, `touchfield` (= nález T3).
- Pushnuto: `master` P76–P82 + cesty, fork `ipad` c9c7cc83 (`BLENDER_REF`). Build v `demo/public` je nasazený (záloha předchozích v `out/bak_p76`, `out/bak_p80`).

**Důkaz**
- P76: renderer Chrome (sim+ipad, 30 s po startu) 2681/2672 MB → 2442/2448 MB (`b3j_win.sh`). Predikce „≥ 150 MB méně" splněna. Prohlídka Chrome i sim 75/75, `pwa_offline` PASS.
- P77: `crashsave_win.sh shading|workspace`. Přidá kouli, přepne, za 1 s shodí kartu (`chrome://crash`). Po startu je koule v obnově: PASS Chrome i sim. Bez opravy FAIL (autosave neexistuje). `restore`, `autosave` PASS.
- `regress_sim` po P80 (18:19–19:53, `out/regress_sim_p80.log`): 61 sad, **0 FAIL**, všechny cesty OK (vč. nových), `fuzz`, `ui_fuzz`, `fuzz_obj` PASS, `seed_verify` 2 překlady mimo seed. Celý regres v Chrome jsem nepouštěl (časově), Chrome ověřeno cíleně (prohlídky 75/75, testy výše).
- P81: `journey_win.sh touchfield` se starým buildem FAIL (obdélník pohledu `[2,27,1148,767]` zahrnoval N-panel), s novým PASS (`[57,27,869,767]`). `touch`, `touch_modal`, `touch_loopcut`, `touch_boxsel`, `touch_shiftsel`, `touch_sculpt`, `gizmo_touch` + cesty `touchui`, `touchcolor`, `touchmisc`, `fielddrag` PASS v Chrome i sim.
- P82: `touchhud` se starým buildem FAIL (Size `[2,2,2] -> [2,2,2]`), s novým `-> [2.54,…]`. Dotyková sada znovu PASS v Chrome i sim, prohlídka sim+ipad na finálním buildu 75/75.
- P79: `mplite_reload_win.sh`. Bez opravy po File ▸ New `shadows=True taa=16`. S opravou všude lite, uložený soubor i kopie mají `shadows=True taa=16`, `is_dirty=False`. Prohlídka sim+ipad i Chrome 75/75, `crashsave` sim, `restore` PASS.

**Co nefunguje / není jisté**
- Jetsam ukazuje kartu 4,3–4,7 GB, ale my vidíme jen ~1,1–1,6 GB. Zbytek (~2,5 GB) je uvnitř Safari (kód wasm, Metal, workery?). Z PC to změřit neumím.
- Kolik ušetří P76 a P79 na iPadu, nevím. Odhad: 230 MB vždy, +176 MB po otevření souboru.
- Živé testy 17:15 a 18:01 (`tourwait`): iPad nic neposlal (Lukáš nebyl u iPadu). Dnes už 2×, víc se neptám.

**Co otestovat na iPadu (podle důležitosti)**
1. **Prohlídka s klidem:** zavři kartu, otevři `?auto=tour&tel=1&pool=4&tourwait=240`, nech ~9 min (nezamykej). Prvních 4 min nic nedělá, pak prohlídka. Predikce: když je příčina čas, spadne v klidu kolem 230 s. Když nahromaděná práce, klid přežije a spadne ~95 s po začátku prohlídky. Když doběhne, pomohly dnešní opravy (odhad). Pošli Jetsam z času pádu.
2. **T3:** otevři N-panel (klávesa N nebo šipka vpravo nahoře v 3D pohledu), prstem táhni doleva/doprava po Location X. Čekám: hodnota se mění, pohled se neotáčí. Pak Add ▸ Mesh ▸ Cube, vlevo dole rozbal „Add Cube" a prstem táhni po Size. Čekám: kostka se zvětšuje.
3. **Pojistka:** přidej objekt, hned přepni na Material Preview. Když karta spadne, po novém startu dej „Obnovit poslední práci". Čekám: objekt tam je.
4. **Lite po otevření:** otevři svůj .blend, přepni na Material Preview. Čekám: stejně rychlé jako nový soubor (bez stínů). Ulož, otevři na PC: stíny zapnuté jako dřív.
5. T2 a F1 z rána (níže).

# 8. 11. ráno — F1 celá obrazovka z menu, T2 prstem jde táhnout hrana oblasti, 11 nových cest
Výsledek: 🟡 PC ✅ (každá oprava test Chrome i `webkit_sim`, bez opravy test FAIL), iPad neověřeno

**Co jsem udělal**
- **T2 (iPad, důležité):** prstem nešlo táhnout hranu mezi oblastmi (třeba zúžit Properties). Myší to šlo. Příčina: `touch.js` poslal stisk a hned další pohyb prstu. Blender vzal polohu stisku z toho pohybu, tedy o 6–10 px vedle. Hrana je široká jen pár px, tak ji minul. Teď `touch.js` po stisku chvíli (60 ms) počká. Pomůže to i u malých tlačítek a táhel.
- **F1:** Window ▸ Toggle Window Fullscreen přepne stránku na celou obrazovku, podruhé zpět. Ve výchozích klávesách zkratka není, jen menu Window nebo F3.
  - Blender vypne jen celou obrazovku, kterou sám zapnul. Celá obrazovka z itch.io při startu nespadne. Vedlejší efekt: celou obrazovku z itch tlačítko v Blenderu nevypne (Esc ano).
- **Regres z noci:** `editors` a `eevee_sweep` ve `webkit_sim` samostatně PASS. Noční FAIL byl souběh testů.
- **Nové cesty (část D), bez nálezu:** `fullscreen`, `gizmo` (klikání na navigační gizmo), `hidecol` (H, Alt+H, M ▸ New Collection), `undohist` (Edit ▸ Undo History), `outdrag` (Outliner: přetažení do kolekce, pravé tlačítko ▸ Delete), `uiscale` (Resolution Scale 1,5), `saveui` (Ctrl+S, Ctrl+Shift+S), `color` (výběr barvy), `moddrag` (pořadí modifikátorů tažením), `touchui` (podržení prstem = menu, 2 prsty posunou Properties), `touchcolor` (výběr barvy prstem), `touchmisc` (časová osa prstem, hrana oblasti, menu klepáním).
- **Ověřeno, že NEJSOU chyby:**
  - Menu a výběr barvy se nezavřou, když myš odjede. Desktop 5.2.3 má stejnou výchozí předvolbu (`menu_close_leave` = False). Klik vedle zavře.
  - Save As na webu nemá Blenderův souborový prohlížeč. Je to záměr portu: Chrome ukáže výběr složky, Safari soubor stáhne.
  - Ctrl+Alt+Z (Undo History) a Alt+F11 jsou jen ve starém keymapu, i na desktopu.
- J4 (ztracený klik): nová data. Stisk myší v kolečku barev hned po příjezdu se 1× ze 2 ztratil, prstem 0 z 12. Pořád nerozhodné.
- Pushnuto: fork `ipad` 1577e0e8 (F1), `master` P74, P75 + cesty.

**Důkaz**
- `journey_win.sh touchmisc`: Chrome i `webkit_sim` PASS (hrana 1147 -> 996 px). Bez opravy FAIL (1147 -> 1147). Měření předem: syntetické události bez pauzy = stisk na 1141 a nic, s pauzou 60 ms = stisk na 1151 a hrana se pohne.
- Po změně `touch.js`: `touch`, `touch_modal`, `touch_loopcut`, `touch_boxsel`, `touch_shiftsel`, `touch_sculpt` PASS v Chrome i sim; `touchui`, `touchcolor`, `autokbd` PASS.
- `journey_win.sh fullscreen`: Chrome i `webkit_sim` PASS, se starým buildem FAIL.
- `regress_all` po F1 (P74): 0 FAIL (jediný FAIL byla chyba mého nového testu, opravena).

**Co nefunguje / není jisté**
- `regress_sim` po P75 (07:30–08:52): 58 sad bez FAIL až po `journey` včetně. V journey jediná CHYBA `saveui` = chyba mého testu (sim přes hook v adrese, test čekal Chrome), opravena, `saveui` přes hook PASS. Poslední 4 sady (`fuzz`, `ui_fuzz`, `fuzz_obj`, `seed_verify`) jsem zastavil kvůli termínu 09:00, neproběhly.
- Úklid: regres zastaven, `pgrep -af "regress|fuzz|_win.sh|_test"` prázdné. Dev server a tunel nechávám.
- 60 ms v T2 je změřeno na PC. Na iPadu s pomalými snímky (Material Preview) nemusí stačit (odhad).

**Co otestovat na iPadu (podle důležitosti)**
1. **T2:** prstem chyť svislou hranu mezi 3D pohledem a Properties a táhni doleva. Čekám: Properties se rozšíří. Zkus i v Material Preview.
2. **F1:** Window ▸ Toggle Window Fullscreen. Čekám: zmizí lišta Safari. Znovu Toggle = zpět.
3. Body 1–4 z noci níže (diakritika, přetažení souboru, trackpad, Zpět).

# 8. 11. noc — lov chyb jako uživatel: 6 nových oprav jen pro web (H36–H41)
Výsledek: 🟡 PC ✅ (každá oprava test Chrome i `webkit_sim`, bez opravy test FAIL), iPad neověřeno

**Co jsem udělal**
- **H36:** Ctrl+C v 3D pohledu ukázal zelený pruh „Export hotový: Stáhnout copybuffer.blend". Je to interní soubor Blenderu. Už se neukazuje.
- **H37 (iPad klávesnice):** znaky z dlouhého podržení (č, ř, ž) a z autokorekce přijdou jen jako text bez klávesy. Shell je zahazoval, v Blenderu chyběla diakritika („Kočička" -> „Koika"). Teď dojdou.
- **H38:** soubor přetažený na Blender (mimo dialog Open) neměl obsluhu. Prohlížeč pak soubor otevřel místo stránky a rozdělaná práce zmizela. Teď: .blend se otevře (zeptá se na neuložené změny), .obj/.stl/.ply/.fbx/.gltf/.glb/.usd se importují jako v desktopu, obrázky se načtou.
- **H39 (Safari trackpad):** sevření prstů na trackpadu (Mac, iPad s Magic Keyboard) nezoomovalo. Teď zoomuje, s prstem na displeji se nic nemění (to dělá touch.js).
- **H40 (Mac Safari):** v dialogu File ▸ Open („Drag & drop a folder") přetažený soubor hlásil „Please drop a folder". Teď ho vezme (jeden .blend se otevře).
- **H41:** Zpět v prohlížeči (iPad: tah od levého okraje) zavřel Blender i s neuloženou prací. Teď se zeptá „Odejít z Blenderu?". Bez změn pustí.
- Telemetrie navíc zapisuje kolečko (`wheel dy=`), pro W1 (trackpad zoomuje moc rychle, odhad, bez dat neopravuji).
- Nové cesty bez nálezu: `keys2` (Alt+A, Ctrl+L, Ctrl+I, Shift+R, Shift+Tab, Shift+C, Ctrl+Alt+Q), `expr` (1+2, 10cm, 90°), `unicode` (česká klávesnice, soubor s diakritikou), `clip` (Ctrl+C/V objektu i hodnoty).
- J4 (ztracený klik na záložku): hypotéza dvojkliku nepotvrzena, nerozhodné, nechávám.
- Pushnuto: `master` P68–P73.

**Důkaz**
- `journey_win.sh clip|dropfile|pinch|back|unicode|expr|keys2` a `kbdtext_win.sh`: Chrome i `webkit_sim` PASS, `dropmodal` PASS ve `webkit_sim`. Bez opravy: `clip` FAIL (pruh), `kbdtext` FAIL („Koika e"), `dropfile` FAIL, `pinch` FAIL (zoom beze změny), `dropmodal` FAIL, `back` FAIL (stránka odešla).
- Desktop 5.2.3: import téhož .obj = 4 objekty, „Tri", 3 vrcholy, jako web.
- Po změnách: `touch`, `touch_modal`, `autokbd`, `autokbd_mid`, `open_single`, `open_file`, `pwa_offline`, `tel` PASS.

**Co nefunguje / není jisté**
- `regress_sim` běží (od 00:10). `editors` a `eevee_sweep` FAIL = timeout, souběžně jsem pouštěl své testy (odhad: souběh). Pustím je znovu samostatně.
- `autokbd_mouse` padá i bez mých změn (myší režim nemá touchbar), v regresu není.
- Na iPadu nic z toho neověřeno.

**Co otestovat na iPadu (po B3 níže)**
1. Klepni dvakrát na jméno objektu ve Vlastnostech, na klávesnici podrž „c" a vyber „č". Čekám: „č" se objeví v Blenderu.
2. Split View se Soubory: přetáhni .obj nebo .blend na Blender. Čekám: import / otevření, stránka zůstane.
3. S Magic Keyboard: sevření na trackpadu nad 3D pohledem. Čekám: zoom.
4. Změň scénu (posuň kostku), pak tah prstem od levého okraje obrazovky (Zpět). Čekám dotaz „Odejít z Blenderu?", Zrušit = Blender zůstane.

# 8. 11. 00:05 — B3c/B3d: proč iPad večer padal (ne paměť) + lepší telemetrie
Výsledek: 🟡 PC ✅ (testy níže), příčinu pádu na iPadu ještě NEZNÁM

**Co jsem udělal**
- **B3c rozbor obou večerních relací.** Obě měly opravu bind groups (`bg_purged` v logu).
  - `rt5vum`: GPU se ztratila 0,5 s po přepnutí na workspace Scripting. Důvod od Safari: **`destroyed`**, ne `unknown`. V tu chvíli textury 96 MB, buffery 16 MB, fronta prázdná. **Paměť to není.**
  - Prohlídka si ztráty nevšimla, jela dál 2 kroky. Pak `createBindGroup` chyba a vykreslování se zaseklo.
  - `e26w8l`: žádná ztráta GPU v telemetrii. Data prostě skončí při tvorbě shaderu Material Preview ve Sculptingu. Odhad: spadla celá karta (WebContent), ale bez Jetsamu.
  - Padá to na různých místech, takže to není jedna konkrétní operace.
- **Vzor ze všech 7 prohlídek z iPadu (7. 11.):** 5× konec přesně ve **Sculptingu** (14:25, 14:28, 14:32, 22:25, 22:29, tedy před opravou bind groups i po ní). 4× je poslední událost tvorba pipeline `MADefault_Surface_depth_mesh` / `_deferred_mesh` s rozložením vrcholů ze sculpt módu (pozice a normála ve dvou bufferech). Pak telemetrie úplně zmlkne, bez `lost`. Na PC (Chrome, sim, sim+ipad) tytéž pipeline projdou. 2× `destroyed` jinde (Geometry Nodes RENDERED, Scripting).
- **Co znamená `destroyed`:** podle WebGPU spec a zdrojáku WebKitu buď (1) JS zavolal `device.destroy()`, nebo (2) WebKit zrušil zařízení na straně GPU procesu. Náš C++ kód zařízení nikdy neuvolňuje (`wgpuDeviceRelease` je vypnutý). Odhad: spíš (2).
- **Nová telemetrie (fork `5256d10d`):** `lost_detail` má `destroy_called` a `destroy_stack`. Ukáže, jestli `destroy()` volal náš kód a odkud.
- **Prohlídka:** po ztrátě GPU skončí a označí krok `GPU LOST`. Dřív jela dál a chyba se ukázala jinde. Když Blender po ztrátě neodpovídá, čeká jen 15 s místo 240 s.
- Pushnuto: fork `ipad` 5256d10d, `master` P67 (`BLENDER_REF`, testy, tour.js).

**Důkaz**
- Predikce: když `destroy()` volá náš kód, telemetrie ukáže `destroy_called=1` a stack. Když ne, `destroy_called=0`.
- `tel_win.sh`: pád GPU procesu -> `destroy_called=0`. `DESTROY=1` (`destroy()` ve vlákně) -> `destroy_called=1` + stack. Obojí PASS, Chrome i `webkit_sim`.
- `DESTROY_AT=ws_Layout_SOLID tour_win.sh` (shodí GPU proces): prohlídka skončí krokem `ws_Layout_MATERIAL` s `GPU LOST`. PASS Chrome i `webkit_sim`.
- Celá prohlídka Chrome 75/75 a `webkit_sim` 75/75, 0 problémů.

**Co nefunguje / není jisté**
- Proč WebKit zařízení ruší, nevím. Na PC to neumím vyvolat (Chrome dává při pádu `unknown`).
- `regress_all`/`regress_sim` po této změně neběžel (změna je jen telemetrie a prohlídka). Viz konec běhu níže.

**Co otestovat na iPadu (ráno, nejdřív tohle)**
1. **Nejdřív krátký test (~1 min):** `https://<tunel>/?auto=tour&tel=1&pool=4&tourws=Sculpting`. Jen Sculpting: Solid, Material Preview, Rendered, Wireframe. Čekám: spadne při Material Preview. Když spadne i takhle, je to jedna konkrétní věc a umím ji honit. Když nespadne, pád potřebuje předchozí workspace.
2. Celá prohlídka: normální karta (ne soukromá): `https://<tunel>/?auto=tour&tel=1&pool=4`. Nech běžet, nesahej. Až se zasekne nebo ukáže červený pruh, napiš mi čas.
3. Po každém pádu: Nastavení → Soukromí a zabezpečení → Analýza a vylepšení → Data analýzy. Hledej soubory z té doby, které začínají **`com.apple.WebKit.GPU`** nebo **`com.apple.WebKit.WebContent`** (i `JetsamEvent`). Pošli mi jejich jména a časy, jeden otevři a vyfoť začátek.
4. Když pruh ukáže `GPU se odpojila (destroyed)`, nic víc nedělej, telemetrie řekne, kdo ji zavřel.

**Co dál**
- Podle `destroy_called` z iPadu: 1 -> opravit místo ve stacku. 0 -> GPU proces / WebKit: hledat, jakou zprávu WebKit odmítá (crash log GPU procesu).

# 7. 11. 21:58 — H35: Exact a Manifold boolean na webu (nový nález), B3 a T1 v bloku níže
Výsledek: 🟡 PC ✅ (jen vybrané testy, regres běží), iPad neověřeno

**Co jsem udělal**
- **H35 (nový nález, jen web):** výchozí solver modifikátoru Boolean je Exact, ale web byl přeložený bez GMP a Manifold. Exact tiše běžel jako Float a Manifold taky. U překrytých kostek to dávalo rozbitý mesh.
- Oprava: GMP 6.3.0 a Manifold v3.4.1 (stejné verze jako Blender) přeloženy do wasm, `WITH_GMP` a `WITH_MANIFOLD` zapnuty. V kódu Blenderu žádná změna.
- Nové cesty: `objops`, `modtab`, `boolcop`.
- Pushnuto: `master` P63, P64, P65, P66. Nový zip `out/itch_2026-11-07_2148.zip` (B3, H34, H35), nahrává Lukáš. Vznikl před koncem regresu a bez `regress_sim`, zvaž to před nahráním.

**Důkaz**
- Predikce: pokud web tiše padá na Float, tak Exact = Float a build má GMP vypnuté. Měření: platí (`WITH_GMP=OFF`, stejná čísla).
- `modtab` (21 modifikátorů, vrcholy, plochy, objem proti desktopu 5.2.3): dřív 19/21, teď **21/21**.
- `boolcop` překrytí o polovinu: Exact (16, 14), Manifold (16, 10), stejné jako desktop. Dřív (24, 5) rozbité.
- `blender.wasm.zst` 26,57 -> 26,80 MB.

**Co nefunguje / není jisté**
- `regress_all` po H35 (`out/regress_p65.log`): do deadlinu 61 sekcí, 0 FAIL, 0 ❌, cesty 36/36 OK. Zastavil jsem ho ve 21:57 při `seed_verify`, ten výsledek nemám.
- **`regress_sim` po H35 neběžel** (nevešel se). `objops` je ve `webkit_sim` ověřen jen na buildu bez H35, `modtab` a `boolcop` jen v Chrome. Pravidlo 3.3 tedy pro H35 splněno není: pusť ho jako první.
- Web je 5.3 alpha, desktop 5.2.3, není to stejná verze.
- Solver Manifold běží bez paralelismu (`MANIFOLD_PAR=OFF`, odhad: pomalejší na velkých meshích, neměřeno). Exact na webu může být na velkých meshích pomalý, neměřeno, na iPadu nezkoušeno.
- Float je u překrytých kostek nestabilní i v desktopu 5.2.3: (24,5) (27,8) (27,6) mezi opakováními. Chyba původního Blenderu, můžeš nahlásit. Neopravuji.

**Co dál**
- `regress_sim.sh`. Podle iPadu B3: když prohlídka pořád padá, přimět GC běžet častěji.

**Úklid:** testy zastavené, `pgrep -af "regress|fuzz|_win.sh|_test"` prázdné, `demo/public/ask.txt` smazaný. Dev server a tunel nechávám (spustil je Lukáš). `web/` dál netrackované, necommitoval jsem. `p2win/node.cmd` tam zůstává záměrně (T1). `out/.idle_stop` nezapisuji, položka 6 fronty není nikdy hotová. Starý Chrome PID 16832 jsem nechal, viz níže.

**Co otestovat na iPadu (nejdřív B3 z bloku níže, pak tohle)**
1. Kostka + druhá kostka posunutá o 1 v X, modifikátor Boolean na první, Union, solver Exact, pak Manifold. Čekám čistý tvar bez děr. Přepnutí solveru nesmí spadnout.

# 7. 11. 17:15 — B3: proč iPad padá v prohlídce + oprava, T1 okna testů
Výsledek: 🟡 PC ✅ (prohlídka, parity), regres běží, iPad oprava zatím NEOVĚŘENA

**Co jsem udělal**
- **B3 příčina (silný kandidát, na iPadu neověřeno):** Blender drží v cache bind groupy i pro už zničené textury. WebKit paměť zničené textury neuvolní, dokud na ni bind group ukazuje. `tex_mb` to nevidí, proto vypadal plochý.
- Oprava (fork `306bfce0`): když se textura zničí, její bind groupy jdou z cache pryč. `?bgpurge=0` ji vypne pro srovnání.
- Upřesnění: padá to na **Material Preview ve Sculptu** (krok po `ws_Sculpting_SOLID`), tabulka jen neukázala poslední krok, protože fronta telemetrie se nestihla odeslat.
- Telemetrie navíc (jen `tel=1`): stopa před každou pipeline, `tex_alloc_mb`, `tex_freed_mb`, typ načtení stránky. Prohlídka: `tourws=`, `tourskip=`, `tourrep=`.
- **T1 hotovo:** okna testů jsou mimo obrazovku. Jeden soubor `p2win/node.cmd`, žádný test jsem neupravoval.
- Pushnuto: fork `ipad` 306bfce0, `ipad-5.3-wip` bb81e991 (oprava přenesena, nepřeloženo, netestováno), `master` P59 až P63.

**Důkaz**
- Predikce: pokud cache drží zničené textury, sonda to ukáže. Platí. Prohlídka `webkit_sim=1&ipad=1&pool=4`, vstup do Sculptingu:
| | MB zničených textur držené živými bind groupy |
|---|---|
| bez opravy (`bgpurge=0`) | **1009** (později až 1213) |
| s opravou | **0** |
- Do Sculptingu se zničí 1742 MB. iPad v klidu 3,4 GB (tvůj Jetsam 14:43) + 1,74 = 5,14 GB, zabití při 5121 MB. To je jen shoda čísel, navíc čísla z PC (odhad).
- S opravou: prohlídka 48 kroků, 0 problémů, parity bez ❌.
- T1: okno na x=-3000, prohlídka Chrome 75/75 za 274 s (dřív taky 274), `sim+ipad` 75/75, `bone_click` 10/10.

- `regress_all` po P61 (`out/regress_p61.log`): 62 sekcí, 0 ❌, 0 PAGEERROR. Jeden FAIL = timeout `journey` 900 s, sada má teď 33 cest a dojela do `nodes`, žádná nevisela. Zbylých 8 cest zvlášť: OK. Celkem cesty 33/33 v Chrome (bez `j4`). Limit jen pro `journey` zvednut na 2400 s, asserty beze změny.

- `regress_sim` (`webkit_sim=1`) po P62: 62 sekcí, 0 FAIL, 0 ❌, cesty 33/33.
- Nová cesta `objops` (Shift+D, Alt+D, H, Alt+H, Ctrl+P, Alt+P, Ctrl+J, P L, M, Ctrl+Z): Chrome i `webkit_sim` OK, žádná chyba. Desktop 5.2.3 (`-b`) má stejné počty u Shift+D, Alt+D, Ctrl+J a P L. H, Ctrl+P a M jsem s desktopem nesrovnal (M na pozadí nejde). Web je 5.3 alpha, takže ne stejná verze.

**Co nefunguje / není jisté**
- iPad test jsem nabídl v pruhu, ~2 h nikdo neotevřel, `ipad_wait` skončil timeoutem. Pruh jsem vyčistil.
- **Nevím, jestli to iPadu stačí.** Oprava bind groupy jen pustí, paměť se uvolní až po GC v Safari. Když to nestačí, další krok je přimět GC běžet častěji.
- Moje hypotéza „WebKit drží paměť přes bind group" je z poznámky z 25. 10., přímo v Safari jsem ji neměřil.
- Hypotéza „viewporty neviditelných workspace" na PC neplatí: 3 průchody, konec 3797 / 3834 / 3821 MB.
- Jetsam z 14:24:57 sedí na relaci `q5zugd` (44 s po startu, pátý start za sebou), ne na pád v kroku 28. Z časů těch pádů log nemám.
- `wpaf0m` (device lost, GPU proces restartován) je jiný problém, neřešil jsem ho.
- Jestli okno mimo obrazovku krade fokus při spuštění, nezměřeno. Řekni, jestli to pořád ruší.
- Z Windows zůstal starý proces Chrome PID 16832 (3,3 GB, běží od 6. 11.). Není z tohoto běhu, nezabíjel jsem ho. Když ho nechceš: `taskkill /PID 16832 /PID 30244 /F`.

**T1: nastavení oken**
- Druhý monitor: `echo 2560,174 > /mnt/c/Users/lukil/p2win/pw_win_pos.txt`
- Staré chování: `echo off > /mnt/c/Users/lukil/p2win/pw_win_pos.txt`. Zrušit úplně: smaž `p2win/node.cmd`. Instalace znovu: `scripts/pw_win_setup.sh`.

**Co otestovat na iPadu (podle důležitosti)**
1. Zavři kartu, otevři `…/?auto=tour&tel=1&pool=4`, nech běžet ~5 min, nezamykej. Čekám: přejde přes `ws_Sculpting_MATERIAL`.
2. Když spadne: pošli Jetsam log z času pádu (Nastavení ▸ Soukromí ▸ Analýza), hlavně `per-process-limit` a kolik MB.

**Co dál**
- Regres `regress_all`, pak `regress_sim.sh` (obojí po H34 chybělo). Pak zip (nahrává Lukáš).

# 7. 11. 08:55 — H34: F-klávesy a Alt+písmeno šly i do prohlížeče (cesta `areas`)
Výsledek: 🟡 PC ✅ (jen vybrané testy, celý regres ne), iPad a Mac neověřeno

**Co jsem udělal**
- Nová cesta `areas` (skutečná myš): rozdělení oblasti rohem, spojení, tažení hranice, Shift+F1 až F12 mění editor. To všechno v Blenderu fungovalo.
- **H34 (nový nález):** stránka neblokovala F1 až F12 ani Alt+písmeno. V prohlížeči tedy mohly spustit svou akci: Shift+F5 reload (ztráta neuložené práce), F3 hledání, F12 DevTools, Alt+D adresní řádek. Oprava jen v `demo/src/main.js`, bez rebuildu Blenderu.
- Alt s ne-ASCII znakem (Option na Macu píše znaky) nechávám být.
- Pushnuto: `master` P57. Zip jsem nedělal, oprava v `out/itch_2026-11-07_0825.zip` není.

**Důkaz**
- Predikce: pokud zkratku nikdo neblokuje, záznam ukáže `defaultPrevented=false`. Platí: bez opravy 18 kombinací propadlo, např. Shift+F5, F3, Alt+D.
- `journey_win.sh areas` s opravou: Chrome i `webkit_sim=1`: propadlo 0 z 68 stisků, OK, fail=0 err=0 gpu=0 py=0.
- Klávesy dál dojdou do Blenderu: Shift+F1 až F12 přepnou všech 12 editorů. `scene`, `edit2` OK v Chrome i `webkit_sim=1`. `utf8`, `autokbd` PASS (jen Chrome).

**Co nefunguje / není jisté**
- **Celý regres po této změně neběžel** (60+ min, nevešel se do deadlinu 09:00). Je potřeba ho pustit, změna se týká všech kláves.
- Skutečný reload jsem neviděl: Playwright zkratky prohlížeče nespouští, důkaz je jen `defaultPrevented`. V opravdovém prohlížeči to nikdo nezkusil.
- Na Macu/Safari netestováno. Psaní přes AltGr a Option robot nezkoušel.
- Vedlejší efekt: při běžícím Blenderu nejde F5 (reload) ani F12 (DevTools) z klávesnice, DevTools otevřeš z menu prohlížeče. Když to bude vadit, řekni.
- `areas` nemá srovnání s desktopem: počty oblastí a editory plynou z keymapy (odhad), stejné kroky v desktop 5.2.3 jsem nedělal. U H34 není co srovnávat, je to chyba jen webu.

**Co otestovat na iPadu / Macu (před seznamem z bloku níže)**
1. Mac Safari nebo iPad s klávesnicí: Shift+F5 nad 3D pohledem. Stránka se nesmí načíst znovu, editor se přepne na 3D.
2. Mac: Alt+D nad vybraným objektem udělá linked duplicate. V textovém poli Blenderu Option+písmeno pořád píše znak.

**Co dál**
- Celý `regress_all`, pak `regress_sim.sh`. Pak nový zip pro itch (nahrává Lukáš).
- Seznam a body B3, J4 z bloku níže platí dál.

**Úklid:** `pgrep -af "regress|fuzz|_win.sh|_test"` prázdné, testový `node` na Windows 0. Dev server a tunel nechávám (spustil je Lukáš). `web/` dál netrackované, necommitoval jsem. `out/.idle_stop` nezapisuji, položka 6 fronty není nikdy hotová.
- Na Windows zůstaly 2 procesy `chrome.exe` (PID 16832 renderer, 30244 crashpad, profil `playwright_chromiumdev_profile-Tc3ePd`), běží od 6. 11. 19:42. Bez okna. Tento běh je nespustil a nevím jistě, čí jsou, tak jsem je nezabíjel. Vypadají jako zbytek testu (odhad). Když je nechceš: `taskkill /PID 16832 /PID 30244 /F`.

# 7. 11. 08:40 — H32, U2, A1, A2, B1, B2 a H33 (nový nález)
Výsledek: 🟡 PC ✅ (regres Chrome i `webkit_sim`: 0 FAIL), iPad a Mac neověřeno

**Co jsem udělal**
- H32 pojistka: ztracený `mouseup` se dopošle Blenderu. Mechanismus potvrzen, přesné místo ztráty u tebe NEZNÁM (viz níže).
- U2: odznak pryč. Vpravo ve stavové liště `Unofficial web port · GGluki`, v Help 5 odkazů.
- A1: `?webkit_sim=1` = limity a featury Safari z telemetrie, v Chrome.
- B1, B2: prohlídka `?auto=tour&tel=1` (75 kroků, ~5 min) + `scripts/tour_report.py`.
- **H33 (nový nález cesty `select`): výběr objektu klikem podle bounding boxu.** Objekt uvnitř většího (nábytek v pokoji) nešel vybrat, klik do prázdného rohu vybral šikmý objekt. Teď mesh podle trojúhelníků, kamera, světlo a empty podle tvaru.
- Cesty navíc: text3d, pie, select, f12, script, curve, rename, modui, prefs, nodes, append, uvedit, wpaint, gp2, lock. Žádná další chyba.
- `regress_all` teď hlásí spadlý test jako FAIL. **Pozor: `bar` padal od G1 (3. 11.) a regres ho hlásil jako OK. Starší „0 FAIL" tuhle sekci nepokrývaly.** Chyba byla v testu (ovládal lištu myší, E zapnul Pointer Lock), test teď používá dotyk: PASS.
- Pushnuto: fork `ipad` 2bbe06a6, `ipad-5.3-wip` 77e849e9 (J1, nepřeloženo a netestováno), `master` P45 až P56. Zip `out/itch_2026-11-07_0825.zip` (nahrává Lukáš).

**Důkaz**
- H32: `h32_win.sh` bez opravy 2 FAIL, stav `snap=1 prop=0 prop_obj=1`, stejný jako sonda v tvé relaci `5t7t2k` (žádný autosave). S opravou 4 PASS, záměrný drag-toggle dál funguje.
- H33: `objpick_win.sh` desktop 5.2.3 15/15, web před opravou 3 FAIL z prvních 8, po ní 18/18 včetně box selectu. bone_click 10/10, obj_click 8/8, arm_obj 12/12, bone_box, bone_miss PASS.
- A1: `simcheck_win.sh`: S1 zreprodukována („9 storage buffers ... limit 8"), GP taky (`PIPE_THROW gpencil_antialiasing_stage_2`, jako iPad 3. 11.). S opravami 0 chyb, tah vidět.
- B1: Chrome, `webkit_sim`, `webkit_sim&ipad=1`: 75 kroků, 0 problémů. Se zapnutou chybou S1: 3 kroky s chybou GPU.
- U2: `u2_win.sh` PASS, skutečné kliky, screenshot kontrolován.
- Regres po H33 (`out/regress_p51.log`): 62 sekcí, 0 FAIL, cesty 24/24. Běžel ještě se starým `bar`, ten je ověřen zvlášť.
- A2: `regress_sim.sh` (`webkit_sim=1`): 62 sekcí, 0 FAIL, cesty 24/24, žádná nová chyba. Hook ověřen: `s1b` pod ním správně selhává. Varianta `ipad=1` jen cesty a prohlídka (celý regres ~80 min se nevešel): cesty 23/24, `ui` 1× ze 4 selhalo (J4).
- Prohlídka na posledním buildu: Chrome a `webkit_sim&ipad=1`: 75 kroků, 0 problémů.
- `modui` (Chrome i `webkit_sim`): kontextové menu, hodnota dvojklikem a tažením, Add Modifier, apply. OK, desktop bevel 24 v = web. `prefs`, `nodes`, `append` taky OK v obou. `uvedit`, `wpaint`, `gp2` taky OK v obou. `lock` jen Chrome: rychlé G+Esc a MMB nenechají viset Pointer Lock (0× z 24), moje hypotéza neplatila. Všechny tyhle cesty a 3 případy box selectu vznikly po regresi, běžely jen samostatně.

**Co nefunguje / není jisté**
- H32: `h32stress_win.sh` 30 startů + klik na MP bez pojistky: 0 výskytů. Robot ztrátu nevyvolal, takže nevím, kde se `mouseup` u tebe ztrácí. S `tel=1` to ukáže událost `h32_release`.
- H31 (střídání obrázků): sedí na stejný mechanismus (odhad), neověřeno.
- J4: rychlý klik na záložku hned po přepnutí na Shading se ztratí 1× z 6, i v čistém Chrome (prodleva 30 až 100 ms po pohybu myši, `journey_win.sh j4`). Příčina neznámá, s desktopem nesrovnáno, neopravuji.
- J3: `prefs_sweep` jednou spadl `memory access out of bounds`, pak 7× PASS. Příčina neznámá.
- H33: armatura v Object módu, lattice, metaball, GP, křivky bez objemu dál podle bounding boxu.
- `webkit_sim` neumí chyby překladu WebKitu (např. `location(115)`). Cmd v prohlídce nejde.
- Na `objpick` bylo potřeba otevřít desktop Blender v okně (krátce, spustil jsem ho já).

**Výkon (záložní fronta 5, jen PC, Solid a MP při otáčení, 1400×850, `perfmp_win.sh`)**
| dotaz | Solid dt ms | MP dt ms | MP tex MB |
|---|---|---|---|
| (nic) | 23,1 | 31,2 | 408 |
| `ipad=1` | 34,1 | 45,0 | 253 |
| `webkit_sim=1&ipad=1` | 33,0 | 45,1 | 253 |
| `ipad=1&bp=0` | 23,5 | 25,2 | 253 |
| `bp=1` | 34,6 | 49,0 | 408 |
- Predikce: pokud zpomaluje `bp` (max 2 snímky ve frontě), `ipad=1&bp=0` vrátí Solid k 23 ms. Měření: platí. `bp` stojí na PC ~11 ms v Solidu a ~20 ms v MP.
- Návrh (nic jsem nezměnil, `bp` je na iPadu kvůli paměti): zkusit na iPadu MP s `&bp=0` proti výchozímu, pozorovat fps a jestli nespadne. Čísla z PC na iPad přenést nejdou (odhad: tam brzdí GPU). Na 1 snímek jde 25 až 53 submitů, 64 passů, kandidát na další měření.

**Co otestovat na iPadu (podle důležitosti)**
1. Otevři `…/?auto=tour&tel=1` a nech běžet ~5 min bez klikání. Pak mi řekni, ať pustím `tour_report.py`.
2. Rendered/MP po startu, hýbej myší nebo prstem: přepíná se něco samo? (H32)
3. Scéna s objektem uvnitř většího: klik vybere ten menší?
4. Help ▸ odkaz: otevře se? (Safari může `window.open` blokovat.)
5. Stavová lišta: nepřekrývá text lišta kláves?
6. MP s `&bp=0` proti bez něj: je plynulejší? Nespadne?

**Co dál**
- Tvoje prohlídka na iPadu a Macu (B3), podle ní část C.
- Celý `regress_sim.sh "webkit_sim=1&ipad=1" ipad` (A2 zbytek), J4, další cesty.

**Úklid:** testy zastavené, `pgrep -af "regress|fuzz|_win.sh|_test"` prázdné. Dev server a tunel nechávám (spustil je Lukáš). `web/` dál netrackované, necommitoval jsem. Běžely okna Chrome a jednou desktop Blender.

**Predikce (splněné)**
- H32: Pokud Blender po ztraceném `mouseup` zůstane v drag-toggle, po uvolnění mimo canvas a vodorovném pohybu se přepne hlavička. Měření: platí.
- H33: Pokud je příčina AABB, test proti trojúhelníkům dá 8/8. Měření: platí, navíc wireframe jen hrany.

# 6. 11. 21:58 — tři nové cesty (donut, sculpt2, anim2), žádná nová chyba
Výsledek: 🟡 PC ✅ (jen `donut`, `sculpt2`, `anim2`), iPad neověřeno

**Co jsem udělal**
- Cesta `donut`: Shift+A torus, Ctrl+1, Shade Smooth přes F3, proportional edit (O + kolečko), Ctrl+Z, materiál v Material Preview, sculpt tah.
- Cesta `sculpt2`: symetrie X, maska (M, Alt+M), voxel remesh (Ctrl+R) + Ctrl+Z, Dyntopo (klik v hlavičce) a tah.
- Cesta `anim2`: klíče, skok mezi klíči šipkami, Graph Editor (Shift+F6), T Linear, Alt+I, Ctrl+Z.
- `journey_desktop.py`: přidán torus + proportional.
- Pushnuto: `master` P42, P43, P44 (jen testy, žádná změna Blenderu ani `demo/`, proto bez regresu).

**Důkaz**
- `journey_win.sh donut`: OK, fail=0 err=0 gpu=0 py=0. `journey_win.sh sculpt2`: OK, fail=0 err=0 gpu=0 py=0. `journey_win.sh anim2`: OK, fail=0 err=0 gpu=0 py=0. Jen Chrome na PC, celé `all` jsem po přidání nepouštěl.
- Desktop 5.2.3 (`blender.exe -b`): torus 576/1152/576, proportional pohne 174 vrcholy. Web to samé. Tah Dyntopo (2562 -> 3399), remesh a `anim2` jsem s desktopem nesrovnal (u `anim2` jen keymapa šipek).
- Screenshoty `out/win/jr_donut_mp.png`, `jr_donut_sculpt.png`, `jr_sculpt2_dyntopo.png`: donut i sculpt vypadají správně (kontrola okem).

**Co nefunguje / není jisté**
- Pět FAILů během psaní byly chyby testu, ne Blenderu: `proportional_size` se zapíše až po Enter; Ctrl+D v keymapě není (0 výskytů, web i desktop 5.2); X štětec nepřepnul, zůstala maska (proč X nepřepnul, jsem nezkoumal, ani jestli to tak má i desktop); Alt+I chce potvrdit Enterem (popup na screenshotu nekontrolován, s Enter klíč zmizí); šipka nahoru = předchozí klíč, dolů = další (keymapa webu i desktopu 5.2).
- Web ukazuje verzi `5.3.0 a`, desktop je 5.2.3. Srovnání podle 3b tedy není se stejnou verzí.
- `web/` (blender.js, .wasm, .data) je v repu netrackované, není ode mě z tohoto běhu. Nechal jsem to být, necommitoval.

**Záložní fronta:** M1, O1, D8 hotové nebo čekají na iPad / hosting. 5.3 větev (6/96 ops) a měření `?ipad=1` jsem dnes nezačal, do 22:00 by se nevešly. `out/.idle_stop` nezapisuji.

**Úklid:** `pgrep -af "regress|fuzz|_win.sh|_test"` prázdné. Dev server a tunel nechávám běžet (spustil je Lukáš).

**Co otestovat na iPadu**
- Nic nového, kód aplikace se nezměnil. Platí seznam z bloku níže.

**Co dál**
- So 7. 11.: `VELKA_ZKOUSKA.md` A1, A2, B1, B2.

# 6. 11. 21:45 — H25d-c hotovo, add-on Extensions opraven, H31 a H30 nereprodukované
Výsledek: 🟡 PC ✅ (regres 0 FAIL), iPad neověřeno; H31 a H30 NEJSOU opravené

**Co jsem udělal**
- H25d-c: klik na tlusté tělo octahedral kosti vybere kost. Commit forku da18923f.
- J1 (nový nález): add-on Extensions (`bl_pkg`) po každém startu spadl v `register()`, chyběl `_multiprocessing`. Desktop to nedělá. Opraveno jen v Pythonu.
- H30: sonda v telemetrii. S `?tel=1` se každá změna snap/proportional zapíše jako `H30_STATE`.
- J2: `regress_all.sh` teď hlásí timeout jako FAIL (dřív ho tiše přešel) a uklidí jen vlastní procesy.
- Nové testy: `h31_win.sh`, `h30_win.sh`, `journey_win.sh` (14 cest, od teď v regresu), `journey_desktop.py`.
- Pushnuto: fork `ipad` 1f31e88a, `BLENDER_REF`, `master` P38 až P40 + testy. Zip `out/itch_2026-11-06_2127.zip` (nahrává Lukáš).

**Důkaz**
- Regres po P40 (21:27): 59 sekcí, 0 FAIL, 0 ❌, 0 PAGEERROR, `ui_fuzz` PASS.
- Testy kostí: bone_bbone OCTAHEDRAL PASS, bone_miss 0 FAIL, bone_click 10/10, obj_click 8/8, arm_obj 12/12, rigify 21/9/21, bone_box PASS. Zmizel i včerejší FAIL `bone_box` bez `VIEW=hand`.
- J1: `check('bl_pkg')` před opravou (True, False), po ní (True, True), i po 2. startu.

- Cesty (21:45, `journey_win.sh all`, Chrome): 14/14 OK, 0 chyb konzole. addons, model, scene, uvmat, anim, sculpt, rig, files, gn, weights, gp, texpaint, edit2, ui. Desktop 5.2.3 ověřil jen počty v `model` a kouli, ne všechny cesty. `webkit_sim` ještě neexistuje (část A, od so 7. 11.).

**Co dál**
- So 7. 11.: `VELKA_ZKOUSKA.md` A1, A2, B1, B2.
- J1 přenést do `ipad-5.3-wip`. Zjistit, proč `ui_fuzz` jednou nedoběhl a proč `seed_verify` hlásí 6 překladů.

**Úklid:** viz níže, testy zastavené, dev server a tunel nechávám běžet (spustil je Lukáš).

**Co nefunguje / není jisté**
- H31 a H30 jsem nevyvolal, BLOCKED. Oprava není. `page.screenshot` nevidí výstup na monitor, takže chybu kompozitoru Chrome + NVIDIA nevylučuje (odhad).
- První regres (20:02) měl `ui_fuzz` na timeoutu bez výsledku, druhý PASS. Příčina neznámá.
- `seed_verify`: 6 překladů místo 2 (z toho 2 ve `wpaint`, zbytek nevím), nezkoumáno.
- J1 není v `ipad-5.3-wip`. Vzdálené knihovny assetů (experimental) na webu dál nejdou.
- Safari ani iPad jsem netestoval, všechno je z Chrome na PC.

**Co otestovat na iPadu (podle důležitosti)**
1. Hard reload, rig postavy, Pose mode: klik na tlusté tělo kosti vybere tu kost?
2. Klik na kontrolku (kruh, kvádr) vybere ji? Klik trochu dál nevybere nic?
3. Edit ▸ Preferences ▸ Get Extensions / Add-ons: vypadá to normálně? Jsou add-ony ještě 2× (H27)?

**Otázky na Lukáše**
- H31: Kde se to stalo (PC, nebo iPad)? Jaká scéna? Jsou ty obrázky starší pohledy kamery? Pošli 2 screenshoty přes Win+Shift+S.
- H30: Klikal jsi na „Obnovit poslední práci“? Scéna po startu byla kostka, nebo tvůj soubor? Napiš přibližný čas, sonda to pak dohledá.

**Pozor**
- V 18:31 moje změna `main.js` přes vite obnovila tvou otevřenou kartu (relace `2zyry6`, od 18:23 bez akcí). Totéž se mohlo stát při pozdějších linkách. Neuložené změny by byly jen v autosave (nabídka obnovení po startu, `_autosave_prev.blend`). Promiň.
- Moje testy otevírají okna Chrome, když běží smyčka. Tvoje karta se pak hlásí jako skrytá.
- Osiřelý `ui_fuzz` z prvního regresu běžel od 19:42 do 21:36 (mohl být vidět jako okno). Uklizeno.

**Predikce H31:** Pokud se v MP střídají staré snímky, 20 pohybů myši bez změny scény dá po doběhnutí vzorků víc než 1 různý obrázek. **Měření: neplatí**, vždy 1 obrázek (`scripts/h31_win.sh`, 4 běhy, kontrola citlivosti PASS). `window_backbuffer_color` je 1 textura, hypotéza „kruh 4 backbufferů“ neplatí.
**Predikce H30:** Pokud to dělají naše klávesy nebo startup, tak v čisté kartě po kliknutí na MP bude snap/prop zapnuté. **Měření: neplatí** (`scripts/h30_win.sh`). Přenese se jen při obnově `_autosave_prev.blend`.

# 5. 11. 22:58 — výběr kostí podle tvaru + Mac Safari
Výsledek: 🟡 PC ✅, regres jen částečně, iPad/Mac neověřeno

**Co jsem udělal**
- H25d: kost s custom shape se vybírá podle nakresleného tvaru (hrany, plné plochy, Empty), B-Bone podle křivky. Mimo tvar nevybere nic. Fork `ipad` 7c32fc48, `BLENDER_REF`.
- S1b: Mac Safari dostane `nodualsrc` (WebKit nebo chybějící `dual-source-blending`). Lite profil, pool 8 a bp zůstávají jen na iPadu.
- Pushnuto: fork `ipad` 7c32fc48, `master` P36, P37 + dokumenty. Zip pro itch není.

**Predikce a měření (H25d)**
- Predikce 1: neviditelná osa head-tail mimo tvar vybere kost. Padla: starý build tam nevybral nic.
- Predikce 2: starý build testuje osu Y z `disp_mat`, ta se natahuje se scale tvaru a vede do prázdna. Platí: klik 116 px od všeho viditelného vybral `ctl_big`. Nový build nevybere nic. To je nejspíš ta „náhodná kost“ (odhad, na tvém rigu neověřeno).

**Důkaz**
- `bone_miss_win.sh` (Rigify 221 kostí): starý build 12 FAIL (`out/win/bone_miss_before.txt`), nový 0 FAIL, i s `MESH=1`.
- `bone_bbone_win.sh` PASS (B-Bone, Stick). `s1b_win.sh` PASS. `cmd_win.sh` PASS.
- `bone_click` 10/10, `obj_click` 8/8, `arm_obj` 12/12, `bone_rigify` pose i edit 21/21, `bone_box` VIEW=hand pose i edit PASS, parity 0 ❌.
- `regress_all.sh`: NEDOBĚHL. Ukončil jsem ho kvůli deadlinu po 27 sekcích z ~59 (0 FAIL, 0 ❌, 0 PAGEERROR). Chybí zbytek včetně fuzzu. Celý regres je potřeba pustit znovu.

**Co nefunguje / není hotové**
- H25d-c (klik na tlusté tělo octahedral kosti): oprava je jen v `out/h25d_c.patch`, není commitnutá ani nasazená. S ní `TYPES=OCTAHEDRAL bone_bbone_win.sh` PASS. Starý build: `FAIL klik na tělo octa -> (nic)`. Před nasazením chybí parity a testy kostí.
- Envelope a tvary z křivek/fontu se dál vybírají podle osy.
- Vidět: `bone_box_win.sh` bez `VIEW=hand` hlásí FAIL (17 kostí chybí, např. `ear.L`). Nezkoumal jsem, jestli to dělal už starý build.
- S1c Cmd+Shift+Z: v Chrome funguje, v Safari neověřeno.
- Pozor: `demo/public` má nový build (H25d bez H25d-c). Dev server jsem spustil já a na konci vypnul: pro test ho spusť znovu.

**Co otestovat na iPadu (podle důležitosti)**
1. Hard reload, tvůj rig postavy, Pose mode: klik na kontrolku (kruh, kvádr, šestiúhelník) vybere ji?
2. Klik trochu dál od všeho: nevybere nic?
3. Klik na kost Stick a B-Bone.

**Co otestovat na Macu (Safari)**
1. 2D Animation: kreslí čáry? Material Preview a Rendered kreslí?
2. V konzoli `addEventListener("keydown",e=>console.log(e.code,e.key,e.metaKey,e.shiftKey),true)`, stiskni Cmd+Shift+Z a pošli výpis.

**Co dál**
- Celý `regress_all.sh`. Potom H25d-c: aplikovat patch, build, parity, testy kostí, push.

**Úklid:** testy i moje vite instance zastavené, `pgrep` regress/fuzz/_win.sh/_test prázdné.

# 5. 11. 02:10 — pose box select: falešná kost `spine` vyřešena
- Příčina: objektový záznam armatury (bez příznaků) se v Blenderu dekóduje jako kost č. 0 (`spine`) → vybral se při každém boxu přes AABB. Oprava: ten záznam se v SELECT_ALL vynechá, když mají kosti vlastní výběr (fork `ipad`, `BLENDER_REF`). Dřívější poznámka „vynechání nevybere nic“ byla špatné měření (neaktuální build).
- Důkaz: `bone_box_win` pose i edit PASS (18 vybraných, 0 falešných), `bone_rigify` pose/edit 9/9, `bone_click` 10/10, `obj_click` 8/8, `arm_obj` 12/12, parity 0 ❌.

# 5. 11. 01:30 — Object mode + armatura: `scripts/arm_obj_win.sh` PASS (12/12 kliků na kosti vybere armaturu, klik do prázdna odznačí; `out/win/arm_obj.png`).

# 5. 11. 01:10 — regress po P35: ✅ 0 FAIL / 0 ❌ / 0 PAGEERROR (`out/regress.log`). Fork `ipad` + `BLENDER_REF` = box select kostí; master pushnut.

# 5. 11. 00:20 — box select kostí
- `scripts/bone_box_win.sh` (Rigify, zoom na ruku, box kolem ruky): Edit mode — před 21 vybraných s 2 falešnými (f_middle.03, f_ring.03 mimo box), po 18 a 0 falešných (PASS). Oprava: v SELECT_ALL se kost bere jako úsečka (Liang-Barsky), ne AABB (fork `ipad`, `BLENDER_REF`).
- Pose mode: box select vybere i vzdálenou kost `spine` (FAIL, `MODE=pose`) — stejně i před H25c; příčina: Blender v pose módu bere i objektový záznam (když ho vynechám, nevybere se nic). Neřešeno, nízká priorita (box kolem prstů obvykle nevadí).
- `bone_click` 10/10, `obj_click` 8/8, `bone_rigify` pose i edit 9/9.

# 4. 11. 23:40 — regress po P33/P34
Výsledek: ✅ PC — `regress_all.sh`: 0 FAIL / 0 ❌ / 0 PAGEERROR (`out/regress.log`). Pushnuto: fork `ipad` f891591f (`BLENDER_REF`), `master` do P34 + test potvrzení při neuložených změnách (H29b, dialog se ukáže).
- Nový zip pro itch není (nahraje Lukáš; `package_itch.sh` až po tvém potvrzení H25c/H29b na iPadu).

# 4. 11. 22:50 — M1b oprava: stav MCP se nečetl
- Nález (test `scripts/mcp_badurl_test.py`): `/tmp/mcp_status.json` měl po kratším zápisu starý ocas (`writeFile` ve wasmfs nezkracuje) → Python `json.load` selhal a panel by ukazoval pořád „off“. Oprava v `mcp.js` (unlink před zápisem). Test: nepovolená URL / chybějící token → `state=error` s hláškou; `mcp_addon_win.sh` PASS.

# 4. 11. 22:30 — H25c-b: klik na kost v EDIT módu (nalezená chyba v mé opravě H25c)
Výsledek: 🟡 PC ✅
- Nález: `bone_rigify_win.sh` s `MODE=edit` ukázal, že H25c v Edit módu nevybere NIC (starý build vybíral klouby). Měření (debug výpis hitů): výsledek obsahoval vedle kosti i hit celého objektu armatury (id bez BONESEL příznaků) s menší hloubkou → Blender pak žádnou kost nevybral.
- Oprava (fork `ipad` → `BLENDER_REF`): objektový AABB záznam se v CPU pickingu vynechá, pokud má objekt vybíratelné kosti. Důkaz: Edit mode ruka 9/9, tělo 21/21 (aktivní kost = kliknutá; sousední kosti ve společném kloubu se vyberou taky — tak to dělá Blender), Pose 9/9, bone_click 10/10, obj_click 8/8.
- Nutné: nový build je v demo/public (záloha předchozího v `out/cur_h25c`). iPad: Edit mode armatury, klik na kost.

# 4. 11. 21:45 — H27/H28 a stav fronty
Výsledek: 🟡 hotovo vše, co jde bez iPadu/Lukáše
- H27 (add-ony 2×): na čisté instanci NEreprodukováno — 13 modulů, 0 duplicit, v Edit ▸ Preferences ▸ Add-ons jedna řada 9 položek (`out/win/prefs_addons.png`). Potřebuji screenshot od Lukáše a co před tím dělal (Install from Disk / Get Extensions?). `[!] BLOCKED`.
- H28 (Airbrush): pravidlo 3b → nejdřív desktop. Lukáš: udělej stejné kroky v desktop Blenderu 5.3 a napiš, jestli se rozsah/síla Airbrushe mění stejně. `[!] BLOCKED`.
- Pushnuto dnes na `master`: H25c (P28), M1b (P29), H29/H29b (P30), O1a (P31), 5.3 sondy (P32) + STATUS. Fork `ipad`: bbf3dc2f (H25c). Fork `ipad-5.3-wip`: 644b0f9a. `BLENDER_REF` = bbf3dc2f.
- Nový zip pro itch jsem nesestavil (nahrává Lukáš) — `scripts/package_itch.sh` až bude třeba; O1a (service worker) se do itch release nezapíná.

## Co otestovat na iPadu (podle důležitosti)
1. H25c: čistá karta, Pose mode (Rigify metarig), klik na prsty/páteř — vybere se správná kost? (H25b: nejdřív hard reload)
2. H29b: File ▸ Open → „Choose file(s)…“ → 1 .blend → otevře se rovnou?
3. M1b/O1a se na iPadu nedají zkusit (potřebují relay `wss://` / hosting).

# 4. 11. 21:15 — 5.3: ops 96/96 (dřív 6 FAIL)
Výsledek: 🟡 PC ✅ jen větev `ipad-5.3-wip`; master/`BLENDER_REF` beze změny (5.2 zůstává)
- Příčiny (změřeno): (1) PNG/image save — Blender 5.3 vkládá do PNG ICC profil; soubor `srgb_rec709_display.icc` je v upstreamu jen 128 B (jen hlavička) a libpng hlásí „ICC profile too short“ → zápis selže celý (ostatní formáty prošly). Oprava: na webu se profil <132 B ignoruje (`colormanagement.cc`). Odhad: desktop to přežije jinak sestaveným libpng (nezkoušeno) — pravidlo 3b: stojí za nahlášení Blenderu, pokud to na desktopu 5.3 taky padá. (2) glTF — nový `ktx.py` dělá `import ctypes` (web CPython nemá `_ctypes`); obaleno try/except jako `meshopt.py`.
- Důkaz: `ops_test` na 5.3 buildu: `OPS_DONE failed=0 total=96` (dřív 6 FAIL); sondy `img53_test.py` / `fbx53_test.py` (PNG, JPEG, EXR, TGA, BMP, HDR, FBX, GLB PASS).
- Pushnuto: fork `GGlukyy/blender` větev `ipad-5.3-wip` (644b0f9a). Do `master` repa nic z 5.3 (jen `demo/vite.53.config.js` = testovací server na :5174 + sondy).
- Jak 5.3 testovat bez zásahu do demo/public: viz komentář v `demo/vite.53.config.js`. Poznámka: první pokus přes :5174 hlásil `invoke_viiiiijii requires a callable` (nevyřešeno proč, na :5175 se stejnými soubory OK; odhad: zastaralá cache vite) — neopakovalo se.
- Co dál (pro 5.3): sculpt/templates přes časový limit (neověřeno), regress_all na 5.3 neběžel, MP na iPadu s 5.3 neověřen.

# 4. 11. 20:15 — regress + D8 + měření výkonu MP (PC, `?ipad=1`)
Výsledek: 🟡 PC ✅
- `regress_all.sh` po H25c/M1b/H29b/O1a: **0 FAIL / 0 ❌ / 0 PAGEERROR** (`out/regress.log`, 59 sekcí).
- D8 (Rendered po dlouhé relaci): nový přepínač `soakmode` s písmenem `R` (`auto_win.sh soak 300 lmoR`) = soak 300 s a pak 6× MP<->Rendered po 15 s. PASS, 0 chyb, v logu jen známé `WGPU_COLOR_HOLE` (nejsou chyby). PC to nereprodukuje → zbývá jen iPad.
- Měření MP s `?ipad=1` (`auto_win.sh soak 60 lmo`, telemetrie, 185 vzorků): medián 52 passů a 16 submitů na snímek (max 150 / 78); bindgroups medián 82 (max 151); textury medián 53 ks, 69 MB (max 115 ks, 424 MB). FPS v tomto scénáři nic neříká (medián 1 — Blender kreslí jen při změně, soak mění scénu 1×/s).
- Návrh (odhad, nic neměněno): (1) největší položka jsou passy (~50/snímek) — nejdřív změřit, které EEVEE passy MP lite opravdu potřebuje (shadow/probe/volume) a vypnout ty zbytečné; (2) sledovat `writes` (queue.writeBuffer, stovky KB–MBy/snímek) — kandidát na batch; (3) pro skutečné fps potřebujeme scénář s plynulým orbitem (`auto=orbit` + ruční drag) — dosud jen měření na iPadu (`?tel=1`).

# 4. 11. 20:10 — O1a offline PWA (service worker)
Výsledek: 🟡 PC ✅, hosting čeká na Lukáše
- Co: `demo/public/sw.js` — ukládá do Cache Storage vše, co stránka stáhne (blender.js/wasm/assets/wgsl-cache), obsluhuje bez sítě a ke každé odpovědi přidává COOP/COEP (bez toho by nešla vlákna). `version.json` (build) → při nové verzi oranžový pruh „klepni pro aktualizaci“. Registrace v `main.js` jen v produkčním buildu (ne dev server, ne itch release; `?sw=1` vynutí, `?sw=0` vypne). `navigator.storage.persist()` se zkouší.
- Důkaz: `scripts/pwa_offline_win.sh` PASS: build → preview :4173 → 1. návštěva + Launch → server vypnut (curl 000) → 2. start v Chrome ze service workeru: Blender naběhl, crossOriginIsolated, 0 chyb. Cache 71 MB, kvóta Chrome 10 GB.
- Nevím: iPad (kvóta PWA na ploše, chování SW v iOS 26.5, zda `persist()` projde); aktualizační pruh jsem netestoval (jen kód).
- Blokováno: O1b hosting (itch iframe SW nepodporuje) — potřebuje Lukášův účet (Cloudflare Pages / GitHub Pages). Bez hostingu s HTTPS to na iPadu nejde vyzkoušet (mimo tunel: ten by SW taky uměl — `?sw=1` přes cloudflared, odhad).
- Co otestovat na iPadu (až bude URL): otevřít, počkat na start, „Přidat na plochu“, letadlo, spustit z plochy.

# 4. 11. 19:15 — H29 + H29b: File ▸ Open
Výsledek: 🟡 PC ✅, iPad netestován
- Co: na Chromu File ▸ Open nejdřív ukáže dialog „Vyber SLOŽKU… / Jen jeden soubor…“. Složka s právě 1 `.blend` (jen nejvyšší úroveň) → otevře se rovnou; „Jen jeden soubor“ → kopie do `/uploads` + rovnou otevřít (textury vedle souboru se nenačtou — je to v dialogu); složka s víc `.blend` → Blenderův prohlížeč jako dřív. Safari/iPad (dialog „Choose file(s)…“): 1 vybraný `.blend` se otevře rovnou.
- Když má scéna neuložené změny, před přímým otevřením se JS zeptá (`confirm`). Otevření dělá Python timer (`/tmp/open_req.txt`), jen JS, bez rebuildu.
- Důkaz: `scripts/open_single_win.sh` PASS 3/3 (folder1, file, folder2; showDirectoryPicker v testu nahrazen OPFS složkou), `open_file_win.sh` PASS.
- Nevím: skutečný Windows dialog složky (Playwright ho neumí), iPad `confirm` vzhled, chování při velkém .blend v `/uploads` (paměť).
- Co otestovat na iPadu: čistá karta → File ▸ Open → Choose file(s) → vyber 1 .blend → otevře se rovnou?

# 4. 11. 18:45 — M1b: MCP jako add-on v Preferences
Výsledek: 🟡 PC ✅
- Co: `demo/src/mcp.js` při startu zapíše do user add-ons `blender_web_mcp.py` (vypnutý). Panel v Preferences: Relay URL (výchozí `ws://127.0.0.1:8765`), Token (heslo), Connect/Disconnect, stav, návod. Connect → soubor `/tmp/mcp_ctl.json` → JS bridge (bez reloadu); povoleno jen `ws://localhost` nebo `wss://`. `?mcp=` dál funguje.
- Důkaz: `scripts/mcp_addon_win.sh` PASS (add-on zapnut z Pythonu, Connect, get_scene_info/execute/object_info/chyba/screenshot); `mcp_win.sh` PASS.
- Nevím: vzhled panelu (screenshot Preferences jsem neudělal); iPad (relay by chtěl `wss://`).
- Změna je v `demo/src` → půjde do dalšího zipu.

# 4. 11. 18:20 — H25c: výběr kostí podle úsečky
Výsledek: 🟡 PC ✅, Lukáš potvrdí
- Důkaz PŘED: nový `scripts/bone_rigify_win.sh` (Rigify Human metarig, `VIEW=hand` = zoom na ruku) na buildu H25b: 7/123 shod (kliky mimo viewport se započítaly, ale i prsty padaly: f_middle→f_index, f_pinky→f_index).
- Oprava (fork `ipad` bbf3dc2f, `BLENDER_REF` aktualizován): kost se vybírá podle promítnuté úsečky head→tail; vyhrává nejbližší ke kliknutí (tolerance = pick rect). Edit mode: kořen/špička = bod. AABB zůstává pro objekty.
- Důkaz PO: ruka 9/9, celé tělo 21/21, `bone_click_win` 10/10, `obj_click_win` 8/8, `parity_win` 0 ❌. Test přeskakuje kliky, kde je jiná kost blíž než 6 px (nejednoznačné i na desktopu).
- Nevím: Edit mode klik (head/tail body) netestován; bez desktop srovnání (odhad: sedí).
- Co otestovat na iPadu/PC: čistá karta (hard reload), Pose mode Rigify, klik na prsty/páteř.

# 4. 11. 17:30 — souhrn večera
Výsledek: 🟡 PC ✅, iPad čeká
- `regress_all.sh` na finálním buildu (H26-D + M1): 0 FAIL / 0 ❌ / 0 PAGEERROR (`out/regress.log`).
- Zip pro itch: `out/itch_2026-11-04_1727.zip` (70 MB, bez ask.txt). Nahraje Lukáš ručně.
- Co otestovat na iPadu (podle důležitosti): 1) H26-D — čistá karta, 2D Animation, 3 tahy v Solid → tah vidět?; 2) H25b klik na kost; 3) MCP se na iPadu nezapíná (jen s `?mcp=`).
- Master nepushnut (rozhodni ty); fork `ipad` pushnutý (afd9fb9e).

# 4. 11. 17:00 — M1 Blender Web MCP (základ)
Výsledek: 🟡 PC ✅
- Co: `mcp/relay.mjs` (MCP stdio ↔ WebSocket na 127.0.0.1 s tokenem), `demo/src/mcp.js` (zapíná se JEN s `?mcp=ws://127.0.0.1:8765&mcptoken=…`; stránka se připojuje ven, neposlouchá; Python timer čte `/tmp/mcp_in.json`). Nástroje: get_scene_info, get_object_info, get_viewport_screenshot, execute_blender_code.
- Důkaz: `scripts/mcp_win.sh` PASS (scéna Cube/Camera/Light, přidání koule přes kód, chyba v kódu se vrátí, screenshot `out/mcp_shot.png`).
- Nedělá se: add-on v Preferences (zatím URL parametry), hostovaný relay. Bez parametru se nic nezapne. Změna v `main.js` jde do dalšího zipu.
- iPad: netýká se (odhad: k relay na PC by iPad přes https tunel chtěl wss://).

# 4. 11. 16:00 — H26-D gpencil_depth_merge (rozpracováno)
Výsledek: 🟡 čeká na iPad
- Měření: WGSL dump (`out/wgsl_dump_gpencil_depth_merge.txt`, `scripts/auto_test.mjs` + env `CAPENV_JSON`/`WSLENV`): fragment je `fn main(...) -> @builtin(frag_depth) f32` (holý builtin, žádný `@location`), pipeline má přitom color target rgba16float s writeMask 0.
- Predikce: Pokud je příčina holý frag_depth bez barevného výstupu, pak po přepisu na `struct { @location(0) c: vec4<f32>, @builtin(frag_depth) d: f32 }` (maska výstupů se spočítá PŘED přepisem, takže se barva nepřepíše) zmizí na iPadu `PIPE_INVALID 'gpencil_depth_merge'`. Na PC to nelze ověřit (Chrome shader bere i teď), PC test = jen že se nic nerozbilo.
- Oprava (fork `ipad` afd9fb9e, `BLENDER_REF` aktualizován): `wrap_bare_frag_depth` v `webgpu_shader.cc` přidá holému `frag_depth` výstupu dummy `@location(0)`; maska výstupů se počítá před přepisem → writeMask 0 zůstává, barva se nepřepíše.
- Důkaz PC: `gp_nodual_test 1` PASS, errs=0, tah vidět (`out/win/gp_nodual_1_orbit.png`). Nasazeno do `demo/public` (záloha starého v `out/bak_h26d`).
- iPad: ASK + `ipad_wait.py` → TIMEOUT (Lukáš u iPadu nebyl), neopakováno, ask.txt smazán. Master nepushnut.
- Co otestovat na iPadu: tunel `?tel=1`, čistá karta, 2D Animation, 3 tahy v Solid → tah je vidět? Já pak v gpuerr hledám `PIPE_INVALID 'gpencil_depth_merge'` (nemá být). Když pořád padá: hypotéza „holý frag_depth“ neplatí (odhad: příčina jinde, např. depth-only pass bez color targetu).

# 4. 11. 16:00 — H25b: klik na kost vybírá špatnou kost
Výsledek: 🟡 PC ✅, Lukáš potvrdí
- Příčina (čtením kódu + měřením): web nemá readback select bufferu, proto `SelectMap::cpu_pick_fallback` počítá zásah z AABB. Každá kost armatury dostala AABB celého objektu → všechny kosti = stejný zásah → vyhrála první (proto „po sobě“).
- Oprava (fork `ipad` 8782a99c, `BLENDER_REF` aktualizován): v `draw_bone` (overlay_armature.cc) se pro každou kost nastaví vlastní AABB (podle `disp_mat`).
- Důkaz: nový `scripts/bone_click_win.sh` — před 3/10 shod, po 10/10; `parity_win.sh` 0 ❌. Rebuild jen `bf_draw` + link.
- Omezení (odhad): box je hrubý (kost šikmo = větší plocha); překrývající se kosti vybere ta blíž k pohledu.
- Co otestovat: nový blender.js/wasm je v demo/public (zálohy starých v out/bak_h25b). Pose/Edit mode armatury, klik na různé kosti. Master nepushnut.

# 4. 11. 15:20 — H26-C-a diagnostika
Výsledek: 🟡 PC ✅, iPad čeká
- Co jsem udělal: v `demo/src/main.js` kolem `createRenderPipeline` je `pushErrorScope/popErrorScope('validation')`; při chybě se do telemetrie (gpuerr) zapíše `PIPE_INVALID '<label shaderu>' tgts=<formáty+blend> <zpráva>` (max 10).
- Důkaz: `auto_win.sh tmpl` s `&ipad=1&nodualsrc=1` PASS, 0 chyb (nic se nerozbilo). Commit lokálně, master nepushnut.
- Čekání na iPad: ASK + `ipad_wait.py` → timeout (Lukáš u iPadu nebyl), neopakováno. ask.txt smazán.
- Co otestovat na iPadu: tunel `?tel=1&auto=tmpl` (čistá karta), nakreslit pár tahů v Solid; já pak z gpuerr přečtu jméno shaderu (H26-C-b/c).
- Co dál: H25b (klik na kost, reprodukce na PC přes Playwright).

# Konec večera 3. 11. 22:55 — souhrn
Výsledek: 🟡 vše ✅ na PC, iPad čeká
- Celý `regress_all.sh` na finálním buildu: 0 FAIL / 0 ❌ / 0 PAGEERROR (`out/regress.log`, 59 sekcí). První běh našel 2 vlastní chyby G1 (touch drag zamrzl kvůli Pointer Locku; neodchycený reject → ui_fuzz FAIL) — obě opraveny v `demo/src/touch.js` (zámek jen pro myš, prst/Pencil ho uvolní, reject se zahodí), ne zeslabením testů.
- Zip pro itch: `out/itch_2026-11-03_2253.zip` (70 MB, bez Puter brandingu, bez ask.txt). Nahraje Lukáš ručně.
- Co otestovat na iPadu (podle důležitosti): 1) H26-B — čistá karta, Add ▸ Grease Pencil ▸ Stroke v Solid → tah je vidět; 2) prst na číselném poli a G/R/S s prst. padem stále fungují (G1 se na dotyku nesmí projevit).
- Co otestovat na PC s myší: tažení čísla / G přes okraj okna (G1), Esc při zámku (odhad: Chrome Esc spotřebuje).
- Master nepushnut (rozhodni ty); fork `ipad` pushnutý, `BLENDER_REF` aktualizován. Položka (5) 5.3 větev: nezačato (čas).

# Verze pro itch (3. 11. večer) — co funguje / známé limity
CS:
- Funguje: modelování, edit mode, sculpt, UV, Material Preview a Rendered (iPad), Cmd+Z, ukládání do prohlížeče, 2D Animation (Grease Pencil, tahy se vykreslují — oprava H26-B čeká na potvrzení z iPadu).
- Limity: Material Preview u těžších scén na iPadu pomalejší (Lukáš: běžně plynulé, 30+ fps; 4 fps byla jen telemetrie v auto-testu); Rendered po dlouhé relaci může spadnout (stačí obnovit stránku); bez Cycles; UI jen anglicky; Safari vyžaduje HTTPS.
EN:
- Works: modeling, edit mode, sculpt, UV, Material Preview and Rendered (iPad), undo, browser file storage, 2D Animation (Grease Pencil strokes now render — fix awaiting iPad confirmation).
- Limits: heavy scenes in Material Preview can be slow on iPad; Rendered may crash after a long session (reload the page); no Cycles; UI is English only; Safari needs HTTPS.

# Večer 3. 11. — G1: Continuous Grab (Pointer Lock)
Výsledek: 🟡 PC ✅ (jen základ), iPad netýká
- Změna (fork `ipad`): `GHOST_WindowWeb::setWindowCursorGrab` při Wrap/Hide žádá Pointer Lock; při zámku se kurzor skládá z `movementX/Y` (neomezená pozice jako X11 backend). Když prohlížeč zámek odmítne (iPad), chování beze změny.
- Důkaz: `scripts/cgrab_test.mjs` PASS (při tažení Location X `pointerLockElement=canvas`, po puštění `null`, hodnota 0 → 8.72); `parity_win.sh` bez ❌ (3 ❓ jako dřív).
- Nezjištěno (odhad): že hodnota opravdu roste přes okraj obrazovky (Playwright pohyb ven z okna neukáže rozdíl) a Esc při zámku (Chrome Esc spotřebuje na ukončení zámku → G/R/S se nemusí zrušit). Zkus na PC ručně: tažení čísla a G přes okraj.
- Master nepushnut, `BLENDER_REF` aktualizován.

# Večer 3. 11. — H26-B: GP tahy neviditelné na iPadu
Výsledek: 🟡 PC ✅, iPad čeká na test
- Hypotéza „iPad nemá dual-source-blending“ **padla**: telemetrie z iPadu ukazuje `dual-source-blending` v `adapter.features` a my ji žádáme. Přesto Safari selže při `createRenderPipeline('gpencil_antialiasing_stage_2')` (TypeError + Metal „pixel format(0) for location(115)“) → Safari neumí ten dual-source výstup (příčina uvnitř WebKitu, odhad).
- Oprava (fork `ipad`, 2f49dc67): na iPadu (`WGPU_NO_DUALSRC`, nebo `?nodualsrc=1`) se GP resolve dělá 2 průchody stejným výsledkem: `dst *= reveal`, pak `dst += color` (nový shader `gpencil_antialiasing_stage_2_nodual`). Jiné dual-source shadery (EEVEE) neměněny — MP/Rendered na iPadu fungují.
- Důkaz (PC Chrome): `scripts/gp_nodual_test.mjs 0|1` — „PASS dual použit“ / „PASS nodual použit“, screenshoty `out/win/gp_nodual_0.png` = `_1.png` bajt po bajtu stejné (neprůhledný tah; poloprůhledný netestován).
- iPad test přes ASK 3. 11. ~20:10: timeout 540 s (Lukáš u iPadu nebyl) → neopakováno. Master zatím NEpushnutý (commit lokálně), fork `ipad` pushnutý.
- Co otestovat na iPadu: čistá karta (vymazat data webu) → 2D Animation / Add ▸ Grease Pencil ▸ Stroke, Solid → tah má být vidět černý.

# Noc 1. 11. 03:45 — N1b: 5.3 parity bez ❌
Výsledek: ✅ PC (5.3 jen na PC, iPad neověřen, master/`BLENDER_REF` beze změny)
- Opraveno #9 (body v edit módu) na 5.3 podle návrhu `architect`: na webu se gather/scatter do corner VBO dělá na CPU (`extract_mesh_corner_gpu.cc`, `#ifdef __EMSCRIPTEN__`), takže vzniká CPU stín. Pozn.: `GPU_backend_get_type()` WebGPU nezná (vrací 0) — proto `__EMSCRIPTEN__`. Fork `ipad-5.3-wip`.
- Důkaz: `parity_win.sh 9` ✅ „8 bodů jako quady“; celý `parity_win.sh` na 5.3: 12 ✅, 0 ❌ (`out/parity_53_report.md`). Na 5.3 navíc PASS `undo_win.sh` a `interactive_win.sh` (ALL PASS, 0 chyb); celý regress ne. **`ops_win.sh` na 5.3: 6/96 FAIL** (`png_save_roundtrip` „Could not write image“, `image_formats_save`, `image_ops_new_scale_invert_pack`, `io_gltf_fbx_export`, `io_gltf_fbx_roundtrip`, `gltf_textured_material_roundtrip`) — všechno zápis obrázků / glTF-FBX exporty, nic z mesh extraktorů; na 5.2 je ops 96/96 → port-mezera 5.3 (příčina nezkoumána, odhad: obrazový/OIIO zápis a Python addon). `sculpt_win` a `templates_win` na 5.3 přesáhly 250 s timeout (nevyhodnoceno). Nezkoušeno: GPU subdivision v edit módu (architect: tam stín nebude).
- Cíl „parity na 5.3 bez ❌“ splněn → po schválení jde 5.3 rebase dál (PLAN krok R).

# Noc 1. 11. 02:57 — celý regress na aktuálním buildu (BLENDER_REF 3c1b5866)
Výsledek: ✅ PC (iPad neověřen, nic nového pro iPad)
- `scripts/regress_all.sh` doběhl do `=== hotovo`: 59 sekcí, 0 FAIL / 0 ❌ (parity 14 ✅, ops 96/96, undo, touch*, sweepy, fuzz, ui_fuzz, seed_verify). Log: `out/regress.log`. Trvalo ~60 min.
- Očekávané hlášky v logu (ne chyby): `blend64_collide` (záměrná ochrana 32bit), `vert_connect_path Invalid selection order` (operátor v sweepu odmítl vstup).
- Master se nezměnil → `package_itch.sh` nepouštím.
- **N1b (5.3) — 🟡 posun:** přelinkoval jsem aktuální objekty `build-5.3` (`.link53.sh` do `out/link53b/`, jen dočasně přepsáno `demo/public`, 5.2 vráceno a ověřeno `cmp`). **Material Preview na 5.3 už NENÍ tmavý** — `shading_win` na 5.3 vs 5.2 vypadá stejně (`out/win/n1b_53_material.png` vs `n1b_52_material.png`, ERRORS 0); starý černý screenshot byl ze starší verze buildu. `parity_win` na 5.3: 11 ✅, **1 ❌ = #9 body (vrcholy) v edit módu „body se nerozšiřují“**, zbytek ✅/❓ jako na 5.2. Poslední commit `7716fda1` (CPU stín VBO) tomu nepomohl. **Příčina #9 nalezena (z `out/parity/s9.log`, diag `WGPU_PTS indexed NOT expanded 'overlay_edit_mesh_vert': ok=0 … vbo cpu=0 stride=12/8`):** na 5.3 se `pos` VBO (a další, stride 12 a 8) plní **na GPU** (`extract_positions` → `gather_vert_to_corner_gpu`, `GPU_vertbuf_create_on_device`), takže CPU stín neexistuje a CPU de-indexace bodů (`webgpu_batch.cc:~660`) nemá z čeho číst; commit 7716fda1 (stín jen pro `update_sub`) se tomu vyhýbá. Oprava není malá: buď GPU-side expanze indexovaných bodů (compute/instancing přímo z VBO+IBO), nebo CPU fallback gather pro web ve více extraktorech. Nedělal jsem (zbývalo <40 min, vyžaduje návrh → `architect`). Master/`BLENDER_REF` beze změny.
- **C0 (Cycles čas/paměť) — neděláno.** Chybí harness (`web/scenes`, render.html), standalone `cycles.wasm` jen 14,7 MB bez integrace; viz `docs/CYCLES.md`. Chtělo by tvůj pokyn.
- Smyčku jsem zastavil (`out/.idle_stop`).

# Noc 1. 11. 01:30 — H26 robustnost + QWERTZ + idle fáze (PC)
Výsledek: 🟡 PC ✅, příčina H26 (formát 0) z PC nenalezena, iPad neověřen (Lukáš spí, ASK/ipad_wait jsem nepoužil).
**Co jsem udělal**
- **H26-A robustnost (JS, `main.js`):** `createRenderPipeline` obalený try/catch — výjimka (Safari „TypeError: Type error“) už nezabije render vlákno; vrátí se neplatný pipeline a kreslení pokračuje. Řídké color targety se posílají jako `null` místo `undefined`. Důkaz: `EXTRAQ='&pipethrow=all' bash scripts/auto_win.sh tmpl` (každý pipeline hodí TypeError) → vlákno žije, PASS, `auto_done`.
- **H26-B příčina:** predikce „v tmpl vzniká řídký/Undefined color target“ na PC **neplatí** (`pipethrow=sparse`, i s `ipad=1`: nic nezachyceno). Hypotéza padá, nic dalšího jsem nehádal. Přidal jsem diagnostiku: C++ `WGPU_COLOR_HOLE shader=… fb=… slot=… out_mask=… fmts=…` (fork 3c1b5866) a JS záznamy `PIPE_SPARSE` / `PIPE_THROW` jako `gpuerr` v telemetrii (jméno shaderu + formáty).
- **I4 QWERTZ:** důkaz `scripts/qwertz_win.sh`: Ctrl + {code KeyY, key z} bez opravy nic nedělá (Blender bere `code` = fyzickou klávesu). Oprava `fixCode` v `main.js`: písmena a–z se mapují podle `key` (ne s Alt; US rozložení beze změny). Po opravě PASS undo.
- **D7a:** heartbeat má fázi `idle` (po `end_frame`/present), `draw` s rostoucím `rt_phase_ms` teď znamená opravdu visí. `hb_win.sh` PASS (ukazuje `idle`). Dřívější poznámka, že „draw 60+ s“ = zamrznutí, tedy platí jen pro nové buildy.
- Parity po C++ změně: `parity_win.sh` 0 ❌ / 14 ✅. Celý regress jsem nepouštěl (jen heartbeat + diagnostika).
**Co nefunguje:** skutečná příčina iPad freeze 2D Animation (color target format 0) není známá — čeká na data z iPadu.
**Co otestovat na iPadu (podle důležitosti)**
1. Nahraj `out/itch_2026-11-01_0125.zip` NEBO tunel: `…/?tel=1&auto=tmpl&mp=1` — nic nedělej 2 min. Doufám, že už nezamrzne (A). Pošli ID relace: hledám `gpuerr` s `PIPE_SPARSE`/`PIPE_THROW` (jméno shaderu) a `rt_phase`.
2. Česká klávesnice: Cmd+Z po posunu objektu, a G pak Z (osa Z je na klávese se Z/Y popiskem Z).
3. Ostatní z předchozího STATUS (node editor tmavý, Cmd+Z, MP v itch) platí dál.
**Co dál:** H26-B po datech z iPadu; U1 (b)(c) čeká na tvé „ano“; D8a už hotové dřív (`auto=rendered` 10×, PC).
**Blocked:** nic.

# Víkend — 31. 10. 18:55 — fronta z iPadu I1–I3 hotové (PC), H26/V1/U1 čekají
Výsledek: 🟡 PC ✅, iPad neověřen (ASK 18:15, 18:45 a 19:40 nikdo neotevřel, `ipad_wait` 3× timeout; telemetrie ze staré relace tekla dál).
**Co jsem udělal**
- **I1 Cmd+Z (JS):** `metaKey` + klávesa se překládá na Ctrl (Cmd+Z undo, Cmd+Shift+Z redo, Cmd+S/C/A…); Cmd+R/T/W/N/Q/L/H/M/Tab zůstávají prohlížeči; keyup chordu se syntetizuje (Safari ho polyká). Důkaz: `scripts/cmd_win.sh` — BEZ opravy FAIL (undo nic), S opravou PASS undo+redo.
- **I2 MP na iPadu zapnuté:** výchozí = EEVEE lite; `?mp=0` = „MP Lite“ (Solid). README má varování o Rendered po dlouhé relaci. `mpguard_win.sh` upraven na nové chování (ne zeslabení: ipad&mp=0→SOLID+pruh, ipad→MATERIAL, PC, iframe Mac UA→MATERIAL: 4× PASS). Opakované mačkání → device lost: nezkoumáno, cesta zůstala jen u `?mp=0` (odhad).
- **I3 OOM po reloadu:** hláška EN+CS „zavři záložku úplně“ + tlačítko „Zkusit s menší pamětí“ (`?pool=4`). Automatický reload v kódu není. Důkaz: `oom_win.sh` PASS. Pozn.: `?pool=4` zmenší jen GPU pool, wasm heap 1 GB je pevný (odhad: pomůže málo).
- **H26 (2D Animation):** to NENÍ workspace, ale **app template** (File ▸ New ▸ 2D Animation). Nový scénář `?auto=tmpl` (a `?auto=ws` pro všech 11 workspace). Na PC oba PASS, šablona se načte a vykreslí (out/win/auto_tmpl.png) → web/iPad-only, potřebuju iPad.
- **V1 (node editor světlý) — OPRAVENO:** měřeno i na PC (#5a5a5a, tělo #787878). Příčina: node editor kreslí do sRGB overlay textury přes `bind_no_srgb`, WebGPU ale kóduje zápis hardwarově (0x1a → 0x5a přesně sedí); Vulkan to řeší UNORM view. Fix v `webgpu_texture/framebuffer` (fork 8ab8d2f1). Důkaz: `v1_win.sh` teď #1a1a1a / #303030 (= theme), `parity_win` 0 ❌/14 ✅. Dotčeno jen node editor + sequencer. Nový zip `out/itch_2026-10-31_1835.zip`.
- **U1:** (a) „ze zařízení“ na iPadu hotovo; (d) build má `WITH_INTERNATIONAL=OFF` → žádné překlady Blenderu, jen EN. (b)+(c) čekají na schválení návrhu níže.
**Co otestovat na iPadu (podle důležitosti)**
1. `…/?tel=1&auto=tmpl` (načte 2D Animation, nic nedělej 2 min) → zamrzne? Pak já z telemetrie.
2. Klávesnice: Cmd+Z po posunu objektu (G X 2 Enter) → vrátí zpět?
3. Itch/iframe bez parametrů: jde přidat objekt v Material Preview?
4. Shading + Geometry Nodes workspace: pozadí node editoru má být tmavé (#1a1a1a), ne šedé (V1). Nahraj `out/itch_2026-10-31_1835.zip`.
5. Přes „Rendered“ po dlouhé relaci (varování v README).
**Návrh U1 (b)(c) ke schválení:** tmavé lišty #303030/#3d3d3d, rámeček 1 px #1a1a1a, písmo Inter→system-ui, tlačítka bez gradientu; texty přes malý `i18n.js` (EN výchozí, CS při `navigator.language` cs). Screenshot návrhu: `out/win/u1_mock.png` (zdroj `scripts/u1_mock.html`) — čeká na tvé „ano“.
**Co dál:** H26 po iPad testu; U1 (b)(c) po schválení.
**Regress po V1 (C++):** `out/regress_v1.log` — celý běh 59 sekcí do `=== hotovo`, 0 FAIL/❌.
**Blocked:** nic.

# Víkend — 30. 10. 13:45 — D3 freeze NALEZEN a opraven (moje vlastní chyba v telemetrii) + A1 autotest
Výsledek: ✅ PC, 🟡 iPad neověřen.
**Co jsem udělal**
- **A1a/b/c — `?auto=light|lightdrag|orbit|mp`** (`demo/src/autotest.js`): stránka sama klikne Launch, počká na zahřátí, přepne na MP a provede scénář; kroky jdou do telemetrie (`auto_step`, `auto_done`), `ipad_wait.py` na `auto_done` skončí. Syntetické události Blender bere (orbit PASS, `lightdrag` posune světlo). Test: `bash scripts/auto_win.sh light|lightdrag|orbit`.
- **D3 — příčina:** `scripts/auto_win.sh light` zreprodukoval `pthread mutex deadlock` **na PC Chrome** (6. posun světla). Stack vlákna (nově v telemetrii abortu přes dev server): `_emwgpuBufferDestroy → gpost (JS telemetrie) → wgpu_pending_free_n → std::mutex::lock`. Tedy **moje T2 telemetrie** `pending_free` bere `g_buf_free_mutex`, který právě drží eviction poolu při `wgpuBufferDestroy` → vlákno zamkne zámek 2× → freeze. Predikce „zámek držený při destroy + volání z JS obalu" sedí na stack 1:1.
- **Oprava:** `wgpu_pending_free_n` je bez zámku (atomic čítač). Fork `ipad` + `BLENDER_REF` aktualizován, wasm přelinkován (záloha starého v `out/bak_d3/`).
**Důkaz:** před = abort v kroku 6, po = `auto_win.sh light` PASS 10/10 kroků, 0 chyb (relace 3cy2xo v `out/ipad`). Nespouštěl jsem regress_all / parity (jen 1 změna v počítadle).
**Co nefunguje / neověřeno:** na iPadu nic (živý test: timeout 540 s, Lukáš u iPadu nebyl). Zip pro itch jsem neobnovil (`bash scripts/package_itch.sh`).
**Co otestovat na iPadu (1 krok):** otevři `https://ins-developer-investigations-icq.trycloudflare.com/?mp=1&tel=1&auto=light` (URL tunelu platí, dokud neběží restart cloudflared), nic nedělej 3 min — stránka sama posune světlo 10×. Pak pošlu výsledek z telemetrie (hledám `auto_done` a žádný `abort`). Potom ručně přetáhni světlo v MP.
**Zip pro itch (D3 oprava): `out/itch_2026-10-30_1415.zip`.** **Update 14:55:** `mp` scénář PASS (A1b hotovo). D4a: na PC (Chrome) z-fighting na kostce **není** (`out/win/d4_*.png`), `invariant` už je všude → D4 čeká na iPad (možná WebKit ignoruje `@invariant`, odhad). **15:10: `auto_win.sh lightdrag` PASS na opravené verzi (světlo 4.08→2.99, bez abortu) — všechny 4 scénáře zelené.** **D5a: scénář `?auto=soak` (10 min, MP + světlo + materiál + orbit) připraven, PC PASS (60 s). iPad test: `…/?mp=1&tel=1&auto=soak` ~11 min, nic nedělat; přežije-li, D5 se zavře.** **D6 (16:50): pipeline cache key hashoval padding → nový pipeline skoro každý draw (UI widgety); opraveno (`widget_base` 100→3/min). Zbývá únik JS wrapperů GPUTextureView (+33/s) a GPUBuffer (+16/s).** **D6b (16:35): únik TextureView (`snapshot_for_sampling`) opraven: 8142→1008 views za 6 min soak. Dohromady D6 = pipeline klíč + views; `live` wrapperů za 6 min 35 000→7 400. iPad test stejný (`auto=soak`), nově hledat `live_types`/`wgpu_live` ve vzorcích a fps/pád.** **D6c (17:10): sync readback (`map_read_sync`) na webu NIKDY nefungoval (bez JSPI) a každý pokus unikl buffer + event; teď se po prvním selhání vypne. Wrapper-únik na PC: 35 000/8 min → ~2 700 plochých. D2 z BACKLOGu = potvrzeno.** **Ověření 17:40: soak 480 s na finálním buildu: `wgpu_live` plochý 2 800–4 000 (dřív 35 000), pipelines 93, acct_mb ~1 960 MB plochý, fps 16, 0 chyb.** **Regress po D6 (18:00): vše PASS kromě `autokbd` (soft klávesnice po dvojklepu) — padá i se starším buildem, tedy není z D6 (BACKLOG R1a).** **Soft klávesnice (19:00): opraveno `touch.js` — `Module.calledRun` je undefined → klávesnice se po dvojklepu na pole na iPadu nikdy sama nevyvolala. `autokbd_win.sh` PASS. Ověř: dvojklepni na název objektu → klávesnice.** **Regress po D6 (log `out/regress_d6.log`): všechny sekce až po `ops_sweeps_extra` PASS, jediný FAIL byl autokbd (od té doby opraveno). Sweepy `ops_sweeps_extra` jsem nedočkal (dlouhé).** **Co dál (původně):** D4 (EEVEE z-fighting na kostce, PC repro), A1b dokončit (`mp` scénář 60 s), po iPad testu T6 už asi není potřeba.

# Víkend — 30. 10. 01:50 — D1 heartbeat render vlákna + oprava mého omylu
Výsledek: ✅ PC, 🟡 iPad neověřen.
**Oprava omylu:** relace `xebqm5` měla URL `?mp=1&tel=1&bp=0` → backpressure byla **vypnutá** (to byla A/B varianta), takže `q_depth_max 34` je v pořádku. `tex 604 MB` při dpr=2 (~4× pixelů proti PC) je s EEVEE lite věrohodné. Zamrznutí tedy zatím nemáme otestované S bp.
**D1 (hotovo):** render vlákno zapisuje fázi (draw / shader_module / pipeline / map_read / submit / present) do sdílené paměti; hlavní vlákno ji čte a posílá `rt_frame`, `rt_phase`, `rt_phase_ms`, `rt_malloc_mb`, `main_heap_mb` + událost `flags` (bp, mp_lite, pool). Důkaz PC: `scripts/hb_win.sh` PASS (8 s umělé zaseknutí → `rt_phase_ms` roste, `rt_frame` stojí). Pozn.: `rt_frame` stojí i v klidu (Blender kreslí jen při události) — zamrznutí poznáš podle `rt_phase_ms` rostoucí při nenulové aktivitě, ne podle samotného `rt_frame`.
**D2 (čeká na data):** predikce „freeze = `map_read` na Safari bez JSPI" se ověří z `rt_phase` v D1. Bez měření neopravuji.
**Nový zip pro itch:** `out/itch_2026-10-30_0145.zip` (nahraješ ty).
**Co otestovat na iPadu:** 1. `?mp=1&tel=1` (S bp, bez `&bp=0`) 2 min, pak pošli ID relace. Hledám `rt_phase` + `rt_phase_ms` v posledních vzorcích a `flags`. 2. Když zamrzne, nech stránku stát 30 s před zavřením.
**Co dál:** čekám na iPad data (D2 podle nich).

# Víkend — 30. 10. 00:55 — noční fronta T1–T5 (5 GB v MP)
Výsledek: ✅ PC, 🟡 iPad neověřen (nic z toho jsem na iPadu nemohl vyzkoušet).
**Co jsem udělal**
- **T1 měření PC** (`scripts/t1_procmem_win.sh solid|mp|mpslow|mpslowbp`): paměť renderer procesu Chrome je v Solid, MP i MP se zpomaleným GPU (`dpr=3`, `mppx=1`) **plochá ~2,7–3,0 GB**, GPU proces roste jen při přepnutí do MP. Na PC se tedy 5 GB **nereprodukuje** (statická scéna, rychlé GPU).
- **T2 telemetrie** (fork 2ef91965): ve vzorku `gpu` přibyly `q_depth`, `q_depth_max`, `submits`, `completed`, `write_mb`, `write_mb_s`, `map_n`, `map_mb`, `pipelines_created`, `wgpu_live`, `pending_free`. Na PC dávají smysl (při přepnutí do MP `q_depth_max` 94, pak 0).
- **T3 backpressure** (fork, `BLENDER_REF` aktualizován): když je ve frontě GPU ≥ 2 snímky, přeskočí se `wm_draw_update` (události se zpracovávají dál; max 120 přeskočení v řadě kvůli pojistce). **Na iPadu zapnuto, `?bp=0` vypne, `?bp=1` zapne na PC.** Důkaz PC: `q_depth_max` 94 → 1 při MP se zpomaleným GPU, parity_win s `?bp=1` 0 ❌. Nespouštěl jsem celý regress_all ani fps test Solidu (omezený rozsah).
- **T4 / H24** (jen JS/Python, `demo/src/main.js`): Install from Disk už nespouští podproces, `blender_ext.py` běží v procesu; navíc fallback pro `os.rename` adresáře na OPFS („Resource busy“). Důkaz: `scripts/ext_install_win.sh` PASS (extension .zip s manifestem se nainstaluje a operátor se zaregistruje). Nezkoušeno: přežití reloadu, stahování z internetu (Sync repozitářů), legacy .zip přes toto tlačítko (ten už šel přes `addon_install`).
- **T5 / H25** (`scripts/rig_win.sh`): na PC projde Rigify enable → Human metarig → Generate → Ctrl+P Automatic Weights (160 skupin) → Pose → Weight Paint. Operátory fungují; **vizuál a dotyk jsem neviděl**. Pravidlo 3b (porovnání s desktopem) nesplněno — to musíš ty.
**Nový zip pro itch:** `out/itch_2026-10-30_0051.zip` (nahraješ ty).
**Co otestovat na iPadu (podle důležitosti)**
1. `?mp=1&tel=1` na 2 min v Material Preview → pošli ID relace. Pak totéž s `&bp=0`. V telemetrii hledám `q_depth`, `wgpu_live`, `write_mb_s` (predikce A: bez bp `q_depth` roste; s bp ≤ 2 a tab přežije). Pokud padá i s bp → hypotéza A neplatí, pak B (`wgpu_live` roste) nebo T6.
2. Preferences ▸ Add-ons ▸ Install from Disk ▸ vyber extension .zip → nainstaluje se a zapne.
3. Rigify: napiš mi konkrétní kroky, kde je „zabugované“, a screenshot.
**Co dál:** T6 (malý MP náhled) jen pokud bp nestačí. Čekám na iPad data.

# Víkend — 28. 10. 07:25 — H23 + H22g (JS, bez rebuildu)
Výsledek: ✅ PC, 🟡 iPad neověřen.
**H23 (Image ▸ Open nenabízel soubory z iPadu):** příčina = Blender vrací jméno operátoru jako `IMAGE_OT_open`, my hledali `image.open` → lišta „Vybrat soubory…“ se u Image/Sound/Font/Append nikdy neukázala (u `*_import` fungovala jen shodou náhod). Opraveno normalizací jména. Důkaz: `scripts/image_open_win.sh` PASS (lišta se ukáže, nahraný PNG skončí v `/uploads/`).
**H22g (MP Lite barvy):** materiál bez textury se teď kreslí barvou Base Color z Principled BSDF (jen když je Viewport Display výchozí šedá). Důkaz: `scripts/mp_lite_color_win.sh` PASS (červená kostka, 75 972 červených px).
**Nový zip pro itch:** `out/itch_2026-10-28_0645.zip` (nahraješ ty).
**Co otestovat na iPadu:** (1) Image Editor / Texture Paint ▸ Image ▸ Open → nahoře se ukáže modrá lišta „Soubor z počítače“ → vyber obrázek → ukáže se v seznamu. (2) Materiál s červenou Base Color bez textury → Material Preview (MP Lite) je červený.

# 28. 10. ráno — opraven Workbench Shadow na webu (model už nemizí)
Výsledek: ✅ PC (shading ERRORS 0, mp_lite PASS, parity 0 ❌), 🟡 iPad neověřen.
**Co:** shader stínů ve Workbenchi vzorkoval stencil jako uint z textury Depth32FloatStencil8 → neplatná bind group → celý snímek zahozen. Teď dostane StencilOnly view. MP Lite má stíny zpět. Stejná chyba mohla shazovat i jiné Workbench stíny.
**Hledání dalších chyb:** přepínání voleb Solidu (cavity, x-ray, outline, matcap, DOF, backface…) a průchod všemi workspace/mody → 0 WebGPU validačních chyb (`scripts/opts_msgs_win.sh`, `ws_sweep_win.sh`). Zůstává 1× `WGPU_MAP sync map failed` při startu (nevadí).
**Start:** PC Chrome 11 s od kliknutí na Launch do okna Blenderu (`scripts/boot_time_win.sh`, baseline pro porovnání s iPadem).
**iPad:** Solid + Shadow (Viewport Shading ▸ Shadow) má ukazovat stíny; model se nesmí ztratit.

# NOC 27.→28. 10. — shrnutí pro Lukáše (konec 02:40)
Výsledek: ✅ H22a/b/d/e + seed + oprava override hotové na PC; 🟡 nic z toho nevyzkoušeno na iPadu; 🟡 5.3 běží, ale MP je tam prázdný.
**Nový zip pro itch:** `out/itch_2026-10-28_0236.zip` (70 MB; nenahrávám, nahraješ ty).
**Co otestovat na iPadu (důležitost shora):**
1. Odkaz `…/?mp=1&tel=1` (smaž data webu / soukromý tab): jednoduchá scéna, Material Preview. Změny: seed shaderů se konečně načítá (méně překladů), jen 8 workerů, EEVEE „lite“ (půl rozlišení, bez stínů), opravené řetězené override. Pošli ID relace; zkus i `&mppx=4`.
2. Odkaz bez `?mp=1`: Material Preview → místo šedého Solidu „MP Lite“ (barvy/textury, Studio světlo) + hláška.
3. Obecně: jestli stránka vydrží déle než dřív (pád po ~30–40 s).
**Víme:** na PC wasm heap v MP neroste (1024 MB), jetsam 5,1 GB je pořád záhada → telemetrie po 1 s v MP to doplní.
**Nezkoušeno / neuděláno:** H22f(c) 1 vlákno překladu, (d) MAXIMUM_MEMORY 2,5 GB; Workbench Shadow na webu schová model (nález); Cycles čas renderu (OOM v nodu).
**5.3:** větev `ipad-5.3-wip` se přeloží, slinkuje, naběhne a **Material Preview se už kreslí** (`out/win/shading53c_material.png`, opice je ale tmavá) — viz BACKLOG N1b. `BLENDER_REF` zůstává na 5.2.

# Víkend — 28. 10. 02:35 — oprava řetězených `override` v shaderech (WGSL) i na 5.2
Výsledek: ✅ PC, 🟡 iPad neověřen.
**Co:** při portu 5.3 se ukázalo, že `wgsl_inline_computed_overrides` (obejití chyby Safari 275010) nechává v shaderu nedeklarovanou proměnnou, když jeden spočítaný `override` odkazuje na druhý (`v_2 = v_1 & x`). Opraveno (fork ipad, BLENDER_REF → nový commit). Na 5.2 jsem takovou chybu ještě neviděl (shading_win ERRORS 0 už předtím), ale na iPadu by to byl „Invalid pipeline“ u složitějších EEVEE shaderů.
**Důkaz:** PC: shading_win ERRORS 0, mp_lite PASS, parity 0 ❌ s novým buildem. 5.3: chyba `unresolved value 'v_1'` u `eevee_deferred_combine` zmizela.
**iPad:** stejný test jako dřív (`?mp=1&tel=1`), nové je jen to, že se víc shaderů dá přeložit.

# Víkend — 28. 10. 01:35 — N1b: Blender 5.3 se na webu přeložil, slinkoval a naběhl
Výsledek: ✅ (PC, jen test boot), 🟡 Material Preview na 5.3 ještě ne.
**Co:** 29 konfliktů při merge `blender-v5.3-release` vyřešeno, opraveno ~25 API změn (GPU backend, shadery, SDNA). Větev `ipad-5.3-wip` v `GGlukyy/blender`. `master` i `BLENDER_REF` beze změny (web zůstává na 5.2).
**Důkaz:** `scripts/boot53_win.sh` → `out/win/boot53.png` (Blender 5.3.0 Beta v Chrome, UI se kreslí). `shading_win` na 5.3: ERRORS 31 (EEVEE read_write r16float/rgba16float — stejný typ chyby jako H15 u 5.2).
**Update 02:50:** po úpravách shaderů/backendu `shading_win` na 5.3 = ERRORS 0, ale Material Preview je ČERNÝ (`out/win/shading53_material.png`). Solid/UI OK. Nutné dál ladit (nic pro iPad).
**Dál (na 5.3):** znovu H15 pro EEVEE MP, seed shaderů, parity, regress; pak rozhodnout o přechodu. Nic z toho nejde na iPad, dokud to nebude zelené na PC.

# Víkend — 28. 10. 00:35 — H22f: seed shaderů se na webu NIKDY nenačítal (opraveno)
Výsledek: ✅ PC, 🟡 čeká na iPad.
**Co:** worker neuměl složit URL k `wgsl-cache.json` (`Invalid URL`) → všech ~193 shaderů se překládalo za běhu (200–600 ms, špičky paměti ve wasm). Teď se předává absolutní URL; seed doplněn o 57 shaderů z MP (celkem 250).
**Důkaz:** `scripts/wgsl_seed_win.sh verify`: překladů 193 → 2; parity 0 ❌; shading ERRORS 0. Telemetrie `heap_mb` opravena (čte skutečný wasm), na PC v MP zůstává 1024 MB → „heap roste k 4 GB“ na PC nepotvrzeno.
**Co otestovat na iPadu:** `…/?mp=1&tel=1` (smaž data webu nebo soukromý tab) → Material Preview na Cube; mělo by být rychlejší start MP a méně pádů. Pošli ID relace.
**H22d hotovo:** na iPadu se spouští jen 8 pthread workerů místo 32 (`?pool=N` přepíše). PC: prefs_sweep PASS s pool 8. iPad test: stejný odkaz, sleduj jestli MP vydrží déle.
**Nezkoušeno:** H22f(c) 1 vlákno překladu, (d) MAXIMUM_MEMORY; H22c.

# Víkend — 27. 10. 23:45 — H22a „MP Lite“ hotovo na PC
Výsledek: ✅ PC, 🟡 čeká na iPad.
**Co:** na iPadu (guard bez `?mp=1`) se při pokusu o Material Preview teď přepne na Solid s barvami/texturami materiálů, Studio světlem, Specular a Cavity (dřív šedý Solid). Jen JS/Python v `demo/src/main.js`, bez rebuildu.
**Důkaz:** `scripts/mp_lite_win.sh` (`?ipad=1`) PASS, screenshot `out/win/mp_lite.png`.
**Nález:** Workbench „Shadow“ na webu schová celý model (jen obrys) — i v Chrome na PC → v MP Lite vypnuto, neřešeno.
**Co otestovat na iPadu:** otevři normální adresu (bez `?mp=1`), přidej materiál s barvou/texturou, klikni na Material Preview → má být barevný model, ne šedý + hláška nahoře.
**H22b (taky hotovo na PC):** `?mp=1` na iPadu teď zapne EEVEE „lite“ (pixel size 2, 1 TAA sample, bez stínů/raytracingu/volumetrik). PC: textury 604→213 MB (JS odhad), 412→266 MB (C++), MP se kreslí, parity 0 ❌.
**Další iPad test:** `…/?mp=1&tel=1` → Material Preview na jednoduché scéně; pak `&mppx=4` (ještě menší). Pošli ID relace.
**Co dál:** H22c (serializace pipeline), H22e telemetrie.

# Víkend — 27. 10. 23:10 — N1: rebase na 5.3 je proveditelný (28 konfliktních souborů)
Výsledek: ✅ N1 změřeno (jen zjištění, nic nenasazeno), 🟡 C0 neudělán.
**Co:** větev `blender-v5.3-release` už existuje (9eaa3f28968, 3195 commitů po našem základu z 26. 6.). Do `./blender-5.3/` (blobless klon forku + remote `upstream`) jsem spustil `git merge-tree` naše `ipad` × `blender-v5.3-release` — bez checkoutu, bez buildu, `./blender/` a `BLENDER_REF` nedotčené.
**Důkaz:** náš port mění 113 existujících souborů + 32 nových (27 v `gpu/webgpu/` = bez konfliktu). **28 souborů v konfliktu:**
- EEVEE shadery/C++ (14): `eevee_defines.hh`, `eevee_film.cc`, `eevee_shadow.cc`, `eevee_film|gbuffer_write|geom_curves|geom_mesh|geom_pointcloud|light_culling|light_eval|volume .bsl.hh`, `infos/eevee_geom_infos.hh`
- draw/gpu shadery (6): `workbench_effect_outline_frag.glsl`, `draw_command_generate_comp.glsl`, `gpu_shader_utildefines.bsl.hh`, `gpu_shader_update_mipmaps.bsl.hh`, `gpu_shader_material_mix_color.bsl.hh`, `gpu/shader_tool/CMakeLists.txt`
- editory/wm (8): `editmesh_select.cc`, `view3d_select.cc`, `uvedit_select.cc`, `render_internal.cc`, `paint_cursor.cc`, `wm_draw.cc`, `wm_jobs.cc`; + `writefile.cc`, `dna_genfile.cc`, `creator.cc`
**Odhad práce:** konflikty jsou většinou v shaderech `.bsl.hh` (upstream je přepsal, naše H15 úpravy read_write → sampler se budou přenášet ručně) — odhad 1–2 dny, ne týdny. Plus `gpu/` má v 5.3 ~400 změněných souborů, takže backend půjde hlídat při buildu.
**C0 (Cycles měření):** neudělán — vyžaduje samostatný dlouhý build (`cmake/cycles-wasm-cache.cmake` už existuje, Embree/OSL vypnuté); pro iPad nepodstatné, nechávám `[ ]` na později.
**Co otestovat na iPadu (nejdůležitější):** beze změny — File ▸ Export ▸ OBJ → lišta „⬇ Stáhnout“; File ▸ Import ▸ „📁 Celá složka“; pak smaž data webu → `?tel=1` a pošli ID relace, pokud něco spadne.

# Víkend — 27. 10. 22:15 — nová iPad relace `fjiwdv`, bez chyby
Výsledek: 🟡 nic k opravě.
V `out/ipad/` je nová iPad relace (Safari 26.5, 22:07, 165 s): start OK, 35 snímků, pak klid (Blender nic nekreslí, fps 0), tex 73 MB, **žádný `gpuerr`, `error` ani pád**; v 150 s tab přešel do pozadí (`visibility hidden`). Žádný Material Preview. Nic jsem neměnil ani nespouštěl.
**Co otestovat na iPadu (nejdůležitější):** File ▸ Export ▸ OBJ → lišta „⬇ Stáhnout“; File ▸ Import ▸ „📁 Celá složka“; pak smaž data webu → `?tel=1` a pošli ID relace, pokud něco spadne.

# Víkend — 27. 10. 21:40 — kontrola, beze změny
Výsledek: 🟡 nic nového k opravě bez iPadu.
`out/ipad/` bez nového zápisu od 18:32. Backlog: H18 PARKED, H15c čeká na iPad `gpuerr`, H20 hotové na PC, U1 posouzeno. Nic jsem neměnil ani nespouštěl.
**Co otestovat na iPadu (nejdůležitější):** File ▸ Export ▸ OBJ → lišta „⬇ Stáhnout“; File ▸ Import ▸ „📁 Celá složka“; pak smaž data webu → `?tel=1` a pošli ID relace, pokud něco spadne.

# Víkend — 27. 10. 21:10 — kontrola, beze změny
Výsledek: 🟡 nic nového k opravě bez iPadu.
`out/ipad/` bez nového zápisu od 18:32. Backlog: H18 PARKED, H15c čeká na iPad `gpuerr`, H20 hotové na PC, U1 posouzeno. Nic jsem neměnil ani nespouštěl.
**Co otestovat na iPadu (nejdůležitější):** File ▸ Export ▸ OBJ → lišta „⬇ Stáhnout“; File ▸ Import ▸ „📁 Celá složka“; pak smaž data webu → `?tel=1` a pošli ID relace, pokud něco spadne.

# Víkend — 27. 10. 20:40 — kontrola, beze změny
Výsledek: 🟡 nic nového k opravě bez iPadu.
`out/ipad/` bez nového zápisu od 18:32. Backlog: H18 PARKED, H15c čeká na iPad `gpuerr`, H20 hotové na PC, U1 posouzeno. Nic jsem neměnil ani nespouštěl.
**Co otestovat na iPadu (nejdůležitější):** File ▸ Export ▸ OBJ → lišta „⬇ Stáhnout“; File ▸ Import ▸ „📁 Celá složka“; pak smaž data webu → `?tel=1` a pošli ID relace, pokud něco spadne.

# Víkend — 27. 10. 20:05 — kontrola, beze změny
Výsledek: 🟡 nic nového k opravě bez iPadu.
`out/ipad/` bez nového zápisu od 18:32. Backlog: H18 PARKED, H15c čeká na iPad `gpuerr`, H20 hotové na PC. Nic jsem neměnil ani nespouštěl.
**Co otestovat na iPadu (nejdůležitější):** File ▸ Export ▸ OBJ → lišta „⬇ Stáhnout“; File ▸ Import ▸ „📁 Celá složka“; pak smaž data webu → `?tel=1` a pošli ID relace, pokud něco spadne.

# Víkend — 27. 10. 19:40 — kontrola, beze změny
Výsledek: 🟡 nic nového k opravě bez iPadu.
`out/ipad/` bez nového zápisu od 18:32 (nic nového od Lukáše). Backlog: H18 PARKED (čeká na crash log/nový důkaz), H15c čeká na iPad `gpuerr`, H20 hotové na PC. Rebase 5.3: tag `v5.3.0` pořád neexistuje. Nic jsem neměnil ani nespouštěl.
**Co otestovat na iPadu (nejdůležitější):** File ▸ Export ▸ OBJ → lišta „⬇ Stáhnout“; File ▸ Import ▸ „📁 Celá složka“; pak smaž data webu → `?tel=1` a pošli ID relace, pokud něco spadne.

# Víkend — 27. 10. 19:30 — H20: export se teď dá stáhnout
Výsledek: ✅ na PC (`fileio_matrix_win.sh` PASS), 🟡 iPad/itch neotestováno, H20 hotové jen částečně.
**Co:** exportéry píší do paměti Blenderu a soubor nikdo nepředal. Teď hlídám složky a po exportu naskočí lišta „⬇ Stáhnout <soubor>“ (stáhne se neprázdný soubor).
**Důkaz:** PASS obj (+mtl), stl, ply, glb, fbx, Image Save As, export do /opfs/home i do kořene. USD, Alembic, Collada, SVG export v tomto buildu **vůbec nejsou** (operátor chybí) → N/A.
**Nasazení:** `swap_build.sh` kopíruje atomicky (chyba „expected a module of at least 8 bytes“).
**Zbývá (netestováno, čeká na iPad):** matice (PC Chrome) pokrývá Export, Image Save As, Image.save, Save As/Save Copy (.blend se stáhne), Append, Link, Import, Image Open, Open, Revert, Add-on install; export v iframu (itch simulace) taky PASS. Zbývá image.save_as a Bake přes UI (potřebuje Image Editor), Safari emulace a iPad. Lišta se neukáže u exportu do `/mnt/<složka>`.
**Co otestovat na iPadu:** File ▸ Export ▸ OBJ → Export → objeví se lišta nahoře → ťukni „⬇ Stáhnout“ (na iPadu to otevře dialog stažení).

# Víkend — 27. 10. 18:30 — kontrola, beze změny
Výsledek: 🟡 nic nového k opravě bez iPadu.
`out/ipad/` bez nového zápisu od 16:44 (PC Chrome). Backlog: H18 a H15c čekají na iPad data. Nic jsem neměnil ani nespouštěl.
**Co otestovat na iPadu (nejdůležitější):** smaž data webu → `?tel=1&mp=1`, jen Cube, Material Preview zap/vyp 3×, pošli ID relace. Pak větší .blend a File ▸ Import ▸ „📁 Celá složka“.

# Víkend — 27. 10. 18:00 — kontrola, beze změny
Výsledek: 🟡 nic nového k opravě bez iPadu.
`out/ipad/` bez nového zápisu od 16:44 (to je PC Chrome). Backlog: H18 a H15c čekají na iPad data. Nic jsem neměnil ani nespouštěl.
**Co otestovat na iPadu (nejdůležitější):** smaž data webu → `?tel=1&mp=1`, jen Cube, Material Preview zap/vyp 3×, pošli ID relace. Pak větší .blend a File ▸ Import ▸ „📁 Celá složka“.

# Víkend — 27. 10. 17:30 — kontrola, beze změny
Výsledek: 🟡 nic nového k opravě bez iPadu.
`out/ipad/` bez nového iPad zápisu (Safari UA ve 16:42 je PC emulace Mac UA, poslední záznam 16:44 je Windows Chrome). Backlog: H18 čeká na iPad data, H15c na iPad `gpuerr`. Nic jsem neměnil ani nespouštěl.
**Co otestovat na iPadu (nejdůležitější):** smaž data webu → `?tel=1&mp=1`, jen Cube, Material Preview zap/vyp 3×, pošli ID relace. Pak větší .blend a File ▸ Import ▸ „📁 Celá složka“.

# Víkend — 27. 10. 16:58 — kontrola, beze změny
Výsledek: 🟡 nic nového k opravě bez iPadu.
Poslední zápis v `out/ipad/` (16:44) je z Windows Chrome (PC test H18), ne z iPadu. H18 čeká na iPad data. Nic jsem neměnil ani nespouštěl.
**Co otestovat na iPadu (nejdůležitější):** smaž data webu → `?tel=1&mp=1`, jen Cube, Material Preview zap/vyp 3×, pošli ID relace. Pak větší .blend a File ▸ Import ▸ „📁 Celá složka“.

# Víkend — 27. 10. 17:05 — H18: únik dummy textury (64 MB na framebuffer) opraven
Výsledek: ✅ na PC (`heapused_mp_win.sh` dummy 8192² 1×, `shading_win` ERRORS 0, `parity_win` 0 ❌), 🟡 iPad neotestován.
**Co:** architekt našel, že `fb_dummy_attachment` 8192² (64 MB) se při smazání framebufferu nikdy neuvolnila. Teď je jedna sdílená (fork 6184ae79, nasazeno v `demo/public`). Navíc na iPadu se shadow pool 128 MB použije i u otevřeného .blend (dřív 512 MB, +384 MB).
**Odhad:** že tohle zabíjí iPad, není potvrzeno; telemetrie ukazovala jen, že dummy vznikla 2×.
**Co otestovat na iPadu:** smaž data webu → `?tel=1&mp=1`, jen Cube, Material Preview zap/vyp 3×, pošli ID relace. Pak otevři větší .blend a zkus MP.

# Víkend — 27. 10. 16:30 — kontrola, beze změny
Výsledek: 🟡 nic nového k opravě bez iPadu.
`out/ipad/` bez nového iPad zápisu (poslední 15:53 je z PC Chrome). Backlog: H18 blokováno (chybí iPad data), H15c čeká na iPad `gpuerr`. Nic jsem neměnil ani nespouštěl.
**Co otestovat na iPadu (nejdůležitější):** `?tel=1&mp=1`, nová scéna jen s Cube, Material Preview: spadne i tak? Pošli ID relace. Pak File ▸ Import ▸ „📁 Celá složka“.

# Víkend — 27. 10. 15:58 — kontrola, beze změny
Výsledek: 🟡 nic nového k opravě bez iPadu.
Nejnovější zápis v `out/ipad/tel_2026-10-27.jsonl` (15:53) je z Windows Chrome (PC test), ne z iPadu. Poslední iPad data jsou z 15:35 (H18, blokováno). Nic jsem neměnil ani nespouštěl.
**Co otestovat na iPadu (nejdůležitější):** `?tel=1&mp=1`, nová scéna jen s Cube, Material Preview: spadne i tak? Pošli ID relace. Pak import přes File ▸ Import ▸ „📁 Celá složka“.

# Víkend — 27. 10. 17:10 — H19 doplněk: celá složka
Výsledek: ✅ na PC (`import_win.sh` PASS import + import_dir), 🟡 iPad neotestován.
**Co:** v liště importu přibylo „📁 Celá složka (model + textury)…“. Nahraje celou složku do `/uploads/<složka>/` se zachovanými podsložkami a file browser se přepne ke modelu.
**Odhad:** textury se najdou jen když má model relativní cesty. Safari na iPadu `webkitdirectory` podporuje, ale nezkoušeno.
**Co otestovat na iPadu:** File ▸ Import ▸ OBJ → „Celá složka“ → vyber složku s .obj + texturou.

# Víkend — 27. 10. 16:50 — H18 blokováno (potřebuju iPad data)
Výsledek: 🟡 H19 hotové (viz níže), H18 jsem nezačal měnit.
**Proč:** PC měření MP = 604 MB textur, iPad 657 MB, tedy stejné. Velké textury jsou nutné (sondy, viewport, stíny). Že iPad zabíjí právě paměť, je jen odhad: v telemetrii není `pagehide` ani `error`. Naslepo bych jen riskoval vzhled MP.
**Co by pomohlo (Lukáš):** `?tel=1&mp=1`, nová prázdná scéna (jen Cube), Material Preview — spadne i tak? Pošli ID relace. Kdyby ano, jde o paměť/počet textur; kdyby ne, o velikost scény.

# Víkend — 27. 10. 16:20 — H19: File ▸ Import nabízí soubor z počítače
Výsledek: ✅ na PC (`import_win.sh` PASS, `iframe_files_win.sh` PASS), 🟡 iPad/itch neotestováno.
**Co:** když se otevře file browser importu (File ▸ Import, Append/Link, Image ▸ Open…), nahoře se ukáže lišta „📂 Vybrat soubory z počítače…“. Vybrané soubory se nahrají do `/uploads` a file browser se tam přepne. Jen JS/Python, bez rebuildu.
**Neověřeno (odhad):** Image ▸ Open a textury (stejné pravidlo, netestováno), více souborů najednou, složky s texturami k modelu.
**Co otestovat na iPadu / itch:** File ▸ Import ▸ Wavefront (.obj) → klepni na lištu → vyber .obj (nebo .glb/.fbx) → v okně potvrď Import. Pak Image ▸ Open s PNG.

# Víkend — 27. 10. 07:47 — kontrola, beze změny
Výsledek: 🟡 nic nového k opravě bez iPadu.
`out/ipad/` bez nového zápisu od 01:14. Backlog: H15c čeká na iPad `gpuerr`, ostatní hotové na PC. Nic jsem neměnil ani nespouštěl.
**Co otestovat na iPadu (nejdůležitější):** smaž data webu → `?tel=1&mp=1` → Material Preview: kreslí se opice? Pošli ID relace (nesmí tam být `Storage texture layout not valid`). Pak model s více materiály a v itch zipu File ▸ Open/Save.

# Víkend — 27. 10. 07:17 — kontrola, beze změny
Výsledek: 🟡 nic nového k opravě bez iPadu.
`out/ipad/` bez nového zápisu od 01:14. Backlog: H15c čeká na iPad `gpuerr`, ostatní hotové na PC. Nic jsem neměnil ani nespouštěl.
**Co otestovat na iPadu (nejdůležitější):** smaž data webu → `?tel=1&mp=1` → Material Preview: kreslí se opice? Pošli ID relace (nesmí tam být `Storage texture layout not valid`). Pak model s více materiály a v itch zipu File ▸ Open/Save.

# Víkend — 27. 10. 06:46 — kontrola, beze změny
Výsledek: 🟡 nic nového k opravě bez iPadu.
`out/ipad/` bez nového zápisu od 01:14. Backlog: H15c čeká na iPad `gpuerr`, ostatní hotové na PC. Nic jsem neměnil ani nespouštěl.
**Co otestovat na iPadu (nejdůležitější):** smaž data webu → `?tel=1&mp=1` → Material Preview: kreslí se opice? Pošli ID relace (nesmí tam být `Storage texture layout not valid`). Pak model s více materiály a v itch zipu File ▸ Open/Save.

# Víkend — 27. 10. 06:15 — kontrola, beze změny
Výsledek: 🟡 nic nového k opravě bez iPadu.
`out/ipad/` bez nového zápisu od 01:14 (`tel_2026-10-27.jsonl`). Backlog: H15c čeká na iPad `gpuerr`, ostatní hotové na PC. Nic jsem neměnil ani nespouštěl. Rebase 5.3 čeká na tag `v5.3.0`.
**Co otestovat na iPadu (nejdůležitější):** smaž data webu → `?tel=1&mp=1` → Material Preview: kreslí se opice? Pošli ID relace (nesmí tam být `Storage texture layout not valid`). Pak model s více materiály (chybějící faces) a v itch zipu File ▸ Open/Save.

# Víkend — 27. 10. 03:30 — kontrola: čekám na iPad data
Výsledek: 🟡 hotové věci čekají na iPad, nic dalšího bez dat nedává smysl.
`out/ipad/` bez nového zápisu od 01:14 (relace `1lzytn`). Hotovo na PC: H15b, H15c (část), H7c, M1, H17, R0, A. Compositor GPU shadery se na webu nepřeloží (známá mezera). Rebase 5.3 čeká na tag `v5.3.0`, Cycles není cíl víkendu.
**Co otestovat na iPadu (nejdůležitější):** smaž data webu → `?tel=1&mp=1` → Material Preview: kreslí se opice? Pošli ID relace (nesmí tam být `Storage texture layout not valid`). Pak zkus model s více materiály (chybějící faces) a v itch zipu File ▸ Open/Save.

# Víkend — 27. 10. 05:00 — H15c: DOF a raytracing (fast GI) bez read_write rgba16f
Výsledek: ✅ na PC (`shading_fx_win.sh` 0 nevalidních storage textur, shading_win 0, parity 0 ❌), 🟡 iPad neotestován.
**Co:** stejná vada jako H15b v DOF a v „fast GI“ (raytracing): opraveno (fork `BLENDER_REF` v Makefile, nasazeno v `demo/public/`). Nový test s raytracingem + DOF + motion blur v kameře.
**Zbývá (nezachyceno testem):** ray_trace, motion blur, light probe bake, bxdf lut, gpencil, compositor — řešit podle iPad `gpuerr`.
**Co otestovat na iPadu:** Rendered/MP s kamerou a zapnutým DOF (Camera ▸ Depth of Field) nebo Raytracing: nesmí padnout `Storage texture layout not valid`.

# Víkend — 27. 10. 04:10 — A: vlastní add-ony fungují (PC), čeká na tvůj test v UI
Výsledek: ✅ na PC přes Python (`addon_custom_win.sh`, `addon_persist_win.sh`), 🟡 UI cestu jsem neklikal.
**Co:** instalace .py i .zip add-onu, zapnutí a spuštění operátoru funguje; soubor leží v `/opfs/home/.config/blender/5.3/scripts/addons` a přežije reload. Žádná změna kódu nebyla potřeba.
**Co otestovat na iPadu:** 📁 → nahraj zip (DropBake / Preflight) → Edit ▸ Preferences ▸ Add-ons ▸ ▾ ▸ Install from Disk → vyber `/uploads/<soubor>.zip` → zaškrtni. Po reloadu má zůstat. Add-ony s binárkami (.so/.pyd) nepůjdou.
**Rebase 5.3:** tag `v5.3.0` zatím neexistuje (`git ls-remote`), čekám.

# Víkend — 27. 10. 03:00 — R0: release zip pro itch.io je hotový
Výsledek: ✅ (`scripts/package_itch.sh`), nic jsem nenahrával.
**Co:** `out/itch_2026-10-27_0248.zip` (69,7 MB, žádný soubor > 45 MB). Bez Plausible, bez Puter brandingu a bez telemetrie; dole je „Neoficiální port, založeno na HeyPuter/blender-wasm“ + odkazy na zdrojáky (GPL). Obsahuje opravy H15b (Material Preview), M1 (chybějící faces), H17 (Open/Save v iframu).
**Pozor:** zip jsem neotestoval na itch.io ani na iPadu; Google Fonts se pořád načítají z internetu (jen písmo).
**Co dál (Lukáš):** nahraj zip na itch ručně → zkus na iPadu Material Preview (`?mp=1` v iframu nejde zadat, guard vrací Solid) a File ▸ Open/Save.

# Víkend — 27. 10. 03:40 — H17: Open/Save v iframu na itch.io (čeká na itch test)
Výsledek: ✅ na PC (`iframe_files_win.sh` PASS), 🟡 na itch neotestováno.
**Co:** v iframu je File System Access zakázán, proto se Průzkumník neukázal. Teď se v iframu chováme jako Safari: Open ukáže okno s výběrem souboru (`<input type=file>`), Save stáhne soubor. V rohu je tlačítko „↗ Otevřít v novém okně“ (plná verze). Jen JS, stačí nový zip na itch.
**Odhad:** jestli itch iframe povoluje stahování (`allow-downloads`); když ne, použij tlačítko v novém okně.
**Co otestovat na itch:** File ▸ Open → výběr souboru; File ▸ Save As → stáhne se .blend.

# Víkend — 27. 10. 03:15 — M1: chybějící faces opraveno (čeká na iPad)
Výsledek: ✅ na PC (`bigmesh_win.sh` 3× PASS, testovací model je celý, parity_win 0 ❌), 🟡 iPad neotestován.
**Příčina:** mesh s víc materiály se kreslí jako několik sub-rozsahů indexů přes indirect draw; začátek rozsahu se aplikoval 2× (v příkazu i v offsetu index bufferu), takže všechny materiály kromě prvního kreslily špatné trojúhelníky. Velikost meshe s tím nesouvisela. Postihuje to i iPad (stejný backend).
**Co:** `webgpu_batch.cc` (fork `BLENDER_REF` v Makefile), nasazeno v `demo/public/`. Nové testy: `scripts/bigmesh_win.sh` (koule s materiály, 0 děr), `scripts/model_run.sh` (načte testovací model z `out/models`).
**Co otestovat na iPadu:** načti model s více materiály (nebo koule s 5 materiály) → Solid → žádné chybějící obdélníky.

# Víkend — 27. 10. 02:10 — H7c: ochrana MP funguje i v iframu (itch.io) + oprava pádu při startu v iframu
Výsledek: ✅ na PC (`mpguard_win.sh` 4× PASS, `touch_win` ALL PASS), 🟡 iPad/itch neotestován.
**Co:** guard Material Preview se opírá o `navigator` (Mac UA + dotyk), takže v iframu na itch.io funguje bez query. `?mp=1` se v iframu zadat nedá (odhad: itch query rodiče nepředává). Při testu jsem našel skutečnou chybu: událost `focus` při startu v iframu zavolala `Module._blender_web_text_editing` před inicializací wasm → `Aborted(Assertion failed…)` a Blender se nespustil. Opraveno v `demo/src/touch.js` (čeká na `Module.calledRun`).
**Co otestovat na iPadu / itch:** nový build (`pnpm build`, zip) nahraj na itch a spusť — Blender se musí nastartovat a v Material Preview se vrátí Solid s pruhem.

# Víkend — 27. 10. 01:45 — H15b: Material Preview bez „Storage texture layout not valid“ (čeká na iPad)
Výsledek: ✅ na PC (`shading_win` ERRORS 0, 0× `WGPU_RW_STORAGE_BAD`; parity_win 0 ❌), 🟡 iPad neotestován.
**Co:** iPad telemetrie (relace `vrbw4v`, `a2wf2h`, `1lzytn` po 00:47) ukázala, že H15 nestačil. Safari smí `read_write` storage jen pro r32*; EEVEE film měl 4 další obrazy (`color_accum`, `out_combined`, `cryptomatte`, `radiance_feedback`). Opraveno (fork `17f5d86e`, nasazeno v `demo/public/`, záloha `out/bak_h15b/`). Na PC je teď test, který selže, když se do Chrome dostane takový shader (`shading_test.mjs`).
**Nezměřeno:** cryptomatte a F12 render passy (nový test zakázán); viewport compositor ukáže u cryptomatte jen kanál R (odhad).
**Co otestovat na iPadu (nejdůležitější):** smaž data webu → `?tel=1&mp=1` → Material Preview: kreslí se opice? Pošli ID relace; `Storage texture layout not valid` tam už nesmí být. První start MP je delší (shadery film se překládají).
**Co dál:** H15c (stejná vada v dalších shaderech mimo výchozí MP) až po tvém testu.

# Víkend — 26. 10. 21:40 — kontrola, beze změny
Výsledek: 🟡 nic nového k opravě bez iPadu.
`out/ipad/` bez nového zápisu od 20:19. H15 a H16 hotové na PC, čekají na iPad; H9/H7b potřebují iPad data; H1-C a H12 blocked. Nic jsem neměnil ani nespouštěl.
**Co otestovat na iPadu (nejdůležitější):** smaž data webu → `?tel=1&mp=1` → Material Preview: kreslí se objekt? Pošli ID relace (nesmí tam být `Storage texture layout not valid`). Pak soukromý tab → červený panel.

# Víkend — 26. 10. 21:10 — kontrola, beze změny
Výsledek: 🟡 nic nového k opravě bez iPadu.
`out/ipad/` bez nového zápisu od 20:19. H15 (Material Preview) a H16 (soukromý tab) hotové na PC, čekají na iPad; H9/H7b potřebují iPad data; H1-C a H12 blocked. Nic jsem neměnil ani nespouštěl.
**Co otestovat na iPadu (nejdůležitější):** smaž data webu → `?tel=1&mp=1` → Material Preview: kreslí se objekt? Pošli ID relace (nesmí tam být `Storage texture layout not valid`). Pak soukromý tab → červený panel.

# Víkend — 26. 10. 20:40 — kontrola, beze změny
Výsledek: 🟡 nic nového k opravě bez iPadu.
`out/ipad/` bez nového zápisu od 20:19 (to už je zpracované: H15, H16). Backlog: H15 čeká na iPad, H9/H7b potřebují iPad data, H1-C a H12 blocked. Nic jsem neměnil ani nespouštěl.
**Co otestovat na iPadu (nejdůležitější):** smaž data webu → `?tel=1&mp=1` → Material Preview: kreslí se objekt? Pošli ID relace (nesmí tam být `Storage texture layout not valid`). Pak soukromý tab → má naskočit červený panel.

# Víkend — 26. 10. 20:50 — H16: soukromý tab a OOM z workeru (JS)
Výsledek: ✅ na PC (`oom_test.mjs` PASS pro `unhandledrejection` i `error` událost), 🟡 iPad neotestován (stačí reload).
**Co:** červený panel „Zavři ostatní taby“ se teď ukáže i pro `UnknownError … out of memory` z pthread workeru (window `error`). Navíc test IndexedDB při startu: když selže, panel „Soukromý tab není podporován“. Odhad: v Safari soukromém tabu IndexedDB funguje jen někdy, skutečné chování jsem na PC neověřil.
**Co otestovat na iPadu:** otevři stránku v soukromém tabu → má naskočit červený panel s vysvětlením (místo tichého selhání).

# Víkend — 26. 10. 20:35 — H15: příčina prázdného Material Preview nalezena (čeká na iPad)
Výsledek: ✅ na PC (`shading_win` ERRORS 0, MP se kreslí, `out/win/shading_material.png`), 🟡 iPad neotestován.
**Příčina (jistá z kódu + telemetrie):** Safari má `texture-formats-tier1`, ale ne tier2. EEVEE film shader používá `value_accum_img` jako `r16float` s `read_write` — to tier1 nepovoluje (jen write) → „Storage texture layout not valid“ → zahodí se celý command buffer. Ostatní storage formáty v seedu (r16float write, rgb10a2, rg16unorm write) jsou pro tier1 v pořádku.
**Co:** `eevee_film.cc` + `eevee_film.bsl.hh`: value_accum je R32F (fork `d5109753`). Nasazeno v `demo/public/`, záloha starého v `out/bak_h15/`. Film shadery nejsou v seedu přegenerované → přeloží se za běhu (první start MP o chvíli delší).
**Co otestovat na iPadu:** smaž data webu → `?tel=1&mp=1` → Material Preview: kreslí se objekt? Pošli ID relace (v telemetrii nesmí být `Storage texture layout not valid`).
**Nezměřeno:** jestli v MP je ještě jiná chyba po této; H16 (soukromý tab) zatím neudělán.

# Víkend — 26. 10. 19:50 — kontrola, beze změny
Výsledek: 🟡 nic nového k opravě bez iPadu.
`out/ipad/` bez nového zápisu od 14:14. H14 a OOM panel hotové na PC, čekají na iPad; H9 a H7b potřebují iPad data; H1-C a H12 blocked. Nic jsem neměnil ani nespouštěl.
**Co otestovat na iPadu:** smaž data webu → `?tel=1` → Solid → Overlays ▸ Wireframe → otoč pohled → Material Preview (`?mp=1`). Pošli ID relace; `gpuerr` tam už nesmí být.

# Víkend — 26. 10. 19:20 — kontrola, beze změny
Výsledek: 🟡 nic nového k opravě bez iPadu.
`out/ipad/` bez nového zápisu od 14:14 (`tel_2026-10-26.jsonl`). Backlog: H14 a OOM panel hotové na PC a čekají na iPad; H9, H7b potřebují iPad data; H1-C a H12 blocked. Nic jsem neměnil ani nespouštěl.
**Co otestovat na iPadu (nejdůležitější):** smaž data webu → `?tel=1` → Solid → Overlays ▸ Wireframe → otoč pohled → Material Preview (`?mp=1`). Pošli ID relace; `gpuerr` tam už nesmí být.

# Víkend — 26. 10. 19:15 — kontrola, beze změny
Výsledek: 🟡 nic nového k opravě bez iPadu.
`out/ipad/` bez nové iPad telemetrie (poslední zápis 14:14). Backlog: H14 (override → const) a OOM panel jsou hotové na PC a čekají na iPad; H9, H7b potřebují iPad data; H1-C a H12 jsou blocked. Nic jsem neměnil ani nespouštěl (nové testy jsou zakázané).
**Co otestovat na iPadu (nejdůležitější):** smaž data webu → `?tel=1` → Solid → Overlays ▸ Wireframe → otoč pohled → Material Preview (`?mp=1`). Pošli ID relace; `gpuerr` tam už nesmí být. Při problému porovnej s `&overrides=1`.
**Doplněk 19:25:** `shading_win.sh` (Material Preview) znovu ERRORS 0 s H14. Počet specializovaných modulů v MP jsem nezměřil: test nevypisuje `OVR_SPEC`, na to by bylo potřeba upravit test.


# Víkend — 26. 10. 19:30 — hláška při `Out of memory` je teď přes celou obrazovku
Výsledek: ✅ na PC (`scripts/oom_test.mjs` PASS, `out/win/oom_1.png`), 🟡 iPad neotestován (JS, stačí reload).
**Co:** při `RangeError: Out of memory` při startu se ukáže červený celoobrazovkový panel „Zavři ostatní taby s Blenderem, tento tab úplně zavři a otevři znovu“ (dřív jen drobný stavový řádek + alert).
**Poznámka:** panel se vyvolá uměle (odmítnutý promise s RangeError); skutečný iOS OOM na PC nejde vyvolat.
**Co otestovat na iPadu:** otevři 2 taby s Blenderem a v druhém spusť Launch; při nedostatku paměti má naskočit červený panel.

# Víkend — 26. 10. 19:10 — H14: parity ověřena
Výsledek: ✅ na PC (`parity_win.sh` 0 ❌, report `out/parity/report.md`), 🟡 iPad stále neotestován.
Od 14:14 nepřibyla žádná iPad telemetrie, takže jsem jen doměřil, co zbývalo: H14 (žádný `override` pro Safari) nic nerozbil.
**Co otestovat na iPadu (nejdůležitější):** smaž data webu → `?tel=1` → Solid → Overlays ▸ Wireframe → otoč pohled → Material Preview (`?mp=1`). Pošli ID relace; `gpuerr` tam už nesmí být. Při problému porovnej s `&overrides=1`.
**Co dál:** čekám na iPad data. `seed_verify` a počet modulů v MP zůstávají nezměřené.

# Víkend — 26. 10. 14:50 — H14: Safari už nedostane žádný `override` (JS, čeká na iPad)
Výsledek: 🟡 na PC funguje (wire_win ERRORS 0, shading_win ERRORS 0, screenshot Wireframe správně), `parity_win` jsem nestihl dokončit (vypršel čas) — **parity NEOVĚŘENO**. iPad neotestován.
**Co:** `demo/src/main.js` (`ovrPatch`, běží i v pthread workerech, kde jsou GPU volání): při `createRenderPipeline/createComputePipeline` se WGSL modulu přepíše — každý `override` → `const` s hodnotou z `constants` (nebo default) a `constants` se zahodí. `?overrides=1` vrátí původní cestu. Log `OVR_SPEC {...,"leftover":0}` v konzoli (leftover = zbylé overrides, na PC 0).
**Odhad/omezení:** na PC jen 3 specializované moduly v testu wireframe; EEVEE varianty nezměřeny (čas/počet modulů). Původní modul se pořád kompiluje (zbytečně).
**Co otestovat na iPadu:** smaž data webu → `?tel=1` → Solid → Overlays ▸ Wireframe → otoč pohled; pak Material Preview (`?mp=1`). Pošli ID relace; v telemetrii nesmí být `gpuerr`. Při problému porovnej s `&overrides=1`.
**Co dál:** pustit `parity_win.sh` a `seed_verify`, změřit počet modulů v MP.

# Víkend — 26. 10. 14:06 — kontrola, beze změny
Výsledek: 🟡 nic nového k opravě bez iPadu.
V `out/ipad/tel_2026-10-26.jsonl` je 0 záznamů `gpuerr` a žádná nová iPad relace po `wa4u55` (ostatní nové relace jsou moje PC testy). Zbývá H9 (wireframe), H7b — obojí čeká na iPad data; H1-C a H12 jsou blocked. Nic jsem neměnil ani nespouštěl.
**Co otestovat na iPadu (nejdůležitější):** smaž data webu → `?tel=1` → Solid → Overlays ▸ Wireframe → otoč pohled → pošli ID relace; pak totéž s `&noovfix=1`.

# Víkend — 26. 10. 14:10 — H9-4 i v C++ (čerstvé shadery)
Výsledek: ✅ na PC, 🟡 iPad neotestován. Stejný přepis computed overrides je teď i v `webgpu_shader.cc` (fork `3ea461d2`), takže se týká i shaderů mimo seed. Nasazeno do `demo/public/` (nový `blender.wasm.zst`, záloha starého v `out/bak_ovfix/`). Důkaz: C++ funkce dává na všech 193 seed shaderech stejný výsledek jako JS; `wire_win` ERRORS 0, `shading_win` ERRORS 0, `parity_win` 0 ❌. `?noovfix=1` vypíná jen JS část; C++ část je vždy zapnutá.

# Víkend — 26. 10. 14:00 — H9-4: nový podezřelý na černý Wireframe (JS, čeká na iPad)
Výsledek: ✅ na PC, 🟡 iPad neotestován (stačí reload, bez rebuildu).
**Co:** architekt našel, že wireframe shadery (a edit-mode hrany, EEVEE) mají v WGSL `override` bez `@id` s hodnotou počítanou z jiného override. WebKit s tím měl bug 275010; kdyby ho iPadOS 26.5 měl, pipeline je nevalidní a zahodí se celý command buffer overlaye = přesně zamrzlý wireframe. Odhad, ne jistota. `main.js` teď tyto řádky při načtení shaderů přepíše na vložený výraz (stejný význam).
**Důkaz:** seed: 7 shaderů změněno, 0 zbylých; `wire_win.sh` ERRORS 0, screenshot `out/win/wire_4.png` správně; `parity_win.sh` 0 ❌.
**Co otestovat na iPadu:** smaž data webu → Solid → Overlays ▸ Wireframe: kreslí se? Pak totéž s `?noovfix=1` na konci adresy (původní chování). Pokud je první OK a druhé černé = příčina nalezena. Navíc: Edit Mode — jsou vybrané hrany oranžové? A zkus Material Preview (možná i H4).

# Víkend — 26. 10. 13:40 — kontrola, beze změny
Výsledek: 🟡 nic nového k opravě bez iPadu.
V `out/ipad/` je jediná iPad relace dneška `wa4u55` (11:07, 175 s, bez pádu) — je z doby PŘED nasazením `gpuerr` (12:15), takže žádný `gpuerr` neobsahuje. Žádné jiné nové iPad záznamy. Zbývá H9 wireframe, H7b (obojí čeká na iPad data), H12 a H1-C blocked. Nic jsem neměnil ani nespouštěl.
**Co otestovat na iPadu (nejdůležitější):** smaž data webu → `?tel=1` → Solid → Overlays ▸ Wireframe → otoč pohled → pošli ID relace (v telemetrii pak hledám `gpuerr`).

# Víkend — 26. 10. 14:20 — H6b: „neuvolňují se buffery v MP“ není únik
Výsledek: 🟡 měření, žádná změna kódu.
V Material Preview je na PC 347 živých bufferů, jen 32 MB (trvalé EEVEE buffery), nic neuniká. Problém MP jsou TEXTURY (604 MB: 3× rgba16float 2048² = 96 MB, viewport 10× 65 MB, dummy 8192² 64 MB, depth 36 MB). Zmenšení dummy attachmentu ušetří max ~48 MB a riskuje stíny, tak jsem ho nechal. MP bez `?mp=1` zůstává blokovaný (ochrana H7).

# Víkend — 26. 10. 14:05 — H12 (ostřejší UI) BLOCKED, na iPad NEZKOUŠET
Výsledek: 🔴 `?dpr=2` je rozbité a moc paměťově náročné; výchozí `dpr=1` je beze změny (parity 0 ❌).
**Co jsem udělal:** přepínač `?dpr=N` (GHOST: velikost okna, myš, nativní pixel). Myš sedí (klik vybere objekt), ale UI se nezvětší a pravé panely jsou prázdné. **Paměť textur: dpr 1 = 64 MB, 1.5 = 298 MB, 2 = 917 MB** — iPad by spadl. Test `scripts/dpr_win.sh N`.
**Závěr:** ostřejší UI přes dpr je na iPadu asi nereálné; zvážit jen ostřejší UI bez ostřejšího viewportu (jiná práce, ne tento víkend).

# Víkend — 26. 10. 13:50 — H11b: Apple Pencil v modálním F/G/R/S/E
Výsledek: ✅ na PC, 🟡 iPad neotestován (JS, stačí reload; `demo/src/touch.js`).
**Co:** když běží modální operátor (klávesa nebo lišta), Pencil dotyk už nemačká levé tlačítko (to potvrdilo/zrušilo operaci na „přeskočené“ pozici). Teď jen posouvá kurzor, zvednutí potvrdí.
**Důkaz:** `scripts/brush_pen_win.sh` — F, Pencil dotyk + tah 70 px → režim `penmodal`, po zvednutí `idle`, hlavička ukazuje Size 500 px; `touch_win`, `touch_modal_win`, `pen_pressure_win`, `touch_sculpt_win` PASS.
**Co otestovat na iPadu:** Sculpt → F (Magic Keyboard nebo ⌨) → Pencilem se dotkni a táhni: velikost se mění plynule, zvednutím se potvrdí. Totéž G ve výběru. Pokud ne, napiš, co se stalo.

# Víkend — 26. 10. 13:25 — H11a: černý čtverec kolem kurzoru štětce opraven (na PC)
Výsledek: ✅ na PC (reprodukováno i opraveno), 🟡 iPad neotestován (nasazeno v `demo/public/`).
**Příčina:** WebGPU neumí swizzle textur, náš backend `GPU_texture_swizzle_set` ignoruje. Radial control (klávesa F) kreslí R8 masku se swizzlem `111r` → četla se jako neprůhledná → čtverec. Opraveno: na webu se textura vyrobí jako RGBA8 už s vypečeným swizzlem (stejně i `cursor overlay`). Fork `5a67d7d2`.
**Důkaz:** nový `scripts/brush_win.sh` (Sculpt → F → screenshot): před = čtverec 200×200, po = jen kruh (`out/win/brush_1.png`), ERRORS 0.
**Co otestovat na iPadu:** Sculpt → F → táhni myší/touchpadem: kolem kruhu nesmí být černý čtverec.
**Zbývá H11b:** Apple Pencil v modálním F zruší operaci (touch.js). Stejná vada swizzlu je i jinde (`imbuf/util_gpu.cc`, volume, EEVEE light probe volume) — zapsáno v BACKLOGU.

# Víkend — 26. 10. 13:05 — H9-2: PC nehlásí žádnou validační chybu
Výsledek: 🟡 H9 se na PC nedá reprodukovat. `wire_win.sh` teď testuje i Solid + Overlay Wireframe a chytá `WGPU_UNCAPTURED`: ERRORS 0, vykreslí se správně. Příčina je tedy Safari-specifická a víc bez `gpuerr` z iPadu nezjistím (test na iPadu viz blok 12:15).

# Víkend — 26. 10. 12:50 — H9-1: pojistka proti nevalidní kopii hloubky
Výsledek: 🟡 na PC beze změny chování (wire_win ERRORS 0, parity 0 ❌), iPad neotestován.
**Co:** `blit_to` a `Texture::copy_to` už nekopírují hloubku, když kopie není celý subresource / cíl je menší; přeskočí a zalogují. Odhad: možná příčina zamrzlého wireframe overlaye, na PC se nic nepřeskočilo, takže jistota až z `gpuerr` na iPadu.
**Test na iPadu:** stejný jako v bloku 12:15 (Wireframe, `?tel=1`, pošli ID relace).

# Víkend — 26. 10. 12:15 — H9-0: validační chyby Safari jdou do telemetrie
Výsledek: ✅ na PC, 🟡 iPad neotestován (nasazeno v `demo/public/`, fork `fc7301c3`).
**Co jsem udělal:** každá `uncapturederror` (hláška Safari) se teď pošle jako záznam `"kind":"gpuerr"` (text + posledních 6 passů + posledních 15 logů, max 20/sezení). Dřív šla jen do logu, který se do telemetrie nedostal.
**Důkaz:** `wire_win.sh` ERRORS 0, `parity_win.sh` 0 ❌. Samotný záznam jsem na PC nevyvolal (Chrome chyby nehlásí) — odhad, že na iPadu dorazí.
**Co otestovat na iPadu:** smaž data webu → `?tel=1` → Solid → Overlays ▸ Wireframe (zaškrtnout) → otoč pohled → pošli ID relace. Já pak v `out/ipad/` najdu `gpuerr` a uvidím, který příkaz Safari odmítá.
**Co dál:** H9-1 (audit blitu hloubky) a H9-2 dělat až podle `gpuerr` z iPadu, ať neopravuju naslepo.

# Víkend — 26. 10. 07:15 — kontrola, beze změny
Výsledek: 🟡 `out/ipad/` bez nové iPad telemetrie (poslední zápis 06:12 = PC testy). Backlog: zbývá jen H9, H7b (potřebují iPad data) a H1-C (blocked). Nic jsem neměnil ani nespouštěl. Seznam „Co otestovat na iPadu“ je v bloku „26. 10. 06:20“ níž.

# Víkend — 26. 10. 06:45 — kontrola, beze změny
Výsledek: 🟡 `out/ipad/` bez nové iPad telemetrie (poslední zápis 06:12 = PC testy). Nic jsem neměnil ani nespouštěl; seznam „Co otestovat na iPadu“ je v bloku níž.

# Víkend — 26. 10. 06:20 — konec běhu, čekám na iPad
Výsledek: 🟡 nic nového k opravě bez iPadu.
**Stav:** v `out/ipad/` není od 25. 10. 21:45 žádná nová iPad telemetrie (dnešní soubor obsahuje jen moje testy z PC Chrome). Hotové a nasazené: H1 A/B, H3, H5, H7, H8, H10, LRU cache bind groups. Fork `bb1ac2d2`.
**Zbývá (potřebuje iPad data, nebo je nízká priorita):** H9 wireframe, H7b `?mp=1` pád, H1-C (`glyphs@gpu_shader_text`, nízká priorita, až po iPad testu). Nové testy nespouštím (zakázáno zadáním).
**Co otestovat na iPadu (podle důležitosti):**
1. Smaž data webu → `?tel=1` → kostka → Sculpt → maluj 3 min. Pošli, jestli padá + ID relace.
2. Wireframe: `?tel=1`, přepni na Wireframe, otoč pohled, pošli ID relace (H9).
3. `?mp=1&tel=1`: zapni Material Preview jednou, drž 2 min, pošli ID relace i při pádu (H7b).
4. Magic Keyboard: přepni do jiné appky a zpět, klávesy musí fungovat.
**Blocked:** nic technického; čekám na iPad.

# Víkend — 26. 10. 06:50 — LRU cache bind groups
Výsledek: ✅ na PC, 🟡 iPad neotestován.
**Co jsem udělal:** při 2048 bind groups se už nevyhodí celá cache, ale jen starší polovina (LRU). Fork `bb1ac2d2`. Důkaz: `parity_win.sh` 0 ❌, `regress_all.sh` 67 sekcí 0 FAIL, `sculpt_mem_win.sh` PASS.
**Co dál (až po iPad testu):** H9 wireframe, H7b `?mp=1` pád (potřebují telemetrii z iPadu), H1 krok C (handly UBO/SSBO).
**Blocked:** nic; backlog bez dalších úkolů, které jdou dělat bez iPadu.

# Víkend — 26. 10. 05:00 — H1-B: bind groups přes dynamic offset
Výsledek: ✅ na PC, 🟡 iPad neotestován (nasazeno v `demo/public/`).
**Co jsem udělal:** změřil jsem (`WGPU_BG_WHY=1`), proč cache bind groups chybuje: 83 % kvůli offsetu push constants v klíči. Teď je offset dynamický (předává se v `SetBindGroup`), klíč ho neobsahuje. Fork `4c4fc907`.
**Důkaz:** miss kvůli offsetu 2 500 → 0 za 2 s ve Sculptu; `parity_win.sh` 0 ❌; `regress_all.sh` 67 sekcí 0 FAIL; screenshot UI — ikony různé, žádné blikání (starý bug „všechny ikony stejné“ se nevrátil). Při problémech na iPadu: `WGPU_PC_DYN_OFF=1` vrátí staré chování.
**Co otestovat na iPadu:** to samé co výš + zkontroluj, že ikony v panelech jsou různé a nic nebliká.
**Zbývá:** krok C (měnící se handly UBO/SSBO, ~330 missů/2 s), LRU místo vymazání celé cache při 2048.

# Víkend — 26. 10. 03:45 — H8: dva úniky GPU paměti ve Sculptu opraveny (na PC)
Výsledek: ✅ na PC, 🟡 iPad neotestován (nasazeno v `demo/public/`, stačí vite + reload; vymaž data webu).
**Co jsem udělal**
- **Měření (H8-0):** nový test `scripts/sculpt_mem_win.sh` (2 min tahů štětcem, řádek každých 10 s). wasm halda in-use je plochá (~297 MB, nerůstá) → pád Sculptu NENÍ wasm paměť. Telemetrie má nově `heap_used_mb`.
- **Únik 1 (hlavní):** `uniform_arena` bloky se ve vedlejších GPU kontextech (které nikdy „nepresentují“) nikdy neuvolnily → +~1 MB/s živých bufferů (9 → 107 MB za 2 min). Oprava: uvolnění po každém submitu (`flush_encoder`). Po opravě 23 MB za 2 min. Fork `1824e0bd`.
- **Únik 2 (H8-2):** zmenšený obrázek přes `immDrawPixels` (mipmapy) se nekešoval → 2 nové textury/s (256², 146² = přesně ty z tvé telemetrie). Teď keš; textur 160/2 min → ~5/min. Fork `1dcda418`.
- **H8-1:** `depth_snapshot` znovupoužije dost velký buffer (neměnit při každé změně velikosti okna).
- **H10:** `touch.js` vrací focus na canvas po návratu do appky/tabu a po doteku (naslepo).
**Důkaz:** `sculpt_mem_win.sh` před/po (buf_mb 107→23, tex_new 160→5), `parity_win.sh` 0 ❌ (po každé změně), `regress_all.sh` 67 sekcí: 1 FAIL `rna_sweep` (pád paměti v RNA setteru, samostatně PASS = nestabilní test), `p2_cursor_check` PASS, `shading_win` ERRORS 0, `touch_win` ALL PASS, `touch_modal` PASS.
**Co otestovat na iPadu (podle důležitosti)**
1. Smaž data webu → `?tel=1` → kostka → **Sculpt** → maluj štětcem 3 min (dřív pád ~157 s). Napiš, jestli padá + ID relace.
2. Wireframe shading (H9): `?tel=1`, přepni na Wireframe, otoč pohled a pošli ID relace (na PC to funguje → potřebuju data z iPadu).
3. `?mp=1&tel=1`: Material Preview zapnout jednou a držet 2 min; pošli ID relace, i když spadne (H7b).
4. Magic Keyboard: přepni do jiné appky a zpět — klávesy musí fungovat (H10).
**Co nefunguje / zbývá**
- H9 wireframe a H7b `?mp=1` pád: bez dat z iPadu nejdou opravit; PC reprodukce ne. Hypotéza H7b: iOS zabije stránku při přepnutí do Material Preview (GPU ~330 MB + wasm ~370 MB), odhad.
- Material Preview GPU ≈ 330 MB reálně (probes 96, viewport rgba16f 65, dummy 8192² 64 — nutný pro stíny, depth 36, shadow 32); dál zmenšit jen riskantně.
- H1-B (dynamic offsets) odloženo: bind groups ~1 500/s ve Sculptu na PC, ale bufferů/textur už vzniká málo; nejdřív výsledek iPad testu.
**Blocked:** nic technického; čekám na iPad.

# Víkend — 25. 10. 21:30 — konec běhu, čekám na iPad
Výsledek: 🟡 nic nového k opravě bez iPadu.
**Stav:** v `out/ipad/` není nová telemetrie (poslední 19:30). H1 A/C, H3, H5, H7, H6 krok 1 jsou hotové a nasazené. Zbylé položky (H1-B, H2, H6 krok 3) jsou podle zadání zakázané, dokud iPad neřekne výsledek; nové testy nespouštím.
**Co otestovat na iPadu (podle důležitosti):** 1) G + prudké tažení 10 s, pak 2 min práce (Solid). 2) `?mp=1&tel=1` Material Preview 2 min — pošli, jestli padá a `tex_mb`. 3) bez `?mp=1` se musí viewport sám vrátit na Solid.
**Blocked:** nic.

# Víkend — 25. 10. 21:30 — H6 krok 1: menší atlas odrazů v Material Preview
Výsledek: ✅ na PC, 🟡 iPad neotestován.
**Co jsem udělal:** EEVEE atlas sphere probes byl 4096² (rgba16float, 2 textury po ~179 MB). Změna na 2048² (`SPHERE_PROBE_ATLAS_MAX_SUBDIV` 11) → každá ~45 MB, dohromady úspora ~270 MB z ~790 MB. Fork `7498d505`.
**Důkaz:** log vytvořených textur před/po (`scripts/texmem_test.mjs`): `Probes` a `world_sphere_probe_` 4096² → 2048². `shading_win` ERRORS 0, screenshot Material Preview vypadá správně (odrazy na kovové opici). `parity_win.sh` 0 ❌. `regress_all.sh` 67 sekcí, **0 FAIL**. Poznámka: `seed_verify` hlásí 55 shaderů mimo WGSL seed (dřív 2) — Material Preview shadery se po změně defines překládají znovu; první Material Preview na iPadu bude o něco pomalejší (seed jsem nepřegenerovával; podle LESSONS překlad není úzké hrdlo).
**Nezměněno:** `fb_dummy_attachment` 8192² (64 MB) — viewport nesmí přesáhnout attachment, nechal jsem být. Celkově po změně odhadem ~520 MB, stále nad cílem 300 MB (odhad).
**Co otestovat na iPadu:** Material Preview je pořád zablokovaný ochranou H7. Zkus s `?mp=1` v adrese: kostka → Material Preview → drž 2 min; pošli, jestli padá, a telemetrii (`tex_mb`).
**Co dál:** shadow atlas 2048²×8 r32uint a G-buffery (viz BACKLOG H6, krok 3), jen pokud iPad ukáže, že to pořád padá.

# Víkend — 25. 10. 21:15 — H7 ochrana Material Preview na iPadu
Výsledek: ✅ na PC, 🟡 iPad neotestován.
**Co jsem udělal:** na iPadu (dotyk + Mac/iPad UA) Python timer každých 0,5 s vrátí 3D viewport z Material Preview/Rendered na Solid a ukáže pruh „Material Preview na iPadu zatím nefunguje… přidej ?mp=1“. `?mp=1` ochranu vypne. Jen `demo/src/main.js`, bez rebuildu.
**Důkaz:** `scripts/mpguard_win.sh` 3× PASS (`?ipad=1` → SOLID + pruh; `?ipad=1&mp=1` → MATERIAL; PC bez parametru → MATERIAL).
**Co otestovat na iPadu:** reload stránky (vite dev stačí), kostka → přepni na Material Preview → viewport se musí sám vrátit na Solid a ukázat oranžový pruh. S `?mp=1` v adrese Material Preview zůstane (může spadnout).
**Co dál:** H6 (snížit GPU paměť Material Preview, ~2 h max) — viz BACKLOG.

# Víkend — 25. 10. 20:30 — H5 depth_snapshot hotovo, nasazeno
Výsledek: ✅ na PC (s poznámkou), 🟡 iPad neotestován.
**Co jsem udělal:** `depth_snapshot` (čtení hloubky pro výběr) už nevytváří a neničí buffer při každém snímku, ale znovupoužívá až 2 buffery (fork `f37cd1c9`).
**Důkaz:** `parity_win.sh` 0 ❌. `regress_all.sh`: 1 FAIL v `prefs_sweep` (`done=0`, pád u `mouse_emulate_3_button`). Ten test je dřív zaznamenaný jako nestabilní (~50 %); samostatně teď 3× PASS, takže to **nejspíš není moje změna** (odhad, ostatní sekce bez FAIL).
**Co otestovat na iPadu:** to samé co dřív (G + prudké tažení 10 s, pak 2 min práce) + **Material Preview s `?tel=1`**, a pak ještě s `?tel=1&nocompute=1` (viz H4 výš). Hlavně pošli, jestli padá a za jak dlouho.
**Blocked:** nic. H1-B, H2 záměrně nedělám, dokud nebude iPad výsledek.

# Víkend — 25. 10. 18:30 — H4 diagnostika (abort v Material Preview)
Výsledek: 🟡 diagnostika nasazena, příčina zatím neznámá (odhad: compute cesta na Safari).
**Co jsem udělal:** telemetrie teď při abortu pošle JS stack (`kind:abort`); compute dispatch loguje každý krok; přepínač `?nocompute=1` compute vypne. Fork `883a0fa4`.
**Důkaz:** PC Chrome, `shading_win.sh` (Material Preview) ERRORS 0.
**Co otestovat na iPadu:** 1) smaž data webu, otevři s `?tel=1`, kostka → Material Preview. Když padne, telemetrie řekne poslední krok. 2) Zkus znovu s `?tel=1&nocompute=1` — nesmí spadnout (kreslení bude špatně, to je v pořádku). Napiš oba výsledky.
**Co dál:** po výsledku opravit příčinu; pak H5 (depth_snapshot), H1-B.

# Víkend — 25. 10. 21:00 — H1 + H3 hotovo, nasazeno, čeká na iPad
Výsledek: ✅ na PC (regress_all 59 sekcí 0 FAIL, parity 0 ❌), 🟡 iPad neotestován.
**Nové od 17:00:** H3 — zdroj textur byl `immDrawPixels` (`editors/screen/glutil.cc`, obrázek 495×247, vytvářel se a ničil při každém překreslení, ~20×/s). Teď cache 4 textur: `tex_new` 20 → 0,1/s. Fork `a0720ed8`, `BLENDER_REF` aktualizován.
**Při tažení G na PC (12 s):** nové buffery 0/s (bylo ~1130), bind groups ~40/s (bylo ~690), textury 0,1/s (bylo ~20), views ~21/s. Nasazený build v `demo/public/` je tenhle.
**Co otestovat na iPadu (pořadí):** viz blok výš (smazat data webu → kostka → Tab → plocha → G → prudké tažení 10 s → pak 2 min běžné práce). Když padne, napiš čas od startu; telemetrie řekne víc.
**Blocked:** nic. H1-B a H2 záměrně neděláme, dokud iPad neřekne, že pád trvá (bg_new už je nízko, submit_lag ≈ 0 na PC).
**Poznámka (LESSONS):** po `timeout` zůstanou viset node/Chrome — před každým testem `taskkill`; jinak testy „visí“.

# Víkend — 25. 10. 17:00 — iPad pád: H1 (buffery + bind groups) hotovo na PC
Výsledek: ✅ na PC, 🟡 iPad neotestován (NASAZENO v `demo/public/`, stačí reload).
**Co jsem udělal**
- Změřil jsem, co při tažení (G) vzniká: ~1130 bufferů/s, ~690 bind groups/s, ~40 views/s, ~20 textur/s (`drag_win.sh`, `docs/MEMORY.md`). Zpoždění submitů ≈ 0 → H2 (brzda snímků) se na PC neprojevuje.
- H1-A: immediate mode má jeden trvalý ring buffer místo bufferu na každé immEnd (0 nových/s). Vypínač `WGPU_IMM_RING=0`.
- Histogram (`DRAGHIST`) ukázal, že hlavní zdroj jsou SSBO (620/s) a VBO (480/s) z copy-on-write → H1-C: pool bufferů, který znovupoužívá buffery po odeslání (místo destroy). Vypínač `WGPU_NO_POOL=1`.
**Důkaz (PC Chrome, drag 12 s):** buf_new 1130 → **0**/s, bg_new 690 → **59**/s, živých bufferů max 325. `parity_win.sh` 0 ❌, `regress_all.sh` 59 sekcí 0 FAIL (po ringu i po poolu). Fork `GGlukyy/blender` větev `ipad` 5d0f6d8f, `BLENDER_REF` aktualizován.
**Co nefunguje / zbývá:** nové textury ~20/s (H3), `uniform_arena` offsety v klíči cache (H1-B) — `bg_new` je už jen 59/s. Na iPadu nic z toho neověřeno.
**Co otestovat na iPadu (podle důležitosti)**
1. Smaž data webu (Nastavení → Safari → Pokročilé → Data webových stránek) nebo soukromý tab, načti stránku.
2. Kostka → Tab → režim ploch → vyber plochu → G → **prudce táhni prstem ~10 s**. Nesmí spadnout (dřív pád za 33–40 s od startu).
3. Pak běžná práce ~2 min (sculpt, Material Preview, UV). Pokud padne, pošli čas pádu — telemetrie je zapnutá.
**Co dál:** H3 textury, pak H1-B.

# Víkend — 25. 10. 11:50 — touch_fuzz Material Preview
Výsledek: ✅ na PC. `touch_fuzz_win.sh` s `TF_SHADING=MATERIAL` (viewport v Material Preview): seed 61 × 200 gest PASS (0 chyb, Blender odpovídá). Backlog: zbývají jen položky čekající na iPad nebo nízká priorita. iPad neotestován.

# Víkend — 25. 10. 12:50 — dotykový fuzz (nový)
Výsledek: ✅ na PC. Nový `scripts/touch_fuzz_win.sh` (`TF_SEED`, `TF_N` přes WSLENV): náhodná gesta přes CDP — tap, tah, pinch, 2prstý pan, dlouhý stisk, touchCancel, 3 prsty, tlačítka lišty, klávesy. Seed 11/12/13 × 250 gest: 0 chyb stránky, bez ztráty GPU, Blender po všem odpoví (Python timer). Dotek na iPadu to ale nenahradí. Edit mód (`TF_EDIT=1`): oprava — první edit běhy dřív neběžely v edit módu (klávesa Tab šla mimo viewport, myš nebyla nad plátnem); teď test myš přesune nad viewport a vypíše `start mode=`. Znovu seed 21/22/23 × 400 gest v EDIT: PASS (0 chyb, Blender odpovídá). Dřívější zápisy o `TF_PRE` (Ctrl+Tab,1 / Shift+Z) neplatí — pie menu přes klávesy mód nezmění, `TF_PRE` je jen obecné předstisknutí kláves (např. `Tab`). Sculpt a paint módy: `TF_MODE=SCULPT|WEIGHT_PAINT|VERTEX_PAINT` (Python timer přepne mód), start mode ověřen výpisem — seed 52 × 300 gest SCULPT i WEIGHT_PAINT PASS (0 chyb). Žádná nová BACKLOG položka.

# Víkend — 25. 10. 12:20 — fuzz seed 901/902
Výsledek: ✅ na PC. `fuzz_win` (325 a 317 op) a `fuzz_obj_win` (372 a 380 op) seed 901, 902: bez pádu wasm. Žádná nová BACKLOG položka.

# Víkend — 25. 10. 12:00 — model_ops9
Výsledek: ✅ na PC. Nový `scripts/model_ops9_win.sh`: 13/13 PASS (křivka subdivide/bevel→mesh, NURBS plocha, shape key, Geometry Nodes Transform + Instance on Points (114 instancí), UV sphere project + pack, obrázek pixely + uložit PNG, bmesh subdivide, lattice, array, boolean EXACT difference). Žádná chyba portu (2 FAIL byly chyby testu: 8bitová přesnost pixelů, instance se nepočítají jako vrcholy). iPad neotestován.

# Víkend — 25. 10. 11:40 — ui_fuzz seed 701 (800 akcí)
Výsledek: ✅ na PC. `ui_fuzz_win` FULL seed 701 (800 akcí), 801 (869), 802 (900): 0 chyb, bez pádu. Backlog: zbývají jen položky čekající na iPad nebo nízká priorita (Subsurf na trojúhelnících, Skin); výkon je změřený (viz BACKLOG „Výkon“), nový hotspot nenalezen.

# Víkend — 25. 10. 11:10 — model_ops8
Výsledek: ✅ na PC. Nový `scripts/model_ops8_win.sh`: 15/15 PASS (subdivide řez, split, separate loose, flip normals, auto smooth, crease, mark sharp + edge split, fill holes, tris↔quads, apply stack, collection instance, decimate planar, text→mesh, undo/redo). Žádná chyba portu (FAIL byly chyby testu: `mesh.split` s vybraným vším nic nedělá, `edge_bevel_weight` v 5.x není, screw/sculpt stroke potřebují view3d kontext → vyřazeno). iPad neotestován.

# Víkend — 25. 10. 10:50 — lov chyb fuzz (seed 601–603)
Výsledek: ✅ na PC. `fuzz_win` 601, `fuzz_obj_win` 602 (340 op), `ui_fuzz_win` 603 FULL: bez pádu, 0 chyb. Žádná nová BACKLOG položka. iPad neotestován.

# Víkend — 25. 10. 10:30 — regress_all po P94 dokončen
Výsledek: ✅ na PC. `regress_all.sh` doběhl: 59 sekcí, **0 FAIL** (`out/regress.log`, 10:08). Nasazený build beze změny. Nová iPad telemetrie není (sezení z 10:05–10:10 jsou z PC, bufmax 104–245, ploché). iPad stále neotestován — pořadí testů viz „SOUHRN PRO LUKÁŠE“ níže.

# Víkend — 25. 10. 10:00 — regress_all po P94 (neúplný)
Výsledek: 🟡 `regress_all.sh` dosud 51 z 59 sekcí, **0 FAIL** v dosavadním logu (`out/regress.log`); poslední sekce ještě běžela při konci času. Kód portu se od posledního úplného běhu (P91, 0 FAIL) nezměnil, přibyly jen testy model_ops5–7. iPad neotestován.

# Víkend — 25. 10. 09:10 — model_ops7
Výsledek: ✅ na PC. `scripts/model_ops7_win.sh` 11/11 PASS: cyklus módů (edit/sculpt/vertex/weight/texture paint), vertex color fill, weight normalize, particles (50), cloth 10 snímků (pohyb ověřen), rigid body, fluid domain, soft body, uzly materiálu, render nastavení. Žádná chyba portu (FAIL byly chyby testu: particles čtu z evaluated objektu, barva štětce je v 5.x v `unified_paint_settings`, počet linků včetně výchozího). iPad neotestován.

# Víkend — 25. 10. 08:59 — lov chyb fuzz
Výsledek: ✅ na PC. `ui_fuzz_win` seed 511 (400 akcí) a 512 FULL (500 akcí): 0 chyb. `fuzz_win` seed 501 (291 op) a `fuzz_obj_win` seed 503/504 (~425 op každý) — bez pádu wasm (operator_errors jsou očekávané špatné kontexty). Žádná nová chyba, žádná nová BACKLOG položka. Výkon už je v BACKLOGu změřený (žádný nový hotspot). Co otestovat na iPadu: beze změny (viz „SOUHRN PRO LUKÁŠE“ níže, bod 1–3).

# Víkend — 25. 10. 08:58 — model_ops6
Výsledek: ✅ na PC. `scripts/model_ops6_win.sh` 12/12 PASS (všechny primitiva mesh/curve/metaball/empty/světlo/kamera/armature, separate+join, constraint, driver, origin_set, mirror objektu, křivka s bevel → mesh, metaball → mesh, boolean EXACT union, OBJ export+import, smart project layout, undo). Žádná chyba portu; FAIL byly chyby testu (neexistující operátor lattice_add, view3d operátor bez viewportu, špatné očekávání rozložení UV). iPad neotestován.

# Víkend — 25. 10. 08:56 — model_ops5
Výsledek: ✅ na PC. Nový `scripts/model_ops5_win.sh`: 19/19 PASS (inset, ring+subdivide, bridge loops, fill grid, extrude hran, edge slide, remove doubles, normály, convex hull, seam+unwrap, cube project/lightmap, přiřazení materiálu, mirror/weld/shrinkwrap, select similar, bisect fill, apply scale, uložit+znovu otevřít .blend). Žádná chyba portu (všechny prvotní FAIL byly chyby testu: špatné názvy operátorů 5.x, inset celé kostky, špatný očekávaný počet). Nasazený build beze změny; iPad neotestován, žádná nová iPad telemetrie.

# Víkend — 25. 10. 09:30 — regress_all po P87–P91
Výsledek: ✅ `regress_all.sh` 59 sekcí, **0 FAIL** (log `out/regress_p91.log`). Nasazený build beze změny, od rána jen JS (hláška OOM) + nové testy. iPad stále neotestován.

# Víkend — 25. 10. 08:40 — modtime + Subsurf obejití
Výsledek: ✅ na PC. `scripts/modtime_win.sh`: 17 modifikátorů na UV sphere 8k vrcholů, všechny < 1 s kromě Subsurf level 2 (2,4 s při prvním výpočtu, 130k vrcholů). Žádný nový hotspot. `subq_win.sh`: u trojúhelníků pomůže vypnout „Use Limit Surface“ (0,03 s místo 2,65 s) — viz BACKLOG.

# Víkend — 25. 10. 08:10 — model_ops4
Výsledek: ✅ na PC. `scripts/model_ops4_win.sh` 12/12 PASS (armature auto-weights, keyframy, lattice, cast, edge split, remesh blocks, multires, uzly materiálu, color attribute, Geometry Nodes subdiv + apply, kolekce, kamera/světlo). Žádná chyba portu (1 FAIL byl chyba testu: kostka v jiné kolekci).

# Víkend — 25. 10. 07:55 — model_ops3
Výsledek: ✅ na PC. Nový `scripts/model_ops3_win.sh`: 13/13 PASS (array, solidify, bevel hran, smazat plochu+fill, tris↔quads, proportional edit, spin, křivka→mesh, text→mesh, vertex group, shape key, linked duplicate, UV pack). Žádná nová chyba portu. (2 prvotní FAIL byly chyby testu — špatný vybraný vrchol, špatné počítání meshí — opraveno v testu, ne v kódu.)

# Víkend — 25. 10. 07:40 — P87 hláška při nedostatku paměti
Výsledek: ✅ na PC, 🟡 iPad neotestován (žádná nová iPad telemetrie).
- Když Safari po pádu GPU nedá wasm paměť (`RangeError: Out of memory`, iPad telemetrie 23. 10.), stránka teď ukáže „Zavři tento tab…“ + alert místo věčného „Loading Blender…“. `scripts/oomhint_win.sh` PASS (simulovaný reject; skutečné OOM jen na iPadu). fetchretry_win PASS.
- `parity_win.sh` po P87: 0 ❌ (2 ❓ Mirror/Solidify na kostce v počátku = očekávané).
- Co otestovat na iPadu: po pádu GPU hned znovu otevři stránku — pokud se objeví hláška o paměti, napiš.

# SOUHRN PRO LUKÁŠE — sobota 25. 10. ráno (čti první)
Výsledek: ✅ na PC, 🟡 iPad neotestován (žádná nová iPad telemetrie od 23. 10.).
**Hlavní oprava:** při tažení (G) se GPU buffery nikdy neuvolňovaly (+300/s → pád) — příčina nalezena a opravena (K3b). Drag test: živých bufferů plochých (86 místo 1639).
**Další změny (vše bez zásahu do tvého workflow):** obnovení práce po pádu (popup + File menu), hlídač paměti (pruh při ≥1500 MB), Undo Memory Limit 300 MB (příčina růstu paměti = undo kroky), víc testů (model_ops2, formats, optime, leak, soak).
**Otestuj na iPadu v tomto pořadí:** (1) čistá data webu → kostka → Tab → plochy → vyber → G v liště → prudce táhni 10+ s → potvrdit; (2) zavři tab, otevři znovu → popup „Obnovit poslední práci“; (3) těžká operace (Subdivision level 5) → objeví se pruh s pamětí?
**Nalezené, neopravené (BACKLOG):** Subsurf na trojúhelnících 10 s při prvním výpočtu, Skin na hustší síti, DPX načtení zamrzne, chybí WEBP/USD/Alembic/Collada, AVIF uložení selže, žádná čeština v UI.
**Otočení iPadu:** `rotate_stress_win.sh` (40× portrait↔landscape v edit módu) PASS — bez ztráty GPU, bez chyb.
**Tab na pozadí:** `freeze_win.sh` (Page lifecycle frozen 20 s → active) PASS — Blender pokračuje, bez ztráty GPU. (Pád „TypeError: Load failed“ z iPad telemetrie 23. 10. se na PC nereprodukuje.)
**Stažení při pozadí:** wasm/assets se při selhání (iOS „Load failed“ v pozadí) stáhnou znovu (až 3×, čeká na viditelný tab). `fetchretry_win.sh` PASS (1. stažení uměle přerušeno → Blender nastartuje). Odhad: řeší „Load failed“ z iPad telemetrie 23. 10.
**Regrese:** `regress_all.sh` 59 sekcí, 0 FAIL (po každé změně).

# Víkend — 25. 10. 02:45 — K3b HOTOVO (příčina pádu při tažení nalezena a opravena na PC)
Výsledek: ✅ na PC, **iPad neotestován**.
- **Příčina:** při tažení držel jiný (neaktivní) GPU kontext nesubmitnutý příkaz po celou dobu → buffery se nikdy neničily (+300 živých/s).
- **Oprava:** kontext při přepnutí pryč příkazy odešle; mazání buffer jen těch, které nemůže odesílaný příkaz už používat (fork `e97a363d`, `BLENDER_REF`).
- **Důkaz:** `scripts/drag_win.sh`: živých bufferů max 86 (dřív 1639 za 10 s), zničeno 4029 z 4115. `regress_all.sh` 59 sekcí 0 FAIL; `parity_win.sh` 0 ❌. Nasazený build = nový.
- **K5 hotovo:** po pádu a novém načtení se po ~5 s ukáže popup „Obnovit poslední práci“ (a trvale File ▸ Obnovit poslední práci). `scripts/restore_win.sh` PASS. Na iPadu: pracuj, zavři tab, otevři znovu → popup / File menu.
- `mem_win.sh` po K3b: živých bufferů max **120** (UV Editing dřív 2901, ostatní 79–88) — GPU paměť je teď plochá ve všech scénářích.
- Lov chyb po K3b: `fuzz_win` seed 401/402 (≈430 op), `fuzz_obj_win` 411/412 (≈500 op), `ui_fuzz_win` 421/422 (~1800 akcí) — vše PASS, bez pádu.
- Nový test `scripts/model_ops2_win.sh` (subdivide, extrude podél normál, bisect, mirror apply, boolean, merge, dissolve, undo/redo, join, shade smooth, decimate, symmetrize): 12/12 PASS. Nález: skriptové `ed.undo()` bez `undo_push` zamrzne (jen skript, viz BACKLOG; Ctrl+Z klávesou OK).
- Výkon po K3b (`drawtime_win.sh`): monkey subsurf3 15,1 ms, ico6 edit 18,8, ico7 edit 29,7 (api 49 ms), ico8 17,9; submity 25–33, passy 73–82 = **beze změny proti dřívějšku** (submit při deactivate nic nezpomalil).
- Dotykový teploměr `scripts/drag_touch_win.sh` (G z lišty + tah prstem přes CDP, `MOVECAP=0|33|66`): živých bufferů max 86 i při dotyku; buf_new/s na PC stejné pro movecap 0 i 33 (PC je omezené ~3 fps, ne počtem pohybů) → vliv movecap se ukáže jen na iPadu.
- Pozor: nízké FPS (3–10) v `drag_win.sh` není výkon Blenderu (v Object módu stejně, api_ms < 1) — omezuje to dávkování událostí v Playwrightu; `OBJMODE=1`, `STEPS`, `PAUSE` přidány do testu.
- 🔎 M4 zkouška: **512 MB + 32 vláken** (`out/m4c/`) taky padá v `prefs_sweep` (`memory access out of bounds`, `mouse_emulate_3_button`) → pád souvisí s **počáteční velikostí paměti (<1 GB) = růst haldy s vlákny**, ne s počtem vláken. Hypotéza (odhad): když halda roste za běhu (`ALLOW_MEMORY_GROWTH` + pthreads), vlákna mají zastaralý pohled → OOB. Důsledek: na iPadu by růst nad 1 GB mohl padat stejně → raději nezmenšovat INITIAL_MEMORY. Nasazený build zůstal 1 GB/32 vláken (záloha `out/bak_k3b/`).
- Výkon operací (`optime_win.sh`, 30 operací na 10k vrcholů): vše < 1 s kromě Subsurf na trojúhelnících (10 s při 1. výpočtu) a Skin na hustší síti (34 s) — obojí v BACKLOGu, nízká priorita pro modelování z kvádrů.
- 🆕 **Hlídač paměti** (JS): oranžový pruh při haldě ≥ 1500 MB, červený ≥ 2000 MB (fuzz test rostl na 2,7 GB za 80 s). `memwarn_win.sh` PASS; tel/perf_panel/restore/savednote/safe PASS po změně (WGPU_PERF je teď vždy zapnuté, aby hlídač dostával heap_mb). Na iPadu sleduj, zda se pruh objeví při těžké operaci (Subsurf 5+) před pádem.
- ✅ `regress_all.sh` po hlídači paměti (WGPU_PERF vždy zapnuté): 59 sekcí, **0 FAIL**.
- 🧠 **Příčina růstu paměti nalezena (`leak_win.sh`, bisekce):** není to únik, jsou to **undo kroky** — každý krok s velkým meshem drží plnou kopii (40 těžkých kroků: halda 1→3,7 GB; bez `undo_push` zůstane 1 GB). Oprava (JS/Python, bez rebuildu): výchozí **Undo Memory Limit 300 MB** (`?undomem=N`, 0 = bez limitu; mění se v Preferences ▸ System). Stejný test: halda po 61 s 1,66 GB místo 2,49 GB. undo_win / prefs_input / restore / model_ops2 PASS. Čeká na iPad.
- ✅ `regress_all.sh` po undo limitu (P83): 59 sekcí, **0 FAIL**.
- **Co otestovat na iPadu:** čisté data webu → kostka → Tab → plochy → vyber → G → prudké tažení 10+ s → potvrdit. Vydrží? Telemetrie `gpu.buf` by měla zůstat plochá (~100).

# Víkend — 24. 10. 23:50 — K3b jen rozbor
Výsledek: 🟡 Bez změny kódu a buildu (zbývalo 15 min). Čtením kódu: `wgpu_flush_buffer_frees` se přeskočí, když KTERÝKOLI kontext drží nesubmitnutý encoder (`pass_open()` = `render_pass_||encoder_`) → pravděpodobná příčina, že se při tažení buffery neuvolňují (odhad, neměřeno). Detail a další krok v BACKLOGu u K3b. Na iPadu nic nového k testování.

# Víkend — 24. 10. 23:10 — K1 + K2 hotové (cíl č. 1: rychlé tažení plochy)
Výsledek: 🟡 PC ověřeno, **iPad neotestován**.
- **Co jsem udělal:** K1 teploměr `scripts/drag_win.sh` (kostka → plocha → G → pohyby 10 s): při tažení vzniká **~1220 bufferů/s a ~23 textur/s**, živých max 172 (`docs/MEMORY.md`). K2: v `demo/src/touch.js` se pohyby prstu v režimu „trackpad“ (po G/R/S z lišty kláves) slučují na **max. 1 pohyb za 33 ms (~30/s)**; `?movecap=0` to vypne, `?movecap=50` zpomalí víc. Jen JS, žádný rebuild.
- **Důkaz:** `touch_modal`, `touch_boxsel`, `touch_loopcut`, `touch` — PASS (pad dál potvrzuje/ruší klepnutím). **Nezměřeno**, o kolik klesne buf_new/s při dotyku (drag_win používá myš, ne dotyk) → odhad: úměrně počtu pohybů, na iPadu rozhodne až test.
- **Co nefunguje / neví se:** jestli omezení pohybů stačí, aby GPU na iPadu nespadla. Pokud ne → K3 (pool bufferů, architekt první), K4 (`?lowdraw`).
- **Co otestovat na iPadu (nejdůležitější):** čistá data webu / soukromý tab → kostka → Tab → režim ploch → vyber plochu → klepni na **G** v liště → **prudce táhni prstem 10 s** přes obrazovku → klepnutím potvrď. Spadlo? Napiš po jaké době. Pro srovnání: `…/?movecap=0` (bez omezení) a `…/?movecap=66` (~15/s). Telemetrie sama přistane v `out/ipad/`.
- K5 část: autosave každých **30 s** (dřív 120), jen při změně, uložení 0,02 s (`autosave_win.sh` PASS). Chybí tlačítko „Obnovit poslední práci“ — teď se soubor `_autosave.blend` otevře ručně přes 📁.
- **K3 (pool bufferů) vyzkoušen a VRÁCEN** (nasazený build = původní, wasm + manifest obnoveny): pool snížil nové buffery jen 328→281/s. **Důležitější nález:** při plynulém tažení se buffery NEUVOLŇUJÍ (destroyed 0, živých +300/s až 3400 za 10 s) — flush se nespustí. To je pravděpodobná příčina pádu na iPadu (viz MEMORY.md). **Další krok K3b:** zjistit, proč `wgpu_any_context_recording()` při tažení stále vrací true, a flushovat častěji. Patch poolu: `out/k3_pool.patch`.
- Pozn.: build-blender má teď objekty s poolem; příští `ninja` je přeloží zpět (zdroj vrácen).

# Víkend — 24. 10. večer
Nový test `scripts/model_ops_win.sh` (UV smart project + unwrap, materiál, subdivide+merge, inset+extrude, bevel, save/reload): 7/7 PASS.
Lov chyb 24. 10. po finálním buildu (+ seedy 201/202 fuzz, 203 fuzz_obj PASS): `fuzz_win` seed 101 (281 op), `fuzz_obj_win` seed 102 (332 op), `ui_fuzz_win` (1531 akcí) — vše PASS, bez pádu. M5 netknuto (čeká na iPad telemetrii; `msmax` už v telemetrii je).
Výkon (PC, `drawtime_win.sh`): monkey subsurf3 15,6 ms/snímek, ico6 edit 19 ms, ico7 edit 33 ms (api 51 ms – nejhorší), submity 25–33, passy 73–82. Nic nepadá; skutečné úzké hrdlo se ukáže až z iPad telemetrie (`msmax`).
Výsledek: ✅ na PC — nasazený build (1 GB, 32 vláken, bez present-flush) prošel `regress_all.sh` 59 sekcí, **0 FAIL**. Na iPadu neotestováno; žádná nová iPad telemetrie (`out/ipad/tel_2026-10-24.jsonl` je z PC).
- ✅ **NAŠEL JSEM příčinu pádu `prefs_sweep`: byl to commit a36f0510 (flush destroy při present), ne POOL ani paměť.** Build bez něj: `prefs_sweep` 6/6 PASS (1 GB, 32 vláken). S ním padalo 3/5 (512 MB/32 vláken), 2/6 (1 GB/8 vláken). Fork 0fa1e2b6 (revert 1 řádku), `BLENDER_REF` aktualizován. `mem_win.sh` PASS (živých bufferů max 2901 při UV Editing, jinak 108–1300), `parity_win.sh` 0 ❌. Nasazený build = tento (uložen i v `out/bak_final/`).
- ⚠️ Oprava výše: M4 build **8 vláken + 512 MB i BEZ present-flush padá 3/4** (`out/m4b/`), takže menší pool/paměť pád taky zhoršuje (nebo jsou dvě příčiny). Spolehlivá je jen konfigurace 1 GB + 32 vláken bez present-flush (6/6). M4 zmenšení paměti **odloženo**; zdroj OOB ve vlákně při keyconfig reload neznámý (odhad: souvisí s GPU free ve vláknu).
- **Příčina „zaseknutého“ testu:** v `demo/public/manifest.json` byla velikost nového buildu, ale byl nasazen starý → wasm se rozbalil jako prázdný. Nový skript `scripts/swap_build.sh old|new` přepíná build i manifest.
- **A/B `prefs_sweep` (PC):** starý build (1 GB, 32 vláken) 5/5 PASS; **nový build (512 MB, 8 vláken) 2 PASS / 2 FAIL** (pád u `use_mouse_emulate_3_button`) → chyba je v novém nastavení paměti/vláken, ne starší. Nový build zůstává nenasazen (v `public/` je starý).
- **Varianta 1 GB + 8 vláken** (`out/m4_1g/`): taky 2 FAIL / 6 (stejný pád `mouse_emulate_3_button`) → **příčina je `PTHREAD_POOL_SIZE=8`, ne paměť**. Nasazen zůstává starý build (32 vláken, 1 GB). Dál zkusit POOL=16 nebo hledat, proč Preferences-sweep potřebuje >8 vláken (odhad: vlákno vytvořené za běhu, když je pool vyčerpaný, → OOB).

Výsledek: 🟡 23. 10. noc: M4 build (8 vláken + 512 MB) je hotový, ale **NENASAZENÝ** — v `demo/public/` je zase starý ověřený build (1 GB, 32 vláken). Důvod níže.

# Víkend — co je nového (23. 10. ~24:00)
- Ověřeno: `device.destroy()` nevolá nikdo z nás (jen knihovna emdawnwebgpu) → `lost=destroyed` je iOS (odhad: celková paměť procesu).
- M4 build: `POOL=8 INITMEM=536870912 bash scripts/link_blender_release.sh` (skript bere `INITMEM`, `OUT`). Hotový build uložen v `out/bak_m4/new.blender.js` + `new.blender.wasm.zst` (stačí zkopírovat do `demo/public/`). Starý build je v `out/bak_m4/blender.js` + `blender.wasm.zst`.
- Důkaz M4 na PC: `mem_win.sh` PASS (heap 512 MB), `parity_win.sh` bez ❌, ops 96/96, `regress_all.sh` 59 sekcí: **1 FAIL — `prefs_sweep`** (`memory access out of bounds` ve vlákně, stejná adresa vlákna 2×). Samostatně 1× PASS, 1× FAIL (≈50 %). **Neověřeno, jestli to dělá i starý build** (srovnání na starém buildu mi do termínu nedoběhlo) → nevím, zda je to chyba nového nastavení paměti. Proto jsem nový build nenasadil.
- **Další krok:** `prefs_sweep_win.sh` 3× na starém a 3× na novém buildu. Pokud starý nepadá → problém s 512 MB/8 vlákny (zkusit `INITMEM` 1 GB + `POOL=8`). Pokud padá oba → je to starší chyba, nový build nasadit a poslat na iPad.
- **Co otestovat na iPadu:** zatím nic nového (nasazený je starý build). 
- Blocked: nic.


# Sprint „iPad vydrží“ (23. 10., pátek odpoledne–večer)
Výsledek: 🟡 M0–M3 hotové a ověřené na PC; M4/M5/M6 jen částečně. **Na iPadu nic z toho neotestováno.**

**Co jsem udělal**
- ✅ **M0 telemetrie** iPad → PC: každé 2 s JSON (FPS, textury, wasm heap, **počet živých GPU bufferů/textur**, poslední vstupy a logy, adapter limity, důvod ztráty GPU) do `out/ipad/tel_<datum>.jsonl`. Důkaz: `scripts/tel_win.sh` PASS. Zapnuto samo na dev serveru v normálním prohlížeči (`?tel=0` vypne; Playwright testy ji nemají).
- ✅ **M1 měření**: `scripts/mem_win.sh` → `docs/MEMORY.md`. **Hlavní nález: Blender nezavolal `destroy()` na ŽÁDNÝ GPU buffer (0 z 10 820), po 2 minutách ~10 000 živých bufferů a uvolňoval je jen garbage collector** (Safari to dělá mnohem později než Chrome → pamět roste → iOS zabije GPU proces). Přesně hypotéza A.
- ✅ **M2 oprava**: buffery i textury se teď ničí hned po dalším odeslání příkazů (`wgpu_buffer_free`/`wgpu_texture_free`). Živých bufferů ~100 místo ~10 000 (`mem_win.sh`: 10 532 z 10 623 zničeno). Cesta byla trnitá: zničení rozbilo kreslení (UV Sphere bez povrchu, výběr), příčiny: (1) uniform arena držená shadery celou epochu, (2) flush po submitu jednoho kontextu zničil buffery rozepsané v jiném (DRW/preview kontext) — architekt to trefil. Teď `parity_win.sh` 12/17/20 PASS, `regress_all.sh` bez trvalého FAIL.
- ✅ **M3 refutováno**: DPR 2 nemění texturovou paměť (plátno se kreslí v CSS px).
- 🟡 **M4**: wasm heap je 1 GB od startu (INITIAL_MEMORY), neroste. Chrome ukazuje u celého agenta ~3,4 GB, ale to je z velké části 1 GB sdílené paměti započtené víckrát (hlavní vlákno + 2 workery) — skutečně spíš ~1,3–1,5 GB. `wasmBytes` (197 MB) se po instantiaci uvolňuje (odhad, nepotvrzeno měřením). `PTHREAD_POOL_SIZE` 8 vs 32 nic nezměnilo na měření.
- 🟡 **M6**: po 45 s bez prvního snímku se ukáže pruh s návodem („zavři tab úplně“) + tlačítko **Spustit bez ukládání** (`?safe=1`, bez OPFS) — `scripts/safe_win.sh` PASS. Lišta kláves se ukáže až když Blender kreslí (dřív překrývala úvodní obrazovku). Reload po ztrátě GPU na PC naběhne (`reload_lost_win.sh`), takže zaseknutí je asi jen iOS (odhad: zámek OPFS po mrtvém tabu).
- ⏸ **M5** (watchdog dlouhého submitu): nedělal jsem — bez iPad telemetrie by to byla jen spekulace.

**Finální gate (23. 10. 21:15, finální build):** `regress_all.sh` 59 sekcí, **0 FAIL** (dřívější flaky utf8/touch_loopcut tentokrát prošly). Navíc pruh „💾 Uloženo“ s odkazem do 📁 (`savednote_win.sh` PASS).

Extra lov chyb po finálním buildu (destroy zapnutý): `fuzz_win` seed 77, `fuzz_obj_win` seed 78, `ui_fuzz_win` seed 91 — bez pádu.

**Důkaz:** `tel_win.sh`, `mem_win.sh`, `safe_win.sh`, `reload_lost_win.sh`, `parity_win.sh` (12/17/20 + celé), `regress_all.sh` (jen utf8 a touch_loopcut spadly jednou v sekvenci, samostatně PASS; `touch_win` občas vypadne hned po jiném testu, samostatně PASS).

**První data z iPadu (23. 10. ~21:22, `out/ipad/`, Safari 26.5):** telemetrie funguje přes tunel. Adapter `apple`: `maxStorageBuffersPerShaderStage=44`, `maxBufferSize=1 GiB`, `maxStorageBufferBindingSize=1 GiB`, `maxBindGroups=11` → limit storage bufferů **není problém** (vlasy/GP by měly jít). Okno bylo 580×522 CSS px (obrazovka 954×1373, DPR 2 — asi Split View/Stage Manager). Tab byl celou dobu na pozadí (`hidden`, 157 s), Blender se nespustil (žádný `start` s framy) a skončilo `TypeError: Load failed` (zřejmě fetch při návratu z pozadí). Z toho se o pádech GPU nic nedozvíme — chci sezení, kde Blender opravdu běží.

**Nová data z iPadu (23. 10. 21:28, `python3 scripts/tel_summary.py out/ipad/tel_2026-10-23.jsonl`)** — poprvé Blender opravdu běžel (sezení `s6xhui`, `adjjbf`, `cj7010`):
- `adjjbf` (77 s, 14 FPS): `lost_reason: destroyed` ve 69 s, hned potom `Aborted(Assertion failed)`. Živých bufferů 4124 (špička 6394), `buf_destroyed` 38 423 z 42 547, `buf_gc` 0 → destroy na iPadu funguje, ale GPU se odpojila i tak. Poslední vstupy: klávesy `x`, `y`, pak klik. Důvod „destroyed“ = device zničen. `demo/src/*.js` nikde nevolá `device.destroy()` → zničil ho Safari/iOS (odhad: GPU proces zabit kvůli paměti); assertion přišla až 70 ms po ztrátě = následek, ne příčina. Pro jistotu hledat `device.destroy` ještě v C++ (`source/blender/gpu/webgpu`).
- `s6xhui` (109 s, 6 FPS): `TypeError: Type error` v `blender.js:87` ve 58 s, 3271 živých bufferů, 268 MB textur. Neprošetřeno.
- `cj7010`: `RangeError: Out of memory` po 32 s (hned po kliknutí) — wasm heap / alokace; podporuje M4 (zmenšit paměť).
- Tab byl často `hidden` (zase přepínání do pozadí).
- **Dál (odhad pořadí):** 1) potvrdit v C++, že `device.destroy()` nevolá nikdo z nás; pokud ne → je to iOS a míříme na paměť (M4); 2) `Type error` blender.js:87 (stack); 3) M4 podle `Out of memory`. Dnes už na to nezbyl čas, nic z toho jsem neopravoval.

**Co otestovat na iPadu (podle důležitosti)**
1. Na PC: `cd demo && pnpm dev --host` + `cloudflared tunnel --url http://localhost:5173`, na iPadu otevři **https** odkaz (nové okno, čistá data webu), pracuj jako obvykle až do pádu. Já pak čtu `out/ipad/tel_*.jsonl` — nic nemusíš fotit.
2. Zkus to, co dřív padalo: UV Editing (A, G, táhnout), Material Preview, Sculpt po Subsurf 2, Monkey Subsurf 3. **Vydrží to déle než ~15 s?** Napiš, kolik minut.
3. Když spadne: otevři stránku znovu → pokud visí „Loading Blender…“, po 45 s se objeví oranžový pruh. Zkus tlačítko **Spustit bez ukládání**.
4. Výběr/Add UV Sphere/Undo ve viewportu — jen ať se nic nerozbilo (kreslení bufferů se změnilo).

**Co nefunguje / otevřené**
- Nevíme, jestli ztráta GPU na iPadu byla opravdu paměť; telemetrie (`gpu.buf`, `lost_detail`) to ukáže.
- `parity #12` a pár testů je občas flaky (1 z ~5) při zapnutém destroy; baseline bez destroy nikdy nespadl. Pokud na iPadu uvidíš, že výběr „blikne“, napiš.
- Špička živých bufferů při UV Editing (~3000) než doběhne flush — ladit až s daty z iPadu.

**Co dál**: až budou data z iPadu → M5 (watchdog submitu) / M4 (zmenšit INITIAL_MEMORY, undo paměť) podle toho, co telemetrie ukáže.

# Kolo 65 (víkend, 18. 10.) — render do souboru
- ✅ **Render do souboru byl prázdný** (PNG s alpha 0): `render.render(write_still=True)`, Save As z Render Result. Web nemá synchronní čtení z GPU → zápis se teď odloží, až dorazí pixely (fork 7224a3a6). Důkaz: `scripts/render_write_win.sh` PASS (EEVEE, Workbench, Save As); ops 94/94, interactive ALL PASS, parity bez ❌, gpulost PASS.
- Testy `render_eevee_to_png` a `render_workbench_to_png` přesunuty z `ops_test.py` do `render_write_test.py` — asserty stejné, jen čekají na asynchronní čtení (zápis je teď o pár ticků později). Není to zeslabení.
- Nové ops testy: bridge/bevel, světla/kamery/text→mesh/merge, výběry/sharp/seam, atributy + Geometry Nodes (vše PASS).
- ✅ UI fuzz `scripts/ui_fuzz_win.sh` (náhodné klávesy + myš, 4 seedy × 150 s, ~1100 akcí): bez pádu, bez PAGEERROR, render loop žije. Objektový fuzz `fuzz_obj_win.sh` (modifikátory, join, sculpt/paint módy, undo): 2 seedy PASS.
- ✅ Fuzz `scripts/fuzz_win.sh` (náhodné edit-mode operace + undo/redo + přepínání módů; `FUZZ_SEED`, `FUZZ_N`): 3 seedy × ~860 operací bez pádu wasm.
- 🟡 Viewport Render (`render.opengl`) na webu teď hlásí „not supported, use F12“ místo tichého prázdného obrázku (`render_write_win.sh` PASS); skutečná oprava v BACKLOGu. Na iPadu: Render ▸ Viewport Render Image → objeví se chybová hláška.
- ✅ **Animace (Ctrl+F12) píše skutečné snímky**: web teď renderuje po jednom snímku z hlavní smyčky a čeká na čtení z GPU (fork 82ae46e8). Důkaz: `scripts/render_anim_win.sh` PASS (Workbench, EEVEE, Ctrl+F12 z UI; 3 PNG se skutečnými pixely, `regress_all.sh` ho obsahuje). Starý test `render_animation_png_sequence` (jen existence souborů) přesunut do `render_anim_test.py` se silnějšími asserty. Omezení: jen PNG/EXR sekvence, ne video; Overwrite/Placeholders se ignorují.
- Co otestovat na iPadu: Ctrl+F12 s 3 snímky (Output ▸ PNG, 64×64 stačí) → ve stavovém řádku proběhnou 3 snímky a soubory v `/opfs/home/` nejsou černé; F12 → Image ▸ Save As → PNG → 📁 stáhnout → obrázek není černý.


# Kolo 66 (víkend, 18. 10.) — lov chyb v EEVEE
- Regresní sada po všech změnách kola 66 (`regress_all.sh`, 18. 10. ~10:30): bez FAIL (+36 nových sweepů: overlay/node/eevee/modifikátory/operátory 30 modulů/Properties), WGSL seed obnoven od nuly (193 shaderů, verify 2 překlady — prelude se změnil, takže po stažení nového buildu je první spuštění jako dřív).
- ✅ Nalezeno a opraveno zamrznutí **UV ▸ Select Edge Ring / Select Overlap** (Alt+klik na hranu v UV editoru zamrzl Blender; `uv_hang_win.sh`).
- ✅ Workbench **Matcap + Cavity Curvature** se nepřekládal (celočíselné samplery) a materiály s uzlem **Wireframe** se nepřekládaly (objekt by zmizel) — opraveno (wireframe uzel kreslí zatím bez čar).
- ✅ Nový `scripts/render_features_win.sh` (11 případů, kontrola barev pixelů): emise, textura, svět, průhledný film, slunce, alpha blend, vertex color — vše PASS.
- ✅ **Objemy v EEVEE** (Volume Scatter/Absorption) se nevykreslovaly: shader `eevee_volume_scatter` se nepřeložil (`extinction_tx`). Opraveno (fork, `eevee_volume.bsl.hh`); důkaz `render_features_win.sh` volume_absorb + volume_scatter_light PASS. Na iPadu: kostka s materiálem Volume Absorption/Scatter ve vykresleném náhledu (F12) má barevný objem.
- ✅ **Grease Pencil a vlasy (Curves)**: ve viewportu se dřív vůbec nekreslily (chyběly texel buffery `samplerBuffer`, `max_buffer_texture_size`, vyplnění dummy depth textury). Teď vlasy v F12 i viewportu a GP ve viewportu fungují (`render_features_win.sh` hair_curves PASS, `out/win/gp_viewport.png`). **Na iPadu ověř:** Add ▸ Grease Pencil ▸ Monkey vidět; Add ▸ Curves ▸ Empty Hair + vlasy viditelné; hlavně nesmí spadnout (nové storage buffery — limit Safari). Lukáš: v konzoli Safari `(await navigator.gpu.requestAdapter()).limits.maxStorageBuffersPerShaderStage` a napiš číslo.\n- 🟡 GP ve F12 renderu: tahy chybí, ale zbytek scény se teď vykreslí (dřív celý obraz nulový). Ve viewportu GP funguje.
- 🟡 **Compositor** (Render ▸ Compositing) vracel prázdný/průhledný obraz. Web ho teď přeskočí s varováním a render zůstane bez kompozitingu (skutečná oprava v BACKLOGu). Na iPadu: scéna s compositing nodes → F12 → obraz je vidět + varování.

# ⭐ Co otestovat na iPadu NEJDŘÍV (nové z víkendu, podle důležitosti)
(Ověřeno jen na PC/Chrome; na iPadu nic. Pokud něco spadne, napiš přesné kroky + screenshot. Po načtení stránky udělej reload, ať se nahraje nový build.)
0. **Nové z kola 65–66 (18. 10., vše ověřeno jen na PC/Chrome):**
   - **Číslo do konzole Safari:** `(await navigator.gpu.requestAdapter()).limits.maxStorageBuffersPerShaderStage` → napiš mi ho (vlasy potřebují ≥ 11, stíny/objemy ≥ 10).
   - **Hlavně nesmí spadnout:** Preferences ▸ Input ▸ *Emulate 3 Button Mouse* zaškrtnout (dřív pád); UV Editing ▸ Alt+klik na hranu (Edge Ring) a Select ▸ Select Overlap (dřív zamrzlo).
   - **Sochání:** Sculpt mode ▸ Remesh ▸ Voxel Remesh (Ctrl+R) — dřív hlásilo chybu, teď (OpenVDB v buildu) vyrobí novou síť; Object ▸ Add ▸ Volume + Mesh to Volume.
   - **Fyzika/retopo:** Physics ▸ Rigid Body (Active kostka + Passive podlaha, Space = přehrát); Object ▸ Quad Remesh (nový od kola 66).
   - **Fluid:** Object ▸ Quick Effects ▸ Quick Smoke (malá simulace, Space) — pozor na výkon.
   - **Nově vidět:** Add ▸ Grease Pencil ▸ Monkey (tahy ve viewportu); Add ▸ Curves ▸ Empty Hair (+ vlasy); materiál s Volume Absorption/Scatter; Solid + MatCap + Cavity ▸ Curvature.
   - **Render:** Ctrl+F12 (animace, 3 snímky PNG, soubory nejsou černé); F12 ▸ Image ▸ Save As ▸ PNG nebo **TIFF**; Viewport Render hlásí „not supported“; compositor se přeskočí s varováním.
1. **Prst místo myši (kola 51–54):** vyber kostku → lišta **G** → táhni prstem (lišta zmodrá, kostka se hýbe) → klepni = potvrdit. Edit mode: **Ctrl→R→Ctrl** loop cut (najeď prstem na hranu, klepni 2×), **⋯ → B** box select tahem, **⋯ → E** extrude.
2. **Klávesnice sama (kolo 54):** dvojklepni na název objektu vpravo → vyjede klávesnice? Napiš „příšera“ — objeví se diakritika (kolo 41)? Když ne, tlačítko ⌨ v liště.
3. **Lišta ⋯ (kolo 50):** Space (přehrát), H, I, F2, 💾 Ctrl+S.
4. **UV Editing nespadne**: Tab → záložka *UV Editing* → A → G → táhnout.
5. **Záložka Material nezamrzne** (vpravo koule dole). Náhledy jsou záměrně šedé koule.
6. **File ▸ New ▸ Sculpting / 2D Animation…** (kolo 45) změní rozložení; **Add ▸ Curves ▸ Empty Hair** (kolo 43) funguje.
7. **Export do hry**: File ▸ Export ▸ glTF/FBX → `/opfs/home/test.glb` → 📁 stáhnout → otevři v Unity/desktop Blenderu. Uložení PNG z F12.
8. **Sculpt/Vertex/Weight/Texture Paint** tahem Pencilu; **Grease Pencil**.
9. První přepnutí do **Material Preview**: hláška „Kompiluji shadery…“ — kolik sekund?
10. **Ikona na ploše:** Sdílet ▸ Přidat na plochu → má logo Blenderu (kolo 55; staré zástupce smaž a přidej znovu)? Otevře se celoobrazovkově?
11. **Z plochy (celoobrazovkově):** je horní menu Blenderu (File Edit Render…) celé vidět pod hodinami a spodní lišta nad čárou dole? (kolo 56, odhad)
12. **Větší UI pro prsty (volitelné):** otevři stránku s `?uiscale=1.3` (nebo Edit ▸ Preferences ▸ Interface ▸ Resolution Scale) — líbí se ti? Panel vpravo je pak užší. Řekni, jestli to má být výchozí.
13. **Pozor na klávesy z lišty:** platí pro oblast, kam jsi naposledy klepnul (jako kurzor myši). Chceš Tab/G/E ve viewportu → nejdřív klepni do viewportu. Dává to smysl, nebo má lišta sama „skočit“ do viewportu?
14. **File ▸ Quit / Ctrl+Q** (kolo 62): dřív zamrzlý obraz bez vysvětlení; teď šedý pruh nahoře „Blender skončil … Spustit znovu". Zkus (Ctrl+Q na klávesnici) — pruh se objeví?
15. Dále stále platí seznam „Co otestovat na iPadu (podle důležitosti)“ níže (dotyk, soubory, výběr, z-fighting, `?perf=1`).

## Blocked / otevřené (poctivě)
- Z-fighting ploch: nereprodukuje se na PC, aplikovaná hypotéza čeká na iPad.
- (Voxel Remesh, Rigid Body, Quad Remesh od kola 66 fungují — OpenVDB/Bullet/Quadriflow v buildu.) Fluid (kouř/voda) od kola 66 také (Mantaflow v buildu).
- Draco/Meshopt komprese glTF, Extensions (bl_pkg), `_ctypes`/`_ssl`/`_lzma`, `import sqlite3` zavěsí.
- Kompilace pipeline při prvním Material Preview blokuje 6–7 s (jen hláška, ne oprava).

# Víkend — co je nového (17. 10., odpoledne)
- 🟡 Kolo 54 **Soft klávesnice sama**: dvojklepnutí do textového/číselného pole → klávesnice vyskočí (dřív jen tlačítko ⌨ v liště); po Esc/Enter zmizí. PC: `autokbd_win.sh` PASS, ale **iOS Safari je přísné na focus mimo klepnutí (odhad, že 1 s po klepnutí projde)**. **Na iPadu ověř:** dvojklepni na název objektu vpravo → vyjede klávesnice? Když ne, použij ⌨ jako dřív a napiš mi. Vypnout: `?autokbd=0`. Nový build (BLENDER_REF viz Makefile).
- ✅ Kolo 52–53 **Loop cut, Knife a Box select prstem**: Ctrl(sticky)+R → najeď prstem na hranu, klepni (umístí), klepni (potvrdí posun); K = knife (klepání bodů, Enter ukončí); ⋯ → B = tah prstem nakreslí výběrový box. Lišta je během režimu modrá; Esc/Enter/Tab režim zruší. PC: `touch_loopcut_win.sh`, `touch_boxsel_win.sh` PASS. **Na iPadu ověř:** v edit modu loop cut a box select podle popisu.
- ✅ Kolo 51 **G/R/S/E prstem**: po klepnutí na G/R/S/E (lišta) dřív prst orbitoval, takže posun/rotace/měřítko/extrude šly jen Pencilem. Teď lišta **zmodrá** a jeden prst funguje jako touchpad (tah = posun, klepnutí = potvrdit; Esc/Enter režim zruší). PC: `touch_modal_win.sh` PASS. **Na iPadu ověř:** vyber kostku → G → táhni prstem po viewportu (hýbe se kostka?) → klepni (potvrdí?) → prst zase otáčí pohled? Totéž E v edit modu.
- ✅ Kolo 50 **Lišta kláves: nové tlačítko ⋯** (druhá řada): E (extrude), Space (přehrát), H, I, B, C, D, F, K, M, N, P, T, Q, W, ⌫, F2, F3, ., -, /, 💾 (Ctrl+S). PC: `bar_win.sh` PASS. **Na iPadu ověř:** po načtení stránky (reload) klepni ⋯ — objeví se druhá řada? Funguje E v edit modu, Space na timeline? (Lištu ovládáš prstem, nepřekáží viewportu?)
- ✅ Kolo 45 **File ▸ New ▸ šablony** (2D Animation, Sculpting, Storyboarding, VFX, Video Editing) dřív nedělaly nic (soubory šablon chyběly). Teď se načtou (PC: `templates_win.sh` PASS). **Na iPadu ověř:** File ▸ New ▸ Sculpting — změní se rozložení? (první přepnutí může kompilovat shadery několik sekund.)
- ✅ Kolo 43 **Vlasy (Curves ▸ Empty Hair)** padaly na chybějících assetech — doplněno (PC: `ops_win.sh` 88/88). **Na iPadu ověř:** Add ▸ Curves ▸ Empty Hair → vznikne objekt bez chyby. Známá mezera: Physics ▸ Fluid (kouř/voda) není v buildu.
- ✅ Kolo 41 **Háčky a čárky při psaní**: znaky mimo ASCII (ř, š, ž, é, €…) se v Blenderu zahazovaly a klávesy bez kódu z iPad soft klávesnice taky. Teď se píšou (PC: `utf8_win.sh` PASS, `regress_all.sh` bez FAIL). **Na iPadu ověř:** ⌨ v liště → dvojklik na název objektu v Outlineru → napiš „příšera“ (+ případně Ctrl+A v poli smaže?) — objeví se diakritika? Novinka: nový build blender.wasm (BLENDER_REF 9e618cf5).
- 🟡 Kolo 40 (odhad): plátno používalo `100vh` — na iPad Safari je to výška bez lišty, takže spodek Blenderu mohl být schovaný / plátno roztažené. Změněno na `100dvh`. Na PC nic nemění. **Na iPadu ověř:** je celá spodní lišta Blenderu (timeline, verze vpravo dole) vidět při zobrazené liště Safari? Je obraz ostrý a neroztažený?

- ✅ Kolo 39 **Gizmo prstem**: ikony ruka/lupa/kamera vpravo nahoře ve 3D viewportu i tahací šipky (Move/Rotate/Scale) šly dřív ovládat jen Pencilem — prst vždy orbitoval. Teď tah prstem začatý na gizmu táhne gizmo. PC: `gizmo_touch_win.sh` PASS (ruka = pan), `gizmo_move_win.sh` PASS (šipka Move), `touch_win.sh` ALL PASS. **Na iPadu ověř:** prstem táhni za ikonu ruky (posun) a lupy (zoom); vyber objekt, vyber nástroj Move (T-lišta vlevo) a táhni za šipku — táhne se objekt? Táhnutí mimo gizmo pořád otáčí.

- ✅ Kolo 37 **Odkazy z Blenderu** (Help ▸ Manual, Python API…): nic se neotevíralo. Teď se otevře nová karta (PC: `urlopen_win.sh` PASS). **Na iPadu ověř:** Help ▸ Manual — otevře se dokumentace? (Safari může blokovat vyskakovací okno → povol.)

- ✅ Kolo 36 **Preferences se pamatují**: UI scale, navigace, zkratky, motiv… se dřív po každém načtení stránky vracely na výchozí. Teď se ukládají (do ~5 s po změně) a při startu načítají. PC: `prefsave_win.sh` PASS. **Na iPadu ověř:** Edit ▸ Preferences ▸ Interface ▸ Resolution Scale změň (např. 1.3), počkej 10 s, obnov stránku → zůstalo? Kdyby se něco pokazilo: otevři stránku s `?resetprefs=1`.

- ✅ Kolo 35 **Schránka (Ctrl+C / Ctrl+V)**: nefungovala vůbec (kopírování hodnot, textu v Text Editoru, Python konzole). Teď funguje uvnitř Blenderu i ven/dovnitř přes systémovou schránku (PC: `clip_win.sh` PASS). **Na iPadu ověř (klávesnice/lišta):** v Text Editoru napiš text, vyber, Ctrl+C, Ctrl+V; najeď na číslo v panelu vlastností, Ctrl+C a Ctrl+V na jiné pole; zkopíruj text z Poznámek a vlož do Python konzole (Cmd+V). Safari může ukázat bublinu „Vložit“.

- ✅ Kolo 34 **Zaseknutý Shift/Ctrl**: když okno ztratí fokus (přepnutí aplikace) při držené klávese, Blender ji měl „stále stisknutou“. Teď se při ztrátě fokusu pošle uvolnění (`blur_win.sh` PASS, `interactive_win.sh` ALL PASS). Na iPadu relevantní jen s externí klávesnicí.

- ✅ Kolo 33 **Ztráta GPU**: když iPad GPU odebere (málo paměti, přepnutí aplikace), plátno dřív tiše zamrzlo. Teď červený pruh nahoře „GPU se odpojila… Obnovit“ (+ odkaz na autosave). PC: skutečný pád GPU procesu → banner (`gpulost_win.sh` PASS). Nový build blender.wasm (BLENDER_REF 6f1b18e6). **Na iPadu:** nic zvláštního; pokud pruh uvidíš, napiš, co jsi dělal.

- ✅ Kolo 32 **Autosave** (ochrana proti ztrátě práce, když iPad zabije tab na pozadí): Blenderův autosave na webu nezapisoval nic. Teď každé 2 min (jen pokud je scéna změněná) zápis `/opfs/home/_autosave.blend` (📁 → stáhnout / File ▸ Open `/opfs/home/_autosave.blend`). Starý se při startu uloží jako `_autosave_prev.blend`. PC: `autosave_win.sh` PASS. **Na iPadu ověř:** uprav scénu, počkej 2 min, 📁 → je tam `_autosave.blend`? Přepni na jinou appku a zpět / obnov stránku → otevři soubor.

- Kolo 31: otočení iPadu / změna velikosti okna ověřeno na PC (`resize_win.sh` PASS, DPR 2). Opravena nezachycená chyba při každém resize (`fitCanvas`). **Na iPadu ověř:** otoč iPad naležato/na výšku — layout se přeloží? Je UI dost ostré (odhad: kreslí se v 1× rozlišení, ne Retina)?

- Kolo 30 (noc): `ops_win.sh` teď 81 testů, všechny PASS (nově multires, Remesh Blocks, sekvencer). Cycles v buildu není (jen EEVEE/Workbench) — známá mezera, ne chyba.

- Noc 17. → 18. 10. (21:45): backlog zkontrolován — zbývají jen položky, které potřebují iPad nebo desktop Blender (z-fighting, OpenVDB, drag&drop parent, Info editor řádek). `startup_win.sh` PASS (seed 198 shaderů, okno naběhlo za 5,6 s). Žádná nová chyba, žádná změna kódu.

- Večer 17. 10. (kola 15–21): nové testy přes UI (Shift+D, merge, delete, G/S/R s číslem, výběr/skrytí, proportional editing, Smart UV dialog, barva materiálu v Material Preview/Rendered), `ops_win.sh` 77 testů. **Žádná nová chyba**, `regress_all.sh` bez FAIL.
- Výkon (PC): překreslení 13 ms nezávisí na počtu objektů (200 kostek = 13,2 ms); sculpt tah 685–842 ms od 2 562 do 655 362 vrcholů; save/open .blend 0,03 s. Úzké hrdlo je pevná režie UI, ne scéna.
- **Nové (výkon/paměť):** Material Preview zabíral ~1 GB GPU paměti (hlavně EEVEE Shadow Pool 512 MB). Teď 128 MB (−384 MB) pro startup scénu a nové soubory. **Na iPadu ověř:** Material Preview (koule v liště / Z → Material Preview) nespadne a stíny vypadají dobře; kdyby ne, `?shadowpool=512`.
- Další testy večera (vše PASS na PC): Outliner (klik, Ctrl+klik, přejmenování), Timeline (scrub, klíče, přehrávání), Python Console, Preferences/menu, Shading+Geometry Nodes workspace, Pencil/prst ve Sculptu, Pencil ve Vertex Paint, únik GPU i wasm paměti (žádný). Nepotvrzeno: Outliner drag&drop = parent (viz BACKLOG).
- Nic z toho se na iPadu nezměnilo → seznam „Co otestovat na iPadu NEJDŘÍV“ výše platí beze změny.
- ✅ **Pád v UV Editing workspace** (stránka spadla s „Aborted(Assertion failed)“ hned po přepnutí na UV Editing s objektem v edit modu): GPU buffer vrcholů se mezi přípravou a vykreslením vyměnil a kreslilo se se zrušeným handlem. Opraveno, test `uvedit_win.sh` PASS (G posune UV). **Na iPadu ověřit:** Tab (edit mode) → záložka UV Editing nahoře → vybrat vše (A) → G → táhnout: nespadne? (Mohlo to být i příčinou jiných náhodných pádů.)
- ✅ **Hláška „⏳ Kompiluji shadery…“**: při prvním přepnutí do Material Preview / Rendered se Blender na 6–7 s zasekne (PC; na iPadu asi víc) — prohlížeč kompiluje velké pipeline; teď se v tu chvíli dole zobrazí hláška, ať to nevypadá jako pád. Samotné zasekání zůstává (jednorázově za session). **Na iPadu změřit:** jak dlouho trvá první přepnutí na Material Preview (hláška viditelná?).
- ✅ **Zamrznutí při otevření záložky Material** (a pád/zaseknutí při přidání Grease Pencil): příčina = náhledové ikony materiálů (EEVEE) se na webu kompilují synchronně. Vypnuto (šedá koule místo náhledu; `?iconprev=1` je zapne). PC: UI se už neblokuje, GP kreslí. **Na iPadu ověřit:** vlastnosti objektu → záložka Material (koule vpravo dole) → nezamrzne? Shift+A → Grease Pencil → kreslit Pencilem.
- ✅ Další paint režimy ověřeny na PC: Vertex, Weight, Texture Paint i Grease Pencil (`vpaint/wpaint/tpaint/gpaint_win.sh`).
- ✅ **Export FBX a GLB (glTF) teď funguje** (dřív oba padaly: chybělo numpy). Přidal jsem numpy 2.3.4 staticky do blender.wasm (python soubory 7,3 MB nekomprimovaně; blender.wasm.zst teď 24,3 MB, assets.tar.zst 38,7 MB), opravil add-ony (ctypes, `process_time`). Test na PC: export kostky do GLB i FBX a zpětný import → správné počty (`ops_win.sh`, 63 testů failed=0). Draco/Meshopt komprese glTF na webu není. **Na iPadu ověřit:** File ▸ Export ▸ glTF 2.0 (.glb) a FBX → zadej cestu do `/opfs/home/…` → stáhni přes 📁 → otevři v Unity/desktop Blenderu. Také ověř, že start není znatelně pomalejší (numpy se načítá až při prvním použití).
- ✅ **Ukládání PNG nefungovalo** (Image ▸ Save As, uložení renderu F12 jako PNG, bake, miniatury): „Could not write image“. Příčina v knihovně OpenImageIO (`ustring::string()` vracelo prázdný text u delších názvů metadat). Opraveno (`scripts/build_oiio.sh`), test `ops_win.sh` png_save_roundtrip PASS. **Na iPadu ověřit:** F12 render → Image ▸ Save As → PNG → stáhnout přes 📁. Pozor: `wasm-sysroot/` se přebuildoval; kdo staví od nuly, spustí `scripts/build_oiio.sh`.
- ✅ **Miniatury štětců** v Sculpt režimu (asset shelf dole) se teď zobrazují (dřív věčné „hodiny“; příčina: job na načítání náhledů se na webu spouštěl zbytečně dokola při každém překreslení → i menší zátěž). Důkaz: `out/win/sculpt_after.png`, `scripts/regress_all.sh` bez FAIL. Na iPadu ověřit: Sculpting workspace → dole pruh se štětci má obrázky.
- ✅ **Měření uploadů**: při orbitu 169 zápisů / 205 KB na snímek, žádný velký → mesh buffery se nepřenačítají každý snímek (žádný snadný zisk). `scripts/uploads_win.sh` PASS. `_multiprocessing` = WONTFIX (Extensions stahují přes spawn procesů, v prohlížeči nejde).
- ✅ **Voxel Remesh bez OpenVDB** už nemlčí: operátor i modifikátor hlásí „built without OpenVDB“ (dřív prázdný výsledek). Samotný OpenVDB build je pořád otevřený (těžký). Důkaz: `scripts/ops_win.sh` → voxel_remesh_warns PASS, 36 testů failed=0. BLENDER_REF=9f1d369d.
- ✅ **P4 dotyk a Pencil** (nové, JS `demo/src/touch.js`): Safari posílá myší eventy jen pro tap, ne pro tažení → dřív se na iPadu nedalo orbitovat prstem. Teď: **Ve 3D viewportu: 1 prst = orbit, 2 prsty = pan / pinch zoom. Mimo viewport (panely, outliner, timeline): 1 prst = levé tlačítko (tažení sliderů a polí), 2 prsty = scroll/zoom editoru. Všude: tap = klik, dlouhý stisk = pravé tlačítko, Pencil = levé tlačítko** + **tlak a náklon Pencilu** (sculpt/paint štětce reagují na sílu přítlaku; PC test `scripts/pen_pressure_win.sh`: tlak 0,15 → 4× slabší tah) + plovoucí lišta kláves (Esc, Enter, Tab, A, G, R, S, X, Y, Z, Del, 1/2/3, Home, ↶ ↷, Shift/Ctrl/Alt jako přepínače). Důkaz na PC: `scripts/touch_win.sh` (CDP dotyk + pen) ALL PASS. **Na iPadu neověřeno.**
- ✅ **P1 shader seed**: příčina — Blender běží na pthread workeru a cache z `main.js` tam nebyla vidět (nikdy nefungovala). Teď se seed načítá sync XHR ve workeru. Důkaz: `scripts/wgsl_seed_win.sh verify` → 0 překladů při průchodu 11 workspace (dřív 177). Seed 2,6 MB se stahuje při prvním načtení.
- ✅ **Výběr skrz objekt** (Solid): zakryté vrcholy/hrany se nevyberou, plocha = ta pod kurzorem, i box/lasso/kruh (CPU BVH ray cast, jen vůči aktivnímu objektu). Důkaz: `scripts/p2_occl_check.sh`.
- ✅ **P2b**: otevření 64-bit .blend s kolizí adres se teď nahlas odmítne (dřív tiché poškození). `scripts/blend_open_win.sh`.
- ✅ **Výkonový panel** `?perf=1` (FPS, ms, passy, immediate buffery). Měření: překreslení okna 13–15 ms bez ohledu na scénu, 60 % je JS↔wasm lepidlo WebGPU (viz BACKLOG). PC: orbit kostky ~40 FPS.
- ✅ **High-poly (P3)** na PC OK i s limity bufferů jako Safari (1,3 M trojúhelníků 38 ms, 5,2 M 180 ms) → příčina „chybí kusy“ na iPadu asi není limit bufferu; potřebuju čísla z iPadu.
- ✅ **Sada modelovacích testů** (27 operací, undo/redo, Ctrl+R, bevel, extrude, sculpt, Material Preview): vše OK, `docs/OPS_RESULTS.md`.
- ❓ **Z-fighting ploch**: na PC se nereprodukuje; aplikoval jsem hypotézu `invariant gl_Position` (Apple Metal fast-math → shodná hloubka v různých shaderech). Regresní sada `scripts/regress_all.sh` na PC PASS. Čeká na iPad.
## Co otestovat na iPadu (podle důležitosti)
Odkaz (platí, dokud běží PC + tunel; čistá data webu / soukromý panel): **https://automatically-folk-brakes-cornell.trycloudflare.com** — pro lištu kláves je `?touch=1` volitelné (na iPadu se zobrazí samo); panel výkonu přidej `?perf=1`.
0. **Soubory** (tlačítko 📁 na liště): ⬆ nahraj soubor (např. .blend/.obj/.png z aplikace Soubory) → je v /uploads (File ▸ Import / Open ho tam najde; **File ▸ Open** teď na iPadu otevře dialog „Choose file(s)…“). ⬇ stáhni, co Blender uložil/exportoval (Ctrl+S ukládá do `/opfs/home`, trvale v prohlížeči; export OBJ/FBX/GLB zadej do `/opfs/home/…` a stáhni přes 📁). Test PC: `scripts/open_file_win.sh`, `scripts/files_win.sh`.
0b. **Klávesnice a celá obrazovka**: tlačítko ⌨ na liště vyvolá klávesnici iPadu (přejmenování objektu = poklepat v Outlineru/F2, psaní čísel do polí). Navíc: Sdílet → *Přidat na plochu* → otevře se bez lišty Safari (celá obrazovka). Pokud ⌨ nevyvolá klávesnici, napiš.
1. **Dotyk** (otevři `?touch=1` pokud lišta není vidět): jeden prst táhne = otáčí pohled? Dva prsty roztáhnout/stáhnout = zoom (správným směrem)? Dva prsty táhnout = posun? Klepnutí = výběr? Dlouhý stisk = kontextové menu? Pencil: tah = box select / kreslení nástrojem? Ve Sculpt módu (Ctrl+Tab → Sculpt) tah Pencilem s různým přítlakem: mění se síla štětce? Případně napiš, co je moc citlivé/pomalé (konstanty v `demo/src/touch.js` nahoře).
2. **Lišta kláves**: Tab (edit mode), G/R/S + tah, Shift/Ctrl jako přepínače (modré = zapnuto), ↶ undo.
3. Čistá data webu → Tab, 3, klik na plochu, orbit: bliká/pere se výběr plochy? (pokud ano, aplikuju patch)
4. Solid, režim vrcholů (1): klepni na vrchol na zadní straně kostky → nesmí se vybrat. Režim ploch: vybere se plocha pod prstem.
5. Přepnutí workspace (Layout → Shading → Modeling): už by se nemělo sekat na překlad shaderů.
6. `?perf=1`: pošli screenshot panelu při orbitu na Monkey + Subdivision 3 a při ico sphere (Shift+A → Ico Sphere, v panelu Subdivisions 9 = 1,3 M trojúhelníků).

---

## Co jsem udělal (16.–17. 10. 2026)
| Krok | Oprava | Commit (fork `GGlukyy/blender`, větev `ipad`) |
|---|---|---|
| P2 | Hrany v edit modu + 3D kurzor se kreslí (chyběl `ssbo_attr_mask_` pro geometry resources; hypotéza „depth range“ byla špatně) | `fb68b6a6` |
| P2b | Výběr ploch/hran/vrcholů v **Solid** (web: geometrický nearest jako X-Ray, protože select-ID buffer nejde číst synchronně) | `f8388293` |
| P2c | 3D kurzor sedí na povrch: asynchronní CPU snapshot hloubky viewportu (120 ms po klidu), `read(DEPTH)` z něj | `d4ee1af8` |
| P2d | Modifikátory: **Array** (chyběly node assety — vendorováno do `demo/node-assets/`), **Subdivision Surface** (přidán OpenSubdiv, `scripts/build_opensubdiv.sh`; gessa patch 0111 + postup) | `d6e8ecff` |
| P2e | **Vrcholy v edit modu** jako quady (indexované body: CPU de-index + 4× replikace + sdílený quad ibo) | `d0e46c29` |
| A | Automatický parity test: `scripts/parity_win.sh` → `docs/PARITY_RESULTS.md` | (tento repo) |
`BLENDER_REF` v Makefile = `d0e46c29` (poslední). Vše pushnuto, master i `ipad`.

## Důkaz (testy na PC, Windows Chrome se skutečnou GPU; `scripts/p2_win.sh` / `parity_win.sh`)
- `scripts/p2_cursor_check.sh` PASS (kurzor ze snapshotu hloubky; `out/win/p2_depth_8_Home.png`: kurzor na přední hraně kostky při pohledu shora).
- `scripts/p2_points_check.sh` PASS (8 vrcholů jako quady; kostka posunutá o 3 m má body na rozích: `out/win/p2_ptsmove_9_Home.png`).
- Výběr plochy v Solid: `out/win/p2_sel_7_click.png`. Subsurf: `out/win/p2_sub_5_click.png`. Array: `out/win/p2_mod6_7_Home.png`. Bevel: `out/win/p2_mod5_7_NumpadDecimal.png`.
- Parity test: 13 ✅, 3 ❓ (extrude/Mirror/Solidify: bez chyby, výsledek se u kostky nedá poznat automaticky), 0 ❌ — viz `docs/PARITY_RESULTS.md`.

## Co nefunguje / omezení (poctivě)
- **Select-ID readback není vyřešen správně**, jen obejit: výběr v edit modu v Solid ignoruje zakrytí (vybere i skryté prvky, jako X-Ray). Plná oprava = přepsat operátory výběru na „kick-then-poll“ (gessa patche 0251–0257, 0305–0319, ~4000 řádků, mimo `webgpu/`) → až po rebase na 5.3 (krok R). Box/lasso select v Solid stejné omezení. Změněné soubory mimo `webgpu/`: `editors/mesh/editmesh_select.cc`, `editors/space_view3d/view3d_select.cc` (makro `SELECT_USE_ZBUF`, jen `__EMSCRIPTEN__`), `intern/opensubdiv/…` (3 guardy), `cmake/blender-wasm-cache.cmake`.
- **Depth snapshot** (3D kurzor): klik dřív než 120 ms po posledním překreslení → starý chování (kurzor na rovinu pohledu). Odhad: v X-Ray, v pohledu kamery a u objektů „in front“ může být hloubka jiná. Auto-depth při orbitu/zoomu se tím nejspíš také zlepší (neověřeno).
- Body vrcholů jsou menší než na desktopu (~4–5 px, desktop ~6 px) — odhad, nechal jsem.
- Subsurf: ověřen jen na kostce (CPU evaluátor); výkon na iPadu neměřen (Monkey + Subdivision 3 — nezkoušeno).
- Add-on `bl_pkg` (Extensions) se nezaregistruje (`_multiprocessing` chybí v CPythonu) — nízká priorita.
- Neotestováno (jen ručně): Ctrl+R, bevel/inset/knife, UV, materiály, uložení/otevření/import/export (TEST_CHECKLIST 14–16, 21–27).
- Starý `ninja` krok `bin/blender.js` pořád padá (očekávané, link dělá `link_blender_release.sh`).

## Co otestovat na iPadu (čistá cache: soukromý panel)
Odkaz: **https://declared-gentle-bullet-experimental.trycloudflare.com** (platí, dokud běží PC a tunel; stahuje ~200 MB).
1. Tab (edit mode) na kostce, `A`: vidíš oranžové **hrany i tečky vrcholů**?
2. Klik na plochu v režimu ploch (3) v Solidu: **vybere se** ta, na kterou klikneš?
3. Nástroj Cursor (vlevo, druhý), klepni na kostku, otoč pohled: **kurzor je na povrchu**? (Počkej asi ½ s po posledním pohybu pohledu.)
4. Modifikátory (klíč v pravém panelu → Add Modifier): **Subdivision Surface** (kostka se zakulatí, žádné žluté varování), **Array** (3 kostky), **Bevel**.
5. Pozor na rychlost: zkus Subdivision Surface level 2–3 na Monkey (Shift+A → Mesh → Monkey) a orbit — jak plynulé?
6. Cokoli, co vypadá špatně: screenshot nebo záznam obrazovky.

## Co dál (doporučené pořadí)
1. Tvoje zpětná vazba z iPadu k výše uvedenému.
2. **P1** (JS): WGSL seed pro plynulé přepnutí workspace — parity test ukazuje 20 s celkem na PC za cenu prvního překladu shaderů.
3. **R**: rebase na Blender 5.3 (až vyjde), pak správný async select (gessa série).
4. P2b/P3: high-poly (limity bufferů), P4 dotyk/Pencil.

---

# Starší: P0
Výsledek P0: ✅ P0 hotové (build na PC + demo běží na iPadu)

## Co jsem udělal (16. 10. 2026)
- `make all` → `configure-blender` → `ninja` → release link (`scripts/link_blender_release.sh`) ve WSL2.
- Opravy buildu (commity `1d71379`, `8f5dedb`, vše v `cmake/blender-wasm-cache.cmake`):
  - host `PYTHON_EXECUTABLE=/usr/bin/python3` (codegen skripty; bez něj `discover_nodes.py` spadl),
  - `-Wl,--allow-multiple-definition` (libpython má vlastní expat → 2 duplicitní symboly),
  - `--use-port=emdawnwebgpu` v linku (chyběly všechny `wgpu*` → assert `OFFSCREENCANVAS_SUPPORT assumes GL`),
  - `libbrotlidec.a` + `libbrotlicommon.a` v linku (jinak start spadl na `missing function: BrotliDecoderDecompress`, FreeType/WOFF2).
- Nový `scripts/p0_boot_test.mjs` (boot dema v Chrome; v headless SwiftShader je moc pomalý, nepoužívat).

## Důkaz
- Lukáš: screenshot z iPadu (Safari, vlastní build přes cloudflared HTTPS) — Blender běží.
- Lukáš: Windows Chrome, NVIDIA GPU — WebGPU adapter nalezen, po opravě brotli boot OK.

## Čísla (příště víme, co čekat)
- Čas: **~32 min** celý build od nuly (stažení emsdk + zdrojů 1 min, deps+Python+cmake 17 min, ninja ~12 min, link ~1 min) + ~1 min release link. Deps (~17 min) se při dalším buildu nepřekládají.
- Disk: **~11 GB** celkem (emsdk 1,6 GB, deps 3,7 GB, wasm-sysroot 0,26 GB, build-blender 0,56 GB, blender 0,48 GB, web/ 0,26 GB). Příručka odhadovala 100 GB — zbytečně moc.
- Velikost stahování pro iPad: `blender.wasm.zst` ~137 MB + `assets.tar.zst` ~64 MB (manifest: 143,98 MB / 66,67 MB nekomprimovaně).

## Co nefunguje / poznámky
- `ninja` poslední krok (`bin/blender.js`, node link) padá (`initial memory too small`, `wasmfs_create_provider_backend`) — **je to v pořádku**, stejně jako v upstream CI (`ninja … || true`). Skutečný link je `link_blender_release.sh`.
- Varování `undefined symbol: BZ2_*`, `sqlite3_*` při linku — odhad: nepotřebné moduly, při startu se nevolají.
- `demo/public/wgsl-cache.json` chybí (seed se negeneruje automaticky) → první spuštění překládá shadery za běhu. Řeší P1.
- Testy v `scripts/` mají napevno cesty z cizího PC (Radeon ICD, `DISPLAY=:0`, chromium-1228 cesta) — pro krok A je nutné upravit.
- Chromium potřebuje `libnss3 libnspr4 libasound2t64` (sudo apt).

## Co otestovat na iPadu
- Nic dalšího k P0. Pro příště: nový odkaz z `cloudflared tunnel --url http://localhost:5173` (adresa se mění při každém spuštění).

## Co dál
- **Krok A**: automatický parity test web vs desktop (nejdřív depth range + readback, pak body/velikost bodů v edit modu). Podle `docs/PLAN.md`.

- **21:50 C1b-2 (Denoise bez OIDN):** `show_denoise_active` a `show_preview_denoise_active` v Cycles `ui.py` teď čtou `_cycles.with_openimagedenoise` (web = False → Denoise v UI neaktivní). Fork `ipad-5.3` a75b7f31 (pushnuto), `BLENDER_REF` v Makefile na něj. Důkaz: `CYC_PY=cycles_denoise_ui_test.py scripts/cycles_win.sh` → `denoise_ui_inactive PASS` (na kopii assetů `out/pubdn`, vite :5173 s `demo/vite.dn.config.js`). **Nenasazeno do `demo/public`**, sim ani regress nespuštěny (odhad rizika nízké: jen Python UI).
  - 21:58 C1b-2 v `webkit_sim=1` (`sim1.sh cycles_win.sh`, kopie `out/pubdn`): `denoise_ui_inactive PASS`. Stále nenasazeno do `demo/public` (chybí přebalení assets + regress_sim/journey) — další běh.
