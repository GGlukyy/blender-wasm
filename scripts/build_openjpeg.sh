#!/usr/bin/env bash
# OpenJPEG 2.5.3 (BSD-2-Clause, verze jako Blender 5.3 versions.cmake) → wasm-sysroot/lib/libopenjp2.a.
# JPEG 2000 čtení/zápis (WITH_IMAGE_OPENJPEG, V2f). Bez nástrojů, bez vláken.
set -euo pipefail
source "$(dirname "$0")/dep_common.sh"
src=$(fetch_extract "https://github.com/uclouvain/openjpeg/archive/v2.5.3.tar.gz" "openjpeg-v2.5.3.tar.gz" "openjpeg-2.5.3")
em_cmake "$src" openjpeg -DBUILD_CODEC=OFF -DBUILD_TESTING=OFF -DBUILD_STATIC_LIBS=ON -DOPJ_USE_THREAD=OFF -DBUILD_THIRDPARTY=OFF
log "done"
