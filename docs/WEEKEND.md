## NOW — NIGHT RUNS 22.–27. 12. (Opus 5.6, Lukáš 22. 12. 00:35). This block replaces every older "NEXT RUN / PLAN / ORDER" line below.
Nights only (daytime usage = Lukáš's klauzury). Each session: take the first unfinished stage, tick it in BACKLOG, continue next night from there. Do not start a later stage while an earlier one is red.
All Gemini docs (`docs/*_AUDIT.md`, `docs/H87_ANALYSIS.md`, `docs/REVIEW_GEMINI.md`) are UNVERIFIED leads: reproduce with a failing test or a measurement first; if it does not reproduce, write "not confirmed" in BACKLOG and move on.
- [x] (22. 12., PC+sim, iPad pending) Stage 0: full `regress_all` PC + `regress_sim` lean on the current 20. 12. builds = baseline (never run on them yet). Real FAILs first.
- [x] (22. 12., PC+sim, iPad pending) Stage 1: **G10 P0 #1–#6** data safety (release blockers; #6 = U5 beforeunload, not implemented in demo/src), then G10 P1.
- [x] (22. 12., PC+sim, iPad pending) Stage 1b: **H82** iPad dots, now UNBLOCKED (render-pass result 22. 12. 00:54): missing G-buffer samples, DEPTH_EQUAL vs prepass is the leading cause. Prove on PC, then fix, steps in BACKLOG H82. This supersedes "waits for Lukas's screenshots" below.
- [x] (22. 12., PC+sim, iPad pending) Stage 2: **H87 + G9** (backend type, real device limits, GPU subdivision). Respect the DANGER table in GPU_CAPS_AUDIT.md. WGSL reseed + seed_verify 0 translations when shader keys change.
- [x] (23. 12.: all deployed, full regress green, `BLENDER_REF` 328153fbe6c, iPad pending) Stage 3: **G11** performance.
  Start Stage 3 with **H88** (iPad pinch zoom stutter in Rendered, measure orbit vs pan vs pinch).
- [~] (23. 12.: #3 #4 #7 #8 #9 #14 deployed; open list in BACKLOG G12) Stage 4: **G12** RAM, cheap wins first.
- [~] (23. 12.: 00 0a 0b 0 1 2 3 done, 4 parked: H71 H79; 000 L7 done except what needs Lukáš) Stage 5 (Lukas 22. 12. 20:23: plenty of usage left, use it for quality): find bugs BEFORE beta testers do. Order: (000) **L7** licences + exact source (BACKLOG top, no wasm build; after the running regress is green, before packaging). (00) **S1** security (BACKLOG top; after the next green regress rebuild `package_pages` so that the fix can be published). (0a) **Q2** (BACKLOG top, short: desktop Blender windows grab his mouse; do before the next regress_all). (0b) **G14** input audit (touch/Pencil/keyboard, 7 of 12 findings already confirmed in the code): right after G13. Then **G15** boot / first visit (release relevant). (0) **G13** (BACKLOG top: 6 concrete data-loss leads from reading, G13.1-G13.4 first; they come BEFORE the rest of G12 RAM). (1) data-safety matrix web <-> desktop (A1 section with the undo-after-reopen item): every save way x crash/kill/reload/offline/second tab. (2) Fresh-eyes review by the architect: loader, save path, SW update flow, loss/corruption only. (3) Smoke: every modifier, node type and operator that exists on web does something and = desktop (H-section "Existence != function"); a table of differences, fix the most used first. (4) Known desktop differences still open in BACKLOG: light probe bake no effect, UV Minimum Stretch = 0, smart_project, SSS back light `v2_tr`, cjk flake. Every finding: failing test first, then fix.
- [x] (24. 12.: 0-3 done, PC + sim, iPad pending; `docs/REALFILES.md`; H79 fixed, H71 parked) Stage 6 (supervisor 23. 12. 13:10; no iPad results yet = page and builds stay as published unless a real bug is found): **real-world use**, all tests so far use scenes we made ourselves.
  0. `g13_save` in sim to the end (was cut by the 12 min limit).
  1. **Real files**: official Blender demo files (https://www.blender.org/download/demo-files/ , only from blender.org, keep outside git in `out/demo_files/`, note licence): 12-15 files, mixed (rig + animation, geometry nodes, hair, grease pencil, EEVEE materials, sculpt, large scene, old versions 2.8x-4.x). Each on web PC + lean sim: opens without error, no missing data vs desktop 5.3.1 (reuse the a1_round property dump), screenshot Solid + Material Preview + Rendered vs desktop, orbit fps, RAM peak, save -> opens on desktop the same. Table in `docs/REALFILES.md`, fix the worst difference first. A file too big for the iPad must end in a clear message, never a silent crash.
  2. **Real sessions**: 60 min scripted work with real input events on one scene (model -> modifiers -> UV -> material -> rig -> animate -> render still -> save, reload in between), PC + lean sim: RAM curve, undo, autosave, errors.
  3. **Popular free add-ons** from extensions.blender.org (10, pure Python): install, enable, main operator runs, survives a reload; what fails and why (web limits belong in the user guide).
  4. H71, H79 only when 0-3 are done. Do not start E1/E2/F1 (features) without Lukas.
- [x] Stage 7: [x] **H89** + **G16** done 23. 12. (iPad pending), regress green + packaged 24. 12., REALFILES iPad column filled. **G18** done 25. 12. Then **G19** (GPU memory: measure P1 first, JS only).
- [x] (26. 12.: G19 measured, 01 + 02 fixed, all in the build of 26. 12., PC + sim, iPad pending) Stage 8 (Lukas 25. 12. 02:47: plenty of usage until Saturday night): first **G19** (P1, P2), then the reports in `docs/side/*.md` (read-only Claude reviews; 01 + 02 are done and VERIFIED, 03-08 stopped by Lukas 25. 12. 18:34 because of usage, do NOT start `scripts/side_quests.sh` yourself). Take only files whose line 2 starts with `VERIFIED`, order: data loss, crash, wrong picture, rest. "CONFIRMED IN CODE" is still not measured: failing test first, then the fix; tick it in the report. Never edit a report without the VERIFIED line (the second reader is working on it). 08_beta_guide = text for Lukas + supervisor, no loop work.
- [ ] **NEXT = Stage 10 (supervisor 29. 12. 21:45): iPad results are in = G20 (BACKLOG top), order G20-1, G20-3, G20-2.** Then the rest of Stage 9. Package at the end, STATUS with exact iPad steps.
- [ ] **Stage 9 (supervisor 27. 12. 12:30): finish and freeze.** (1) The rest of `out/queue_1227.txt` (194 sections) on the build of 27. 12., PC + sim, plus `nodefeat` without the time limit. Real FAILs: test first, smallest fix. (2) iPad results from Lukas as soon as they are in BACKLOG: they go before everything else. (3) No new random hunts, no new features, no GIF / MP4 work: the build is about to go to beta testers. When (1) is green and nothing is waiting, write STATUS and end the run early.
- USE THE WAITING TIME: a full regress takes ~3 h. While it runs do only work that needs no CPU/GPU load: read code for the next item, write the next failing test, review your own diff of the night with fresh eyes, prepare the fix in the source WITHOUT building. Never idle just waiting for a log. Still one browser at a time and no builds beside tests.
H82 (iPad dots): fix deployed in the P4 build (depth bias), published by Lukas 22. 12. evening; wait for his iPad verdict, no more work on it before that.
QUIET=1 in env (loop header prints "QUIET: CPU boost off"): Lukas sleeps next to the PC. Use $NJ for ninja, never more; one test browser at a time; no builds in parallel with tests. CPU is slower then: perf numbers are comparable only with a baseline measured in the same quiet run, do not report them as regressions.
GPU check: at the start of each regress run `scripts/q1_adapter_probe.mjs` once and log vendor/arch; expected nvidia. Anything software (swiftshader, llvmpipe, WARP, no adapter) = stop and fix first, results would be worthless and the CPU would boil.
After each stage: full regress both modes, web2desk + desk2web PASS, `package_pages.sh` + `pages_win` PASS, STATUS with before/after numbers + iPad test steps. Keep the previous builds in `out/bak_*` so any stage can be rolled back alone. One fix per commit. Do NOT publish Pages (Lukáš does).

## PLAN AFTER KLAUZURY (Opus, 4 runs; Run 4 = G12 RAM cheap wins, docs/RAM_AUDIT.md): Run 1 = G10 P0 data safety (test-first). Run 2 = H87 + G9 (backend type, real caps, GPU subdiv, multi-viewport). Run 3 = G11 perf: cheap wins first (P5, P10, P14/P13/P7/P17, P20), then P2 mimalloc, P4/P21 build flags, then hot path. Full regress + seed_verify after each run. All Gemini docs are unverified leads.
## RELEASE BLOCKERS (Lukáš 20. 12.): G10 P0 #1–#6 (data safety) — with/before H87+G9. Test-first.
## OPUS RUN (after klauzury): **H87 via `docs/H87_ANALYSIS.md`** (Gemini Carbon trace, unverified — verify each claim first). Key leads: (1) `GPU_backend_get_type()` in gpu_context.cc has NO WebGPU branch → returns GPU_BACKEND_NONE (also audit every other caller of GPU_backend_get_type — other features may silently take a "no GPU" path on web!); (2) `GCaps.max_compute_shader_storage_blocks = 8` hardcoded in webgpu_backend.hh < MAX_GPU_SUBDIV_SSBOS 12 → read real device limits; (3) OpenSubdiv patch basis source not compiled in for WITH_WEBGPU_BACKEND (CMakeLists + evaluator_capi.cc); (4) WebGPUIndexBuf::ensure_buffer skips device-built IBOs (data_ == nullptr); (5) select_instance.hh web click-pick forces CPU subdiv; (6) ALIAS-SNAP buffer per refine. Then remove the wm_files.cc web override. Test: h87_drag_win (bone R ≥ 50 fps PC with subsurf), parity screenshots subsurf vs desktop, iPad sim 8 vs 44 SSBO fallback.
## SONNET RUN (Lukáš 20. 12.): ONLY (1) full `regress_all` PC + `regress_sim` lean on the 20. 12. builds — fix only test flakes / test bugs, report real FAILs in STATUS (don't fix C++), (2) A1 undo-after-reopen script fixed and run vs desktop, (3) package_pages + pages_win. **Do NOT touch H87 (GPU subdiv) or any C++ — Opus later.** Stop when done.
## ALSO (Lukáš 20. 12.): U5 confirm-before-close when unsaved (quick JS).
## AFTER the 19. 12. order (Lukáš 23:00): **H87 pose/rig perf** (high), **A1 data-safety matrix**, H85 bevel cursor, H86 select parity check.
## RUN 19. 12. (Opus) ORDER: **H84** (web .blend → desktop, release blocker; Gemini lead: dna_genfile.cc / makesdna.cc sdna_align_up) → **G1** (PC local-folder save rename = data loss) → **G2** (production link -O1/ASSERTIONS → -O2/-O3, measure + full regress) → **G4** (touch modal arming from C++) → G3/G5/G6 verify-then-fix → L2b, U4, T9f (JS, if time). Verify every Gemini claim with a test first (docs/REVIEW_GEMINI.md is unverified).
## NEXT RUN FIRST (Lukáš 16. 12.): **H84 release blocker — web-saved .blend does not open on desktop ("Invalid struct size in SDNA file")**. Opus + architect. Nothing else before it is fixed and tested web→desktop.
## NEXT RUN (Lukáš 13. 12. 15:10): H83 (Clear data stuck), T9b-2 (key bar collapse), L6c (way back to launcher), L7 (README demo GIF). Then T9d double-tap frame + T9e touch UI scale preset ONLY if Lukáš said yes (check STATUS/BACKLOG). H82 waits for iPad result.
## (done 13. 12. 09:30: L6b ✅, R531 ✅ BLENDER_REF f67313b5521, H82 candidate fix waits for iPad — see STATUS) NEXT RUN (Lukáš 12. 12. 23:50): FIRST **H82** (iPad Sky Texture dots, screenshot in docs/bugs), then **L6b** launcher v2 (simpler + auto-launch), then **R531 — rebase fork `ipad-5.3` onto Blender v5.3.1** (bug-fix release; roadmap phase 2). Steps: fetch upstream tag v5.3.1, new branch `ipad-5.3.1` = our commits rebased (resolve conflicts, keep every web fix), update BLENDER_REF, rebuild PC + lean, reseed WGSL if keys change (seed_verify 0 translations both modes), get desktop **5.3.1** (Windows + Linux) for parity tests (keep 5.3.0 too, switch default to 5.3.1), full regress_all PC + regress_sim lean 0 real FAIL, re-check UPSTREAM.md bugs #1–#9 on desktop 5.3.1 (fixed → mark), tour 75/75, package_pages + pages_win. If rebase gets messy (stuck 2×) → architect; if not done by end, keep old branch as BLENDER_REF (main stays green). Old `ipad-5.3` branch stays untouched as backup.
## NEXT RUN (Lukáš 12. 12. 12:20): **H80 noise (quick, taa_samples) first**, then **L6 launch screen (2 variants + screenshots) FIRST**, then L3 self-hosted font, L2 English strings. H79 parked (low impact, PC F12 only). T9a waits for iPad wake numbers.
## (done 12. 12. 01:00 except T9a = needs iPad `wake` telemetry, see STATUS) NEXT (Lukáš 11. 12. 19:50, iPad feedback): H78 freeze Texture→Shading (seed/stall) FIRST, then T9a first-touch latency, T9b hide key bar with hardware keyboard, T9c 2/3-finger tap undo/redo (approved). See BACKLOG top.
## (done 11. 12. 17:10, headless default — see BACKLOG Q1) DO FIRST NOW (Lukáš 11. 12. 16:25): tests must not steal his mouse/focus (he types/plays games while the loop runs). Item Q1 in BACKLOG. Do it before anything else, then continue the run.
# WEEKEND — samostatná práce (Lukáš je pryč, iPad netestuje)

You are running unattended in a loop (`scripts/weekend_loop.sh`). Each run is a fresh
session: read `CLAUDE.md`, `docs/STATUS.md`, `docs/PLAN.md` and `docs/BACKLOG.md` first.
Lukáš cannot test on the iPad until he is back — verify everything yourself in Windows
Chrome on the real GPU (`scripts/p2_win.sh`, `scripts/parity_win.sh`).

## (done 11. 12. 08:00) NIGHT RUN 11. 12. 00:10 → 13:00 (Opus). Order: (1) M3 multi-instance warning, (2) H77 wipe stale caches on version change, (3) **T8(0) simultaneous 2-finger pan+zoom** (architect picks NDOF vs direct nav, implement, synthetic-gesture test, works in 3D + UV/node/image editors, iPad sim + Android-like touch), (4) T8(b)(c) smoothness: measure + cheapest wins, (5) T8(a) `docs/T8_SHARIT.md` (puck/confirm bar = proposal only). Each: tour 75/75 lean sim ipad; end: regress pick PC + lean sim, `package_pages.sh`, `pages_win` PASS, STATUS with exact iPad feel-test steps for 2-finger gesture.
## NEXT RUN (Lukáš 10. 12.): M3, H77 first (JS, quick), then **T8** (study -=S=- navigation smoothness, measure ours, cheapest wins). iPad RAM work paused.
## NEXT RUN FIRST (Lukáš 9. 12.): M3 multi-instance warning (JS), H77 stale state after update (wipe all persistent caches on version change). Then iPad results from Lukáš.
## LONG RUN (Lukáš 7. 12. 20:00 → 8. 12. 22:00). Model schedule: Opus until 8. 12. 12:00, Sonnet 12:00–17:40, Opus 17:40–22:00. Your prompt says which model you are and when THIS run must end — finish + cleanup + STATUS + push before it.
Goal of this run: make iPad modeling of small assets reliable. RAM PC-side levers are exhausted (see STATUS 6. 12.); don't invent new RAM work without iPad/Mac data. If Lukáš adds iPad results to STATUS/BACKLOG during the run, they go FIRST.
**Opus blocks (hard C++/GPU):**
1. **H65 Smart UV Project ≠ desktop** (core asset workflow). Root cause + fix, `v2_uv2` part PASS.
2. **H64 Minimum Stretch (SLIM) zero UVs** on ngon-cap cylinder. Fix, `v2_uv2` PASS → regress_all.
3. **Black readbacks** left: viewport render (View ▸ Viewport Render Image), .blend file thumbnails, camera/asset previews (`ED_view3d_draw_offscreen_imbuf`) — reuse H72/H73 canvas trick or async readback; test vs desktop.
4. **C2b** EEVEE non-Combined passes zero (compositor Normal/Depth/AO) — fix idea H60 capture slots.
5. H71 (volume bake): architect decides approach (async bake vs skip); implement only if architect says it's contained (<1 night); else document UI message "bake on desktop".
6. H57/H58/H59 F12 differences, in that order.
**Sonnet block (8. 12. 12:00–17:40, routine, no big C++ refactors):** full `regress_sim` lean + PC `regress_pick` on the morning state, fix test flakes (H58/H69), keep `docs/INVENTURA.md` + STATUS tidy, small JS-only fixes from BACKLOG, coverage hunt ONLY for modeling workflows (edit-mode ops, modifiers stack, UV, materials, export glTF/OBJ/FBX round-trip vs desktop). Anything that needs deep C++ → write BACKLOG note for the Opus block.
**End of loop (before 22:00):** `package_pages.sh` + `pages_win` PASS, STATUS summary of the WHOLE long run at top (what fixed, proof, iPad test list).
Rules as before: quality cuts iPad-only; never weaken tests; stuck 2× → architect; T6 gestures/X1 still NOT without Lukáš.

## NOW (Lukáš 6. 12. 00:20, run until 04:00): (1) H68 armature Edit Mode joints hollow (quick, all platforms, test vs desktop, add to regress). (2) RAM: GPU process +180 MB Solid→MP — count/size pipelines + shader modules + bind group layouts in MP (iPad profile), find duplicates/variants never reused, free/dedupe; measure GPU proc priv before/after. (3) fb_dummy_attachment 64 MB (iPad only when shadows ON). (4) depth ×5 owners via labels. Same rules: quality cuts iPad-only, measure every lever, tour 75/75 lean sim ipad, end: regress pick + package_pages + pages_win.
## FIRST (Lukáš 5. 12. 02:40, quick): H67 — Lattice Edit Mode vertices 1 px (all point-drawing overlays sweep, general fix in point expansion). Then back to RAM (H66 residual growth, fb_dummy_attachment 64 MB).
## RULE (Lukáš 4. 12. 15:00): anything that lowers quality/features (smaller atlases, lower res, fewer probes, disabled effects) = **iPad/lean profile only, PC unchanged**. Pure waste/leak fixes with identical output (e.g. lever A snapshot free) may apply everywhere. Sphere atlas 2048→1024 → iPad only.
## RAM step 2 (Lukáš 4. 12. 15:05, after current levers): **leak/growth tracker on PC** — iPad crashes come after minutes of work, not at start. `scripts/ram_soak_win.sh` (lean sim ipad profile): 15 min scripted loop of real work (MP on/off, orbit, add/delete objects, subdivide+apply, sculpt strokes, undo/redo, material edits, F12 once) and every 30 s sample: renderer + GPU process private, tracked tex/buf + counts, bind groups, pipelines, wasm heap_used, JS heap per realm. Output CSV + `SOAK slope MB/min` per category. Anything growing linearly = leak → find owner (memtop diff between t=1 min and t=15 min) → fix (all platforms if pure leak) → re-run, slope ~0. Also Chrome memory-infra trace (`--enable-tracing` / CDP Tracing `disabled-by-default-memory-infra`) once for allocator split (partition_alloc / v8 / gpu / blink) Solid vs MP.
## Side task (Lukáš 4. 12. 15:10, ≤45 min, only when RAM work waits on a build/regress): `docs/UPSTREAM.md` — candidate bugs of Blender itself (CLAUDE.md 3b). For each: minimal repro (`-b --python` script in `scripts/upstream/`), run on **desktop 5.3.0** (Windows, not web), verdict REPRODUCED / NOT. Only REPRODUCED ones get a ready-to-paste report (title, steps, expected/actual, version, .py). Candidates: (1) Edit Mode undo step size 0 → undo_memory_limit ignored (`editmesh_undo.cc`; measure memory with limit 50 MB + 30 topology edits); (2) `uv.select_edge_ring` endless loop (find input that hangs desktop; use timeout!); (3) Boolean Float solver unstable on overlapping cubes (check if already documented as known limitation → then drop); (4) Info editor workspace line missing property name; (5) Bump + Noise without explicit Texture Coordinate flat; (6) python paint `stroke=[...]` ignores brush radius. Desktop MP 2.4 GB for a cube = not a bug, skip.
## PRIORITA 0 (Lukáš 4. 12. 11:50): RAM ONLY. No hunt tests, no UV bugs (H64/H65 stay in BACKLOG), no new features. Lukáš: "main problém je menší RAM".
Already done (don't redo): shadow pool 128 on iPad, MP lite profile, undo 256 MB/16, CJK lazy, no Mantaflow, threads 4 / pool 8, dead WGSL cache copy.
Measure everything in iPad profile `?cycles=0&webkit_sim=1&ipad=1`, Solid AND Material Preview (cube default scene), table before/after per lever in STATUS.
1. **GPU breakdown**: from WebGPU backend accounting list top 20 live textures/buffers by bytes with label/size/format (MP + Solid); pipelines + bind groups count. Write `scripts/ram_top_win.sh` → `MEMTOP` lines.
2. Per big item, cut on iPad only (PC unchanged) + measure: e.g. MP studio-light HDRI/LUT resolution, light probe atlas/irradiance sizes, screen buffers rgba32f→rgba16f where safe, HiZ/depth mip chains, duplicate pipelines/bind-group cache (B3), workers pool 8→4 / threads 4→2 (measure renderer private + speed of subsurf 3 apply).
3. JS side: renderer private memory (Chrome) before/after each lever; anything retained > 20 MB → drop refs.
4. Target: −300 MB measured total (renderer + GPU process) in iPad profile MP. Lever without effect → log number, revert, next.
5. After each kept lever: tour 75/75 lean ipad sim; at end `regress_sim` lean (0 real FAIL), `package_pages.sh`, `pages_win` PASS.
6. STATUS "co otestovat na iPadu": RAM label Solid/MP before vs after + 5 min MP soak.
If done early: still RAM — wasm heap used vs growth (`heap_used_mb`), MEMFS content size (assets unpacked), Python modules loaded at startup.

## PRIORITA 0 (3. 12. 21:00, Mac footprint — see BACKLOG H50i): target = **WebKit Malloc ~1.3 GB** (JS side, present cold AND warm; wasm only ~150–210 MB, graphics ~0.7 GB). Cold-vs-warm +1.4 GB NOT reproduced → don't chase it.
Steps: (1) on PC/sim measure JS heap per realm (main + each worker: `performance.measureUserAgentSpecificMemory` / CDP `Runtime.getHeapUsage` per target), count workers actually created on iPad profile; (2) find retained JS: WGSL seed JSON object, translated WGSL strings, shader-module/pipeline descriptor refs, assets/zst/wasm bytes, telemetry arrays → drop refs after use; (3) reduce worker count on iPad if workers dominate; (4) measure before/after (table in STATUS), tour 75/75 sim + regress_sim 0 FAIL; (5) `package_pages.sh`, STATUS "co otestovat na iPadu" (Mac: `footprint` WebKit Malloc before/after). Then K1, H50h.
## PRIORITA 0 (Lukáš 3. 12.): K1 inventura stavebnice (docs/INVENTURA.md) → H50h srovnání RAM s desktopem (docs/PAMET.md) → zbytek níže.
## PRAVIDLO (29. 11.): do LEAN (iPad) buildu nepřidávat nové knihovny/funkce (WEBP, JPEG2000, PDF, sqlite… přibylo +1–2 MB wasm) bez souhlasu Lukáše — iPad bojuje o každý MB. Nové věci jen do PC buildu; v lean jen opravy chyb. Lov formátů/exportérů je hotový → nepokračovat v něm.
## PRIORITA 0 (Lukáš 28. 11. 14:00) — HOTOVO 29. 11. na PC (viz STATUS; iPad neověřen) — iPad úspory s volbou „experimentální"
Rozhodnutí Lukáše: OpenVDB NECHAT (Voxel Remesh). Mantaflow a CJK font na iPadu ve výchozím stavu VYPNOUT, ale dát uživateli možnost je zapnout jako experimentální.
1. **CJK font** (−10,9 MB RAM): v lean/iPad buildu ho nenačítat při startu (vyjmout z `assets.tar` do samostatného souboru), dotáhnout líně, když (a) se UI jazyk přepne na čínštinu/japonštinu/korejštinu, nebo (b) uživatel zapne volbu „Fonty pro CJK (experimentální)". PC beze změny. Test: přepnutí jazyka na ja_JP → text se zobrazí (ne čtverečky).
2. **Mantaflow** (−6 MB kódu): vypnout v lean buildu (`WITH_MOD_FLUID=OFF`). Místo zvláštního buildu: volba **„Plná verze (experimentální)"** na iPadu = načíst PC build (`blender-pc.wasm`: Cycles, Mantaflow, video, CJK) s varováním „víc paměti, častější pády". Přepínač na úvodní obrazovce/Launch (pamatovat v localStorage, `?full=1`), štítek RAM to musí vědět (jiný základ).
3. Fluid modifier v lean buildu: srozumitelná hláška „Simulace kapalin je jen v plné verzi (experimentální)" místo tichého selhání.
4. Měření: `h50e_win.sh` lean sim před/po, tour 75/75 sim (lean) + 1× s `full=1`, regress_sim. Pak `package_pages.sh`.
Dál pokračovat podle bloku níže (T6 gesta stále NEDĚLAT bez souhlasu).

## PRIORITA 0 (28. 11., běh na Opus) — snížit ZÁKLADNÍ paměť iPad (lean) buildu. Cíl −500 MB proti dnešku, měřeno.
Proč: Jetsam ukazuje Blender na iPadu ~4 GB i s prázdnou scénou (strop ~5 GB) → každá akce navíc = pád. Jednotlivé funkce neřešit, snížit základ.
Měř vše v `?cycles=0&webkit_sim=1&ipad=1` přes `scripts/h50e_win.sh` (renderer commit + WS) PŘED a PO každé změně, tabulka do STATUS. Po každém kroku tour 75/75 sim.
1. **JS heap ~240 MB** hlavního vlákna: drží se po startu `assets.tar` (ArrayBuffer/Uint8Array) nebo rozbalené kopie? Po zápisu do MEMFS uvolnit (null + nic dalšího neodkazuje), totéž zst buffery, wasm bajty po `instantiate` (Safari drží původní bajty kvůli tieringu — `WebAssembly.compileStreaming` z Response místo bajtů v paměti).
2. **Pthready na iPadu**: kolik workerů reálně vznikne s `threads=4` (32 na PC sim) — `PTHREAD_POOL_SIZE` / předvytvořené workery, TBB/task pool; každý worker = vlastní JS realm + kopie glue. Snížit na nutné minimum bez rozbití (audio, fyzika, shader kompilace).
3. **Velikost lean wasm** (strojový kód v Safari škáluje s velikostí): co je v lean buildu zbytečné pro iPad (FFmpeg ne, Cycles ne — ověř; dál např. OpenVDB, Alembic/USD stuby, OSL, nepotřebné importéry, Python moduly v assets) → `twiggy`/`wasm-objdump` top položky, návrh co vypnout (CMake volby) + změřit. Funkčnost: regress_sim 0 FAIL.
4. **MEMFS**: kolik MB leží v MEMFS (assets rozbalené: Python stdlib, datafiles, fonty, ikony) — každý soubor v MEMFS je v RAM. Líné načítání velkých/zřídka užívaných částí (např. stdlib zip místo rozbaleného, `.pyc` jen to potřebné).
5. **Undo paměť (Lukáš 28. 11.)**: Blender má výchozí `Undo Memory Limit = 0` (neomezeně) a 32 kroků → každý Ctrl+Z krok drží kopii scény (u sculptu/hustých meshů stovky MB). Změř v sim: kostka → subdivision 5 + 20 operací, `rt_malloc_mb` vs počet undo kroků. Na iPadu při startu nastavit `preferences.edit.undo_memory_limit` (návrh 256 MB) + `undo_steps` 16 (PC beze změny), ověřit že Ctrl+Z dál funguje (tour + journey undo).
6. Po zelené regresi: `bash scripts/package_pages.sh` (publish = Lukáš) a do STATUS „co otestovat na iPadu" + nová kalibrace M2 (`membase`).
Dál: **O1d (aktualizace bez klikání)**, V2e (Render Border na webu), pak zbytek níže. T6 gesta NEDĚLAT, dokud Lukáš neřekne.
## (26. 11.) (Lukáš 26. 11.): H54 (růžový referenční obrázek na iPadu) → U3 (Open/Import napřímo přes systémový výběr souboru) → T6b (přečíst design workshop) → po zelené regresi `bash scripts/package_pages.sh` (publish dělá Lukáš). Pak:
## (23. 11.) (Lukáš 23. 11. 17:25): H50f threads=4 jen iPad → M2 ukazatel RAM na iPadu → H52 (chybí text po obnově) → H53 (soft body paměť). Po zelené regresi: `bash scripts/package_pages.sh` (publish dělá Lukáš). Pak:
## (22. 11. 16:30): H51 (záporné měřítko) → H50e (rozpad 2,4 GB na PC) → F2b (Ocean/FFTW3) → V2 jen odhad. Pak zbytek níže.
## (21. 11.): O1c (auto-update aplikace z plochy + ochrana smyčky autosave + verze na splash) → pak publish_pages.sh (Lukáš). Dál:
## (19. 11.): H49 (heap corruption, File>New>Sculpting) → pak H50 (náhodné pády iPadu). Podrobnosti v BACKLOG H50. Až pak mise níže.

## Mission now (od út 17. 11. odpoledne, Lukáš) — pořadí:
1. **Známé chyby:** H32c (ztracené puštění myši při kompilaci shaderů → mění shading/snap), Cycles Rendered černé pozadí, H46 (Solid+Shadows ztmavuje objekt), H45 (Workbench DoF, nízká priorita).
2. **B3 stabilita iPadu — co jde na PC:** dlouhý soak v `?webkit_sim=1&ipad=1` (prohlídka 3× za sebou, `tour_report.py`): roste `js_used`/`tex_mb`/počet bufferů mezi koly? Najít a opravit úniky; snížit paměť po startu a po přepnutí workspace (cíl: měřitelně méně než dnes, čísla do STATUS). Pak připravit iPad sezení pro Lukáše (přesný URL + co poslat).
3. **D1 .blend z desktopu** (P2b dnes jen nahlas odmítne soubor s kolizí adres): (a) změřit, jak často — sada reálných souborů z desktopu 5.3.0 (demo soubory Blenderu, velké scény, Lukášovy soubory pokud dodá) → kolik se odmítne; (b) když to není vzácné: skutečná oprava = interning 64bit starých adres na unikátní 32bit klíče konzistentně v BHead i v DNA převodu ukazatelů (`readfile`, `dna_genfile.cc`) — NÁVRH přes architekta (ADR), pak implementace, test `blend_open_win.sh` s kolizním souborem = otevře se správně.
4. **O1b offline verze mimo itch:** připrav vše tak, aby Lukáš jen zapnul GitHub Pages: architekt rozhodne (ADR) GitHub Pages (vlastní `sw.js` přidá COOP/COEP hlavičky + offline cache, soubory < 100 MB) vs Cloudflare Pages (limit 25 MiB/soubor → dělit wasm). Výstup: skript, který z `demo/public` udělá složku pro Pages, test lokálně bez COOP/COEP hlaviček serveru (jen přes sw.js) v Chrome + sim, návod pro Lukáše do STATUS („Potřebuju od tebe: založ repo X, zapni Pages“).
5. **Denoise:** jen zjistit (max 1 h), jestli jde OIDN přeložit do wasm (ISPC/TBB problém) → zapsat odhad práce; neimplementovat bez souhlasu.
NEDĚLAT: proxy/online knihovna (X1), UI úpravy bez Lukáše.

## (hotovo 17. 11. ráno) Mission od út 17. 11. noc
1. **H44 dokončit:** lean (iPad) build s opravou dual-source → `regress_all` + `regress_sim` na OBOU buildech (PC `blender-pc`, lean `?cycles=0`) → nasadit oba do `demo/public` → `bash scripts/package_itch.sh` a nechat zip v `out/` (Lukáš ho ráno vezme na iPad test). Do STATUS napiš přesný název zipu.
2. **C1b:** journey/touch cesty pro lean build (záložky hledat podle jména, ne pixelů); černé pozadí světa v Cycles Rendered.
3. **N1c** rychlé cesty novinek 5.3 (Material Lighting nodes, řazení Outlineru, hledání v sidebaru, Comment node) — jen ověřit = desktop 5.3.0.
4. Otevřené chyby z BACKLOGu: **H42** (filebrowser operátory), **H43** (kolečko v itch iframe), **H32c** (ztracené puštění myši při kompilaci shaderů).
5. Pak záložní fronta níže.
X1 (proxy) NEDĚLAT — čeká na rozhodnutí Lukáše.

## (hotovo 15. 11.) Mission od pá 13. 11. — R: přechod na Blender 5.3.0
JEDINÝ úkol tohoto běhu: plán R v `docs/FABLE_TYDEN.md` bod 1 (a `docs/PLAN.md` sekce R). Nic jiného z BACKLOGu nedělej.
- Pracuj v `./blender/` na větvi `ipad-5.3` z tagu `v5.3.0` (vyjdi z `ipad-5.3-wip`, přenes všechny commity `ipad` od odbočení).
- Postup v malých krocích, po každém kroku commit na `ipad-5.3` a push do forku (`git push origin ipad-5.3`). Stav piš do `docs/STATUS.md`.
- `BLENDER_REF` v Makefile a master tohoto repa měň AŽ když: build projde, `regress_all.sh` + `regress_sim.sh` 0 FAIL, prohlídka 75/75 Chrome i sim. Do té doby `ipad` a master zůstávají beze změny (Lukáš musí mít funkční verzi).
- Konflikty řeš podle Vulkan/Metal backendu v 5.3.0, ne starou verzí. Zasekneš se 2× → `architect`.
- Až to bude zelené: pravidlo 3b, přetestuj seznam otevřených chyb (H32c, H42, H43, B3…) a zapiš, které po 5.3 zmizely.
- Až je R hotové (master + `BLENDER_REF` na 5.3, regrese zelené) → **C1 níže**. Záložní fronta platí až po C1.

## C1 — Cycles (CPU) na PC verzi (Lukáš 13. 11., úkol pro Fable)
Cíl: v prohlížeči na PC jde vybrat render engine Cycles a udělat F12 render i Rendered náhled ve viewportu. Základ: `docs/CYCLES.md` (standalone Cycles se do wasm přeložil, +~5 MB zst; v nodu OOM).
- Na 5.3 (`ipad-5.3`), samostatná build složka (`build-cycles53/`), hlavní build nerozbít. `WITH_CYCLES=ON`, bez Embree/OSL/OIDN/OpenVDB/path guiding, CPU vlákna přes pool (TBB nebo náš pthread pool).
- Jeden build pro PC i iPad, jen pokud to iPadu nepřidá > 50 MB paměti po startu (změř `?webkit_sim=1&ipad=1`). Jinak zvlášť `blender-pc.wasm` a loader vybere podle zařízení. O způsobu rozhodne `architect` (ADR).
- Na iPadu Cycles v nabídce nechat, ale Rendered s Cycles zatím nepovolovat (paměť), stačí F12 malého rozlišení — nebo skrýt, rozhodne architect.
- Důkaz: nový test `scripts/cycles_win.sh` — výchozí kostka 64 samples 960×540 F12 v Chrome: obrázek uložen, porovnání s desktopem 5.3.0 (stejná scéna, Cycles CPU) vizuálně podobné, čas a paměť do STATUS. Plus Rendered náhled 10 s bez chyby. Plus `regress_all` 0 FAIL (nic jiného se nerozbilo).
- Do master až po zeleném důkazu. Zaseknutí 2× → `architect`, 3× → `[!] BLOCKED` s popisem.

## (dříve) Mission od 4. 11. — BACKLOG.md shora dolů
Pracuj podle bloků nahoře v `docs/BACKLOG.md` (nejnovější blok = nejvyšší priorita). Starý cíl "iPad crash / IPAD_CRASH.md" (25. 10.) je HOTOVÝ, neplatí.
Fuzz/`regress_all` jen JEDNOU po změně kódu, nikdy jako výplň času.

## Víkend od so 7. 11.: hlavní úkol = `docs/VELKA_ZKOUSKA.md` (A1 -> A2 -> B1 -> B2), před tím dokonči S1 a H25d. Do pátku 6. 11. NEZAČÍNAT.

## NEKONČIT PŘEDČASNĚ (Lukáš 4. 11.: smyčka se opakovaně ukončila, i když práce byla)
Úkol, který čeká na iPad / Lukáše / vydání 5.3, NENÍ důvod končit. Nejdřív: ASK na iPad max 2× za večer (viz níže), pak ho přeskoč a pokračuj
v této ZÁLOŽNÍ FRONTĚ (jen PC, v pořadí; každou položku buď dodělej, nebo označ `[!] BLOCKED: <proč>` v BACKLOGu):
1. M1 — Blender Web MCP (add-on + relay ve `mcp/`), viz BACKLOG M1
2. O1 — offline PWA: service worker + test v PC Chrome offline (hosting nezakládej, jen kód + test na localhost)
3. 5.3 větev `ipad-5.3-wip`: 6/96 ops FAIL (image save, glTF/FBX export) — do master nic
4. D8 — přepínání MP <-> Rendered po dlouhé relaci (PC repro přes `auto=soak` + `auto=rendered`)
5. Výkon MP na iPadu: jen měření na PC s `?ipad=1` (fps, počet pipeline/draw callů), návrh do STATUS, bez velkých změn
6. Lov chyb jako cizí uživatel: `docs/VELKA_ZKOUSKA.md` část D (cesty přes UI + srovnání s desktopem). Vždy je další cesta k napsání, takže tahle položka nikdy není "hotová" — dělej ji do deadlinu.
`out/.idle_stop` smíš zapsat JEN když jsou všechny položky výše `[x]` nebo `[!] BLOCKED` a do `.idle_stop` napiš, které to jsou.

## Push
Lukáš povolil (4. 11.): po každém zeleném kroku `git pull --rebase && git push` i do `master` tohoto repa (a fork `ipad` + `BLENDER_REF` jako dřív). Do STATUS napiš, co jsi pushnul. Zip pro itch dál nahrává jen Lukáš.

## How to work
1. Take the first unchecked item in `docs/BACKLOG.md`. Mark it `[~]` (in progress) and commit.
2. Fix it with the smallest change; prove it with a script in `scripts/` (screenshot + PASS line).
3. Commit + push after every green step (blender fork branch `ipad` + update `BLENDER_REF`,
   then this repo `master`). Mark the item `[x]` with the proof line.
4. Same error 2× → ask the `architect` subagent. 3× → mark `[!] BLOCKED: <why>` and move on.
5. Backlog AND záložní fronta (viz "NEKONČIT PŘEDČASNĚ") hotové nebo BLOCKED → write STATUS.md, then `echo "<proč, 1 řádek>" > out/.idle_stop` (smyčka se tím ukončí, nepálit tokeny kontrolami) and END the run (no bug hunting, no performance work this weekend).
6. Never break the build. If a change cannot be made green, revert it and write why in STATUS.md.
7. Before ending a session: update `docs/STATUS.md` top section ("Víkend — co je nového",
   "Co otestovat na iPadu" sorted by importance, "Blocked"). Keep it short, terse English (agents read it, not Lukáš).

## Pravidlo „nejdřív důkaz" (27. 10., po 3 neúspěšných opravách MP)
- Před každou opravou napiš do STATUS **predikci**: „Pokud je příčina X, pak měření M ukáže Y." Oprava se dělá až když M opravdu ukázalo Y. Bez měření žádná oprava.
- Neplatí-li predikce → hypotéza padá, nezkoušej další variantu téže opravy.
- Podezřívej vlastní telemetrii: hodnota, která se nikdy nemění (např. `max_heap` vždy 1024), je spíš chyba měření než fakt. Kde to jde, ověř nezávislým zdrojem (Jetsam log, desktop Blender, Chrome DevTools).
- Po 2 neúspěšných opravách téhož příznaku: STOP, sepiš všechna fakta + rozpory (jen data, bez příběhu) a dej je `architect` subagentovi bez svých hypotéz.

## Živý test na iPadu (Lukáš je u iPadu, telemetrie teče na PC)
Když Lukáš řekl, že je u iPadu (nebo je to den s ním), NEPIŠ jen "vyzkoušej a pošli". Udělej tohle:
1. Ověř, že běží dev server + tunel (`pgrep -af "vite|cloudflared"`); URL tunelu je v logu tunelu. Když neběží, napiš to do `out/ipad/ASK.txt` a končíš.
2. Nasaď build (atomicky), pak napiš JEDNU konkrétní instrukci do `demo/public/ask.txt` ve tvaru `ASK: Material Preview, přetáhni světlo` (iPad ji sám ukáže žlutým pruhem nahoře, jen s `?tel=1`; Lukáš nemusí sledovat PC). Kopii dej i do `out/ipad/ASK.txt`. Bell/echo nepomůže (výstup smyčky jde do logu).
3. Spusť `python3 scripts/ipad_wait.py --max-sec 540` s Bash `timeout: 590000` (jinak se zabije po 2 min!) (blokuje; čte jen nové řádky telemetrie, nestojí tahy). Výstup = abort/lost/error, `rt_phase` + `rt_phase_ms` (visí vlákno?), fps, tex_mb.
4. Po testu vyprázdni pruh: `echo 'ASK:' > demo/public/ask.txt` a na konci práce `rm -f demo/public/ask.txt` (ať nejde do itch zipu). Z výsledku vyvoď další krok sám (oprava / další měření) a opakuj. Max 3 iPad testy za hodinu, ať Lukáše nezahltíš; mezi testy dělej práci na PC (build, testy).
5. Timeout (exit 2) = Lukáš u iPadu není: neopakuj, pokračuj jinou prací z BACKLOGu.
Do STATUS.md piš u každého testu: co jsi čekal, co přišlo (řádek z ipad_wait), co z toho plyne.

## Úklid před koncem běhu (Lukáš 5. 11.: po konci smyčky dál vyskakovala okna Chrome z testů)
Před `out/.idle_stop` i před koncem každého běhu: zastav VŠE, co jsi pustil na pozadí (`setsid nohup` testy, regress, fuzz, vite instance, které jsi spustil ty):
`pkill -f regress_all.sh; pkill -f "_win.sh"; pkill -f fuzz` a Windows Node z testů (`cmd.exe /c "taskkill /IM node.exe /F"` jen když jde o tvé testy). Ověř `pgrep -af "regress|fuzz|_win.sh|_test"` = prázdné a napiš to do STATUS. Dev server a tunel, které spustil Lukáš, nech být.
