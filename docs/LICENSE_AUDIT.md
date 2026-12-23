# Licence & Public Claims Audit (`out/pages`)

## Findings (12 max, launch blockers first)

### 1. [BLOCKER] Live published build has URL code-execution hole (`S1`) and broken iPad 2nd menu save (`G13`), plus shared `github.io` storage origin
- **Where:** `docs/STATUS.md:3`, `docs/STATUS.md:22`, `demo/index.html:213`, `docs/launch/STRANKA.md:70`
- **What is wrong:** The currently live deployment (P4) lets a crafted link (`?auto=tmpl&tmpl=…`, `?shadowpool=…`, `?mcp=wss://…`) run arbitrary Python in a visitor's Blender without a click — falsifying `"your files never leave your device"` (`demo/index.html:213`, `docs/launch/STRANKA.md:70`) — and drops `File ▸ Save` menu downloads on iPad from the 2nd save onward. Both are fixed in local `out/pages`, not yet published. Also, hosting at `<user>.github.io/<repo>` shares OPFS/IndexedDB/localStorage with every other GitHub Pages repo of the same account (`docs/STATUS.md:22`).
- **Smallest fix:** Publish the rebuilt `S1`+`G13` `out/pages` via `scripts/publish_pages.sh` before posting any public link, and serve from a dedicated custom domain (or separate GitHub account) before public launch.

### 2. [BLOCKER] Official Blender logo and `"Blender"` app name used as site icon, iPad Home Screen app icon/title, and `?splash=old` hero logo
- **Where:** `demo/index.html:10`, `demo/index.html:12`, `demo/index.html:45`, `demo/index.html:90-96`, `demo/index.html:122`, `README.md:1` (plus `demo/public/favicon.svg`, `demo/public/apple-touch-icon.png`, `demo/public/app.webmanifest` per `scripts/rename_brand.sh:4,19`)
- **What is wrong:** `apple-mobile-web-app-title` is `"Blender"`, `favicon.svg` and `apple-touch-icon.png` use the official Blender logo, and `?splash=old` (`demo/index.html:90-96`) renders the full-colour Blender logo. Installed on an iPad Home Screen, it impersonates an official Blender Foundation app. Blender's logo and trademark are not licensed under the GPL. Leading the product name with `"Blender Web"` (`demo/index.html:122`, `README.md:1`) also conflicts with Blender Foundation trademark rules (`docs/launch/STRANKA.md:5-7`).
- **Smallest fix:** Pick the independent brand name (e.g. `Polyslate`), run `ICON=1 bash scripts/rename_brand.sh "Polyslate"`, replace `demo/index.html:10` with `<meta name="apple-mobile-web-app-title" content="Polyslate" />`, and delete the `.sp-old` elements and switch (`demo/index.html:50-59`, `demo/index.html:64-85`, `demo/index.html:88-111`).

### 3. [BLOCKER] `out/pages` distributes ~105 MB of binaries and fonts with zero licence texts or third-party copyright notices
- **Where:** `demo/index.html:212`, `demo/index.html:217-220`, `demo/index.html:224-228`, `scripts/package_pages.sh:7-10`
- **What is wrong:** Visitors download `blender.wasm.zst`, `blender-pc.wasm.zst`, `assets.tar.zst`, `fonts/Inter.woff2`, `font-cjk.woff2`, and bundled `zstddec`, but `out/pages` contains neither GPL licence text nor required BSD/MIT/Apache-2.0/zlib/SIL OFL-1.1 copyright notices and disclaimers, and the UI has no link to any licence document.
- **Smallest fix:** Ship `GPL-3.0.txt`, `GPL-2.0.txt`, and `THIRD-PARTY-LICENSES.txt` (combining `blender/release/license/THIRD-PARTY-LICENSES.txt` with web-port notices for `HeyPuter`, `zstddec`, `Inter.woff2`, `Noto Sans CJK Regular.woff2`, and all `scripts/build_*.sh` libraries) under `demo/public/licenses/`, and append to `demo/index.html:228`:
  ```html
  <a href="./licenses/THIRD-PARTY-LICENSES.txt" target="_blank" rel="noreferrer" data-cs="Licence a knihovny (GPL)">Licences &amp; notices (GPL)</a>
  ```

### 4. [BLOCKER] Repo `LICENSE` is GPL-2.0, while `blender.wasm` statically links Apache-2.0 libraries (`Manifold` etc.)
- **Where:** `LICENSE:1-2`, `docs/THIRD_PARTY.md:3`, `docs/THIRD_PARTY.md:22`, `cmake/blender-wasm-cache.cmake:44,51,52,57,75`
- **What is wrong:** `LICENSE` is GPL v2 (`LICENSE:1-2`), whereas `blender.wasm` and `blender-pc.wasm` link `Manifold v3.4.1` (`Apache-2.0`, `docs/THIRD_PARTY.md:22`) and other libraries commonly under Apache-2.0 (`oneTBB`, `OpenImageIO`, `OpenColorIO`, `OpenVDB`, `shaderc`, `Mantaflow`). Apache-2.0 is incompatible with `GPL-2.0-only` and compatible with Blender's `GPL-2.0-or-later` only when the combined binary is distributed under **`GPL-3.0-or-later`**. Whether `HeyPuter/blender-wasm` and `HeyPuter/blender` files carry `GPL-2.0-or-later` or `GPL-2.0-only` headers is not verified here (not a lawyer, needs checking).
- **Smallest fix:** Verify `HeyPuter/blender-wasm` and `HeyPuter/blender` permit `GPL-2.0-or-later` (not a lawyer, needs checking); include `GPL-3.0.txt` as the binary licence alongside `LICENSE` (GPL-2.0 for `GPL-2.0-or-later` source files), and state in `demo/index.html:212` and `README.md:42`: `"Binaries distributed under GPL-3.0-or-later; source GPL-2.0-or-later and compatible licences."`

