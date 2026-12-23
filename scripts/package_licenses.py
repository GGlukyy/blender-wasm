#!/usr/bin/env python3
"""L7: <package>/licenses/: licence texts of everything in the package + index.html with the exact source. Stops (exit 1) when a linked library is
not listed here, a licence file is missing or public/source.json does not belong to the packaged wasm. package_licenses.py <package dir>"""
import hashlib, html, json, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D, EM = "deps/src", "emsdk/upstream/emscripten"
PORT, FORK = "https://github.com/GGlukyy/blender-wasm", "https://github.com/GGlukyy/blender"
# name, version, licence as the project states it, source, licence files, static libraries (regex; "" = not a library)
C = [
 ("Abseil", "in Dawn", "Apache-2.0", "https://github.com/abseil/abseil-cpp", [f"{D}/dawn/third_party/abseil-cpp/LICENSE"], r"libabsl_\*"),
 ("Brotli", "1.0.9", "MIT", "https://github.com/google/brotli", [f"{D}/brotli-1.0.9/LICENSE"], r"libbrotli.*"),
 ("bzip2", "1.0.8", "bzip2 licence", "https://sourceware.org/bzip2/", [f"{D}/bzip2-1.0.8/LICENSE"], r"libbz2"),
 ("CPython", "3.13.13", "PSF-2.0", "https://www.python.org", [f"{D}/Python-3.13.13/LICENSE"], r"libpython3\.13"),
 ("Dawn / Tint", "{dawn}", "BSD-3-Clause", "https://dawn.googlesource.com/dawn", [f"{D}/dawn/LICENSE"], r"libtint_\*"),
 ("emdawnwebgpu", "175430", "see text", "https://dawn.googlesource.com/dawn", [f"{D}/dawn/third_party/emdawnwebgpu/LICENSE"], ""),
 ("Eigen", "8a1083e9bf41", "MPL-2.0 (parts: see text)", "https://gitlab.com/libeigen/eigen", [f"{D}/eigen-8a1083e9bf41b91fdea6546681f806154efdc25a/{f}" for f in ("COPYING.README", "COPYING.MPL2", "COPYING.BSD", "COPYING.MINPACK", "COPYING.APACHE")], ""),
 ("Emscripten runtime, musl, LLVM runtimes", "6.0.1", "MIT / NCSA, MIT, Apache-2.0 with LLVM exception", "https://github.com/emscripten-core/emscripten", [f"{EM}/LICENSE"] + [f"{EM}/system/lib/{f}" for f in ("libc/musl/COPYRIGHT", "compiler-rt/LICENSE.TXT", "libcxx/LICENSE.TXT", "libcxxabi/LICENSE.TXT", "libunwind/LICENSE.TXT", "llvm-libc/LICENSE.TXT")], ""),
 ("Expat", "2.7.5", "MIT", "https://github.com/libexpat/libexpat", [f"{D}/libexpat-R_2_7_5/COPYING"], r"libexpat"),
 ("FFmpeg", "7.1", "GPL-2.0-or-later (built with --enable-gpl)", "https://ffmpeg.org", [f"{D}/ffmpeg-7.1/LICENSE.md", f"{D}/ffmpeg-7.1/COPYING.GPLv2", f"{D}/ffmpeg-7.1/COPYING.LGPLv2.1"], r"lib(av|sw).*"),
 ("FFTW", "3.3.10", "GPL-2.0-or-later", "https://www.fftw.org", [f"{D}/fftw-3.3.10/COPYING"], r"libfftw3.*"),
 ("fmt", "12.1.0", "MIT", "https://github.com/fmtlib/fmt", [f"{D}/fmt-12.1.0/LICENSE"], r"libfmt"),
 ("FreeType", "2.13.3", "FTL or GPL-2.0", "https://freetype.org", [f"{D}/freetype-2.13.3/LICENSE.TXT", f"{D}/freetype-2.13.3/docs/FTL.TXT"], r"libfreetype"),
 ("GMP", "6.3.0", "LGPL-3.0-or-later or GPL-2.0-or-later", "https://gmplib.org", [f"{D}/gmp-6.3.0/{f}" for f in ("COPYING.LESSERv3", "COPYINGv2", "COPYINGv3")], r"libgmp(xx)?"),
 ("Imath", "3.2.2", "BSD-3-Clause", "https://github.com/AcademySoftwareFoundation/Imath", [f"{D}/Imath-3.2.2/LICENSE.md"], r"libImath.*"),
 ("libdeflate", "1.18", "MIT", "https://github.com/ebiggers/libdeflate", [f"{D}/libdeflate-1.18/COPYING"], r"libdeflate"),
 ("libharu", "2.4.5", "Zlib", "https://github.com/libharu/libharu", [f"{D}/libharu-2.4.5/LICENSE"], r"libhpdf"),
 ("libjpeg-turbo", "2.1.3", "IJG, BSD-3-Clause, Zlib", "https://github.com/libjpeg-turbo/libjpeg-turbo", [f"{D}/libjpeg-turbo-2.1.3/LICENSE.md", f"{D}/libjpeg-turbo-2.1.3/README.ijg"], r"libjpeg"),
 ("libpng", "1.6.58", "libpng-2.0", "https://github.com/pnggroup/libpng", [f"{D}/libpng-1.6.58/LICENSE"], r"libpng(16)?"),
 ("libtiff", "4.7.1", "libtiff", "https://gitlab.com/libtiff/libtiff", [f"{D}/tiff-4.7.1/LICENSE.md"], r"libtiff"),
 ("libwebp", "1.6.0", "BSD-3-Clause", "https://chromium.googlesource.com/webm/libwebp", [f"{D}/libwebp-1.6.0/COPYING"], r"lib(webp.*|sharpyuv)"),
 ("Manifold", "3.4.1", "Apache-2.0", "https://github.com/elalish/manifold", [f"{D}/manifold-3.4.1/LICENSE"], r"libmanifold"),
 ("minizip-ng", "4.0.10", "Zlib", "https://github.com/zlib-ng/minizip-ng", [f"{D}/minizip-ng-4.0.10/LICENSE"], r"libminizip-ng"),
 ("NumPy", "2.3.4", "BSD-3-Clause (parts: see text)", "https://github.com/numpy/numpy", [f"{D}/numpy-2.3.4/LICENSE.txt", f"{D}/numpy-2.3.4/LICENSES_bundled.txt"], r"libnumpy_static"),
 ("oneTBB", "2022.3.0", "Apache-2.0", "https://github.com/uxlfoundation/oneTBB", [f"{D}/oneTBB-2022.3.0/LICENSE.txt", f"{D}/oneTBB-2022.3.0/third-party-programs.txt"], r"libtbb"),
 ("OpenColorIO", "2.5.0", "BSD-3-Clause", "https://github.com/AcademySoftwareFoundation/OpenColorIO", [f"{D}/OpenColorIO-2.5.0/LICENSE", f"{D}/OpenColorIO-2.5.0/THIRD-PARTY.md"], r"libOpenColorIO"),
 ("OpenEXR", "3.4.10", "BSD-3-Clause", "https://github.com/AcademySoftwareFoundation/openexr", [f"{D}/openexr-3.4.10/LICENSE.md"], r"lib(OpenEXR|Iex|IlmThread).*"),
 ("OpenImageIO", "3.1.13.1", "Apache-2.0", "https://github.com/AcademySoftwareFoundation/OpenImageIO", [f"{D}/OpenImageIO-3.1.13.1/LICENSE.md", f"{D}/OpenImageIO-3.1.13.1/THIRD-PARTY.md"], r"libOpenImageIO.*"),
 ("OpenJPEG", "2.5.3", "BSD-2-Clause", "https://github.com/uclouvain/openjpeg", [f"{D}/openjpeg-2.5.3/LICENSE"], r"libopenjp2"),
 ("OpenJPH", "0.26.3", "BSD-2-Clause", "https://github.com/aous72/OpenJPH", [f"{D}/OpenJPH-0.26.3/LICENSE"], r"libopenjph"),
 ("OpenSubdiv", "3.7.0", "TOST-1.0", "https://github.com/PixarAnimationStudios/OpenSubdiv", [f"{D}/OpenSubdiv-3_7_0/LICENSE.txt", f"{D}/OpenSubdiv-3_7_0/NOTICE.txt"], r"libosd(CPU|GPU)"),
 ("OpenVDB / NanoVDB", "13.0.0", "see text", "https://github.com/AcademySoftwareFoundation/openvdb", [f"{D}/openvdb-13.0.0/LICENSE"], r"libopenvdb"),
 ("pugixml", "1.14", "MIT", "https://github.com/zeux/pugixml", [f"{D}/pugixml-1.14/LICENSE.md"], r"libpugixml"),
 ("pystring", "1.1.3", "BSD-3-Clause", "https://github.com/imageworks/pystring", [f"{D}/pystring-1.1.3/LICENSE"], r"libpystring"),
 ("robin-map", "1.3.0", "MIT", "https://github.com/Tessil/robin-map", [f"{D}/robin-map-1.3.0/LICENSE"], ""),
 ("shaderc, glslang", "{shaderc}", "Apache-2.0; glslang: see text", "https://github.com/google/shaderc", [f"{D}/shaderc/LICENSE", f"{D}/shaderc/third_party/glslang/LICENSE.txt"], r"libshaderc_combined"),
 ("SPIRV-Tools, SPIRV-Headers", "in Dawn", "Apache-2.0; headers: see text", "https://github.com/KhronosGroup/SPIRV-Tools", [f"{D}/dawn/third_party/spirv-tools/LICENSE", f"{D}/dawn/third_party/spirv-headers/src/LICENSE"], r"libSPIRV-Tools.*"),
 ("SQLite", "3.51.3", "public domain", "https://www.sqlite.org/copyright.html", [], r"libsqlite3"),
 ("x264", "{x264}", "GPL-2.0-or-later", "https://code.videolan.org/videolan/x264", [f"{D}/x264/COPYING"], r"libx264"),
 ("yaml-cpp", "0.8.0", "MIT", "https://github.com/jbeder/yaml-cpp", [f"{D}/yaml-cpp-0.8.0/LICENSE"], r"libyaml-cpp"),
 ("zlib", "1.3.1", "Zlib", "https://zlib.net", [f"{D}/zlib-1.3.1/LICENSE"], r"libz"),
 ("Zstandard", "1.5.6", "BSD-3-Clause or GPL-2.0", "https://github.com/facebook/zstd", [f"{D}/zstd-1.5.6/LICENSE"], r"libzstd"),
 ("zstddec (page)", "0.1", "see text", "https://github.com/donmccurdy/zstddec", ["demo/node_modules/zstddec/LICENSE"], ""),
 ("Inter, Noto Sans CJK, Noto fonts", "from Blender", "OFL-1.1", "https://projects.blender.org/blender/blender", ["blender/release/license/spdx/OFL-1.1.txt"], ""),
 ("Blender asset library (brushes, node groups)", "5.3 / 5.2", "see text", "https://projects.blender.org/blender/blender-assets", ["demo/brush-assets/LICENSE"], ""),
 ("Studio lights: worlds", "from Blender", "see text", "https://projects.blender.org/blender/blender", ["blender/release/datafiles/studiolights/world/license.txt"], ""),
 ("Studio lights: matcaps", "from Blender", "see text", "https://projects.blender.org/blender/blender", ["blender/release/datafiles/studiolights/matcap/license.txt"], ""),
 ("Cycles", "from Blender", "Apache-2.0 (parts: see text)", "https://projects.blender.org/blender/cycles", [f"blender/intern/cycles/doc/license/{f}" for f in ("SPDX-license-identifiers.txt", "Apache2-license.txt", "BSD-3-Clause-license.txt", "MIT-license.txt", "Zlib-license.txt")], r"libcycles_\*"),
]
# Blender's extern/: the texts are in Blender's own list (release/license/license.md); this maps library -> name there
EXTERN = {"quadriflow": "QuadriFlow", "rangetree": "RangeTree", "bullet": "Bullet", "md4c": "MD4C", "ufbx": "ufbx", "nanosvg": "NanoSVG", "curve_fit_nd": "Curve-Fit-nD",
          "xxhash": "xxHash", "wcwidth": "WC Width", "mantaflow": "Mantaflow"}
