# Side quests: read-only reviews by Claude, parallel to the loop (`scripts/side_quests.sh`)
Rules for every session:
- READ ONLY. No builds, no tests, no browser, no code changes. You write exactly ONE file: the one named in your prompt. The script commits it.
- You work in separate copies: this folder = blender-wasm (master), `../blender` = our fork (branch ipad-5.3.1). Our changes against Blender 5.3.1: `git -C ../blender diff v5.3.1 HEAD -- <path>` (tag fetched by the script).
- First read `docs/LESSONS.md`, the open items of `docs/BACKLOG.md` and the audit of the same area. Known or fixed = do not report again.
- Report only what has a concrete failure: exact user steps -> what goes wrong -> file:line -> why nothing else catches it. No style, no "could be cleaner". Compare with the Vulkan / Metal / GL backend or the untouched 5.3.1 code.
- Try to disprove each finding yourself first. 5 real bugs beat 30 guesses. "Nothing found in X, checked Y" is a good result.
- Max 12 findings, format per finding: `### N. title` / Severity (data loss, crash, wrong picture, slow, cosmetic) / Who meets it (PC, iPad, both; how common) / Steps / Code / Test that would fail today / Smallest fix. At the end: what you checked and did not check.
- Terse English.

## 01 review_gpu: fresh-eyes review of our GPU backend changes since 19. 12.
`git -C ../blender log --since=2026-12-19 -- source/blender/gpu` (~60 commits written fast by one author, nobody else read them). Focus: sampler merging for > 16 textures, `wgsl_emulate_read_write_images`, clip distance emulation, freed CPU copies (vertex, storage buffers) with a later reader, pipeline eviction / `drop_bad_pipelines`, lifetime of released objects, cache keys that miss a state.

## 02 review_editors: fresh-eyes review of all our changes outside `source/blender/gpu` and `draw`
Window manager, GHOST, editors, blenkernel, blenloader, makesdna, render, python. Focus: early returns that change behaviour for PC too, operators that end in the wrong state, async selection / readback finishing after undo, file load, mode change or deletion of the object, autosave / save during a running job, use after free.

## 03 shader_semantics: classes of GLSL vs WGSL / WebGPU differences
Found so far, each one hid 3-10 bugs: no early fragment tests, NaN / inf assumptions, inf -> int, no texture swizzle, no border colour, no barycentrics, texture_size overloads. List the REMAINING classes systematically (integer division / shift / overflow, out of bounds access, uninitialised variables, derivatives in non-uniform control flow, unfilterable or unblendable formats, depth range and clamp, provoking vertex, storage read after write inside a pass, atomics, min / max with NaN, pow of negatives, precision, workgroup limits). For each: the rule in the spec, then every shader in `../blender/source/blender` that depends on it, then which are already handled.

## 04 wasm32: bugs that exist only because pointers and size_t are 32 bit
`size_t` products that overflow (w*h*channels*4, verts*layers), int64 -> size_t truncation, `long`, pointer hashes and unions, file offsets > 2 GB, allocation failure paths that dereference null, alignment of 64 bit members, struct sizes shared with JS or shaders. Start at paths a user reaches: big images, big renders, dense sculpt, big .blend, bake, video export.

## 05 stubs: every feature that silently does nothing
All `__EMSCRIPTEN__` / `WITH_*=OFF` / empty stub / early return places, plus menu entries and operators whose build option is off. For each one the user can reach from the UI: what he sees today (nothing, wrong result, honest message). Table: feature, where in the UI, today, wanted. Rank by how often a beginner modeling small assets meets it. `docs/INVENTURA.md` = known list, report only what is missing or wrong there.

## 06 tests: tests that cannot fail and areas nobody tests
`scripts/regress_all*`, `regress_sim*` and every test they call. (a) tests that pass when Blender never started, when the output file is stale, when a step was skipped, when the tolerance is bigger than the bug, or that swallow an exit code. (b) the 25 most used operators / panels for modeling, UV, materials, sculpt, rig, render, files that no test touches, with a one-line test idea each.

## 07 shell_js: `demo/src/*.js`, service worker, launcher
Review as a senior web engineer. Focus: races between boot, restore, autosave, update and second tab; storage quota full or evicted; iPad Safari suspends the tab at any await; unhandled rejections; memory held by closures or caches; touch state stuck after pointercancel, system gesture, keyboard or Split View; offline start after a partial update. DATA_SAFETY, BOOT and INPUT audits = known.

## 08 beta_guide: what a beta tester needs
Draft for `docs/launch/`: (1) known limits in plain English from INVENTURA, REALFILES, BACKLOG (only confirmed facts, each with its source line), (2) FAQ of 15 questions a Blender user will really ask, (3) 10 short test missions of 10 minutes for 5-10 testers, chosen so that together they cover what automated tests cannot (real hands, Pencil, real files), (4) what to ask after each mission. Use "this port", no product name.