### 5. [BLOCKER] Source links do not resolve to the exact commit of the running `.wasm` (and launcher omits the Blender fork completely)
- **Where:** `demo/index.html:225`, `demo/src/main.js:175-179`, `demo/src/main.js:898-899`, `demo/src/main.js:3194-3196`, `scripts/publish_pages.sh:9-12`, `scripts/build_ffmpeg.sh:9`
- **What is wrong:**
  1. `demo/index.html:225` links only to `https://github.com/GGlukyy/blender-wasm` (`HEAD`) and omits `GGlukyy/blender` altogether (unreachable if Blender fails to boot).
  2. `CREDIT_PY` (`demo/src/main.js:3194,3196`) links to floating repo roots, while the deployed `.wasm` lags behind pushed branches (`docs/STATUS.md:46,50`: `out/pages` runs `7fe064c334c`, while `ipad-5.3.1` is at `ca4f3523d06`).
  3. `version.json` stores only `{"v": <epoch_ms>}` and `scripts/publish_pages.sh:11` force-pushes an orphan `gh-pages` commit with no source SHA.
  4. `scripts/build_ffmpeg.sh:9` clones unpinned `x264.git` (`--depth 1` default branch).
- **Smallest fix:** Pin `x264` to an exact commit hash in `scripts/build_ffmpeg.sh:9`; write `{"v": <ms>, "wasm_sha": "<sha>", "blender_sha": "<lean_sha>", "blender_pc_sha": "<pc_sha>"}` into `version.json` when staging builds; link those exact commit URLs in `#sp-build` (`demo/src/main.js:898`) and `CREDIT_PY`; and add after `demo/index.html:225`:
  ```html
  <a id="sp-src-blender" href="https://github.com/GGlukyy/blender/tree/7fe064c334c" target="_blank" rel="noreferrer" data-cs="Zdrojový kód Blenderu (fork)">Blender fork source</a>
  ```

### 6. [HIGH] Leftover Puter Labs branding, links, and social card in `demo/index.html` and `demo/public/`, while HeyPuter copyright/fork notice is incomplete
- **Where:** `demo/index.html:24`, `demo/index.html:30-33`, `demo/index.html:42-43`, `demo/index.html:64-85`, `demo/index.html:217-218`, `scripts/package_pages.sh:11` (plus `demo/public/blender-browser-card-354898ad.png`)
- **What is wrong:** `demo/index.html:24,30-33,42-43` still hardcodes `og:site_name="Puter Labs"` and `https://developer.puter.com/labs/blender-web/blender-browser-card-354898ad.png` (only rewritten when `RELEASE=1`), `demo/public/blender-browser-card-354898ad.png` ships HeyPuter's card image into `out/pages/`, and `<header class="top-nav sp-old">` (`demo/index.html:64-85`) still embeds the Puter logo SVG, `href="https://puter.com"` (missed by `scripts/package_pages.sh:11`, which only greps `developer\.puter\.com`), `"Puter Labs"`, and a top-nav `"GitHub"` link to `heyputer/blender-wasm`. Conversely, `demo/index.html:217-218` and `README.md:42` omit HeyPuter's copyright line, modification notice (GPL §2(a)), and link to `HeyPuter/blender`.
- **Smallest fix:** Remove `demo/index.html:64-85`, replace `demo/public/blender-browser-card-354898ad.png` and `demo/index.html:24-43` with own social card metadata, change `scripts/package_pages.sh:11` grep pattern to `"plausible|puter\.com|Puter Labs|Brought to you by"`, and update `demo/index.html:217-219` to:
  ```html
  Powered by <a href="https://www.blender.org" target="_blank" rel="noreferrer">Blender®</a> 5.3 (© Blender Foundation, GPL) · Modified from
  <a href="https://github.com/heyputer/blender-wasm" target="_blank" rel="noreferrer">HeyPuter/blender-wasm</a> &amp;
  <a href="https://github.com/heyputer/blender" target="_blank" rel="noreferrer">HeyPuter/blender</a> (2026).
  Blender is a registered trademark of the Blender Foundation.
  ```

### 7. [HIGH] `docs/THIRD_PARTY.md` omits ~25+ statically linked libraries, `font-cjk.woff2`, `zstddec`, `Emscripten/emdawnwebgpu`, and `demo/brush-assets/`
- **Where:** `docs/THIRD_PARTY.md:1-47`, `demo/package.json:12-14`
- **What is wrong:** `docs/THIRD_PARTY.md` documents 13 items and omits `CPython 3.13.13`, `zlib`, `fmt`, `Imath`, `zstd`, `libjpeg-turbo`, `libdeflate`, `robin-map`, `yaml-cpp`, `expat`, `pystring`, `oneTBB`, `Eigen`, `pugixml`, `Brotli`, Pixar `OpenSubdiv`'s own licence, `libpng`, `minizip-ng`, `OpenJPH`, `libtiff`, `FreeType`, `OpenEXR`, `OpenColorIO`, `OpenImageIO`, `OpenVDB`, `Dawn/Tint`, `SPIRV-Tools`, `shaderc/glslang`, Blender `extern/` (`Bullet`, `QuadriFlow`, `Mantaflow`), `Emscripten/emdawnwebgpu`, `zstddec`, `Noto Sans CJK Regular.woff2` (`font-cjk.woff2`), and `demo/brush-assets/`. Meanwhile `demo/package.json:12-13` lists unused `"events"` and `"tar-stream"`.
- **Smallest fix:** Populate `docs/THIRD_PARTY.md` (and `out/pages/licenses/THIRD-PARTY-LICENSES.txt`) from every `deps/src/*/LICENSE*` and `blender/release/license/THIRD-PARTY-LICENSES.txt`, and delete `"events"` and `"tar-stream"` from `demo/package.json:12-13`.

