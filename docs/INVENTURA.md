# K1 INVENTORY — what web Blender lacks vs desktop 5.3.0 (generated 2026-12-03)
Sources (re-run any time): `scripts/k1_inv.py` (desktop: `blender.exe -b --factory-startup --python k1_inv.py -- out.json`),
`scripts/k1_web_win.sh pc|lean` (web, `Q=cycles=0` = lean), `python3 scripts/k1_diff.py out/k1_desktop.json out/k1_pc.json out/k1_lean.json`.
CMake: `out/k1_cmake_diff.txt` (blender_release.cmake vs `build-5.3/CMakeCache.txt` lean).

## Summary
- **Same as desktop (existence):** all node types (Shader 106, Geometry 284, Compositor 90, Function 56, Texture 36), modifiers 83,
  constraints 29, object types 16, ShaderFx 9, VSE strip types 24, bundled add-ons (13 + our MCP), operators 2529 lean / 2538 PC of 2560.
- **Missing on web (both PC and iPad):** sound (audaspace/OpenAL/sndfile), motion tracking solver (libmv), Alembic, USD, OpenTimelineIO,
  GP Trace Image (potrace), UI translations (international), complex-script text shaping (HarfBuzz/FriBidi), OSL, NDOF, VR (OpenXR),
  OIDN denoise, Embree, Draco/meshoptimizer (glTF compression), MaterialX/Hydra, CPU compositor.
- **Missing only on iPad (lean):** Cycles, Mantaflow (Fluid), FFmpeg video (also FFMPEG image format). Available via „Plná verze (experimentální)".
- Existence ≠ function (Ocean lesson): step (4) smoke tests below are partly done; GN all-nodes smoke test = TODO.

## Table (feature | desktop | web PC | iPad lean | user impact | plan)
| feature | desk | PC | iPad | impact | plan |
|---|---|---|---|---|---|
| audaspace / OpenAL / sndfile | ✅ | ❌ | ❌ | no sound: VSE audio, speakers, audio scrubbing, sound in video export, Bake Sound to F-Curves | WebAudio backend for audaspace = big (est. 1–2 weeks); ask Lukáš if needed |
| libmv (motion tracking) | ✅ | ❌ | ❌ | Movie Clip editor opens, tracking/solve camera does nothing/absent | port libmv (ceres/glog deps, est. days); low priority for modeling |
| Alembic (`wm.alembic_*`) | ✅ | ❌ | ❌ | no .abc import/export (game pipelines use FBX/glTF = present) | low priority |
| USD (`wm.usd_*`), Hydra, MaterialX | ✅ | ❌ | ❌ | no .usd/.usdz import/export | very big dep (USD+TBB), skip |
| OpenTimelineIO (`wm.otio_*`) | ✅ | ❌ | ❌ | VSE timeline exchange | skip |
| potrace (`grease_pencil.trace_image`) | ✅ | ❌ | ❌ | Image ▸ Trace Image to Grease Pencil missing | small C lib (est. 2 h) — PC build only per lean rule, ask Lukáš |
| international (gettext) | ✅ | ❌ | ❌ | UI English only (no Czech/Japanese UI translation; CJK font only draws text). Web: `bpy.app.translations.locales` = 0 vs desktop 51 (checked 12. 12.) | needs Lukáš decision. Cost data 12. 12. (desktop 5.3.0 `datafiles/locale`): all 51 = 83 MB; per language `blender.mo` cs 0.6 MB (zstd-19 157 KB), de 0.9, fr/es 3.7, ja 3.9, zh_HANS 3.2 MB → lazy-load only the chosen language (like CJK font) = small download; code size of WITH_INTERNATIONAL = unmeasured (needs a side build) |
| HarfBuzz / FriBidi | ✅ | ❌ | ❌ | Arabic/Hebrew/Indic text in Text objects/UI not shaped | skip |
| Cycles | ✅ | ✅ | ❌ (full=1) | lean: Rendered/F12 only EEVEE/Workbench | by design (memory) |
| Cycles OSL | ✅ | ❌ | ❌ | Script node / OSL shaders | skip |
| OIDN denoise, Embree, GPU devices | ✅ | ❌ | ❌ | Cycles: no denoise, slower BVH | OIDN study done (BACKLOG Denoise) |
| Mantaflow (fluid) | ✅ | ✅ | ❌ (full=1) | lean: Fluid shows message | by design (P0 28. 11.) |
| FFmpeg (video, FFMPEG format) | ✅ | ✅ | ❌ (full=1) | lean: no video render/VSE movie strips | by design |
| Draco / meshoptimizer | ✅ | ❌ | ❌ | glTF Draco option hidden in UI; via Python `export_draco_mesh_compression_enable=True` finishes uncompressed, no warning (checked 4. 12.) | small; PC only |
| CPU compositor (`WITH_COMPOSITOR_CPU`) | ✅ | ❌ | ❌ | none visible: Device=CPU falls back to GPU, F12 = desktop (`v2_compo` 11 variants PASS PC + lean sim) | — |
| NDOF, OpenXR, WASAPI, console_toggle | ✅ | ❌ | ❌ | 3D mouse, VR, Windows console | n/a on web |
| OIIO version | 3.1.16 | 3.1.13 | 3.1.13 | none known | — |
| Desktop-only user extensions (auto_rig_pro, retopoflow, faceit…) | user-installed on Lukáš's PC | ❌ | ❌ | not bundled with Blender; web extension install = separate topic | — |

## (4) Smoke coverage (existence ≠ function)
Already = desktop: shader nodes (`node_sweep`, `v2_nodes2`, `v2_nodesc`), modifiers (`journey`, `v2_mod3`, `heavymods`), constraints/rig (`v2_rig2`),
image formats (`v2_fmt*`), 3D formats export→import (9), Ocean/FFT, Fluid (PC), GN simulation bake.
Done: every Geometry Node in a minimal tree = desktop (`k1_gn.py`, 276 nodes, `k1_win.sh` in regress_all). Compositor: `v2_compo` 11 variants incl. Device=CPU. 8. 12.: viewport display vs desktop added: `ovl_desk` (23 overlays/Solid options), `mp_desk` (MP + Rendered), `paint_desk` (paint/sculpt/UV).
