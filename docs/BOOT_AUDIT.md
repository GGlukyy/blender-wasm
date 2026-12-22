# Boot Audit

## Findings

### 1. Uncaught top-level `await` rejections freeze the splash in `"loading"`, while `onOom`, `unhandledrejection`, and the Safari private-tab check live inside `start()`
- **Status:** certain from code
- **Where:** `demo/src/main.js:412-415`, `demo/src/main.js:770-776`, `demo/src/main.js:163-166`, `demo/src/main.js:2147`, `demo/src/main.js:2943-2989`, `demo/src/main.js:3256`
- **Steps:**
  1. First visit (empty `localStorage` and caches); fail `manifest.json` (500 / offline / invalid JSON) **or** fail `assets.tar.zst` / `blender*.wasm.zst` on all 4 network attempts **or** hit `RangeError: Out of memory` during `zstdDecode` (e.g. Safari private tab or low-RAM reload).
  2. Optional: enable `localStorage.autolaunch = "1"` beforehand.
- **What the user sees:** ES module evaluation rejects at line `414` or `770` and stops. Because `showFatalPanel`, `onOom`, `addEventListener("unhandledrejection")`, `addEventListener("error")`, and `indexedDB.open("blender-probe")` (`2943-2989`) are all declared inside `start()` (`2147-3256`), none of them are registered yet. Uncaught rejections do not pass through `console.error`, so even the on-page `#console-output` shows nothing; the error exists only in DevTools. `#stage-card` stays in `data-phase="loading"` forever (`"Preparing Blender…"`, `"Downloading Blender"`, or `"Decompressing Blender"` at `100%`) with no Retry button. With auto-launch on, `#al-chip` (`"Launching Blender automatically · Stop"`) stays visible on a dead page. In a Safari private tab, the user downloads 50–80 MB and decompresses ~200 MB before `blender-probe` could ever run.
- **Smallest fix:** Move `showFatalPanel`, `onOom`, `unhandledrejection`/`error` listeners, and the private-tab/storage probe to the top of `main.js` (before line `411`, aborting downloads if private mode is unsupported), and wrap lines `411-843` in `try { ... } catch (e)` that calls `alStop()`, distinguishes OOM (`OOM_RE` -> `onOom()`) vs offline/fetch failure, sets `#splash-status` to a clear message, and renders a `Reload` button.
- **How to test:** In Playwright, `page.route("**/manifest.json", r => r.fulfill({ status: 503 }))` (and a second test fulfilling `**/assets.tar.zst` with `status: 500`); assert a visible error + retry button appear within 5 s and `#al-chip` is hidden when `localStorage.autolaunch = "1"`.

---

### 2. No `crossOriginIsolated` / `SharedArrayBuffer` gate when the Service Worker is blocked, in private/embedded windows, or bypassed by Hard Reload
- **Status:** certain from code
- **Where:** `demo/src/main.js:69`, `demo/src/main.js:88`, `demo/src/main.js:92`, `demo/src/main.js:559-578`, `demo/src/main.js:596-629`, `demo/src/main.js:2119-2132`
- **Steps:**
  1. Open the GitHub Pages site where COOP/COEP headers come only from `sw.js`, in any state where `sw.js` does not control the page:
     - Firefox Private Window, Safari Private Tab, Chrome with site data/cookies blocked (`register()` rejects at line `92` with `console.warn` only), `?sw=0`, or an in-app browser/iframe (`window.self !== window.top` skips line `69`), **or**
     - Normal tab after Visit 1 (`sessionStorage.coi_reload === "1"`), then press `Ctrl+Shift+R` / `Cmd+Shift+R` (Hard Reload bypasses SW navigation -> `crossOriginIsolated === false`, and `sessionStorage.getItem("coi_reload")` is already `"1"` so line `88` does not reload).
  2. Wait for downloads to finish and click `Launch Blender` (or let `autolaunch=1` fire).