### 8. [HIGH] Page `<title>` and social meta descriptions omit `"unofficial"` and read like an official Blender service
- **Where:** `demo/index.html:13-17`, `demo/index.html:25-29`, `demo/index.html:37-41`
- **What is wrong:** `<title>Blender Web — Online Blender in the Browser</title>`, `og:title` / `twitter:title` (`"Blender in the Browser"`), and all three descriptions (`"Access Blender online, entirely on the web..."`) omit `"unofficial"`, making search snippets and social embeds appear official.
- **Exact replacement text:**
  - `demo/index.html:13`: `<title><NAME> — Unofficial Browser Port of Blender 5.3</title>`
  - `demo/index.html:15-16` (and `27-28`, `39-40`): `content="Unofficial browser port of Blender 5.3 (WebAssembly + WebGPU). Runs locally in your browser with no install. Not affiliated with the Blender Foundation."`
  - `demo/index.html:25` and `demo/index.html:37`: `content="<NAME> — Unofficial Browser Port of Blender"`

### 9. [HIGH] `README.md` and `docs/launch/STRANKA.md` present iPad features as confirmed on real hardware while `STATUS.md` marks them pending
- **Where:** `README.md:7`, `README.md:10`, `docs/launch/STRANKA.md:25`, `docs/launch/STRANKA.md:36-38`, `docs/launch/STRANKA.md:45`
- **What is wrong:** `README.md:7` shows an unqualified `iPad Safari | supported` badge and `STRANKA.md:36-38,45` states Pencil pressure/tilt, `2-finger tap = Undo, 3-finger tap = Redo`, and crash-recovery autosave as tested on `iPad Air (M1, 8 GB)`. Per `docs/STATUS.md:13-21,27,47,53` and `docs/launch/PRUVODCE_DOTYK.md:22`, all 22.–23. 12. changes (`G13`, `G14`, `H82`, `H87`, `H88`, `P4`) and 2/3-finger tap undo/redo have only run on PC + WebKit simulator; real Safari storage writes, download prompts, and Pencil feel remain unconfirmed.
- **Smallest fix:** Complete the 7 real-iPad checks in `docs/STATUS.md:14-21` before launch; until then, replace `README.md:7` with `![iPad Safari](https://img.shields.io/badge/iPad_Safari-beta-000000?logo=apple&logoColor=white)` and mark 2/3-finger tap undo/redo as `(beta)` in `docs/launch/STRANKA.md:37`.

### 10. [MEDIUM] Full-build routing and video-export claims contradict `G15` ≤4 GB lean fallback and compiled FFmpeg codecs
- **Where:** `README.md:24`, `docs/launch/STRANKA.md:40`
- **What is wrong:** `README.md:24` claims `"Cycles only in the full build (desktop default, iPad opt-in)"` and `STRANKA.md:40` claims `"Desktop build adds Cycles (CPU), fluid simulation and video export."` Since `G15` (`docs/STATUS.md:8`, `demo/src/main.js:565-572`), desktops/Chromebooks reporting `<= 4 GB` RAM (`navigator.deviceMemory <= 4`) and multi-touch laptops/phones also get the lean build by default. Furthermore, video export supports only compiled codecs (silent MP4/H.264 — no audio, no WebM/VP9/AV1 encoder per `docs/THIRD_PARTY.md:43`).
- **Exact replacement text:**
  - `README.md:24`: `- Cycles, fluid simulation & silent MP4/H.264 export only in the full build (>4 GB desktop default; opt-in on iPad and ≤4 GB devices) · Blender UI in English only · needs WebGPU (Chrome/Edge, Safari on iPadOS 26+)`
  - `docs/launch/STRANKA.md:40`: `- Full build (default on desktops with >4 GB RAM; opt-in "Full version (experimental)" in ⚙ Settings on iPad and ≤4 GB devices) adds Cycles (CPU), fluid simulation and silent MP4/H.264 video export.`

