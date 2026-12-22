# Security & Privacy Audit

## Findings

### 1. Arbitrary Python execution via unescaped `shadowpool` URL parameter (`certain from code`)
- **Location:** `demo/src/main.js:2243` (passed to `--python-expr` at `demo/src/main.js:2858`; auto-launched via `demo/src/main.js:574`)
- **To reach:** User opens a link with a crafted `shadowpool` query parameter (zero clicks if paired with `autostart=1` or `auto=...`, or if the user enabled `autolaunch=1`; one click on **Launch Blender** otherwise). `SHADOW_POOL` is sanitized to digits at `demo/src/main.js:2188`, but line `2243` interpolates raw `${_qp.get("shadowpool") || ""}` inside a single-quoted Python string in `SHADOW_POOL_PY`. `URLSearchParams.get()` decodes percent-encoded quotes and newlines, allowing top-level Python statements to execute at boot.
- **Impact:** Full Python code execution inside Blender on startup: read/write/delete all browser-saved `.blend` files, autosaves, `userpref.blend`, and persistent add-ons in OPFS (`/opfs/home`); outbound `wss://` WebSocket connections via `/tmp/mcp_ctl.json` (Finding 5); and full main-page DOM XSS on `<user>.github.io` if chained with Finding 3.
- **Smallest fix:** In `demo/src/main.js:2243`, replace `'${_qp.get("shadowpool") || ""}' == ''` with `'${_qp.has("shadowpool") ? "1" : ""}' == ''`, and disable `?autostart=1` (`demo/src/main.js:574`) when `__RELEASE__` is true.
- **Safe test:** Open `?shadowpool=256` and `?shadowpool=invalid_text` locally; verify Blender boots without Python `SyntaxError` in the startup console and `bpy.context.scene.eevee.shadow_pool_size` remains valid.

### 2. Active `autotest.js` / `tour.js` harness in production allows zero-click launch, Python injection, and OPFS overwrite (`certain from code`)
- **Location:** `demo/src/autotest.js:11, 97, 116, 135, 203-213` and `demo/src/tour.js:45-54, 191, 196` (wired at `demo/src/main.js:2858`)
- **To reach:** User opens a link with `auto=tmpl` + `tmpl=...`, `auto=soak` + `soakscene=...` / `soakmode=...`, or `auto=tour`. Because `autotest.js` has no `__RELEASE__` guard, lines `203-209` automatically check `#gpu-ack` and click `#start-btn` without user interaction.
- **Impact:** `tmpl` (`autotest.js:116`), `soakmode`, and `soakscene` (`autotest.js:97`) are substituted via raw `.replace()` into single-quoted Python literals passed to `--python-expr`, giving zero-click arbitrary Python execution via a link (same impact as Finding 1). Even without parameter injection, `?auto=tour` starts a 50 ms `/tmp/tour_cmd` `eval`/`exec` poller (`tour.js:45-54`), synthesizes UI input, and overwrites `/opfs/home/tour.blend` and `/opfs/home/tour.glb` (`tour.js:191, 196`).
- **Smallest fix:** Gate `AUTO` off in release builds at `demo/src/autotest.js:11` (`export const AUTO = (typeof __RELEASE__ !== "undefined" && __RELEASE__) ? "" : (_q.get("auto") || "");`) and validate `tmpl`, `soakmode`, and `soakscene` against `/^[A-Za-z0-9_]+$/`.
- **Safe test:** In a `RELEASE=1` build, load `?auto=mp` and `?auto=tmpl&tmpl=2D_Animation`; confirm `#start-btn` is not auto-clicked and `Module.arguments` contains no autotest `--python-expr`.

