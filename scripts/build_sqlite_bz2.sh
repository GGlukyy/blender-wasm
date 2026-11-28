#!/usr/bin/env bash
# SQLite 3.51.3 (public domain) + bzip2 1.0.8 (BSD-like) → wasm-sysroot (libsqlite3.a, libbz2.a). Verze jako Blender 5.3 versions.cmake.
# Python je přeložený s _sqlite3 a _bz2, ale knihovny chyběly (link s ERROR_ON_UNDEFINED_SYMBOLS=0) → `import _sqlite3` na webu visel (F9).
set -euo pipefail
source "$(dirname "$0")/dep_common.sh"
s=$(fetch_extract "https://www.sqlite.org/2026/sqlite-autoconf-3510300.tar.gz" "sqlite-autoconf-3510300.tar.gz" "sqlite-autoconf-3510300")
b="$BLD/sqlite"; rm -rf "$b"; mkdir -p "$b"
emcc $WASM_CFLAGS -DSQLITE_THREADSAFE=1 -DSQLITE_OMIT_LOAD_EXTENSION -DSQLITE_ENABLE_FTS5 -DSQLITE_ENABLE_JSON1 -c "$s/sqlite3.c" -o "$b/sqlite3.o"
emar rcs "$SYSROOT/lib/libsqlite3.a" "$b/sqlite3.o"; cp -f "$s/sqlite3.h" "$s/sqlite3ext.h" "$SYSROOT/include/"
z=$(fetch_extract "http://http.debian.net/debian/pool/main/b/bzip2/bzip2_1.0.8.orig.tar.gz" "bzip2_1.0.8.orig.tar.gz" "bzip2-1.0.8")
b="$BLD/bzip2"; rm -rf "$b"; mkdir -p "$b"
for f in blocksort huffman crctable randtable compress decompress bzlib; do emcc $WASM_CFLAGS -D_FILE_OFFSET_BITS=64 -c "$z/$f.c" -o "$b/$f.o"; done
emar rcs "$SYSROOT/lib/libbz2.a" "$b"/*.o; cp -f "$z/bzlib.h" "$SYSROOT/include/"
log "done"