### 11. [MEDIUM] Wrong fork branch & broken build commands in `README.md`; placeholders, stale download size, and outdated Czech-banner claims in `docs/launch/`
- **Where:** `README.md:35`, `README.md:38`, `docs/launch/STRANKA.md:24`, `docs/launch/STRANKA.md:46`, `docs/launch/STRANKA.md:57`, `docs/launch/STRANKA.md:75`, `docs/launch/PRUVODCE_DOTYK.md:64`, `docs/launch/PRUVODCE_DOTYK.md:67`
- **What is wrong:**
  1. `README.md:38` says `(branch ipad)`, whereas 5.3.1 lives on `ipad-5.3.1` (`docs/STATUS.md:50`) and `Makefile:15` pins `7fe064c334c`.
  2. `README.md:35` `make all && make blender-web` fails on a clean clone (`Makefile:52` `all: toolchain blender` skips `blender-assets`, `deps`, `configure-blender`, and compilation, and `blender-web` writes to `web/`, not `demo/public/`).
  3. `docs/launch/STRANKA.md:24,75` still has raw `# <NAME>` and `FEEDBACK_FORM_URL` placeholders.
  4. `docs/launch/STRANKA.md:46` claims `"First load: about 70 MB download"` (stale pre-Cycles/FFmpeg/OpenVDB/CJK-font size; `docs/launch/KANALY.md:22` measures `out/pages` at 105 MB total across both builds).
  5. `docs/launch/STRANKA.md:57` (`"Some web-page messages (banners, tooltips) are still in Czech"`) and `docs/launch/PRUVODCE_DOTYK.md:64,67` (quoting `"✅ Aktualizováno"` and `"⚠️ Blender je otevřený i jinde"`) are outdated after `L2` localized web-shell messages (`demo/src/main.js:2411`, `demo/src/instance.js:59`).
- **Smallest fix:** Update `README.md:34-38` to the real build steps (`make configure-blender && ninja -C build-blender blender && bash scripts/link_blender_release.sh`) and `(branch ipad-5.3.1, commit 7fe064c334c)`; replace `<NAME>` and `FEEDBACK_FORM_URL`; re-measure lean vs PC first-load transfer MB; delete `STRANKA.md:57`; and quote `"✅ Updated"` and `"⚠️ Blender is already open elsewhere"` in `PRUVODCE_DOTYK.md:64,67`.

### 12. [MEDIUM] `Makefile` header claims WebGPU is out of scope and only headless Cycles MVP is targeted
- **Where:** `Makefile:4-5`
- **What is wrong:** `Makefile:4-5` says `"Target MVP: headless Cycles CPU rendering in the browser... WebGPU backend is out of scope for now."`, contradicting the actual build scripts that serve as part of GPL corresponding source.
- **Exact replacement text:** `# Target: full Blender 5.3 compiled to WebAssembly + WebGPU (lean and full/PC browser builds).`

---

## Answers to Questions 1–6

### 1. Third-party code, libraries, fonts, images, and assets in `out/pages`
`out/pages` ships **both** `blender.wasm.zst` (lean/iPad) and `blender-pc.wasm.zst` (full/PC), plus `blender.js`, `blender-pc.js`, `assets.tar.zst`, `wgsl-cache.json`, `fonts/Inter.woff2`, `font-cjk.woff2`, `sw.js`, `index.html`/`404.html`/`closed.html`, `assets/*.js`, and icons/images. *(Unused in `out/pages`: `events` and `tar-stream` in `demo/package.json:12-13` are never imported in `demo/src/`; `mcp/` Node dependencies `@modelcontextprotocol/sdk`, `ws`, `zod` are not bundled; `m4-1.4.19` in `scripts/build_gmp.sh:7` is host-only.)*