### 3. Unescaped `innerHTML` in `showGpuLost` allows DOM XSS from Blender console lines containing `WEBGPU_LOST ` (`certain from code`)
- **Location:** `demo/src/main.js:941, 1244` (fed by `demo/src/main.js:2719, 2739-2740, 2752, 2860-2861`; also note `demo/src/main.js:588, 620, 627`)
- **To reach:** Any Blender stdout/stderr line reaches `scan(t)` (`main.js:2860-2861`), where `if (t.includes("WEBGPU_LOST"))` (`main.js:1244`, unanchored substring match) passes the next space-delimited token directly into `b.innerHTML` (`main.js:941`). Reachable **even with Python auto-run disabled** via: (a) a chosen/dropped filename containing `WEBGPU_LOST ` (`print('OPEN_REQ', fp)` at `2752`, `print('DROP_REQ', fp, r)` at `2719`); (b) an opened `.blend` containing an `Image`, `Sound`, or `VectorFont` datablock whose `name` contains `WEBGPU_LOST ` and whose `filepath` matches an existing `/uploads/...` file (`_pack_uploads` prints `d.name` every 0.3 s at `2739-2740`); or (c) any running Python `print()`. Separately, `gpuWarningText.innerHTML` (`main.js:588`) renders unescaped WebGPU adapter `desc` (`620`) and `probeGpu` exception text (`627`).
- **Impact:** Escapes the Wasm/Python sandbox into main-window JavaScript execution on the `<user>.github.io` origin, exposing all OPFS files, `localStorage`, IndexedDB `FileSystemDirectoryHandle` grants, Service Worker caches, and unrestricted outbound network requests.
- **Smallest fix:** In `demo/src/main.js:941`, replace `b.innerHTML = ...` with DOM nodes/`textContent` (`b.append(...)` + `createElement`), anchor `demo/src/main.js:1244` to `/^WEBGPU_LOST ([A-Za-z0-9_-]+)/`, and escape `desc` / `e.message` before `gpuWarningText.innerHTML` at `demo/src/main.js:620, 627`.
- **Safe test:** Call `window.__scan("notice WEBGPU_LOST <test>")` in DevTools; verify non-prefixed lines are ignored and, for `"WEBGPU_LOST <test>"`, the banner displays literal `<test>` text with only `<code>` and `<button>` child elements.

### 4. Single-file `File ▸ Open` inherits `G_FLAG_SCRIPT_AUTOEXEC` from a prior trusted file instead of user preferences (`certain from code`)
- **Location:** `demo/src/main.js:2753` and `blender/source/blender/windowmanager/intern/wm_files.cc:2511-2526, 3404-3407, 4835`
- **To reach:** User leaves **Auto Run Python Scripts** off (default), opens or generates a trusted file and clicks **Allow Execution** once (setting `G.f |= G_FLAG_SCRIPT_AUTOEXEC` via `WM_OT_revert_mainfile` at `wm_files.cc:4835`), then opens a stranger's `.blend` in the same session via default single-file `File ▸ Open`.
- **Impact:** Unlike desktop `File ▸ Open` and the folder file-browser path (`wm_files.cc:3357, 3382`, which pass `use_prefs = true`), `OPEN_REQ_PY` calls `bpy.ops.wm.open_mainfile(filepath=fp)` (`exec` without `use_scripts`), hitting `wm_open_init_use_scripts(op, false)` (`wm_files.cc:3404`) and reusing `G_FLAG_SCRIPT_AUTOEXEC` (`true`). Embedded Python `Register` text blocks and Python drivers in the stranger's `.blend` run silently without a warning prompt, with full access to `/opfs/home`, any mounted `/mnt/<folder>`, and the bridges in Findings 3 and 5.
- **Smallest fix:** In `demo/src/main.js:2753`, pass the preference explicitly: `bpy.ops.wm.open_mainfile(filepath=fp, use_scripts=bpy.context.preferences.filepaths.use_scripts_auto_execute)`.
- **Safe test:** With Auto Run Python Scripts disabled, open a local `.blend` whose registered text block prints `"AUTORUN_A"`, click **Allow Execution**, then open a second `.blend` printing `"AUTORUN_B"` via single-file `File ▸ Open` and verify `"AUTORUN_B"` does not print automatically.

### 5. Unconditional `/tmp/mcp_ctl.json` poller gives in-Blender Python outbound `wss://` / `ws://localhost` access without user consent (`certain from code`)
- **Location:** `demo/src/mcp.js:11-17, 201-210` and `demo/src/main.js:2920` (see also `WEB_OPEN_URL` at `demo/src/main.js:1240-1242`)
- **To reach:** Python runs inside Blender (e.g. user allows scripts on an opened `.blend`, or via Findings 1, 2, or 4) while the Blender Web MCP add-on is disabled, and writes `{"action":"connect","url":"wss://<host>","token":"..."}` to `/tmp/mcp_ctl.json` in MEMFS.
- **Impact:** `startMcp` runs on every boot (`main.js:2920`) and polls `/tmp/mcp_ctl.json` every 500 ms, calling `mcpValidate` (which allows any `wss://` URL and `ws://localhost` / `ws://127.0.0.1`). Python inside Wasm is therefore **not** network-isolated: it can silently open bidirectional WebSockets to any remote `wss://` server (exfiltrating `/opfs/home` scenes, mounted `/mnt/<folder>` files, or viewport screenshots) or probe local loopback services. Python can also open external URLs via `print("WEB_OPEN_URL https://...")` (`main.js:1240-1242`, subject to popup blocking).
- **Smallest fix:** In `demo/src/mcp.js:206-209`, require a browser `window.confirm(...)` naming `r.url` before connecting to any URL requested via `/tmp/mcp_ctl.json` that has not already been approved in the page UI during the current session.
- **Safe test:** With the MCP add-on disabled, write `{"action":"connect","url":"wss://example.invalid","token":"t"}` to `/tmp/mcp_ctl.json` from Blender's Python console and verify no WebSocket opens unless confirmed in a browser dialog.

