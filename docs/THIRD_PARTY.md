# THIRD_PARTY — převzatý kód

Base: HeyPuter/blender-wasm + HeyPuter/blender (GPL-2.0).

| Co | Odkud (repo, commit, soubor) | Licence |
|---|---|---|

## gessa-ai/blender-web (GPL-2.0-or-later) — ref. commit 0e02e84 (~/ref/gessa)
- **OpenSubdiv pro wasm** (16. 10. 2026): postup převzat z `scripts/deps/opensubdiv.sh` (CPU-only build, `-DOSD_PATCH_SHADER_SOURCE_GLSL=ON`, `osdGPU` s `GLSLPatchShaderSource`) → naše `scripts/build_opensubdiv.sh`.
  Ochranné `#if !defined(__EMSCRIPTEN__)` kolem desktop-GL includů v `intern/opensubdiv/internal/evaluator/eval_output_gpu.h` a `gpu_compute_evaluator.cc` převzaty z `patches/0111-opensubdiv-gpu-eval-guard-desktop-gl-includes.patch` (v našem forku Blenderu, větev `ipad`).

## Blender essentials node assety (CC0) — projects.blender.org, větev `blender-v5.2-release`
- `demo/node-assets/nodes/{geometry,shading,compositing}_nodes_essentials.blend` + `geometry_nodes_dynamics_assets`, `procedural_hair_node_assets`, `principal_components` (z Blender 5.2 desktop, CC0): assety pro modifikátory Array, Scatter on Surface apod. (git-lfs upstreamu je neanonymní, proto vendorováno; starší verze souboru se v 5.3 alpha načítají).

## numpy 2.3.4 (static, wasm) — `scripts/build_numpy.sh`
- Source: numpy 2.3.4 sdist (BSD-3-Clause). Cross-compile recipe (meson cross file values `longdouble_format='IEEE_QUAD_LE'`, `-Wno-return-type`, cython from the build machine) follows numpy PR #24603 / numpy "cross compilation" docs and the Pyodide numpy recipe (pyodide/pyodide-recipes, MPL-2.0 recipe, ideas only, no files copied). Static linking via CPython inittab is our own (`numpy_inittab.o`).
- `demo/app-templates/*/startup.blend`: šablony File ▸ New (2D Animation, Sculpting, Storyboarding, VFX, Video Editing), zkopírováno z Blenderu 5.2 (GPL), protože v forku jsou git-lfs ukazatele.

## mcp/ (Blender Web MCP)
- Názvy nástrojů (`get_scene_info`, `get_object_info`, `get_viewport_screenshot`, `execute_blender_code`) převzaty z ahujasid/blender-mcp (MIT) kvůli kompatibilitě promptů; kód je vlastní. Závislosti: `@modelcontextprotocol/sdk` (MIT), `ws` (MIT), `zod` (MIT).
- GMP 6.3.0 (LGPL-3.0-or-later / GPL-2.0-or-later), https://gmplib.org, stejná verze jako Blender, přeloženo do wasm `scripts/build_gmp.sh`, bez úprav.
- Manifold v3.4.1 (Apache-2.0), https://github.com/elalish/manifold, stejná verze jako Blender, přeloženo do wasm `scripts/build_manifold.sh` (`MANIFOLD_PAR=OFF`), bez úprav.

## coi-serviceworker (vzor pro `demo/public/sw.js`)
- Autor: Guido Zuidhof, MIT, https://github.com/gzuidhof/coi-serviceworker. Převzat jen princip (service worker přidá COOP/COEP/CORP hlavičky, stránka se po registraci jednou znovu načte); kód `sw.js` je vlastní (+ offline cache). Použito v `demo/public/sw.js`, `demo/src/main.js` (O1a/O1b, 15.–17. 11. 2026).

## SQLite 3.51.3 (public domain) + bzip2 1.0.8 (BSD-like), static, wasm — `scripts/build_sqlite_bz2.sh`
Python moduly `sqlite3` a `bz2` (F9 28. 11.; Blender 5.3 `_bpy_internal/disk_file_hash_service/backend_sqlite.py` sqlite používá). Zdroje https://www.sqlite.org/2026/sqlite-autoconf-3510300.tar.gz (amalgamace) a http://http.debian.net/debian/pool/main/b/bzip2/bzip2_1.0.8.orig.tar.gz (verze jako Blender 5.3 `versions.cmake`), beze změn.

## OpenJPEG 2.5.3 (BSD-2-Clause, static, wasm) — `scripts/build_openjpeg.sh`
JPEG 2000 čtení/zápis (`WITH_IMAGE_OPENJPEG`, V2f 28. 11.). Zdroj https://github.com/uclouvain/openjpeg/archive/v2.5.3.tar.gz (verze jako Blender 5.3 `versions.cmake`), beze změn, bez vláken a nástrojů.

## libharu 2.4.5 (zlib/libpng licence, static, wasm) — `scripts/build_libharu.sh`
Grease Pencil ▸ Export ▸ PDF (`WITH_HARU`, F6 28. 11.). Zdroj https://github.com/libharu/libharu/archive/refs/tags/v2.4.5.tar.gz (verze jako Blender 5.3 `versions.cmake`), beze změn; jen `-DMATH_LIB=m -DM_LIB=m` (emscripten má libm v libc). Licence je s GPL kompatibilní.

## libwebp 1.6.0 (BSD-3-Clause, static, wasm) — `scripts/build_libwebp.sh`
Čtení/zápis .webp (`WITH_IMAGE_WEBP`, V2f 28. 11.). Zdroj https://storage.googleapis.com/downloads.webmproject.org/releases/webp/libwebp-1.6.0.tar.gz (verze jako Blender 5.3 `versions.cmake`), beze změn; libwebp, libsharpyuv, libwebpdemux, libwebpmux, bez SIMD a vláken. BSD je s GPL kompatibilní.

## FFTW 3.3.10 (GPL-2.0-or-later, static, wasm) — `scripts/build_fftw3.sh`
Ocean modifier a FFT ve Glare/Convolve compositoru (`WITH_FFTW3=ON`, F2b). Zdroj https://www.fftw.org/fftw-3.3.10.tar.gz, beze změn; libfftw3, libfftw3f, libfftw3f_threads. Blender je GPL, takže kompatibilní.

## FFmpeg 7.1 + x264 (GPL-2.0-or-later, static, wasm) — `scripts/build_ffmpeg.sh`
Export/import videa (`WITH_CODEC_FFMPEG=ON`, V2, jen PC build). FFmpeg https://ffmpeg.org/releases/ffmpeg-7.1.tar.xz, x264 https://code.videolan.org/videolan/x264 (stable), beze změn, bez asm, jen vybrané kodeky/muxery. Blender je GPL, takže kompatibilní; H.264 má patentová omezení → jen PC build.

## Inter (UI font of the launch screen) — L3 12. 12. 2026
- `demo/public/fonts/Inter.woff2` = unchanged copy of `blender/release/datafiles/fonts/Inter.woff2` (Blender 5.3 ships it as its UI font). Inter by Rasmus Andersson, https://github.com/rsms/inter, SIL Open Font License 1.1. Replaces the Google Fonts Roboto request (no third-party request from the launch screen).