| Component in `out/pages` | Licence | Compatible with Blender's GPL? |
|---|---|---|
| Blender 5.3.1 fork (`GGlukyy/blender` + `HeyPuter/blender` + `gessa-ai/blender-web` guards) | `GPL-2.0-or-later` (`docs/THIRD_PARTY.md:3,8`) | Yes (base licence; combined binary becomes `GPL-3.0-or-later` when linked with Apache-2.0 — not a lawyer, needs checking). |
| Web harness (`demo/` from `HeyPuter/blender-wasm`) | `GPL-2.0` (`LICENSE:1-2`, `docs/THIRD_PARTY.md:3`; `-only` vs `-or-later` unverified) | Yes with GPLv2; if any C++ file linked into `.wasm` is `GPL-2.0-only`, conflicts with Apache-2.0 libs (not a lawyer, needs checking). |
| `sw.js` (own code, `coi-serviceworker` pattern) & MCP tool names (`ahujasid/blender-mcp`) | `MIT` (`docs/THIRD_PARTY.md:20,25`) | Yes. |
| `zstddec` (`^0.1.0`, bundled in `assets/*.js`) | unknown, check `demo/node_modules/zstddec/LICENSE` | Needs checking once licence file is verified. |
| Emscripten runtime / WASMFS / `emdawnwebgpu` (`emsdk 6.0.1`) | unknown, check `emsdk/upstream/emscripten/LICENSE` | Needs checking once licence file is verified. |
| NumPy 2.3.4 (`libnumpy_static.a`) | `BSD-3-Clause` (`docs/THIRD_PARTY.md:16`) | Yes (requires BSD copyright/disclaimer notice). |
| GMP 6.3.0 (`WITH_GMP=ON`) | `LGPL-3.0-or-later OR GPL-2.0-or-later` (`docs/THIRD_PARTY.md:21`) | Yes (dual licence covers both GPLv2+ and GPLv3+). |
| Manifold 3.4.1 (`WITH_MANIFOLD=ON`) | `Apache-2.0` (`docs/THIRD_PARTY.md:22`) | **No with `GPL-2.0-only`; Yes with `GPL-2.0-or-later` upgraded to `GPL-3.0-or-later`** (not a lawyer, needs checking). |
| SQLite 3.51.3 (`libsqlite3.a`) | Public domain (`docs/THIRD_PARTY.md:27`) | Yes. |
| bzip2 1.0.8 (`libbz2.a`) | BSD-like bzip2 licence (`docs/THIRD_PARTY.md:27`) | Yes (requires copyright notice). |
| OpenJPEG 2.5.3 (`WITH_IMAGE_OPENJPEG=ON`) | `BSD-2-Clause` (`docs/THIRD_PARTY.md:30`) | Yes (requires BSD notice). |
| libharu 2.4.5 (`WITH_HARU=ON`) | `Zlib` (`docs/THIRD_PARTY.md:33`) | Yes. |
| libwebp 1.6.0 (`WITH_IMAGE_WEBP=ON`) | `BSD-3-Clause` (`docs/THIRD_PARTY.md:36`) | Yes (requires BSD notice). |
| FFTW 3.3.10 (`WITH_FFTW3=ON`) | `GPL-2.0-or-later` (`docs/THIRD_PARTY.md:39`) | Yes. |
| FFmpeg 7.1 + x264 (`blender-pc.wasm.zst` only) | `GPL-2.0-or-later` (`docs/THIRD_PARTY.md:42`) | Yes for copyright licence; H.264 patent terms separate (`docs/THIRD_PARTY.md:43`, not a lawyer, needs checking). |
| Undocumented `scripts/build_*.sh` static libs (`CPython 3.13.13`, `zlib 1.3.1`, `fmt 12.1.0`, `Imath 3.2.2`, `zstd 1.5.6`, `libjpeg-turbo 2.1.3`, `libdeflate 1.18`, `robin-map 1.3.0`, `yaml-cpp 0.8.0`, `expat 2.7.5`, `pystring 1.1.3`, `oneTBB 2022.3.0`, `Eigen 8a1083e9bf41`, `pugixml 1.14`, `Brotli 1.0.9`, `OpenSubdiv 3.7.0`, `libpng 1.6.58`, `minizip-ng 4.0.10`, `OpenJPH 0.26.3`, `libtiff 4.7.1`, `FreeType 2.13.3`, `OpenEXR 3.4.10`, `OpenColorIO 2.5.0`, `OpenImageIO 3.1.13.1`, `OpenVDB 13.0.0`, `Dawn/Tint 31e25af254ab`, `SPIRV-Tools`, `shaderc v2024.4` + `glslang`) | unknown, check `deps/src/<pkg>/LICENSE*` and `blender/release/license/THIRD-PARTY-LICENSES.txt` | Upstream Blender ships most of these under `GPL-3.0-or-later` binary distribution; also verify `Eigen` (`COPYING.README` for non-MPL modules) and WebGPU shader libs (`Dawn/Tint`, `shaderc`, `glslang`) — not a lawyer, needs checking. |
| Blender `extern/` & `intern/` libs (`extern/bullet2`, `extern/quadriflow`, `extern/mantaflow` in PC, `intern/cycles` in PC, plus default `extern/*`) | unknown, check `blender/extern/*/LICENSE*` and `blender/release/license/THIRD-PARTY-LICENSES.txt` | Shipped by upstream Blender; check notices and Apache-2.0 (`mantaflow`, `cycles`) → `GPL-3.0-or-later` implication. |
| `fonts/Inter.woff2` | `SIL Open Font License 1.1` (`docs/THIRD_PARTY.md:46`) | Yes as a separate font file aggregated in the web app, provided OFL-1.1 copyright & licence text are included (not a lawyer, needs checking). |
| `font-cjk.woff2` (`Noto Sans CJK Regular.woff2`) & fonts inside `assets.tar.zst` (`5.3/datafiles/fonts/*`) | unknown, check `blender/release/license/THIRD-PARTY-LICENSES.txt` | Needs OFL/font licence text included in `out/pages`. |
| `demo/node-assets/nodes/*.blend` (Blender 5.2 essentials) | `CC0-1.0` (`docs/THIRD_PARTY.md:12-13`) | Yes. |
| `demo/app-templates/*/startup.blend` (Blender 5.2) | `GPL` (`docs/THIRD_PARTY.md:17`) | Yes. |
| `demo/brush-assets/**` & `5.3/datafiles/**` (OCIO LUTs, icons, studiolights, scripts) | unknown, check `blender/release/datafiles/assets/LICENSE` and `blender/release/license/THIRD-PARTY-LICENSES.txt` | Shipped by upstream Blender; include upstream notices. |
| `favicon.svg`, `apple-touch-icon.png`, inline Blender SVG (`demo/index.html:90-96`) | Official Blender logo — **not GPL** (Blender Foundation trademark/copyright) | **No** — must be replaced with own icon (`Finding 2`). |
| `blender-browser-card-354898ad.png`, inline Puter SVG (`demo/index.html:68`), GitHub SVG (`79`), Wasm SVG (`100`) | unknown, check `demo/public/blender-browser-card-354898ad.png` / brand policies | Replace Puter card & header (`Finding 6`); remove `.sp-old` (`Finding 2`). |

### 2. What a visitor must be able to find, and what is missing today
- **Required:**
  1. Full governing GPL text (`GPL-3.0` if Apache-2.0 libs are linked, plus `GPL-2.0` — not a lawyer, needs checking).
  2. Copyright notices, warranty disclaimers, and full permissive/font licence texts (BSD-2/3, MIT, Apache-2.0 + any `NOTICE` files, zlib, bzip2, SIL OFL-1.1 for `Inter.woff2` and `font-cjk.woff2`).
  3. Modification notices and dates on modified GPL works (GPLv2 §2(a) / GPLv3 §5(a)).
  4. Direct, equivalent access to the Complete Corresponding Source (exact commits of `blender-wasm` and `GGlukyy/blender` for **both** `blender.wasm.zst` and `blender-pc.wasm.zst`, plus pinned dependency build scripts).