### 6. Production `?env=` URL parameter overrides `WGSL_SEED_URL`, `HOME`, and Python/Blender paths (`certain from code`)
- **Location:** `demo/src/main.js:2903` (runs after `ENV` initialization at `demo/src/main.js:2869-2877`)
- **To reach:** User opens a link with `?env=KEY=VALUE,...` and starts Blender (or link includes `&autostart=1`).
- **Impact:** Any `/^[A-Z0-9_]+$/` variable can overwrite values set earlier in `preRun`. Setting `WGSL_SEED_URL=https://...` causes the Blender pthread worker to issue an outbound third-party request (leaking IP/UA and, if the server sends CORS + `Cross-Origin-Resource-Policy: cross-origin`, loading external WGSL shader text into WebGPU); overriding `HOME`, `BLENDER_USER_CONFIG`, `BLENDER_USER_SCRIPTS`, or `PYTHONPATH` redirects where preferences, autosaves, or Python modules are loaded and written.
- **Smallest fix:** Disable `?env=` when `__RELEASE__` is true at `demo/src/main.js:2903`, or restrict `k` to an allowlist of harmless logging flags (`/^(WGPU_LOG_(STENCIL|DRAWS|COMPILE)|WGPU_(PASSLOG|REGIONLOG))$/`).
- **Safe test:** In a `RELEASE=1` build, open `?env=HOME=/tmp,WGSL_SEED_URL=https://example.invalid/seed.json`; verify `os.environ["HOME"]` in Blender remains `"/opfs/home"` and DevTools Network shows no request to `example.invalid`.

### 7. Shared `<user>.github.io` origin exposes OPFS files/add-ons/MCP tokens, local-folder handles, and SW caches to sibling Pages repos (`certain from code`)
- **Location:** `demo/src/main.js:85-90, 130, 215-223, 1557-1573, 1624, 2870` and `demo/src/instance.js:11, 85-102`
- **To reach:** Any other GitHub Pages project under the same account (`https://<user>.github.io/<other-repo>/`)—or an XSS in any such project—executes in the exact same web origin.
- **Impact:** Sibling pages on `<user>.github.io` share:
  1. **OPFS (`/opfs/home`):** Full read/write/delete access to browser-saved `.blend` scenes, `_autosave*.blend`, `userpref.blend` (including any saved MCP `PASSWORD` token), and `.config/blender/5.3/scripts/addons/` (planting an add-on + `userpref.blend` entry achieves persistent Python execution on every future Blender boot via `bpy.ops.wm.read_userpref()` at `main.js:2250`).
  2. **IndexedDB (`mountIdbPut`, `main.js:1624`):** Stored `FileSystemDirectoryHandle` objects for the user's real local disk folders (readable/writable without a new prompt while the origin's permission grant is active in Chromium).
  3. **Cache Storage (`window.caches`, `main.js:85-90, 130, 735`):** Sibling pages can poison cached JS/Wasm responses served by `/blender-wasm/sw.js`.
  4. **`localStorage` & `BroadcastChannel`:** Settings keys (`autolaunch`, `manifest.json`, etc.), forced tab shutdown via `{ type: "quit" }` on `BroadcastChannel("blender-instance")` (`instance.js:95-100`), and permission prompts via `BroadcastChannel("localdir-perm")` (`main.js:1557-1573`).
  5. **Destructive clear:** Clicking **Clear data…** (`#sp-clear`, `main.js:215-223`) deletes all `caches`, `indexedDB.databases()`, OPFS root entries, and `localStorage` of **every** sibling project on `<user>.github.io`.
- **Smallest fix:** Host on a dedicated custom domain/subdomain (dedicated origin), and scope `#sp-clear` (`demo/src/main.js:215-223`) to remove only Blender's own caches, IndexedDB databases, OPFS entries, and `localStorage` keys.
- **Safe test:** Set `localStorage.setItem("sibling_test", "1")`, run **Clear data…**, and confirm `sibling_test` survives; once on a custom domain, confirm `location.origin` is dedicated to Blender Web.