- **What the user sees:** `probeGpu()` returns `ok: true`; 50–80 MB download and ~200 MB decompression run in full; `"Launch Blender"` enables (or auto-launches, setting `al_pending=1`). Clicking Launch switches to the console screen (`"Starting…"`); Emscripten fails (`SharedArrayBuffer is not defined`), which neither matches `OOM_RE` nor shows a fatal banner. After 45 s, `#start-hang` falsely blames an *"iPad file lock"* and offers *"Start without saving"* (`?safe=1`), which fails the same way.
- **Smallest fix:**
  1. At line `88`, if `!crossOriginIsolated && navigator.serviceWorker.controller === null && reg.active`, allow one reload even if `coi_reload` was set earlier (use a counter `<= 2` cleared once `crossOriginIsolated` is true).
  2. Before downloading (or inside `probeGpu()`), check `if (!crossOriginIsolated || typeof SharedArrayBuffer === "undefined")` (after giving SW registration up to ~3 s to trigger the COI reload) and return a `fatal: true` status explaining that multithreaded WebAssembly needs Cross-Origin Isolation / Service Workers (use a normal non-private browser tab with site data enabled, and do a normal reload instead of Shift+Reload).
- **How to test:** Playwright on a static server without COOP/COEP headers: (a) block `**/sw.js` with `page.route("**/sw.js", r => r.abort())` -> assert fatal warning appears immediately without downloading `.zst` and `startBtn.disabled === true`; (b) load once so `coi_reload === "1"`, then `cdpSession.send("Page.reload", { ignoreCache: true })` -> assert page recovers `crossOriginIsolated === true`.

---

### 3. Captive portal returning `200 text/html` (or subresource `302 -> 200`) permanently poisons the Service Worker `blender-web-offline` cache
- **Status:** certain from code
- **Where:** `demo/public/sw.js:58`, `demo/public/sw.js:70-79`, `demo/public/sw.js:94`, `demo/src/main.js:697-702`
- **Steps:**
  1. Open the page while `sw.js` is active (e.g. right after `coi_reload` cached `index.html` and `version.json`, or as a returning visitor whose `blender.js` / `blender-pc.wasm.zst` is not cached yet).
  2. Connect through a hotel/airport/campus captive portal (or proxy error page) that answers subresource GETs with `200 OK` `text/html` (directly or after a `302` redirect).
  3. Log in to the Wi-Fi portal so real internet works, then reload the page.
- **What the user sees:** In `sw.js:77-78`, `if (req.mode === "navigate" && net.redirected)` ignores redirects on subresources (`req.mode !== "navigate"`), and `cache.put` does not check `net.redirected` or `Content-Type`. The HTML login page is cached in `blender-web-offline` under `assets.tar.zst`, `blender*.wasm.zst`, `manifest.json`, or `blender*.js`. `loadZst` (`main.js:699`) deletes only `BIN_CACHE` (`blender-bin-v1`), so its retry `fetch(url)` hits `sw.js:72` (`if (hit) return withIso(hit)`) and receives the same cached HTML again, dying with an unhandled rejection on `"Decompressing…"`. Even after authenticating to Wi-Fi and reloading, `checkVersion()` sees cached `version.json === fresh` (`"same"`), so `blender-web-offline` stays poisoned until a new build is deployed or site data is manually cleared. (Note: `sw.js` also stores `.zst` files in `blender-web-offline` duplicating `blender-bin-v1`.)
- **Smallest fix:**
  1. Add `\.zst$` to `SKIP` in `sw.js:34` (`fetchZst` already caches `.zst` in `BIN_CACHE` and validates zstd size before/after).
  2. In `sw.js:58`, validate `JSON.parse(fresh).v` before caching `version.json`.
  3. In `sw.js:78` and `94`, do not `cache.put` if `net.redirected` is true or if a `.js`/`.json`/`.wasm`/`.woff2` URL returns `Content-Type: text/html`.
- **How to test:** Playwright: after initial SW activation, intercept `**/blender*.wasm.zst` and `**/blender*.js` once with `{ status: 200, contentType: "text/html", body: "<html>login</html>" }`, then unroute (restoring real files) and `page.reload()`; assert Blender finishes loading and reaches `"Ready to launch"`.

---

### 4. Stalled sockets never time out on `version.json`, `manifest.json`, or `.zst` stream chunks (`reader.read()`)
- **Status:** certain from code
- **Where:** `demo/src/main.js:122`, `demo/src/main.js:350-380`, `demo/src/main.js:411-415`, `demo/public/sw.js:54`
- **Steps:**
  1. Start loading on lossy Wi-Fi / mobile data where a TCP connection accepts headers (or SYN) and then stalls without FIN/RST:
     - Case A (returning visitor, SW bypassed or `version.json` uncached): stall `version.json` (`main.js:122`) or `manifest.json` (`main.js:413`).
     - Case B (first visit): deliver 10 MB of `blender.wasm.zst`, then stop sending bytes without closing the socket.