- **Missing today:**
  - Zero licence files (`LICENSE`, `GPL-3.0.txt`, `THIRD-PARTY-LICENSES.txt`, `OFL-1.1.txt`) in `out/pages` and zero links to them in `demo/index.html` or `CREDIT_PY`.
  - No third-party copyright/disclaimer page (and `docs/THIRD_PARTY.md` omits ~25+ linked libraries and `font-cjk.woff2`).
  - `demo/index.html:225` does not link `GGlukyy/blender` at all; visitors who cannot start WebGPU never reach `CREDIT_PY`.
  - No exact commit hashes for the running binaries (see Q3).

### 3. Is the source link exact?
**No.**
- `demo/index.html:225` links only to `https://github.com/GGlukyy/blender-wasm` (default branch) and omits `GGlukyy/blender`.
- `CREDIT_PY` (`demo/src/main.js:3194,3196`) links to repo roots (`GGlukyy/blender-wasm` and `GGlukyy/blender`), not commits or even the active `ipad-5.3.1` branch (`README.md:38` names the outdated branch `ipad`).
- `version.json` (`demo/src/main.js:175-179`) records only `{"v": <epoch_ms>}`, and `scripts/publish_pages.sh:10-12` pushes a fresh orphan `gh-pages` commit with only a timestamp.
- `docs/STATUS.md:46,50` confirms drift happens in practice: `out/pages` serves `BLENDER_REF = 7fe064c334c` (P4) while `GGlukyy/blender` `ipad-5.3.1` is already pushed at `ca4f3523d06`. Also `scripts/build_ffmpeg.sh:9` clones unpinned `x264.git`.

### 4. Where `"Blender"` or its logo is used in a way that looks official
- **Official Blender logo:** `demo/public/favicon.svg` (`demo/index.html:45`), `demo/public/apple-touch-icon.png` (`demo/index.html:12`), `demo/public/app.webmanifest` (`demo/index.html:11`), inline SVG in `demo/index.html:90-96` (`?splash=old`), and `demo/public/blender-browser-card-354898ad.png`.
- **Official-looking product/app name:**
  - `demo/index.html:10`: `<meta name="apple-mobile-web-app-title" content="Blender" />` (labels the iPad Home Screen icon literally `"Blender"` alongside the official Blender icon).
  - `demo/index.html:13`: `<title>Blender Web — Online Blender in the Browser</title>` (no `"unofficial"`).
  - `demo/index.html:25,37,107`: `"Blender in the Browser"` (no `"unofficial"`).
  - `demo/index.html:14-17,26-29,38-41`: meta descriptions `"Access Blender online, entirely on the web..."` (no `"unofficial"`).
  - `demo/index.html:122`, `README.md:1`, `demo/src/main.js:3193`, `demo/public/app.webmanifest`: `"Blender Web (unofficial)"` still uses the trademark `"Blender"` as the product name instead of an independent name + descriptive subtitle (`scripts/rename_brand.sh` is prepared but unexecuted).

### 5. Claims in `README.md` and `docs/launch/` that are wrong, outdated, or unproven vs `STATUS.md`
- **Privacy / `"your files never leave your device"` (`STRANKA.md:70`, `demo/index.html:213`):** **False on the currently live P4 deployment** (`STATUS.md:3`: URL parameters execute arbitrary Python / connect remote relay without a click), and **unsafe on shared `<user>.github.io`** (`STATUS.md:22`). True by default once local `S1` `out/pages` is published on an isolated domain (verified: `telemetry.js:4` is compile-time disabled under `RELEASE=1`, Plausible was removed in `S1`, and `Inter.woff2`/`font-cjk.woff2` make zero third-party font requests).
- **iPad Safari `"supported"` & feature claims (`README.md:7,10`, `STRANKA.md:25,36-38,45`):** **Unproven on real iPad** for the current codebase (`STATUS.md:3,13-21,27,47,53`: live P4 drops 2nd `File ▸ Save` menu download on iPad; Dec 22–23 `G13`/`G14`/`H82`/`H87`/`H88`/`P4` and 2/3-finger tap undo/redo are verified only in PC + WebKit simulator, pending real-iPad confirmation).
- **Full build = `"desktop default, iPad opt-in"` & `"video export"` (`README.md:24`, `STRANKA.md:40`):** **Outdated/overbroad.** Per `STATUS.md:8` and `demo/src/main.js:565-572`, PCs/Chromebooks with `<= 4 GB` RAM and multi-touch laptops/phones also default to the lean build (no Cycles/fluid/video), and FFmpeg export is silent MP4/H.264 only (no audio, no WebM/AV1).
- **Fork branch & build commands (`README.md:35,38`):** **Wrong.** Fork branch is `ipad-5.3.1` (`STATUS.md:50`), not `ipad`, and `make all && make blender-web` fails on a clean checkout (`Makefile:52,177`).
- **`"First load: about 70 MB download"` (`STRANKA.md:46`):** **Outdated/unverified** against current dual-build `out/pages` (`105 MB` total in `KANALY.md:22`, plus eager `10.9 MB` `font-cjk.woff2` on PC).
- **Czech banner claims (`STRANKA.md:20,57`, `PRUVODCE_DOTYK.md:64,67`):** **Outdated.** Web-shell banners/tooltips are localized into English for non-CS/SK browsers since `L2` (`demo/src/main.js:2411`, `demo/src/instance.js:59`).
- **Draft placeholders (`STRANKA.md:24,75`):** `# <NAME>` and `FEEDBACK_FORM_URL` remain unreplaced.