err = []


def rd(p): return open(f"{ROOT}/{p}", encoding="utf-8", errors="replace").read()
def rev(p): return subprocess.run(["git", "-C", f"{ROOT}/{p}", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()[:12]


def main(pkg):
    out = f"{pkg}/licenses"; os.makedirs(out, exist_ok=True)
    ver = {k: rev(f"{D}/{k}") for k in ("dawn", "shaderc", "x264")}
    bl_list = rd("blender/release/license/license.md")
    try: src = json.load(open(f"{pkg}/source.json"))
    except OSError: src = {}
    libs = {}
    for key, label in (("blender", "lean"), ("blender-pc", "full")):
        if not os.path.exists(f"{pkg}/{key}.wasm.zst"): continue
        e = src.get(key)
        if not e: err.append(f"{key}: no source stamp (scripts/source_stamp.py)"); continue
        if hashlib.sha256(open(f"{pkg}/{key}.wasm.zst", "rb").read()).hexdigest() != e["sha256"]: err.append(f"{key}: source.json belongs to another wasm")
        if "dirty" in e["fork"] + e["port"]: err.append(f"{key}: built from uncommitted source {e['fork']} {e['port']}")
        for l in e["libs"]: libs.setdefault(l[:-2], set()).add(label)
    used = {}
    for l, where in libs.items():
        m = re.match(r"libextern_(\w+)", l)
        if m:
            if EXTERN.get(m[1], "?") not in bl_list: err.append(f"{l}: not in Blender's licence list")
            continue
        hit = [c[0] for c in C if c[5] and re.fullmatch(c[5], l)]
        if len(hit) != 1: err.append(f"{l}.a is linked but has {len(hit)} entries in package_licenses.py"); continue
        used.setdefault(hit[0], set()).update(where)
    rows = []
    for name, v, lic, url, files, pat in C:
        if pat and name not in used: continue
        fn = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") + ".txt"
        for f in files:
            if not os.path.exists(f"{ROOT}/{f}"): err.append(f"{name}: licence file missing: {f}")
        if files: open(f"{out}/{fn}", "w").write("\n\n".join((f"===== {os.path.basename(f)} =====\n\n" if len(files) > 1 else "") + rd(f) for f in files if os.path.exists(f"{ROOT}/{f}")))
        only = " (full version only)" if used.get(name) == {"full"} else ""
        rows.append(f'<tr><td><a href="{url}">{html.escape(name)}</a>{only}</td><td>{html.escape(v.format(**ver))}</td><td>' + (f'<a href="{fn}">{html.escape(lic)}</a>' if files else html.escape(lic)) + "</td></tr>")
    open(f"{out}/GPL-3.0.txt", "w").write(rd("blender/release/license/spdx/GPL-3.0-or-later.txt"))
    open(f"{out}/GPL-2.0.txt", "w").write(rd("LICENSE"))
    open(f"{out}/blender-third-party.txt", "w").write(bl_list)
    vj = json.load(open(f"{pkg}/version.json")); link = lambda repo, c: f'<a href="{repo}/tree/{c.removesuffix("-dirty")}">{c[:12]}{" + local changes" if c.endswith("-dirty") else ""}</a>'
    srcrows = f"<tr><td>This page</td><td>{link(PORT, vj['page'])}</td><td></td></tr>" + "".join(
        f"<tr><td>{n}</td><td>{link(PORT, e['port'])}</td><td>{link(FORK, e['fork'])}</td></tr>" for k, n in (("blender", "blender.wasm (iPad, low memory)"), ("blender-pc", "blender-pc.wasm (full version)")) if (e := src.get(k)))
    open(f"{out}/index.html", "w").write(f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Licences and source code</title>
<style>:root{{color-scheme:dark}}body{{font:15px/1.5 system-ui,sans-serif;background:#1d1d1d;color:#e6e6e6;max-width:900px;margin:0 auto;padding:24px 16px}}a{{color:#8ab4f8}}table{{border-collapse:collapse;width:100%}}td,th{{text-align:left;padding:5px 10px 5px 0;border-bottom:1px solid #3d3d3d;vertical-align:top}}</style></head><body>
<p><a href="../">← Back</a></p><h1>Licences and source code</h1>
<p>This is an unofficial port of <a href="https://www.blender.org">Blender</a> to the browser, not affiliated with or endorsed by the Blender Foundation. Blender is a registered trademark of the Blender Foundation.</p>
<p>Blender: © Blender Authors, GNU GPL (<a href="GPL-3.0.txt">GPL 3.0 text</a>, <a href="GPL-2.0.txt">GPL 2.0 text</a>). The WebAssembly and WebGPU port was made by HeyPuter (<a href="https://github.com/HeyPuter/blender-wasm">blender-wasm</a>, <a href="https://github.com/HeyPuter/blender">blender</a>) and modified by GGlukyy in 2026. The programs come with no warranty.</p>
<h2>Exact source of this version</h2><table><tr><th>File</th><th>blender-wasm</th><th>Blender fork</th></tr>{srcrows}</table>
<p>The build scripts of all libraries below are in <a href="{PORT}/tree/{vj['page'].removesuffix('-dirty')}/scripts">scripts/build_*.sh</a>, with the exact versions.</p>
<h2>Libraries, fonts and assets</h2><table><tr><th>Part</th><th>Version</th><th>Licence</th></tr>{''.join(rows)}</table>
<p>Code that is part of Blender's own source (Bullet, QuadriFlow, Mantaflow, ufbx and others) and the fonts: <a href="blender-third-party.txt">Blender's list of third-party licences</a>.</p></body></html>""")
    if err: print("\n".join("LICENCES FAIL " + e for e in err)); sys.exit(1)
    os.remove(f"{pkg}/source.json"); print(f"LICENCES OK {len(rows)} parts, {len(libs)} linked libraries, page {vj['page'][:12]}")


main(sys.argv[1])