- **What the user sees:**
  - Case A: `await window.__buildCheck` (`main.js:411`) or `await fetch("manifest.json")` (`main.js:413`) has no `AbortSignal.timeout`, hanging forever on `"Preparing Blender…"` even when `localStorage["manifest.json"]` and `BIN_CACHE` already hold a complete offline copy.
  - Case B: `fetchZstOnce` (`main.js:368`) awaits `reader.read()` with no per-chunk inactivity timer, so `fetchZstNet`'s 3-retry loop (`main.js:350-359`) is never entered; progress freezes forever at e.g. `"Downloading Blender · 10.0 MB / 52.0 MB"` (`19%`). With `autolaunch=1`, `#al-chip` also remains stuck.
- **Smallest fix:** Add `AbortSignal.timeout(6000)` to `fetch("version.json")` (`main.js:122` and `sw.js:54`) and `fetch("manifest.json")` (`main.js:413`); in `fetchZstOnce` (`main.js:361-373`), attach an `AbortController` whose timer resets on every `reader.read()` chunk (e.g. 20 s inactivity timeout) so stalled streams abort into `fetchZstNet`'s retry loop (and show a retry UI if all 4 attempts fail).
- **How to test:** Playwright route on `**/assets.tar.zst` that writes 1 MB via a custom local HTTP test handler and stalls for 25 s without closing on attempt 1, then serves normally on attempt 2; assert `fetch retry 1` logs and boot reaches `"Ready to launch"`. Also stall `**/version.json` and `**/manifest.json` for a returning visitor and assert cached boot still completes in <10 s.

---