### 6. HeyPuter leftovers and credit check
- **Analytics:** Clean — Plausible script removed (`STATUS.md:6`) and blocked by `scripts/package_pages.sh:11`.
- **Leftover links, branding, and images:**
  - `demo/index.html:64-85` (`.sp-old`, reachable at `?splash=old`): Puter logo SVG (`68-71`), `https://puter.com` (`66`, missed by `package_pages.sh:11`), `https://developer.puter.com/` + `"Puter Labs"` (`73-75`), and top-nav `"GitHub"` link to `https://github.com/heyputer/blender-wasm` (`78`).
  - `demo/index.html:24,30-33,42-43`: `og:site_name="Puter Labs"` and `https://developer.puter.com/labs/blender-web/blender-browser-card-354898ad.png` remain in source HTML (rewritten only when `RELEASE=1`).
  - `demo/public/blender-browser-card-354898ad.png`: HeyPuter's card image is still shipped inside `out/pages/`.
- **Is HeyPuter credited properly?** **Partially.** `demo/index.html:218`, `demo/src/main.js:3197`, `README.md:42`, and `STRANKA.md:29,80` thank and link `HeyPuter/blender-wasm`, **but** lack: (1) HeyPuter's copyright notice, (2) an explicit GPL §2(a) statement/date that the files were modified, and (3) a link to `HeyPuter/blender` (where the original C++ WebGPU backend came from).

---

## Ready-to-Use Third-Party Notices for the Website

> **Note before publishing:** Items marked `unknown, check <file>` are compiled/packaged into `out/pages` (`scripts/build_*.sh`, `cmake/blender-wasm-cache.cmake`, `scripts/.link53.sh`, `demo/package.json`) without a verified licence entry in `docs/THIRD_PARTY.md`. Replace each `unknown, check <file>` from the cited `LICENSE` file (or `blender/release/license/THIRD-PARTY-LICENSES.txt`) and ship the full licence texts at `./licenses/THIRD-PARTY-LICENSES.txt` (not a lawyer, needs checking).

### Verified in repository documentation (`LICENSE`, `docs/THIRD_PARTY.md`)
- **Blender 5.3.1** — GPL-2.0-or-later (combined binary distributed under GPL-3.0-or-later; not a lawyer, needs checking) — https://www.blender.org / exact fork source: https://github.com/GGlukyy/blender/tree/7fe064c334c
- **HeyPuter/blender-wasm & HeyPuter/blender** (original WebAssembly/WebGPU port, modified 2026) — GPL-2.0 (check upstream headers for `-or-later`; not a lawyer, needs checking) — https://github.com/heyputer/blender-wasm · https://github.com/heyputer/blender
- **gessa-ai/blender-web** (OpenSubdiv WebAssembly build configuration & `#if !defined(__EMSCRIPTEN__)` guards) — GPL-2.0-or-later — https://github.com/gessa-ai/blender-web
- **Blender Essentials Node Assets (5.2)** — CC0-1.0 — https://projects.blender.org/blender/blender
- **Blender Application Templates (5.2)** — GPL-2.0-or-later — https://projects.blender.org/blender/blender
- **Inter (UI font)** — SIL Open Font License 1.1 — https://github.com/rsms/inter
- **NumPy 2.3.4** — BSD-3-Clause — https://github.com/numpy/numpy
- **GNU MP (GMP) 6.3.0** — LGPL-3.0-or-later OR GPL-2.0-or-later — https://gmplib.org
- **Manifold 3.4.1** — Apache-2.0 — https://github.com/elalish/manifold
- **SQLite 3.51.3** — Public Domain — https://www.sqlite.org
- **bzip2 1.0.8** — bzip2 (BSD-like) — https://sourceware.org/bzip2/
- **OpenJPEG 2.5.3** — BSD-2-Clause — https://github.com/uclouvain/openjpeg
- **libharu 2.4.5** — Zlib — https://github.com/libharu/libharu
- **libwebp 1.6.0** — BSD-3-Clause — https://chromium.googlesource.com/webm/libwebp
- **FFTW 3.3.10** — GPL-2.0-or-later — https://www.fftw.org
- **FFmpeg 7.1** (full/PC build only) — GPL-2.0-or-later — https://ffmpeg.org
- **x264** (full/PC build only) — GPL-2.0-or-later — https://code.videolan.org/videolan/x264
- **coi-serviceworker** (cross-origin isolation design pattern only; `sw.js` implementation is original) — MIT — https://github.com/gzuidhof/coi-serviceworker
- **blender-mcp** (MCP tool-name compatibility only; `mcp.js` implementation is original) — MIT — https://github.com/ahujasid/blender-mcp

