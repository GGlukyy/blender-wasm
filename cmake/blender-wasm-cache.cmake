# CMake initial-cache for the full Blender → WASM build (WITH_BLENDER=ON).
# Initial target: get DNA/RNA codegen running (host tools via node) + the core
# modules compiling. Headless for now (no GL/GHOST) to minimize configure walls;
# WebGPU backend + GUI come after the core builds. Passed via `cmake -C`.

set(WITH_BLENDER             ON  CACHE BOOL "")
set(WITH_PYTHON              ON  CACHE BOOL "")
set(WITH_PYTHON_MODULE       OFF CACHE BOOL "")
set(WITH_PYTHON_INSTALL      OFF CACHE BOOL "")
set(WITH_LIBS_PRECOMPILED    OFF CACHE BOOL "")
set(WITH_STRICT_BUILD_OPTIONS OFF CACHE BOOL "")

# --- our cross-compiled CPython 3.13 in the wasm sysroot -------------------
set(PYTHON_VERSION       "3.13" CACHE STRING "")
set(PYTHON_INCLUDE_DIR   "${CMAKE_SOURCE_DIR}/../wasm-sysroot/include/python3.13" CACHE PATH "")
set(PYTHON_INCLUDE_DIRS  "${CMAKE_SOURCE_DIR}/../wasm-sysroot/include/python3.13" CACHE PATH "")
set(PYTHON_LIBRARY       "${CMAKE_SOURCE_DIR}/../wasm-sysroot/lib/libpython3.13.a" CACHE FILEPATH "")
set(PYTHON_LIBPATH       "${CMAKE_SOURCE_DIR}/../wasm-sysroot/lib" CACHE PATH "")
set(WITH_PYTHON_NUMPY    OFF CACHE BOOL "")
# HOST python: runs codegen scripts (discover_nodes.py etc.), not the wasm one
set(PYTHON_EXECUTABLE     "/usr/bin/python3" CACHE FILEPATH "")

# --- GPU: WebGPU backend (our gpu/webgpu/), no GL/Vulkan -------------------
# Headless GHOST (no window); EEVEE renders offscreen through the WebGPU device
# obtained from JS (emscripten_webgpu_get_device), bypassing GL/Vulkan context.
set(WITH_HEADLESS            OFF CACHE BOOL "")
set(WITH_GHOST_WEB           ON  CACHE BOOL "")
set(WITH_WEBGPU_BACKEND      ON  CACHE BOOL "")
set(WITH_OPENGL_BACKEND      OFF CACHE BOOL "")
set(WITH_VULKAN_BACKEND      OFF CACHE BOOL "")
set(WITH_GHOST_SDL           OFF CACHE BOOL "")
# The web GHOST backend is the only one; disable the desktop backends so their
# find_package(X11 REQUIRED) / Wayland probes don't wall a headless CI runner
# (they only passed locally because the dev box has libx11-dev installed).
set(WITH_GHOST_X11           OFF CACHE BOOL "")
set(WITH_GHOST_WAYLAND       OFF CACHE BOOL "")
set(WITH_OPENIMAGEDENOISE    OFF CACHE BOOL "")
set(WITH_INTERNATIONAL       OFF CACHE BOOL "")
set(WITH_HARFBUZZ            OFF CACHE BOOL "")
set(WITH_FRIBIDI            OFF CACHE BOOL "")