### 8. Destructive URL parameters `?resetprefs=1` and `?restore=discard` silently delete preferences or discard autosaves (`certain from code`)
- **Location:** `demo/src/main.js:2192-2199, 2205, 2247-2249, 2532-2534`
- **To reach:** User opens a link containing `?resetprefs=1` or `?restore=discard` (with `&autostart=1`, user `autolaunch=1`, or clicking **Launch Blender**).
- **Impact:** `?resetprefs=1` unlinks `/opfs/home/.config/blender/5.3/config/userpref.blend` on boot with no confirmation (`main.js:2249`) and stays in `location.search` for subsequent reloads. `?restore=discard` hides itself via `history.replaceState` (`main.js:2194`) and moves `_autosave_prev.blend` and `_autosave.blend` over `_autosave_discarded.blend` (`main.js:2533-2534`), suppressing recovery and overwriting `_autosave_prev.blend` when both files exist.
- **Smallest fix:** Replace `?restore=discard` / `once` URL navigation (`demo/src/main.js:1038, 1049, 2192-2196`) with a one-shot `sessionStorage` key set only by the **Discard**/**Open** button click handlers, and require `window.confirm(...)` (then strip `resetprefs` via `history.replaceState`) before honoring `?resetprefs=1`.
- **Safe test:** Save a custom preference and an autosaved scene, then open `?resetprefs=1` (decline prompt) and `?restore=discard` directly via URL; verify preferences remain and the autosave is still restored or offered.

### 9. Builds run without `RELEASE=1` retain third-party Plausible analytics and `?tel=1` keystroke/GPU telemetry (`needs verification`)
- **Location:** `demo/vite.config.js:64-79`, `demo/index.html:30, 42, 61-65`, and `demo/src/telemetry.js:4, 71, 80-82`
- **To reach:** Building with `vite build` or `PAGES=1 vite build` when `RELEASE=1` is not also set in the environment (deployment workflow scripts were outside the review file list, so CI environment flags need verification).
- **Impact:** `PAGES=1` does not imply `RELEASE=1` in `vite.config.js:64-65`. If `RELEASE` is unset, `releasePlugin` does not strip `https://plausible.io/js/pa-k6ilPWiCwLaAeuy_X0NVc.js` (third-party script without SRI sending pageviews/URLs/UA to HeyPuter's Plausible account) or `https://developer.puter.com/...` card images, and `__RELEASE__` stays `false` so `?tel=1` activates `telemetry.js` (recording `keydown` `e.key` values, GPU adapter limits/info, and query strings, POSTing to `/__telemetry`, and polling `/ask.txt`).
- **Smallest fix:** Remove the legacy HeyPuter `plausible.io` script and `developer.puter.com` meta tags from `demo/index.html:30, 42, 61-65` directly, and set `const RELEASE = !!process.env.RELEASE || PAGES;` in `demo/vite.config.js:64`.
- **Safe test:** Run a production build with only `PAGES=1` (without `RELEASE=1`) and inspect `dist/index.html` and the JS bundle to confirm `plausible.io` is absent and `__RELEASE__` is `true`.

### 10. Unguarded dev/test hooks in production (`?instguard=0`, `?pipethrow=`, `?updevery=`, `?memtop=1`, `?autostart=1`) allow crash-guard bypass and tab DoS (`certain from code`)
- **Location:** `demo/src/instance.js:42` and `demo/src/main.js:113, 394, 574, 677, 847, 2858, 2878, 3002, 3092, 3126, 3181, 3206, 3212`
- **To reach:** User opens a link with test query parameters (optionally paired with `&autostart=1`).
- **Impact:** `?instguard=0` (`instance.js:42`) disables the multi-instance Web Lock gate, allowing `?autostart=1&instguard=0` to launch a second ~1.8 GB Blender tab on iPad and trigger an iOS Jetsam crash of an already-open Blender tab; `?pipethrow=all` (`main.js:3092, 3212`) breaks all WebGPU render pipelines; `?updevery=0.001` (`main.js:113`) runs an unclamped `setInterval` spamming Service Worker update checks; `?memtop=1` (`main.js:3126, 3181`) wraps WebGPU allocations and broadcasts resource tables every 3 s on `BroadcastChannel("blender-memtop")`. (`window.__BARGS` at `2858` and `window.__CAPENV` at `2878` are also active if any same-window JS executes.)
- **Smallest fix:** Gate fault-injection and test parameters (`autostart`, `instguard=0`, `pipethrow`, `zstdfail`, `memtop`, `nantest`, `memstage`, `webkit_sim`, `updevery`) on `!__RELEASE__` (or clamp `updevery` to `>= 30` s).
- **Safe test:** In a `RELEASE=1` build with one Blender tab already running, open `?instguard=0&pipethrow=all&updevery=0.001` in a second tab; verify the multi-instance warning still appears, pipelines compile normally, and no sub-second SW ping loop runs.

---

## Checked and Found Safe

- **Remote `?mcp=` relay links (`demo/src/mcp.js:11-26`):** `mcpValidate` parses via `new URL()` (preventing `localhost.attacker.tld` or `127.0.0.1@attacker.tld` confusion) and `mcpConfig` rejects any URL parameter not matching `/^ws:\/\/(127\.0\.0\.1|localhost)[:/]/`.
- **Fresh-session `.blend` Python auto-run (`wm_files.cc:563, 1302, 3357, 3382, 3739`):** Default preferences keep `USER_SCRIPT_AUTOEXEC_DISABLE` set (`G_FLAG_SCRIPT_AUTOEXEC` off) on startup, folder-open file browser (`use_prefs = true`), and autosave recovery (`wm_recover_auto_save_exec`, `use_prefs = true`); only single-file re-open after an in-session "Allow Execution" leaks the flag (Finding 4).
- **Local folder isolation on page load (`demo/src/main.js:1601-1643, 1652`):** `/mnt` starts empty on every load; a local folder is mounted only after an explicit `showDirectoryPicker` gesture (read-only initially; writes require `requestPermission({ mode: "readwrite" })` at `1566`, and Safari/Firefox drag-drop mounts are read-only). Cross-origin iframes disable File System Access (`IS_FRAMED`).
- **`?wasm=` script-src parameter (`demo/src/main.js:424, 3254`):** Guarded by `manifest[q.get("wasm") + ".wasm.zst"]`, preventing arbitrary script URLs or path traversal unless same-origin `localStorage["manifest.json"]` is already poisoned offline (Finding 7).
- **Numeric URL parameters (`demo/src/main.js:2188-2189, 2203-2207, 2216, 2696, 2854`):** `SHADOW_POOL` (except line `2243`), `AUTOSAVE_S`, `UNDO_MB`, `UNDO_STEPS`, `EMU_NUMPAD`, `UI_SCALE`, `MP_LITE_PX`, `POOL_N`, and `THREADS_N` strip non-numeric characters or use `parseInt` before reaching Python/CLI args. `?safe=1` (`main.js:2118, 2870`) switches `HOME` to ephemeral `/tmp` without deleting `/opfs/home`.
- **Other DOM / `innerHTML` sinks (`demo/src/main.js:952, 1063-1064, 1220, 1231, 1661, 1927-1937, 1954, 2126, 2950`, `demo/src/instance.js:19, 59-60, 90`, `demo/src/telemetry.js:74`):** File paths and error strings in `showSaved`, `export-bar`, `open-bad`, `write-bad`, and `telemetry.js` use `textContent` or `Node.append()`; `showFatalPanel` has only static callers (`2966, 2984, 2988`); `instance.js:59` coerces lock timestamps via `+t || 0`; no `eval` or `new Function` exists in `main.js`.
- **Production data egress with `RELEASE=1 PAGES=1` (`demo/vite.config.js:9, 38, 66-79`, `demo/src/telemetry.js:4`, `demo/index.html:47`):** `releasePlugin` removes Plausible and `developer.puter.com` tags; `telEnabled` and `H30_PROBE_PY` are dead (`__RELEASE__ === true`); Vite `/__telemetry` and `abortStackPlugin` middlewares exist only in `configureServer` (dev server); UI and CJK fonts are self-hosted on the same origin (no Google Fonts or third-party CDN requests).

---

## Website Privacy Summary (5 Lines)

Your 3D scenes, textures, and exported files are processed locally on your device in WebAssembly and are never uploaded to any server.
Projects saved inside the browser, crash-recovery autosaves, cached program files, and Blender preferences are stored locally in your browser's storage on this site's origin.
When you open or save files in a local folder on your device, Blender reads and writes them directly through your browser without sending them over the network.
In normal use, the app only connects to GitHub Pages (GitHub/Fastly) to download Blender's static application files, self-hosted fonts, and periodic update-check metadata (`version.json`), with no analytics, tracking cookies, or telemetry.
Other network connections happen only if you open an external link or manually enable and connect the optional Blender Web MCP add-on to a relay server you choose.