### Shipped in `out/pages`, licence to be copied from source file before launch
- **zstddec 0.1.0** — unknown, check `demo/node_modules/zstddec/LICENSE` — https://github.com/donmccurdy/zstddec
- **Emscripten 6.0.1 runtime & emdawnwebgpu** — unknown, check `emsdk/upstream/emscripten/LICENSE` — https://github.com/emscripten-core/emscripten
- **Noto Sans CJK Regular (`font-cjk.woff2`) & bundled Blender UI fonts** — unknown, check `blender/release/license/THIRD-PARTY-LICENSES.txt` — https://github.com/notofonts/noto-cjk
- **Blender Essentials Brush Assets & Datafiles (`demo/brush-assets/`, OCIO config/LUTs, studiolights)** — unknown, check `blender/release/datafiles/assets/LICENSE` and `blender/release/license/THIRD-PARTY-LICENSES.txt` — https://projects.blender.org/blender/blender
- **CPython 3.13.13** — unknown, check `deps/src/Python-3.13.13/LICENSE` — https://www.python.org
- **zlib 1.3.1** — unknown, check `deps/src/zlib-1.3.1/LICENSE` — https://github.com/madler/zlib
- **fmt 12.1.0** — unknown, check `deps/src/fmt-12.1.0/LICENSE` — https://github.com/fmtlib/fmt
- **Imath 3.2.2** — unknown, check `deps/src/Imath-3.2.2/LICENSE.md` — https://github.com/AcademySoftwareFoundation/Imath
- **Zstandard (zstd) 1.5.6** — unknown, check `deps/src/zstd-1.5.6/LICENSE` — https://github.com/facebook/zstd
- **libjpeg-turbo 2.1.3** — unknown, check `deps/src/libjpeg-turbo-2.1.3/LICENSE.md` — https://github.com/libjpeg-turbo/libjpeg-turbo
- **libdeflate 1.18** — unknown, check `deps/src/libdeflate-1.18/COPYING` — https://github.com/ebiggers/libdeflate
- **robin-map 1.3.0** — unknown, check `deps/src/robin-map-1.3.0/LICENSE` — https://github.com/Tessil/robin-map
- **yaml-cpp 0.8.0** — unknown, check `deps/src/yaml-cpp-0.8.0/LICENSE` — https://github.com/jbeder/yaml-cpp
- **Expat 2.7.5** — unknown, check `deps/src/libexpat-R_2_7_5/expat/COPYING` — https://github.com/libexpat/libexpat
- **pystring 1.1.3** — unknown, check `deps/src/pystring-1.1.3/LICENSE` — https://github.com/imageworks/pystring
- **oneTBB 2022.3.0** — unknown, check `deps/src/oneTBB-2022.3.0/LICENSE.txt` — https://github.com/uxlfoundation/oneTBB
- **Eigen (`8a1083e9bf41`)** — unknown, check `deps/src/eigen-8a1083e9bf41b91fdea6546681f806154efdc25a/COPYING.README` — https://gitlab.com/libeigen/eigen
- **pugixml 1.14** — unknown, check `deps/src/pugixml-1.14/LICENSE.md` — https://github.com/zeux/pugixml
- **Brotli 1.0.9** — unknown, check `deps/src/brotli-1.0.9/LICENSE` — https://github.com/google/brotli
- **OpenSubdiv 3.7.0** — unknown, check `deps/src/OpenSubdiv-3_7_0/LICENSE.txt` — https://github.com/PixarAnimationStudios/OpenSubdiv
- **libpng 1.6.58** — unknown, check `deps/src/libpng-1.6.58/LICENSE` — https://github.com/pnggroup/libpng
- **minizip-ng 4.0.10** — unknown, check `deps/src/minizip-ng-4.0.10/LICENSE` — https://github.com/zlib-ng/minizip-ng
- **OpenJPH 0.26.3** — unknown, check `deps/src/OpenJPH-0.26.3/LICENSE` — https://github.com/aous72/OpenJPH
- **libtiff 4.7.1** — unknown, check `deps/src/tiff-4.7.1/LICENSE.md` — https://gitlab.com/libtiff/libtiff
- **FreeType 2.13.3** — unknown, check `deps/src/freetype-2.13.3/LICENSE.TXT` — https://freetype.org
- **OpenEXR 3.4.10** — unknown, check `deps/src/openexr-3.4.10/LICENSE.md` — https://github.com/AcademySoftwareFoundation/openexr
- **OpenColorIO 2.5.0** — unknown, check `deps/src/OpenColorIO-2.5.0/LICENSE` — https://github.com/AcademySoftwareFoundation/OpenColorIO
- **OpenImageIO 3.1.13.1** — unknown, check `deps/src/OpenImageIO-3.1.13.1/LICENSE.md` — https://github.com/AcademySoftwareFoundation/OpenImageIO
- **OpenVDB 13.0.0** — unknown, check `deps/src/openvdb-13.0.0/LICENSE` — https://github.com/AcademySoftwareFoundation/openvdb
- **Dawn / Tint (`31e25af254ab`)** — unknown, check `deps/src/dawn/LICENSE` — https://dawn.googlesource.com/dawn
- **shaderc v2024.4 (incl. SPIRV-Tools & glslang)** — unknown, check `deps/src/shaderc/LICENSE` and `deps/src/shaderc/third_party/glslang/LICENSE.txt` — https://github.com/google/shaderc
- **Blender bundled `extern/` & `intern/cycles` libraries (`bullet2`, `quadriflow`, `mantaflow` in full/PC, `cycles` in full/PC, `nanovdb`, `tinygltf`, `json`, `lzma`, `xxhash`, `wcwidth`, `rang`, `curve_fit_nd`)** — unknown, check `blender/extern/*/LICENSE*` and `blender/release/license/THIRD-PARTY-LICENSES.txt` — https://projects.blender.org/blender/blender