# --- trim heavy/irrelevant features to reach codegen fast ------------------
set(WITH_CYCLES              OFF CACHE BOOL "")
set(WITH_OPENVDB             ON  CACHE BOOL "")   # scripts/build_openvdb.sh (kolo 66): Voxel Remesh, Mesh to Volume
set(OPENVDB_ROOT_DIR         "${CMAKE_SOURCE_DIR}/../wasm-sysroot" CACHE PATH "")
set(WITH_OPENVDB_BLOSC       OFF CACHE BOOL "")
set(WITH_OPENVDB_3_ABI_COMPATIBLE OFF CACHE BOOL "")
set(WITH_OPENSUBDIV          ON  CACHE BOOL "")
set(OPENSUBDIV_ROOT_DIR      "${CMAKE_SOURCE_DIR}/../wasm-sysroot" CACHE PATH "")
set(WITH_OPENCOLORIO         OFF CACHE BOOL "")
set(WITH_OPENIMAGEIO         ON  CACHE BOOL "")
set(WITH_TBB                 ON  CACHE BOOL "")
set(WITH_TBB_MALLOC_PROXY    OFF CACHE BOOL "")
set(WITH_LIBMV               OFF CACHE BOOL "")
set(WITH_DRACO               OFF CACHE BOOL "")
set(WITH_MESHOPTIMIZER       OFF CACHE BOOL "")
set(WITH_MOD_FLUID           ON  CACHE BOOL "")   # bundled extern/mantaflow (kolo 66): Fluid (kouř/voda)
set(WITH_AUDASPACE           OFF CACHE BOOL "")
set(WITH_CODEC_FFMPEG        OFF CACHE BOOL "")
set(WITH_CODEC_SNDFILE       OFF CACHE BOOL "")
set(WITH_SDL                 OFF CACHE BOOL "")
set(WITH_JACK                OFF CACHE BOOL "")
set(WITH_PULSEAUDIO          OFF CACHE BOOL "")
set(WITH_OPENAL              OFF CACHE BOOL "")
set(WITH_FFTW3               ON  CACHE BOOL "")   # F2b: Ocean + Glare FFT, scripts/build_fftw3.sh
set(FFTW3_ROOT_DIR           "${CMAKE_SOURCE_DIR}/../wasm-sysroot" CACHE PATH "")
set(WITH_IMAGE_WEBP          ON  CACHE BOOL "")   # V2f: .webp čtení/zápis, scripts/build_libwebp.sh
set(WEBP_ROOT_DIR            "${CMAKE_SOURCE_DIR}/../wasm-sysroot" CACHE PATH "")
set(WITH_IMAGE_OPENJPEG      ON  CACHE BOOL "")   # V2f: JPEG 2000, scripts/build_openjpeg.sh
set(OPENJPEG_ROOT_DIR        "${CMAKE_SOURCE_DIR}/../wasm-sysroot" CACHE PATH "")
set(WITH_GMP                 ON  CACHE BOOL "") # H35: Exact boolean, scripts/build_gmp.sh
set(WITH_POTRACE             OFF CACHE BOOL "")
set(WITH_HARU                ON  CACHE BOOL "")   # F6: GP PDF export, scripts/build_libharu.sh
set(HARU_ROOT_DIR            "${CMAKE_SOURCE_DIR}/../wasm-sysroot" CACHE PATH "")
set(WITH_MANIFOLD            ON  CACHE BOOL "") # H35, scripts/build_manifold.sh
set(WITH_QUADRIFLOW          ON  CACHE BOOL "")   # bundled extern/quadriflow (kolo 66): Quad Remesh
set(WITH_INPUT_NDOF          OFF CACHE BOOL "")
set(WITH_BULLET              ON  CACHE BOOL "")   # bundled extern/bullet2 (kolo 66): Rigid Body
set(WITH_COMPOSITOR_CPU      OFF CACHE BOOL "")
set(WITH_XR_OPENXR           OFF CACHE BOOL "")
set(WITH_ALEMBIC             OFF CACHE BOOL "")
set(WITH_USD                 OFF CACHE BOOL "")
set(WITH_HYDRA               OFF CACHE BOOL "")
set(WITH_MATERIALX           OFF CACHE BOOL "")

# emscripten ships arm_neon.h emulation → Blender's NEON probe misfires.
set(SUPPORTS_NEON_BUILD      FALSE CACHE INTERNAL "")
set(WITH_TESTS               OFF CACHE BOOL "")
set(WITH_GTESTS              OFF CACHE BOOL "")
set(CMAKE_INSTALL_PREFIX     "${CMAKE_BINARY_DIR}/install" CACHE PATH "")
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY BOTH CACHE STRING "")
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE BOTH CACHE STRING "")
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE BOTH CACHE STRING "")

# libpython bundles its own expat (pyexpat) next to our libexpat.a; 2 internal
# symbols (g_reparseDeferralEnabledDefault, _INTERNAL_trim_to_complete_utf8_characters)
# are defined twice. Both copies are equivalent -> first one wins.
# + emdawnwebgpu port: provides wgpu* (see source/blender/gpu/CMakeLists.txt)
# + brotli (FreeType WOFF2/Brotli fonts): FreeType is in libs but brotli was never on the link line
set(_wl "${CMAKE_SOURCE_DIR}/../wasm-sysroot/lib")
set(CMAKE_EXE_LINKER_FLAGS "--use-port=emdawnwebgpu -Wl,--allow-multiple-definition ${_wl}/libbrotlidec.a ${_wl}/libbrotlicommon.a" CACHE STRING "")

# Like blender_release.cmake. ON = abort() in release code too (guardedalloc errors, BMESH_ASSERT): Blender died where desktop prints a line.
set(WITH_ASSERT_ABORT        OFF CACHE BOOL "" FORCE)