### 5. Mix of files from two builds (`LinkError` / broken startup) across a deploy via un-precached lazy assets (`blender*.js`, `wgsl-cache.json`) or `max-age=600` HTTP cache
- **Status:** certain from code
- **Where:** `demo/src/main.js:89-90`, `demo/src/main.js:314-316`, `demo/src/main.js:337-342`, `demo/src/main.js:362`, `demo/src/main.js:413`, `demo/src/main.js:3253-3255`, `demo/public/sw.js:51-62`, `demo/public/sw.js:68-79`, `demo/public/sw.js:100`
- **Steps:**
  - **Path A (SW active):**
    1. Visit 1 on Build V1: wait for `"Ready to launch"` and close the tab without clicking Launch (or on iPad run Lite `blender.js`, leaving `blender-pc.*` uncached). `CACHE` now holds V1 `index.html`, `version.json`, `manifest.json`, and `.zst`, **not** `blender.js` / `blender-pc.js` / `wgsl-cache.json` (`precache` at `main.js:89` only caches `performance.getEntriesByType("resource")`).
    2. Deploy Build V2 (fixed un-hashed filenames `blender.js`, `blender-pc.js`, `wgsl-cache.json`).
    3. Visit 2: `checkVersion()` fails once on wake/tunnel (`"unknown"` -> `version-ok`) **or** `sessionStorage.auto_upd` already equals `"v" + V2` after `restorePrevIfOffline()` restored V1. Once online, click `Launch Blender` (or toggle Full version).
  - **Path B (SW bypassed / `?sw=0` / Shift+Reload within GitHub Pages' `max-age=600` window):**
    1. Visit on Build V1 populates browser HTTP cache; deploy Build V2 within 10 minutes; open without SW control.
- **What the user sees:**
  - Path A: `wasmBytes` in memory is V1 from `CACHE`/`BIN_CACHE`, while `<script src="blender.js">` misses `CACHE`, fetches V2 `blender.js` from GitHub Pages, and caches V2 `blender.js` inside V1's `CACHE`. Emscripten V2 JS glue fails linking V1 Wasm (`LinkError` / `ABORT`), stranding the user on `"Starting…"` / `"Failed to start"`.
  - Path B: `headToken()` (`main.js:315`) uses `{ cache: "no-store" }` and reads V2's ETag/size, then `fetchZstOnce()` (`main.js:362`) and `fetch("manifest.json")` (`main.js:413`) call plain `fetch()` without `{ cache: "no-cache" }`, reading stale V1 bytes from the browser HTTP cache and writing them into `BIN_CACHE` stamped with V2's `x-bin-token` (`main.js:342`) — failing `loadZst`'s size check on both attempts and crashing boot.
- **Smallest fix:**
  1. Pass `{ cache: "no-cache" }` to `fetch("manifest.json")` (`main.js:413`) and `fetch(url, { cache: "no-cache" })` in `fetchZstOnce` (`main.js:362`), and take `x-bin-token` from the GET response headers in `fetchZstOnce` instead of a separate `HEAD`.
  2. Append `?v=${window.__BUILD_V__ || ""}` when loading `wasmName() + ".js"` (`main.js:3254`) (or include `wasmName() + ".js"` and `wgsl-cache.json` in `precache` at `main.js:89`, and clear `sessionStorage.removeItem("auto_upd")` inside `restorePrevIfOffline` via client message).
- **How to test:** Serve V1 with `Cache-Control: public, max-age=600`; load splash without clicking Launch; swap server directory to V2 (with incompatible dummy symbol in `blender.js` and updated `manifest.json`/`version.json`); test (a) failing `version.json` once on reload then clicking Launch, and (b) loading with `?sw=0` within `max-age=600`. Assert no V1/V2 mismatch occurs.

---

### 6. `<script src="blender.js">` in `start()` is not precached and has no `onerror` handler: network loss before Launch hangs silently for 45 s, then blames an "iPad file lock"
- **Status:** certain from code
- **Where:** `demo/src/main.js:89-90`, `demo/src/main.js:2119-2132`, `demo/src/main.js:2181-2184`, `demo/src/main.js:3253-3255`
- **Steps:**
  1. First visit online: wait until `"Ready to launch"` (`assets.tar.zst` and `blender*.wasm.zst` are downloaded, decompressed, and cached; `blender*.js` has not been requested yet).
  2. Go offline (airplane mode / lost Wi-Fi) or have `blender.js` return HTTP 502/404.
  3. Tap `Launch Blender`.
- **What the user sees:** `start()` switches to `setUiPhase("console")`, sets `startBtn` to `"Starting…"` (disabled), starts `startWatchdog()`, and appends `<script src="blender.js">` with no `s.onerror`. `<script>` load errors do not bubble to `window` `error` or `console.error`, so the startup log stays silent for 45 s, then `#start-hang` tells the user (even on desktop Chrome/Firefox) that *"After a crash the iPad may keep a file lock: close this tab completely… [Start without saving]"*.
- **Smallest fix:** Include `wasmName() + ".js"` (and `"wgsl-cache.json"`) in the `precache` URL list at `main.js:89`, and attach `s.onerror = () => { showFatalPanel(csen("Nepodařilo se načíst Blender", "Failed to load Blender"), csen("Zkontroluj připojení k internetu a načti stránku znovu.", "Check your internet connection and reload the page."), { label: csen("Načíst znovu", "Reload"), onclick: () => location.reload() }); };` at `main.js:3254`. Also make `#start-hang` copy platform-aware (`IPAD_DEVICE`).
- **How to test:** Playwright: wait for `#start-btn:not([disabled])`, call `context.setOffline(true)`, click `#start-btn`; assert either Blender boots offline (precached) or an immediate connection-error panel with Reload appears in <2 s instead of waiting 45 s for `#start-hang`.

---

### 7. iPhones, Android phones/tablets, and low-RAM non-iPad devices have `IPAD_DEVICE === false`, forcing the heavy desktop `"blender-pc"` Cycles build + eager 11 MB CJK font
- **Status:** certain from code (misclassification, eager +11 MB CJK load, and hidden Lite toggle; exact OOM crash threshold on specific handsets needs a real device)
- **Where:** `demo/src/main.js:420-431`, `demo/src/main.js:745`, `demo/src/main.js:756-768`, `demo/src/main.js:821-823`, `demo/src/main.js:2159`
- **Steps:**
  1. Open the site on an iPhone (`iPhone; CPU iPhone OS 26_0...`) or an Android phone/tablet (`Linux; Android 15...`, e.g. 4–6 GB RAM) with WebGPU.
- **What the user sees:** `IPAD_DEVICE` (`main.js:420`) checks `/Macintosh|iPad/.test(navigator.userAgent)` (unlike line `962`, which checks `/Macintosh|iPad|iPhone/`). Because `IPAD_DEVICE` is `false`:
  1. `wasmName()` (`main.js:425`) picks `"blender-pc"` (Full desktop build with Cycles, Mantaflow, video) instead of Lite `"blender"`.
  2. `cjkEager()` (`main.js:431`) sees `wasmName() === "blender-pc"` and eagerly loads +11 MB `font-cjk.woff2` into RAM.
  3. On Android, `_wk` (`main.js:822`) is `false`, so `tarToDisk` is skipped and the 64 MB `assetsTar` also stays in JS RAM.
  4. `#exp-opts` (`main.js:756`) is hidden (`if (IPAD_DEVICE)`), so the user cannot switch down to the Lite build in Settings, `instanceGate` (`main.js:2159`) does not block second tabs, and no small-screen or low-memory warning is shown before Jetsam / OOM kills the tab.
- **Smallest fix:** Define a mobile/low-memory default `LEAN_DEFAULT = IPAD_DEVICE || /iPhone|Android|Mobile/i.test(navigator.userAgent) || (navigator.deviceMemory && navigator.deviceMemory <= 4)` for `wasmName()` (`main.js:425`), `#exp-opts` visibility (`main.js:756`), `tarToDisk` (`main.js:823`), and `instanceGate` (`main.js:2159`), and show a concise non-blocking note on phone-sized viewports (`Math.min(screen.width, screen.height) < 600`) recommending iPad or desktop.
- **How to test:** Playwright with `devices["iPhone 15 Pro"]` and `devices["Pixel 7"]`: assert `**/blender.wasm.zst` (not `blender-pc.wasm.zst`) is requested, `**/font-cjk.woff2` is not eagerly fetched at boot, and `#sp-edition` reads `"Lite (low memory)"`.

---

### 8. `probeGpu()` runs fire-and-forget and `refreshStartGate()` treats `gpuStatus === null` as valid: fatal GPUs still download 50–80 MB, slow/hung `requestAdapter()` bypasses GPU gates, and `!navigator.gpu` omits Mac Safari & Firefox guidance
- **Status:** certain from code
- **Where:** `demo/src/main.js:557-578`, `demo/src/main.js:596-629`, `demo/src/main.js:680`, `demo/src/main.js:770-841`, `demo/src/main.js:2174-2180`
- **Steps:**
  - **Case A (Unsupported browser — no WebGPU or no adapter):** Open in a browser with `navigator.gpu === undefined` or `requestAdapter() -> null` (e.g. older Safari/Firefox, Linux Chrome without Vulkan, 32-bit browser).
  - **Case B (Slow or hung `requestAdapter()` + cached assets + `autolaunch=1` or `?autostart=1`):** Returning visitor with cached `.zst` and `autolaunch=1` (or `?autostart=1`), where `navigator.gpu.requestAdapter()` takes >3 s (cold dGPU wake / WARP software fallback) or never resolves (hung GPU process).
- **What the user sees:**
  - Case A: `probeGpu()` fails in <5 ms and displays `#gpu-warning`, yet lines `770-840` still download 50–80 MB, decompress ~200 MB into RAM (risking OOM on weak/32-bit devices), and switch the card to `data-phase="ready"` (`"Ready to launch"`) with a disabled `Launch Blender` button above the warning. Furthermore, the `!navigator.gpu` text (`main.js:600-601`) lists only *"iPad: Safari on iPadOS 26 or newer"* and *"Chrome/Edge (113+)"*, omitting target browsers **Mac Safari** (Safari 26+ or Develop ▸ Feature Flags ▸ WebGPU) and **Firefox** (141+ on Windows or `dom.webgpu.enabled` in `about:config`).
  - Case B: While `gpuStatus` is still `null`, `refreshStartGate()` (`main.js:561-577`) computes `startBtn.disabled = false` and fires `autoLaunch` / `?autostart=1` (`main.js:2174` also checks `if (gpuStatus && gpuStatus.fatal)` -> `false`), bypassing the software-renderer acknowledgement checkbox (`#gpu-ack`) or hanging in C++ WebGPU init until `#start-hang` blames an iPad file lock.
- **Smallest fix:**
  1. Add a timeout (e.g. 8 s -> fatal message suggesting browser restart / hardware acceleration check) to `probeGpu()`, `await` `probeGpu()` **before** starting `loadZst` downloads at line `770`, and stop early (`return`) without downloading if `gpuStatus.fatal` is true.
  2. In `refreshStartGate()` (`main.js:561`), require `if (!gpuStatus || gpuStatus.fatal) { startBtn.disabled = true; return; }`.
  3. Add Mac Safari and Firefox instructions to `probeGpu()` (`main.js:600-601`).
- **How to test:** Playwright `addInitScript`: (a) `delete Navigator.prototype.gpu` -> assert `#gpu-warning` mentions Safari/Firefox/Chrome, `#stage-card` does not show `"Ready to launch"`, and zero requests are made to `*.zst`; (b) mock `navigator.gpu.requestAdapter` to resolve `{ isFallbackAdapter: true, features: new Set(), limits: {} }` after 4 s with `localStorage.autolaunch = "1"` -> assert `start()` does not auto-launch without `#gpu-ack`.

---

### 9. `zstdDecode` has no timeout, `zstdPing` skips `decoder.init()`, and worker failure wipes valid `BIN_CACHE` then re-posts to the same failed worker
- **Status:** certain from code (broken retry/fallback and missing timeout; silent WebKit worker termination under memory pressure without `onerror` needs a real device)
- **Where:** `demo/src/zstd_worker.js:6-12`, `demo/src/main.js:386-409`, `demo/src/main.js:688-703`
- **Steps:**
  1. Worker passes `{ ping: 1 }` (`zstd_worker.js:7` replies immediately before `await decoder.init()`), then `decoder.init()` hangs/throws, **or** allocating ~230 MB during `decoder.decode` triggers `w.onerror` (or silent WebKit worker Jetsam kill).
- **What the user sees:**
  - If the worker dies silently (WebKit Jetsam kill of worker process) or `decoder.init()` hangs, `zstdDecode` (`main.js:408`) has no timeout and waits forever on `"Decompressing Blender"` (`100%`).
  - If `w.onerror` fires (`main.js:391`), `zstdReady` (`main.js:395`) remains resolved and `zstdWorker` is not replaced or switched to `zstdMain`. `loadZst` (`main.js:697-701`) misdiagnoses the worker error as `"bin cache corrupt, refetching"`, deletes the valid `.zst` from `BIN_CACHE`, re-downloads 30–50 MB over the network, and posts `attempt = 1` back into the same broken `zstdWorker` (hanging or throwing an uncaught top-level error at line `770`).
- **Smallest fix:** Run `await decoder.init()` inside the `ping` handler in `zstd_worker.js:7`; in `main.js:391`, have `w.onerror` terminate `w` and set `zstdWorker = null; zstdReady = null;` (falling back to a fresh worker or `zstdMain` on retry, and routing `OOM_RE` errors directly to `onOom()` without deleting `BIN_CACHE`); add a 30 s timeout to `zstdDecode` (`main.js:408`).
- **How to test:** Playwright route on `zstd_worker.js` injecting a worker that answers `ping` and throws `Error("Cannot allocate Wasm memory")` (or never replies) on the first decode message; assert `BIN_CACHE` is not unnecessarily re-downloaded on worker crash/timeout, `onOom()` triggers on OOM, and a hung worker falls back or surfaces an error within 30 s.

---

### 10. Download progress bar jumps to `100% Decompressing` mid-download and freezes width with hidden byte counts on retry or missing `Content-Length`
- **Status:** certain from code
- **Where:** `demo/src/main.js:275-286`, `demo/src/main.js:297-305`, `demo/src/main.js:355`, `demo/src/main.js:364`, `demo/src/main.js:692`, `demo/src/main.js:770-773`
- **Steps:**
  1. Throttle network (e.g. 15 Mbps) on a cold load so `assets.tar.zst` finishes downloading several seconds before `blender-pc.wasm.zst`, **or**
  2. Serve either `.zst` response without a `Content-Length` header (chunked transfer / proxy) **or** fail one download mid-way so `fetchZstNet` resets `dl[key].loaded = 0; dl[key].total = 0;` (`main.js:355`).
- **What the user sees:**
  - Step 1: As soon as `assets.tar.zst` finishes downloading, `loadZst` (`main.js:692`) calls `setProgress({ phase: "decompressing", percent: 1, message: "Decompressing assets" })`, snapping the bar to `100%` while `wasm` is still half-downloaded; the next `wasm` chunk calls `renderDownloads()` and snaps the bar backwards to `~50% Downloading Blender`.
  - Step 2: Whenever `dl.assets.total` or `dl.wasm.total` is `0`, `renderDownloads()` (`main.js:299`) sets `total = undefined` and `percent = undefined`. `setProgress()` (`main.js:277-281`) checks `(p.loaded && p.total)`, hiding `formatBytes(p.loaded)` completely, clears `percentEl`, and returns early **without updating `fillEl.style.width`** — leaving the bar visually frozen (at `0%` or `100%`) with static text `"Downloading Blender"` and no moving byte counter for minutes on a slow link.
- **Smallest fix:** Track `dl[key].done` so `loadZst` only switches `setProgress` to `"decompressing"` once **both** downloads have finished (`dl.assets.done && dl.wasm.done`); in `setProgress` (`main.js:277-281`), show `${p.message} · ${formatBytes(p.loaded)}` when `p.loaded && !p.total`, and toggle an indeterminate style (or reset `fillEl.style.width = "0%"`) when `pct == null`.
- **How to test:** Playwright route serving `assets.tar.zst` immediately and streaming `blender*.wasm.zst` in 4 delayed chunks without a `Content-Length` header; assert `#splash-status` continuously updates downloaded MB (`formatBytes(loaded)`), phase never flips to `Decompressing` while chunks are still arriving, and `aria-valuenow` never regresses from `100` to `<100`.

---

## Checked and Found Correct

- **Truncated `.zst` entry in `BIN_CACHE` (`H52`, `demo/src/main.js:688-703`):** `loadZst` verifies `out.length === manifest[url]` after zstd decode; on mismatch or corrupt stream it deletes the `BIN_CACHE` entry and refetches from the network once (`skipRead = true`).
- **Stale build caches after an update completes (`H77`, `demo/src/main.js:122-135, 411`, `demo/public/sw.js:76`):** `__buildCheck` wipes `BIN_CACHE`, `localStorage["manifest.json"]`, and old `blender-fs` IndexedDB (with a 2 s `onblocked` timeout) before downloads start whenever `build_v` changes, and SW fetches use `{ cache: "no-cache" }` to revalidate past GitHub Pages' `max-age=600`.
- **Offline rollback on interrupted update (`G10 #16`, `demo/public/sw.js:14-33, 68, 101-108`, `demo/src/main.js:2161-2163`):** `keepPrev()` snapshots the old build into `blender-web-offline-prev` with a trailing `PREV_OK` marker before deleting `CACHE`, and `restorePrevIfOffline()` restores the complete old build if navigation goes offline before the new build signals `{ type: "ready" }`.
- **Storage full (`QuotaExceededError`) during cache writes and `tarToDisk` (`demo/src/main.js:343, 825-832`, `demo/public/sw.js:15-23`):** `BIN_CACHE` `cache.put` failure deletes partial entries and continues from RAM; `tarToDisk` enforces an 8 s timeout, verifies file size + first 512 bytes, cleans up unlocked `__assets_*.tar` files via Web Locks, and falls back to in-memory `assetsTar`; `keepPrev()` cleans up `PREV` if two builds do not fit.
- **Safari storage eviction (`demo/src/main.js:91, 321-345, 412-415`, `demo/public/sw.js:69-83`):** `navigator.storage.persist()` is requested, and partial or total eviction of `CACHE`, `BIN_CACHE`, or `localStorage` cleanly falls back to network download.
- **Dead module worker after iOS site-data clear (`H83`, `demo/src/main.js:386-408`):** `zstdInit()` pings up to 2 worker instances (8 s timeout) before transferring `.zst` buffers, falling back to main-thread `zstddec` if workers fail to start.
- **iOS backgrounded-tab download kill (`demo/src/main.js:347-360`):** `fetchZstNet` pauses while `document.hidden` and retries interrupted `.zst` downloads up to 3 times with linear backoff.
- **Auto-launch crash loop & software-renderer warning (`L6b`, `demo/src/main.js:155-172, 582, 2153-2158`):** `al_pending` turns off `autolaunch` and explains why (`#al-note`) if the previous auto-start crashed before `pagehide` or 60 s; `applyGpuStatus` stops auto-launch whenever `!s.ok`; `#al-chip` always gives at least 3 s from page load to press Stop.
- **First-visit COI reload loop & auto-update loop guards (`O1b`/`O1d`, `demo/src/main.js:76-80, 88`):** `sessionStorage.coi_reload` prevents an infinite reload loop when COOP/COEP fails to engage, and `sessionStorage.auto_upd` keyed by version (`"v" + d.v`) prevents repeated auto-update loops while allowing newer deploys later in the same session.
- **Post-crash OPFS file-lock hang recovery (`M6`, `demo/src/main.js:2118-2132, 2869-2870`):** 45 s `startWatchdog()` offers `?safe=1` (`HOME=/tmp`, bypassing OPFS) and auto-removes its banner if the Blender window appears later.
