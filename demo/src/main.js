/* Blender-wasm release demo.
 *
 * Assets (Blender 5.3 scripts/datafiles + the CPython stdlib) ship as
 * assets.tar.zst. Zero-copy load (files + pattern copied from gecko-wasm's
 * chrome-fs.ts + provider_backend.h + provider-fs.js): download + zstd-
 * decompress into ONE buffer, index the tar into path -> Uint8Array VIEWS
 * (no copies), and expose it as an FsProvider (stat/readdir/readFile). The
 * WasmFS ProviderBackend (demo/provider_backend.cpp) mounts it at /assets and
 * reads it provider-first, materializing each file on open — no per-file
 * extraction, no OPFS write storm. Only the persistent HOME touches OPFS
 * (/opfs/home). The wasm itself ships as blender.wasm.zst, decompressed each
 * visit and fed to emscripten via Module.instantiateWasm.
 */
import "./linkguard.js"; /* first: takes test parameters out of the address (S1) */
import { mcpConfig, mcpPyArgs, startMcp } from "./mcp.js";
import { installTouch } from "./touch.js";
import { autoArgs, autoScan, autoStart } from "./autotest.js";
import { installTelemetry, telEnabled, telLog, telEvent, telAdapterLimits } from "./telemetry.js";
import { instanceGate, instanceRunning } from "./instance.js";
import { csen, applyStaticLang, LANG_PREF } from "./i18n.js";
import WEB_LZMA from "./web_lzma.py?raw";
import { zipBlob, zipNames } from "./zip.js";
applyStaticLang(); /* L2: Czech splash texts before anything awaits */
/* G10 #8: WasmFS FS.writeFile does not truncate an existing file (a shorter text/file kept the old tail) → unlink first. */
window.__fsw = (path, data) => { const FS = window.Module.FS; try { FS.unlink(path); } catch (_) { /* new file */ } FS.writeFile(path, data); };
/* G10 #6 (U5): closing / reloading the page with unsaved work asks first (desktop: "Save changes before closing?"). Our own
 * reloads (update, Clear data, Launcher, Discard…) have saved or asked already → __leave(). iPadOS may ignore beforeunload,
 * the autosave on hide (below) covers that. diskPending = saves Blender finished but the user's disk did not get. */
const diskPending = new Set();
const undelivered = new Set(); /* exports (paths) nobody downloaded or dismissed yet (noteExport) */
const exportBytes = new Map(); /* exports written into a dropped folder, which the browser cannot write to: path → bytes */
const inMemory = () => [...undelivered].filter((p) => !p.startsWith("/opfs/")); /* gone with the page */
const isDirty = () => { try { return new TextDecoder().decode(window.Module.FS.readFile("/tmp/dirty.txt")) === "1"; } catch (_) { return false; /* not started */ } };
let _leaveOk = false;
window.__leave = (go) => { _leaveOk = true; setTimeout(() => { _leaveOk = false; }, 5000); go(); };
addEventListener("beforeunload", (e) => {
  if (_leaveOk || !window.__blenderStarted || window.__BLENDER_QUIT__ || window.__GPU_LOST__ || !(isDirty() || diskPending.size || inMemory().length)) return;
  e.preventDefault(); e.returnValue = "";
});
/* The page goes to the background (iPad: other app, screen off; PC: other tab) = the moment it may get killed → autosave now. */
document.addEventListener("visibilitychange", () => { if (document.hidden && window.__blenderStarted && isDirty()) try { window.__fsw("/tmp/autosave_req.txt", "hidden"); } catch (_) { /* not running */ } });
/* The iPad locks itself after 2 minutes without a touch, Safari is suspended and the render stops: keep the screen on while a render or a
 * bake runs (Python prints WEB_BUSY). Touch devices only. WebKit gives the lock without a touch only when an earlier touch got one. */
const _awake = { want: false, lock: null, on: navigator.wakeLock && (navigator.maxTouchPoints > 1 || new URLSearchParams(location.search).get("ipad") === "1") };
const keepAwake = async (want) => {
  _awake.want = want; if (!_awake.on) return;
  if (!want) { const l = _awake.lock; _awake.lock = null; l?.release().catch(() => {}); return; }
  if (_awake.lock || document.hidden) return;
  try { const l = await navigator.wakeLock.request("screen"); if (!_awake.want || _awake.lock) { l.release().catch(() => {}); return; }
    _awake.lock = l; l.addEventListener("release", () => { if (_awake.lock === l) _awake.lock = null; }); /* the browser drops it when the page is hidden */
  } catch (_) { /* low battery */ }
};
if (_awake.on) addEventListener("pointerup", () => { if (!_awake.want) navigator.wakeLock.request("screen").then((l) => l.release()).catch(() => {}); }, { once: true, capture: true });
document.addEventListener("visibilitychange", () => { if (!document.hidden && _awake.want) keepAwake(true); });
/* O1b: registered at the very top — later top-level awaits (wasm download) would delay it for minutes on the first visit. */
/* O1a: offline PWA. Not in the itch release (iframe on another origin), not in the vite dev server (?sw=1 forces, ?sw=0 disables). */
const _swWanted = new URLSearchParams(location.search).get("sw") ? new URLSearchParams(location.search).get("sw") === "1" : (import.meta.env.PROD && (!__RELEASE__ || __PAGES__));
/* O1c: start() waits for this (max 4 s): the SW compares version.json with the cached one and, if they differ, wipes the cache and reloads
 * BEFORE Blender runs (old build can't trap the user in a crash loop). Offline / no SW = resolves at once. Loop guard: one auto-update per session. */
window.__swCheck = Promise.resolve();
const _updKey = (d) => "v" + ((d && d.v) || "1");
const _updQ = new URLSearchParams(location.search);
/* O1d (Lukáš 28. 11.): nová verze nalezená za běhu Blenderu = aktualizovat bez klikání. Počká na klid (2 s bez vstupu, Python:
 * žádný modal operátor, render ani přehrávání), neuloženou scénu uloží do autosave (po reloadu ji R1 sám otevře), pak reload. */
let _updBusy = false, _updDone = false, _updForce = false, _updLater = false, _lastInput = performance.now();
for (const ev of ["pointerdown", "pointermove", "keydown", "wheel", "touchstart"]) addEventListener(ev, () => { _lastInput = performance.now(); }, { capture: true, passive: true });
/* G13.1: things a reload throws away although the scene is safe in the autosave → never reload by ourselves, show the bar. */
const _updKeeps = (st) => [
  / render/.test(st) && "the finished render is saved to 📁",
  inMemory().length && "the exports you have not downloaded are saved to 📁",
  diskPending.size && "the save that did not reach your disk is lost",
  /^err/.test(st) && "BUT saving failed (browser storage full?), so download your work first",
].filter(Boolean);
/* what Python (_upd_tick) has to do before the page goes away for sure: "keep" + the exports that live in memory only */
const _keepReq = () => {
  const l = [];
  for (const p of inMemory()) { let q = p; if (exportBytes.has(p)) { q = "/uploads/" + p.split("/").pop(); try { window.Module.FS.mkdir("/uploads"); } catch (_) { /* exists */ } window.__upl(window.Module.FS, q, exportBytes.get(p)); } l.push(q); }
  return ["keep", ...l].join("\n");
};
/* Bar for a running Blender: tap = save (scene → autosave, render → 📁) and update. */
function updBar(d, keeps) {
  if (_updLater || document.getElementById("sw-update")) return;
  const b = document.createElement("div"); b.id = "sw-update";
  b.style.cssText = "position:fixed;left:50%;bottom:14px;transform:translateX(-50%);z-index:99996;padding:8px 14px;border-radius:8px;background:#e87d0d;color:#111;font:600 14px system-ui;max-width:92vw";
  b.append("A new version is available. Updating restarts Blender: your scene comes back" + keeps.map((k) => ", " + k).join("") + ". ");
  const go = document.createElement("button"), later = document.createElement("button");
  go.id = "sw-update-go"; go.textContent = "Update now"; later.textContent = "Later";
  for (const x of [go, later]) x.style.cssText = "margin-left:8px;font-size:15px";
  go.onclick = () => { _updForce = true; b.textContent = "Saving your work, then updating…"; runningUpdate(d); };
  later.onclick = () => { _updLater = true; b.remove(); }; /* the next page load updates */
  b.append(go, later); document.body.appendChild(b);
}
/* done = sw.js already has the new build (this tab or another one asked for it), only our reload is left. */
function runningUpdate(d, done) {
  if (done) _updDone = true;
  if (_updBusy) return; _updBusy = true;
  const FS = window.Module && window.Module.FS;
  const put = (f, t) => { try { window.__fsw(f, t); } catch (_) { /* Blender not running */ } };
  let askedAt = 0;
  const tick = () => {
    let st = ""; try { st = new TextDecoder().decode(FS.readFile("/tmp/upd_state.txt")).trim(); } catch (_) { /* nic */ }
    const quiet = performance.now() - _lastInput > 2000;
    if (/^(saved|clean|err)/.test(st)) {
      put("/tmp/upd_state.txt", "");
      /* G10 #16: input since the question = there may be newer work → ask Python again once it is quiet */
      if (quiet && _lastInput < askedAt) {
        const err = /^err/.test(st); if (err && _updForce) { _updForce = false; document.getElementById("sw-update")?.remove(); }
        const keeps = _updForce ? [] : _updKeeps(st);
        if (keeps.length) {
          console.log("O1D update waits for the user:", keeps.join("; ")); updBar(d, keeps);
          const wait = () => { if (_updLater) return; if (_updForce || !(/ render|^err/.test(st) || _updKeeps("").length)) { document.getElementById("sw-update-go")?.parentNode.remove(); tick(); } else setTimeout(wait, 1000); };
          wait(); return;
        }
        console.log("O1D updating", st);
        if (_updDone) {
          sessionStorage.setItem("auto_upd", _updKey(d)); sessionStorage.setItem("upd_note", st.split(" ")[0]); sessionStorage.setItem("upd_autostart", "1");
          window.__leave(() => location.reload());
        } else {
          /* G13.2: sw.js now copies the old build (~100 MB); the answer "updated" comes back here with done and asks Python once more */
          _updBusy = false;
          navigator.serviceWorker.controller && navigator.serviceWorker.controller.postMessage({ type: "update", v: d && d.v });
        }
        return;
      }
    }
    /* Python odpoví jen když JS vidí klid; jinak žádost znovu za 1 s */
    else if (quiet && st !== "asked") { askedAt = performance.now(); put("/tmp/upd_state.txt", "asked"); put("/tmp/upd_req.txt", _updForce ? _keepReq() : "1"); }
    else if (!quiet && st === "asked") { try { FS.unlink("/tmp/upd_req.txt"); } catch (_) { /* taken */ } put("/tmp/upd_state.txt", ""); }
    setTimeout(tick, 1000);
  };
  console.log("O1D update found while running, waiting for idle");
  tick();
}
if (_swWanted && "serviceWorker" in navigator && window.self === window.top) {
  window.__swCheck = new Promise((res) => {
    const done = () => res();
    setTimeout(done, 10000); /* O1d: 4 → 10 s (pomalá wifi) */
    navigator.serviceWorker.addEventListener("message", (e) => {
      const t = e.data && e.data.type;
      if (t === "version-ok") done();
      else if (t === "update-available" && !window.__blenderStarted && sessionStorage.getItem("auto_upd") !== _updKey(e.data)) {
        /* O1d: ochrana smyčky podle verze (dřív 1× za session → druhá nová verze téhož dne už sama neprošla) */
        sessionStorage.setItem("auto_upd", _updKey(e.data)); sessionStorage.setItem("upd_note", "1");
        const s = document.getElementById("splash-status"); if (s) s.textContent = csen("Aktualizuji na novou verzi…", "Updating to the new version…");
        navigator.serviceWorker.controller && navigator.serviceWorker.controller.postMessage({ type: "update", v: e.data.v });
      }
    });
    navigator.serviceWorker.ready.then((reg) => reg.active && reg.active.postMessage({ type: "check" })).catch(done);
  });
  navigator.serviceWorker.register("./sw.js").then(async () => {
    const reg = await navigator.serviceWorker.ready;
    /* O1b: static hosts without COOP/COEP (GitHub Pages): the first load is not cross-origin isolated; once the SW controls the page, reload once so threads work. */
    /* G15 #2: also after a hard reload (it skips the SW), at most 2 reloads in a row */
    if (!crossOriginIsolated) { const n = +(sessionStorage.getItem("coi_reload") || 0); if (n < 2) { sessionStorage.setItem("coi_reload", String(n + 1)); location.reload(); return; } window.__noIso && window.__noIso(); return; }
    sessionStorage.removeItem("coi_reload");
    const urls = [location.pathname, ...performance.getEntriesByType("resource").map((r) => r.name)];
    reg.active && reg.active.postMessage({ type: "precache", urls });
    navigator.storage && navigator.storage.persist && navigator.storage.persist().catch(() => {});
  }).catch((e) => { console.warn("sw register failed", e); window.__swFail = true; window.__noIso && window.__noIso(); });
  navigator.serviceWorker.addEventListener("message", (e) => {
    if (e.data && e.data.type === "update-available" && !window.__blenderStarted && sessionStorage.getItem("auto_upd") !== _updKey(e.data)) return; /* O1c: handled above */
    if (e.data && e.data.type === "update-available" && window.__blenderStarted && sessionStorage.getItem("auto_upd") !== _updKey(e.data)) runningUpdate(e.data);
    else if (e.data && e.data.type === "update-available" && window.__blenderStarted) updBar(e.data, []); /* updated to it once already: loop guard */
    else if (e.data && e.data.type === "update-available" && !document.getElementById("sw-update")) {
      const b = document.createElement("div");
      b.id = "sw-update";
      b.style.cssText = "position:fixed;left:50%;top:8px;transform:translateX(-50%);z-index:2000;padding:8px 14px;border-radius:8px;background:#e87d0d;color:#111;font:600 14px system-ui;cursor:pointer";
      b.textContent = "A new version is available — tap to update";
      b.onclick = () => navigator.serviceWorker.controller && navigator.serviceWorker.controller.postMessage({ type: "update", v: e.data.v });
      document.body.appendChild(b);
    } else if (e.data && e.data.type === "updated") { if (window.__blenderStarted) runningUpdate(e.data, true); else location.reload(); }
    /* G10 #7: ANOTHER tab updated (the cache is the new build now). It must not reload this one under the user's hands:
     * running = the same quiet save + reload as O1d, not started yet = reload (nothing to lose). */
    else if (e.data && e.data.type === "peer-updated" && sessionStorage.getItem("auto_upd") !== _updKey(e.data)) {
      if (window.__blenderStarted) runningUpdate(e.data, true);
      else { sessionStorage.setItem("auto_upd", _updKey(e.data)); location.reload(); }
    }
  });
  /* O1d: za běhu se nová verze hledá každých 5 min a po návratu do aplikace (dřív jen při načtení stránky). */
  const _swPing = () => { if (_updQ.has("updevery")) console.log("O1D ping", !!navigator.serviceWorker.controller, !!window.__blenderStarted); navigator.serviceWorker.controller && window.__blenderStarted && navigator.serviceWorker.controller.postMessage({ type: "check" }); };
  setInterval(_swPing, +(_updQ.get("updevery") || 300) * 1000);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) _swPing(); });
}

installTelemetry();
/* L7: exact source of the running page and wasm (version.json). Up here: used by the launcher before the module is through its top-level awaits. */
const srcUrl = (repo, c) => "https://github.com/GGlukyy/" + repo + (c ? "/tree/" + c.replace("-dirty", "") : "");
const buildSrc = () => { const j = window.__BUILD_SRC__ || {}, w = (wasmName() === "blender-pc" ? j.pc : j.lean) || {}; return { page: j.page || "", fork: w.fork || "" }; };
/* O1c: build date on the splash (version.json of the running build; the SW serves the cached copy, so it matches what runs).
 * H77 (Lukáš iPad 9. 12.: after an update Edit Mode in MP drew garbage until site data was cleared): a new build drops
 * everything persistent that belongs to the OLD build — compressed wasm/assets in the bin cache, the dead IndexedDB of old
 * builds (WGSL rows), the manifest copy. User files (OPFS home, local folder mounts) stay. Awaited before any download. */
window.__buildCheck = fetch("version.json", { cache: "no-cache", signal: AbortSignal.timeout(8000) }).then((r) => r.json()).then(async (j) => {
  const el = document.getElementById("build-version");
  if (!j || !j.v) return;
  window.__BUILD_SRC__ = j; /* L7: exact commits (vite.config.js buildSource) */
  window.__BUILD_V__ = j.v; /* M3: lock name + telemetry, to match a Jetsam log with a build */
  if (el) el.textContent = "build " + new Date(j.v).toLocaleString(csen("cs-CZ", "en-GB"), { day: "numeric", month: "numeric", hour: "2-digit", minute: "2-digit" });
  let prev = null; try { prev = localStorage.getItem("build_v"); } catch { return; }
  if (prev === String(j.v)) return;
  const done = [];
  try { if (await caches.delete(BIN_CACHE)) done.push("bin"); } catch {}
  try { localStorage.removeItem("manifest.json"); } catch {}
  await new Promise((res) => { try { const rq = indexedDB.deleteDatabase("blender-fs"); rq.onsuccess = () => { done.push("idb"); res(); }; rq.onerror = rq.onblocked = res; } catch { res(); } setTimeout(res, 2000); });
  try { localStorage.setItem("build_v", String(j.v)); } catch {}
  console.log("H77 new build " + prev + " -> " + j.v + ", wiped: " + (done.join(",") || "-"));
}).catch(() => {});

/* ---- Splash UI: progress bar + startup console (ported from gecko-wasm's
 * demo/chrome/src/main.ts). ---- */
const splashEl = document.getElementById("splash");
const splashShell = document.getElementById("splash-shell");
const stageCard = document.getElementById("stage-card");
const stageEl = document.querySelector(".stage");
const statusEl = document.getElementById("splash-status");
const phaseEl = document.getElementById("progress-phase");
const percentEl = document.getElementById("progress-percent");
const fillEl = document.getElementById("progress-fill");
const progressbar = document.querySelector(".progress-track");
const consoleOutput = document.getElementById("console-output");
const startBtn = document.getElementById("start-btn");
const gpuWarning = document.getElementById("gpu-warning");
const gpuWarningText = document.getElementById("gpu-warning-text");
const gpuAckRow = document.getElementById("gpu-ack-row");
const gpuAck = document.getElementById("gpu-ack");

/* L6b: auto-launch (⚙ Settings, localStorage autolaunch=1, default off). ?splash=1 shows the launcher anyway. The chip
 * "Launching automatically · Stop" stays >= 3 s from page load, so the user can always cancel to the launcher.
 * Crash guard: an automatic start sets al_pending; pagehide (close/reload/update) or 60 s of running clears it. Still set
 * on the next load = the page died while starting (iPad Jetsam / GPU crash) → auto-launch goes off and the launcher says so.
 * Runs before the first top-level await, so the chip is there at once. */
const _alLs = (k, v) => { try { if (v === undefined) return localStorage.getItem(k); if (v) localStorage.setItem(k, "1"); else localStorage.removeItem(k); } catch { return null; } };
const AL_CRASHED = _alLs("al_pending") === "1";
if (AL_CRASHED) { _alLs("al_pending", false); _alLs("autolaunch", false); }
const autoLaunch = { armed: _alLs("autolaunch") === "1" && new URLSearchParams(location.search).get("splash") !== "1" && !/[?&]autostart=1/.test(location.search), timer: 0, auto: false };
const alChip = document.getElementById("al-chip");
const alStop = () => { autoLaunch.armed = false; clearTimeout(autoLaunch.timer); if (alChip) alChip.hidden = true; };
if (alChip) { alChip.hidden = !autoLaunch.armed; document.getElementById("al-stop").onclick = () => { alStop(); console.log("L6B auto-launch stopped"); }; }
if (AL_CRASHED) {
  const n = document.getElementById("al-note");
  if (n) { n.hidden = false; n.textContent = csen("Automatické spouštění je vypnuté: minule se Blender při startu zavřel (pád). Znovu ho zapneš v ⚙ Nastavení.",
    "Auto-launch was turned off: Blender closed while starting last time (crash). Turn it back on in ⚙ Settings."); }
  console.log("L6B auto-launch off after a crash while starting");
}

/* L6b: icon row → one popover at a time; outside click / Escape closes; Enter on the launcher = Launch. Before the first await. */
{
  const pops = [["sp-btn-set", "sp-pop-set"], ["sp-btn-info", "sp-pop-info"], ["sp-btn-links", "sp-pop-links"]]
    .map(([b, p]) => [document.getElementById(b), document.getElementById(p)]).filter(([b, p]) => b && p);
  const close = () => pops.forEach(([b, p]) => { p.hidden = true; b.setAttribute("aria-expanded", "false"); });
  for (const [b, p] of pops) b.addEventListener("click", (e) => {
    e.stopPropagation();
    const open = p.hidden; close();
    if (open) { p.hidden = false; b.setAttribute("aria-expanded", "true"); if (p.id === "sp-pop-info" && window.__spStorage) window.__spStorage(); }
  });
  const onSplash = () => !splashEl.classList.contains("done") && splashShell.dataset.phase !== "console";
  /* pointerdown, not click: iOS Safari sends no click to document for a tap on a non-clickable area. Icon buttons toggle
   * on their own click (else pointerdown would close and click reopen the same popover). */
  document.addEventListener("pointerdown", (e) => { if (onSplash() && !e.target.closest(".sp-pop, .sp-icon")) close(); });
  document.addEventListener("keydown", (e) => {
    if (!onSplash()) return;
    if (e.key === "Escape") close();
    else if (e.key === "Enter" && !startBtn.disabled && !e.target.closest("input, select, textarea, button, a")) { close(); void start(); }
  });
  const alOn = document.getElementById("al-on");
  if (alOn) { alOn.checked = _alLs("autolaunch") === "1"; alOn.onchange = () => _alLs("autolaunch", alOn.checked); }
  /* T9f: "emu_numpad" = "1" on / "0" turned off here / unset = leave Blender's own preference alone (EMU_NUMPAD below). */
  const emuNp = document.getElementById("emu-numpad");
  if (emuNp) { emuNp.checked = _alLs("emu_numpad") === "1"; emuNp.onchange = () => { try { localStorage.setItem("emu_numpad", emuNp.checked ? "1" : "0"); } catch {} }; }
  const langSel = document.getElementById("lang-sel");
  if (langSel) {
    langSel.value = LANG_PREF;
    langSel.onchange = () => {
      try { if (langSel.value === "auto") localStorage.removeItem("ui_lang"); else localStorage.setItem("ui_lang", langSel.value); } catch {}
      const u = new URL(location.href); u.searchParams.delete("lang"); location.replace(u.href);
    };
  }
  /* "Clear data…": everything this site stored (caches, IndexedDB, OPFS incl. files saved in the browser, settings). */
  const clr = document.getElementById("sp-clear");
  if (clr) clr.onclick = async () => {
    if (!confirm(csen("Smazat všechna data této stránky v tomto prohlížeči?\n\nZmizí i soubory .blend uložené v prohlížeči (ne ty v Souborech / na disku) a nastavení. Blender se pak stáhne znovu. Zavři nejdřív ostatní karty s Blenderem.",
      "Delete all data this site stored in this browser?\n\nThis also removes .blend files saved inside the browser (not those in Files / on disk) and the settings. Blender will download again. Close other Blender tabs first."))) return;
    /* G10 #23: a running Blender in another tab would keep writing into the storage being deleted */
    try { const n = ((await navigator.locks.query()).held || []).filter((l) => /^blender-run\|/.test(l.name)).length;
      if (n) { alert(csen("Blender ještě běží v jiné kartě. Ulož si práci, zavři ji a zkus to znovu.", "Blender is still running in another tab. Save your work there, close it and try again.")); return; } } catch {}
    clr.disabled = true;
    try { for (const k of await caches.keys()) await caches.delete(k); } catch {}
    try {
      const dbs = indexedDB.databases ? await indexedDB.databases() : [{ name: "blender-fs" }];
      for (const d of dbs) if (d.name) await new Promise((r) => { const q = indexedDB.deleteDatabase(d.name); q.onsuccess = q.onerror = q.onblocked = r; setTimeout(r, 2000); });
    } catch {}
    const left = [];
    try { const root = await navigator.storage.getDirectory(), names = []; for await (const n of root.keys()) names.push(n);
      for (const n of names) await root.removeEntry(n, { recursive: true }).catch(() => left.push(n)); } catch {}
    try { localStorage.clear(); sessionStorage.clear(); } catch {}
    console.log("L6B site data cleared", left.length ? "LEFT " + left.join(",") : "");
    if (left.length) alert(csen("Některé soubory v prohlížeči nešly smazat: ", "Some files in the browser could not be deleted: ") + left.join(", "));
    window.__leave(() => location.reload());
  };
}

const esc = (s) => String(s).replace(/[&<>"]/g, (c) => "&#" + c.charCodeAt(0) + ";"); /* text inside innerHTML */
/* iOS gives no 1 GB wasm memory right after a GPU crash: instantiation throws "RangeError: Out of memory"
 * and the splash would stay on "Loading Blender…" forever. Tell the user what to do instead. */
const showFatalPanel = (title, text, retry) => {
  if (document.getElementById("oom-overlay")) return;
  const o = document.createElement("div");
  o.id = "oom-overlay";
  o.style.cssText = "position:fixed;inset:0;z-index:99999;background:#b00020;color:#fff;display:flex;" +
    "flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:32px;" +
    "font:600 28px/1.4 -apple-system,sans-serif";
  o.innerHTML = "<div style='font-size:64px'>⚠️</div><div>" + title + "</div>" +
    "<div style='font-weight:400;font-size:22px;margin-top:16px;max-width:640px'>" + text + "</div>";
  if (retry) {
    const b = document.createElement("button");
    b.textContent = retry.label;
    b.style.cssText = "margin-top:24px;font-size:22px;padding:10px 22px";
    b.onclick = retry.onclick;
    o.appendChild(b);
  }
  document.body.appendChild(o);
};
const OOM_RE = /out of memory|Cannot allocate Wasm memory/i;
/* I3: after a crash/reload WebKit frees the old tab's memory lazily -> reloading the SAME tab keeps failing, a new tab works.
 * Say that (EN+CS), offer a retry with a smaller GPU pool, and never reload automatically. */
const onOom = () => {
  statusEl.textContent = "Out of memory — close this tab completely and reopen the page. / Nedostatek paměti — zavři tento tab a otevři stránku znovu.";
  showFatalPanel("Safari didn't give Blender memory / Safari nedalo Blenderu paměť",
    "<b>Close this tab completely</b> (swipe it away in the tab overview) and open the page again — Safari frees the memory of a crashed tab late. " +
    "Close other heavy tabs too. Private tabs have a lower limit.<br><br>" +
    "<b>Zavři tuhle záložku úplně</b> (v přehledu záložek ji odsuň pryč) a otevři stránku znovu — Safari uvolňuje paměť spadlé záložky se zpožděním. " +
    "Zavři i ostatní těžké záložky. V soukromém tabu je limit nižší.",
    { label: "Try with less memory / Zkusit s menší pamětí", onclick: () => {
        const u = new URL(location.href); u.searchParams.set("pool", "4"); location.href = u.toString(); } });
};
addEventListener("unhandledrejection", (e) => {
  if (OOM_RE.test(String(e.reason && (e.reason.message || e.reason)))) onOom();
});
/* H16: pthread workers report `UnknownError ... out of memory` as window `error` events, not rejections. */
addEventListener("error", (e) => {
  if (OOM_RE.test(String(e.message || (e.error && e.error.message) || ""))) onOom();
});
/* H16: Safari private tabs: IndexedDB is unusable there (and memory is lower) — say so clearly. */
try {
  const prq = indexedDB.open("blender-probe");
  prq.onerror = () => showFatalPanel(csen("Soukromý tab není podporován", "Private tabs are not supported"),
    csen("Otevři Blender v normálním tabu Safari (ne v soukromém).", "Open Blender in a normal Safari tab (not a private one)."));
  prq.onsuccess = () => { try { prq.result.close(); } catch (e) {} };
} catch (e) {
  showFatalPanel(csen("Soukromý tab není podporován", "Private tabs are not supported"), csen("Otevři Blender v normálním tabu Safari (ne v soukromém).", "Open Blender in a normal Safari tab (not a private one)."));
}

/* G15 #1: these listeners used to exist only after Launch. An error while loading (top-level await) stopped the page on "Preparing…" for ever. */
const bootFail = (e) => {
  const m = String((e && e.message) || e); console.error("boot failed:", m); telEvent("boot_fail", { msg: m.slice(0, 200) }); alStop();
  statusEl.textContent = csen("Blender se nepodařilo načíst.", "Blender could not be loaded.");
  if (OOM_RE.test(m) || /allocation failed|Array buffer/i.test(m)) { onOom(); return; }
  showFatalPanel(csen("Blender se nepodařilo načíst", "Blender could not be loaded"), csen("Zkontroluj připojení k internetu (i přihlášení do wifi ve škole nebo hotelu) a načti stránku znovu. Co se už stáhlo, zůstává.",
    "Check your internet connection (also the login page of a school or hotel Wi-Fi) and reload. What is already downloaded is kept.") + "<br><small>" + esc(m).slice(0, 200) + "</small>",
    { label: csen("Načíst znovu", "Reload"), onclick: () => location.reload() });
};
const orFail = (p) => Promise.resolve(p).catch((e) => { bootFail(e); return new Promise(() => {}); }); /* loading stops here, the panel stays */

function setUiPhase(next) {
  splashShell.dataset.phase = next;
  splashEl.dataset.phase = next; /* L6b: icon row + popovers hide once Blender boots */
  stageCard.dataset.phase = next;
  stageEl.dataset.phase = next;
}

/* Mirror console.{log,warn,error} into the on-page startup log. */
const nativeConsole = {
  log: console.log.bind(console),
  warn: console.warn.bind(console),
  error: console.error.bind(console),
};
const MAX_CONSOLE_LINES = 400;
const stringifyArg = (a) => {
  if (a instanceof Error) return a.stack || a.message;
  if (typeof a === "string") return a;
  try { return JSON.stringify(a); } catch { return String(a); }
};
let consoleHidden = false; /* P14: Blender runs, the startup log is not visible: no DOM work and no layout per line */
function appendConsoleLine(level, args) {
  if (consoleHidden) return;
  const line = document.createElement("div");
  line.className = `console-line ${level}`;
  const prefix = document.createElement("span");
  prefix.className = "console-prefix";
  prefix.textContent = `[${level}] `;
  line.append(prefix, args.map(stringifyArg).join(" "));
  consoleOutput.appendChild(line);
  while (consoleOutput.childElementCount > MAX_CONSOLE_LINES) {
    consoleOutput.firstElementChild?.remove();
  }
  consoleOutput.scrollTop = consoleOutput.scrollHeight;
}
console.log = (...a) => { appendConsoleLine("log", a); nativeConsole.log(...a); };
console.warn = (...a) => { appendConsoleLine("warn", a); nativeConsole.warn(...a); };
console.error = (...a) => { appendConsoleLine("error", a); nativeConsole.error(...a); };
const log = (m) => console.log(m);

function formatBytes(n) {
  const u = ["B", "KB", "MB", "GB"];
  let v = n, i = 0;
  while (v >= 1024 && i < u.length - 1) { v /= 1024; i++; }
  return `${v >= 10 || i === 0 ? v.toFixed(0) : v.toFixed(1)} ${u[i]}`;
}
function setProgress(p) {
  const pct = p.percent == null ? undefined : Math.max(0, Math.min(1, p.percent));
  statusEl.textContent = (p.loaded && p.total)
    ? `${p.message} · ${formatBytes(p.loaded)} / ${formatBytes(p.total)}`
    : p.message;
  phaseEl.textContent = p.phase[0].toUpperCase() + p.phase.slice(1);
  if (pct == null) { progressbar.removeAttribute("aria-valuenow"); percentEl.textContent = ""; return; }
  const r = Math.round(pct * 100);
  fillEl.style.width = `${r}%`;
  progressbar.setAttribute("aria-valuenow", String(r));
  percentEl.textContent = `${r}%`;
}
/* Legacy status() shim used elsewhere in this file. */
const status = (t) => { statusEl.textContent = t; };

/* ---- Combined download manager: the asset tar and the engine wasm (both
 * zstd) download CONCURRENTLY and share one progress bar (summed bytes), then
 * both are decompressed. ---- */
const dl = {
  assets: { loaded: 0, total: 0 },
  wasm: { loaded: 0, total: 0 },
};
function renderDownloads() {
  const loaded = dl.assets.loaded + dl.wasm.loaded;
  const total = (dl.assets.total && dl.wasm.total) ? dl.assets.total + dl.wasm.total : undefined;
  if (dl.assets.done && dl.wasm.done) return;
  setProgress({
    phase: "downloading", loaded, total,
    percent: total ? loaded / total : undefined,
    message: "Downloading Blender",
  });
}
/* Stream `url` with progress into `dl[key]`, return the compressed bytes. */
/* R2a: own cache WITHOUT a service worker (works in the itch iframe, where the SW is off). The compressed wasm/assets go into
 * Cache API under their URL; a cheap HEAD request tells whether the server copy changed (ETag/Last-Modified/size). HEAD fails
 * (offline, 404, slow wifi timeout) → the cached copy is used as is, so after a killed tab nothing is downloaded again. */
const BIN_CACHE = "blender-bin-v1";
const binToken = (r) => [r.headers.get("etag"), r.headers.get("last-modified"), r.headers.get("content-length")].join("|");
const binTok = {}; /* token of the bytes really downloaded, not of a HEAD a moment before (a new build may come in between) */
async function headToken(url) {
  try {
    const ac = new AbortController(); const t = setTimeout(() => ac.abort(), 4000);
    const h = await fetch(url, { method: "HEAD", cache: "no-store", signal: ac.signal }); clearTimeout(t);
    return h.ok ? binToken(h) : null;
  } catch { return null; }
}
async function fetchZst(url, key, skipRead = false) {
  let cache = null;
  try { cache = await caches.open(BIN_CACHE); } catch { /* no Cache API (private mode / blocked storage) */ }
  if (cache && !skipRead) {
    try {
      const hit = await cache.match(url);
      if (hit) {
        const tok = await headToken(url);
        if (tok === null || tok === hit.headers.get("x-bin-token")) {
          const out = new Uint8Array(await hit.arrayBuffer());
          dl[key].loaded = dl[key].total = out.length; renderDownloads();
          console.log("bin cache hit", url, out.length, tok === null ? "(server unreachable)" : "");
          return out;
        }
        await cache.delete(url);  /* server has a different version: drop the stale copy */
      }
    } catch (e) { console.warn("bin cache read failed", url, String(e)); }
  }
  const out = await fetchZstNet(url, key), tok = binTok[key];
  if (cache) {
    try {
      navigator.storage && navigator.storage.persist && navigator.storage.persist().catch(() => {});
      await cache.put(url, new Response(out, { headers: { "x-bin-token": tok ?? "", "content-length": String(out.length) } }));
    } catch (e) { console.warn("bin cache write failed (quota?)", url, String(e)); try { await cache.delete(url); } catch {} }
  }
  return out;
}
async function fetchZstNet(url, key) {
  /* iOS suspends/kills fetches when the tab goes to the background ("TypeError: Load failed", seen in iPad telemetry
   * 23. 10.): wait until visible again and retry the whole download (up to 3×). */
  for (let attempt = 1; ; attempt++) {
    try { return await fetchZstOnce(url, key); }
    catch (e) {
      if (attempt >= 4) throw e;
      console.warn("fetch retry", attempt, url, String(e));
      dl[key].loaded = 0; dl[key].total = 0;
      while (document.hidden) await new Promise((res) => setTimeout(res, 500));
      await new Promise((res) => setTimeout(res, 800 * attempt));
    }
  }
}
/* G15 #4: a connection that stops sending never ends by itself (school / hotel wifi) → 20 s without data = abort → retry above */
const STALL_MS = 20000;
async function fetchZstOnce(url, key) {
  const ac = new AbortController(); let timer = 0;
  const alive = () => { clearTimeout(timer); timer = setTimeout(() => ac.abort(new Error(url + ": no data for " + STALL_MS / 1000 + " s")), STALL_MS); };
  alive();
  try { return await fetchZstBody(url, key, ac.signal, alive); } finally { clearTimeout(timer); }
}
async function fetchZstBody(url, key, signal, alive) {
  const r = await fetch(url, { cache: "no-cache", signal });
  if (!r.ok || !r.body) throw new Error(`${url}: HTTP ${r.status}`);
  dl[key].total = Number(r.headers.get("Content-Length")) || 0;
  const reader = r.body.getReader();
  const chunks = [];
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    chunks.push(value); alive();
    dl[key].loaded += value.byteLength;
    renderDownloads();
  }
  if (dl[key].total && dl[key].loaded !== dl[key].total && !r.headers.get("content-encoding")) throw new Error(`${url}: ${dl[key].loaded} of ${dl[key].total} bytes`);
  dl[key].total = dl[key].loaded;
  renderDownloads();
  binTok[key] = binToken(r);
  const out = new Uint8Array(dl[key].loaded);
  let off = 0;
  for (const c of chunks) { out.set(c, off); off += c.length; }
  return out;
}

/* B3j: zstd rozbalení ve workeru, který se po startu ukončí. zstddec v hlavním vlákně držel svou wasm paměť (~230 MB) navždy. */
/* H83 (Lukáš iPad 13. 12.: after Clear data + reload the start sat on "Decompressing assets" until a manual refresh): a module worker
 * that never starts (iOS right after storage was wiped) answered nothing and nothing timed out. Now the worker must answer a ping
 * before the big buffers are sent (8 s, 2 fresh workers), else the decode runs on the main thread (zstddec, memory not freed). */
let zstdWorker = null, zstdDead = 0;
const zstdWait = new Map(); let zstdSeq = 0;
function zstdSpawn() {
  const w = new Worker(new URL("./zstd_worker.js", import.meta.url), { type: "module" });
  w.onmessage = (e) => { const { id, out, err } = e.data, p = zstdWait.get(id); if (!p) return; zstdWait.delete(id); if (err) p.rej(new Error(err)); else p.res(out); };
  w.onerror = (e) => { for (const p of zstdWait.values()) p.rej(new Error("zstd worker: " + (e.message || "error"))); zstdWait.clear(); if (zstdWorker === w) { w.terminate(); zstdWorker = null; zstdReady = null; if (++zstdDead >= 2) { zstdMain = true; zstdReady = Promise.resolve(); } } };
  zstdWorker = w; return w;
}
const zstdPing = (w) => new Promise((res) => { if (new URLSearchParams(location.search).get("zstdfail") === "1") return res(false); /* test hook: worker 'dead' */ const id = ++zstdSeq, t = setTimeout(() => { zstdWait.delete(id); res(false); }, 8000); zstdWait.set(id, { res: () => { clearTimeout(t); res(true); }, rej: () => { clearTimeout(t); res(false); } }); w.postMessage({ id, ping: 1 }); });
let zstdReady = null, zstdMain = false;
const zstdInit = () => zstdReady || (zstdReady = (async () => {
  for (let i = 0; i < 2; i++) {
    const w = zstdSpawn();
    if (await zstdPing(w)) return;
    console.warn("H83 zstd worker did not answer, respawn", i);
    w.terminate(); zstdWorker = null;
  }
  zstdMain = true; console.warn("H83 zstd worker unavailable, decoding on the main thread");
})());
const zstdDecode = async (z, size) => {
  await zstdInit();
  if (zstdMain) { const { ZSTDDecoder } = await import("zstddec"); const d = new ZSTDDecoder(); await d.init(); return d.decode(z, size); }
  return new Promise((res, rej) => { const id = ++zstdSeq, w = zstdWorker, t = setTimeout(() => zstdWait.has(id) && w.onerror({ message: "no answer for 60 s" }), 60000);
    zstdWait.set(id, { res: (v) => { clearTimeout(t); res(v); }, rej: (v) => { clearTimeout(t); rej(v); } }); w.postMessage({ id, buf: z.buffer, size }, [z.buffer]); });
};
/* G15 #2: no cross-origin isolation = no threads = Blender cannot run. Say so before 50–80 MB are downloaded. On static hosts the service
 * worker brings it and reloads the page (above): wait for that. */
if (!window.crossOriginIsolated) {
  await new Promise((r) => { window.__noIso = r; setTimeout(r, _swWanted && "serviceWorker" in navigator && window.self === window.top && !window.__swFail ? 15000 : 0); });
  alStop();
  showFatalPanel(csen("Tady Blender běžet nemůže", "Blender cannot run here"), csen("Prohlížeč na této stránce nepovolil vlákna (cross-origin isolation, service worker). Otevři ji v normálním (ne soukromém) okně Safari nebo Chrome, povol data webu a načti ji znovu obyčejně (ne Shift+Reload).",
    "The browser did not allow threads on this page (cross-origin isolation, service worker). Open it in a normal (not private) Safari or Chrome window, allow site data and reload it the ordinary way (not Shift+Reload)."),
    { label: csen("Načíst znovu", "Reload"), onclick: () => { sessionStorage.removeItem("coi_reload"); location.reload(); } });
  await new Promise(() => {});
}
/* R2a: manifest.json is tiny but offline/killed-tab start needs it too → keep the last good copy in localStorage. */
await window.__buildCheck; /* H77: stale bin cache gone before anything is read from it */
const manifest = await orFail((async () => {
  for (let i = 0; ; i++) {
    try {
      const r = await fetch("manifest.json", { cache: "no-cache", signal: AbortSignal.timeout(8000) }); if (!r.ok) throw new Error("manifest.json: HTTP " + r.status);
      const t = await r.text(), m = JSON.parse(t); try { localStorage.setItem("manifest.json", t); } catch {} return m;
    } catch (e) {
      const t = localStorage.getItem("manifest.json"); if (t) return JSON.parse(t);
      if (i >= 2) throw e;
      await new Promise((res) => setTimeout(res, 1000));
    }
  }
})());
/* C1: PC (Chrome, Mac Safari) gets blender-pc.{js,wasm.zst} built with Cycles (CPU); iPad keeps the lean blender.* (memory). ?cycles=1/0 overrides.
 * P0 (Lukáš 28. 11.): na iPadu volba „Plná verze (experimentální)“ = PC build (Cycles, Mantaflow, video, CJK) — localStorage `full_exp`, ?full=1/0. */
const _lsGet = (k) => { try { return localStorage.getItem(k); } catch { return null; } };
const _lsSet = (k, v) => { try { if (v) localStorage.setItem(k, "1"); else localStorage.removeItem(k); } catch {} };
const IPAD_DEVICE = (() => { const q = new URLSearchParams(location.search); return q.get("ipad") === "1" || (q.get("ipad") !== "0" && navigator.maxTouchPoints > 1 && /Macintosh|iPad|iPhone|Android/.test(navigator.userAgent)); })();
const LOW_RAM = navigator.deviceMemory > 0 && navigator.deviceMemory <= 4 && new URLSearchParams(location.search).get("ipad") !== "0"; /* G15 #7: the PC build needs ~2 GB for itself */
const FULL_EXP = (() => { const f = new URLSearchParams(location.search).get("full"); return f === "1" || (f !== "0" && _lsGet("full_exp") === "1"); })();
const wasmName = () => {
  const q = new URLSearchParams(location.search);
  if (q.get("wasm") && manifest[q.get("wasm") + ".wasm.zst"]) return q.get("wasm"); /* dev: A/B a build staged next to the deployed ones */
  return ((q.get("cycles") ?? ((IPAD_DEVICE || LOW_RAM) && !FULL_EXP ? "0" : "1")) === "1" && manifest["blender-pc.wasm.zst"]) ? "blender-pc" : "blender";
};
/* P0: CJK font (10,9 MB) není v assets.tar (scripts/.link53.sh) → font-cjk.woff2 zvlášť. Hned při startu: PC build, volba
 * „Fonty pro CJK (experimentální)“ (localStorage `cjk_exp`, ?cjk=1), jazyk zařízení zh/ja/ko. Jinak až když ho potřebuje název v souboru (WEB_CJK_NEED). */
const CJK_PATH = "5.3/datafiles/fonts/Noto Sans CJK Regular.woff2";
const _cjkLang = (l) => /^(zh|ja|ko)/i.test(l || "");
const cjkEager = () => { const c = new URLSearchParams(location.search).get("cjk"); return c === "1" || (c !== "0" && (wasmName() === "blender-pc" || _lsGet("cjk_exp") === "1" || _cjkLang(navigator.language))); };

/* ---- In-memory tar FsProvider (pattern + code from gecko-wasm chrome-fs.ts).
 * The tar is indexed as path -> Uint8Array VIEWS into the one decompressed
 * buffer (zero-copy) plus a directory tree; makeProvider() exposes it as the
 * {stat, readdir, readFile} FsProvider that the WasmFS ProviderBackend
 * (demo/provider_backend.cpp + provider-fs.js) reads, provider-first, for
 * /assets. Paths are mount-relative. ---- */
const textDecoder = new TextDecoder();
function parseTarString(bytes, start, length) {
  let end = start;
  const max = start + length;
  while (end < max && bytes[end] !== 0) end++;
  return textDecoder.decode(bytes.subarray(start, end));
}
function parseTarSize(bytes, start) {
  const first = bytes[start];
  if (first & 0x80) {
    let size = first & 0x7f;
    for (let i = start + 1; i < start + 12; i++) size = (size * 256) + bytes[i];
    return size;
  }
  const raw = parseTarString(bytes, start, 12).trim();
  return raw ? Number.parseInt(raw, 8) : 0;
}
function parsePax(data) {
  const text = textDecoder.decode(data);
  const out = {};
  let i = 0;
  while (i < text.length) {
    const space = text.indexOf(" ", i);
    if (space < 0) break;
    const length = Number.parseInt(text.slice(i, space), 10);
    if (!Number.isFinite(length) || length <= 0) break;
    const record = text.slice(space + 1, i + length - 1);
    const eq = record.indexOf("=");
    if (eq >= 0) out[record.slice(0, eq)] = record.slice(eq + 1);
    i += length;
  }
  return out;
}
function tarEntryName(bytes, offset) {
  const name = parseTarString(bytes, offset, 100);
  const prefix = parseTarString(bytes, offset + 345, 155);
  return prefix ? `${prefix}/${name}` : name;
}
function isEmptyBlock(bytes, offset) {
  for (let i = offset; i < offset + 512; i++) if (bytes[i] !== 0) return false;
  return true;
}
// Register a file/dir path into the directory tree, creating implicit parents.
function addToTree(dirs, parts, isDir) {
  let dir = "";
  for (let i = 0; i < parts.length; i++) {
    const isLast = i === parts.length - 1;
    let children = dirs.get(dir);
    if (!children) { children = new Set(); dirs.set(dir, children); }
    children.add(parts[i]);
    if (isLast && !isDir) break;
    dir = dir ? `${dir}/${parts[i]}` : parts[i];
    if (isLast && !dirs.has(dir)) dirs.set(dir, new Set());
  }
}
function indexTar(bytes) {
  const files = new Map();          // path -> Uint8Array view (zero-copy)
  const dirs = new Map([["", new Set()]]);
  let offset = 0;
  let pax, longName;
  while (offset + 512 <= bytes.length && !isEmptyBlock(bytes, offset)) {
    const type = String.fromCharCode(bytes[offset + 156] || 0);
    const size = parseTarSize(bytes, offset + 124);
    const dataStart = offset + 512;
    const dataEnd = dataStart + size;
    if (dataEnd > bytes.length) throw new Error("asset-fs: truncated tar");
    const data = bytes.subarray(dataStart, dataEnd);
    const name = (pax?.path ?? longName ?? tarEntryName(bytes, offset)).replace(/^\.\//, "");
    pax = undefined; longName = undefined;
    const parts = name.split("/").filter(Boolean);
    if (name.startsWith("/") || parts.includes("..")) throw new Error(`asset-fs: unsafe path ${name}`);
    if (type === "x") {
      pax = parsePax(data);
    } else if (type === "L") {
      longName = parseTarString(data, 0, data.length);
    } else if (parts.length && (type === "0" || type === "\0" || type === "")) {
      files.set(parts.join("/"), data);
      addToTree(dirs, parts, false);
    } else if (parts.length && type === "5") {
      addToTree(dirs, parts, true);
    }
    offset = dataStart + Math.ceil(size / 512) * 512;
  }
  return { files, dirs };
}
const normalizeAssetPath = (p) => p.split("/").filter(Boolean).join("/");
function makeAssetProvider(index) {
  return {
    stat(path) {
      const p = normalizeAssetPath(path);
      const file = index.files.get(p);
      if (file) return { size: file.byteLength, isDir: false }; /* Uint8Array view or tardisk {off, byteLength} */
      if (index.dirs.has(p)) return { size: 0, isDir: true };
      return null;
    },
    readdir(path) {
      const children = index.dirs.get(normalizeAssetPath(path));
      if (!children) throw new Error(`asset-fs: no such directory ${path}`);
      return [...children];
    },
    readFile(path) {
      const file = index.files.get(normalizeAssetPath(path));
      if (!file) throw new Error(`asset-fs: no such file ${path}`);
      if (file instanceof Uint8Array) return file; // zero-copy view into the one decompressed buffer
      /* tardisk: slice the disk-backed tar (provider_read awaits this). */
      return index.disk.slice(file.off, file.off + file.byteLength).arrayBuffer().then((b) => new Uint8Array(b));
    },
  };
}

/* ---- GPU capability gate ------------------------------------------------
 * Probe the WebGPU adapter EARLY (concurrent with the download; no user
 * activation needed) so the user learns about a missing/software renderer
 * before waiting for ~50 MB. If WebGPU is absent the Launch button stays
 * disabled; if it falls back to a software renderer (SwiftShader / llvmpipe /
 * Dawn fallback) the button is greyed out until the user ticks an
 * acknowledgement checkbox. A real GPU shows nothing and launches normally. */
let assetsReady = false;
let gpuStatus = null; /* { ok, software, fatal, desc, message } once resolved */

function refreshStartGate() {
  /* No hard blocker resolves the button purely on asset readiness; a fatal GPU
   * problem keeps it disabled; a software fallback needs the ack checkbox. */
  if (!gpuStatus || gpuStatus.fatal) {
    startBtn.disabled = true;
    return;
  }
  const needAck = !!(gpuStatus && gpuStatus.software);
  const acked = needAck ? gpuAck.checked : true;
  startBtn.disabled = !assetsReady || !acked;
  if (autoLaunch.armed && !startBtn.disabled && !autoLaunch.timer) {
    autoLaunch.timer = setTimeout(() => { if (autoLaunch.armed) { autoLaunch.auto = true; void start(); } }, Math.max(0, 3000 - performance.now()));
  }
  /* H66: ?autostart=1 launches without a click, so memory soaks can run in a plain Chrome with no
   * automation/DevTools attached (CDP itself retains renderer memory). */
  if (!startBtn.disabled && !refreshStartGate.auto && /[?&]autostart=1/.test(location.search)) {
    refreshStartGate.auto = true;
    setTimeout(() => void start(), 0);
  }
}

function applyGpuStatus(s) {
  gpuStatus = s;
  if (!s.ok) alStop(); /* L6b: the user must see the GPU warning */
  if (s.ok) {
    gpuWarning.hidden = true;
    gpuAckRow.hidden = true;
  } else {
    gpuWarning.hidden = false;
    gpuWarningText.innerHTML = s.message;
    /* Only a software fallback is launch-able (via the ack); a total absence of
     * WebGPU cannot start Blender, so no override checkbox is offered. */
    gpuAckRow.hidden = !s.software;
  }
  refreshStartGate();
}

async function probeGpu() {
  if (!navigator.gpu) {
    return { ok: false, software: false, fatal: true, desc: "",
      message: csen("Tento prohlížeč nemá <b>WebGPU</b>, Blender nemůže běžet. ", "This browser has no <b>WebGPU</b> support, so Blender cannot start. ") +
        csen("Na iPadu: Safari na iPadOS 26 nebo novějším. Na Macu: Safari 26 (macOS 26) nebo Chrome. Na Windows: aktuální Chrome nebo Edge se zapnutou hardwarovou akcelerací.",
          "On iPad: Safari on iPadOS 26 or newer. On a Mac: Safari 26 (macOS 26) or Chrome. On Windows: a recent Chrome or Edge with hardware acceleration enabled.") };
  }
  try {
    const adapter = await Promise.race([navigator.gpu.requestAdapter(), new Promise((_, rej) => setTimeout(() => rej(new Error("the graphics driver does not answer, restart the browser")), 15000))]);
    if (adapter) telAdapterLimits(adapter);
    if (adapter) window.__noDualSrc = !adapter.features.has("dual-source-blending"); /* S1b: Mac Safari ji nehlásí */
    if (!adapter) {
      return { ok: false, software: false, fatal: true, desc: "",
        message: csen("Není dostupný žádný <b>WebGPU adaptér</b>, Blender nemůže běžet. Zapni v prohlížeči hardwarovou akceleraci / přístup ke GPU a načti stránku znovu.",
          "No <b>WebGPU adapter</b> is available, so Blender cannot start. Enable hardware acceleration / GPU access in your browser and reload.") };
    }
    const info = (adapter.info) || {};
    const desc = [info.vendor, info.architecture, info.device, info.description].filter(Boolean).join(" | ");
    const software = adapter.isFallbackAdapter ||
      /swiftshader|software|llvmpipe|lavapipe|basic|warp|microsoft basic/i.test(desc);
    if (desc) log("WEBGPU_ADAPTER " + desc);
    if (software) {
      return { ok: false, software: true, fatal: false, desc,
        message: csen("WebGPU běží na <b>softwarovém rendereru</b>", "WebGPU is running on a <b>software renderer</b>") +
          (desc ? " (<code>" + esc(desc) + "</code>)" : "") +
          csen(" — Blender bude <b>extrémně pomalý</b>. Zapni hardwarovou akceleraci GPU", " — Blender will be <b>extremely slow</b>. For real performance, enable hardware GPU acceleration") +
          " (Chrome: <code>--enable-unsafe-webgpu --enable-features=Vulkan --ignore-gpu-blocklist</code>)." };
    }
    return { ok: true, software: false, fatal: false, desc, message: "" };
  } catch (e) {
    return { ok: false, software: false, fatal: true, desc: "",
      message: "WebGPU probe failed (" + esc(e && e.message || e) + "). Blender cannot start." };
  }
}

/* H82: ?nantest=1 — does this browser's shader compiler fold NaN/inf self-tests (WGSL allows "fast math")? Old preamble
 * isnan = !(x == x), isinf = abs(x) > FLT_MAX; new = bit tests. One compute dispatch, result in a banner + console
 * "H82NAN {...}" + telemetry. iPad: old=0 & new=1 confirms the H82 cause (dead NaN filter in EEVEE film). */
async function nanTest() {
  const box = document.createElement("div");
  box.style.cssText = "position:fixed;left:8px;right:8px;top:8px;z-index:99999;background:#000d;color:#fff;font:14px/1.4 monospace;padding:10px;border-radius:6px;white-space:pre-wrap";
  box.id = "h82nan"; box.textContent = "H82 NaN test…"; document.body.appendChild(box);
  box.onclick = () => box.remove(); /* tap closes; start() removes it too (it would cover Blender's top bar) */
  try {
    const dev = await (await navigator.gpu.requestAdapter()).requestDevice();
    const code = `@group(0) @binding(0) var<storage, read> inp: array<f32>;
@group(0) @binding(1) var<storage, read_write> res: array<u32>;
fn b(v: bool) -> u32 { return select(0u, 1u, v); }
@compute @workgroup_size(1) fn main() {
  let n = inp[0]; let p = inp[1]; let f = inp[2]; let z = inp[3];
  let n2 = z / z; let p2 = 1.0 / z;
  res[0] = b(!(n == n)); res[1] = b(n != n); res[2] = b(abs(p) > 3.402823466e38);
  res[3] = b((bitcast<u32>(n) & 0x7fffffffu) > 0x7f800000u); res[4] = b((bitcast<u32>(p) & 0x7fffffffu) == 0x7f800000u);
  res[5] = b(!(f == f)); res[6] = b((bitcast<u32>(f) & 0x7fffffffu) > 0x7f800000u);
  res[7] = b(!(n2 == n2)); res[8] = b((bitcast<u32>(n2) & 0x7fffffffu) > 0x7f800000u); res[9] = b((bitcast<u32>(p2) & 0x7fffffffu) == 0x7f800000u);
}`;
    const mod = dev.createShaderModule({ code });
    const pipe = dev.createComputePipeline({ layout: "auto", compute: { module: mod, entryPoint: "main" } });
    const inp = dev.createBuffer({ size: 16, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST });
    dev.queue.writeBuffer(inp, 0, new Float32Array([NaN, Infinity, 1.5, 0]));
    const out = dev.createBuffer({ size: 40, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
    const rb = dev.createBuffer({ size: 40, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
    const bg = dev.createBindGroup({ layout: pipe.getBindGroupLayout(0), entries: [{ binding: 0, resource: { buffer: inp } }, { binding: 1, resource: { buffer: out } }] });
    const enc = dev.createCommandEncoder(); const pass = enc.beginComputePass();
    pass.setPipeline(pipe); pass.setBindGroup(0, bg); pass.dispatchWorkgroups(1); pass.end();
    enc.copyBufferToBuffer(out, 0, rb, 0, 40); dev.queue.submit([enc.finish()]);
    await rb.mapAsync(GPUMapMode.READ); const v = [...new Uint32Array(rb.getMappedRange())]; rb.unmap();
    const r = { old_isnan: v[0], ne_isnan: v[1], old_isinf: v[2], new_isnan: v[3], new_isinf: v[4], finite_old: v[5], finite_new: v[6],
      rt_old_isnan: v[7], rt_new_isnan: v[8], rt_new_isinf: v[9] };
    const folded = !r.old_isnan || !r.old_isinf || !r.rt_old_isnan;
    const newOk = r.new_isnan && r.new_isinf && !r.finite_new && r.rt_new_isnan && r.rt_new_isinf;
    console.log("H82NAN " + JSON.stringify(r));
    telEvent("h82nan", r);
    box.textContent = "H82 NaN test\n" + JSON.stringify(r) + "\n" +
      (folded ? csen("⚠️ Tento prohlížeč vyhazuje starý test NaN (x == x) → příčina H82 potvrzena.", "⚠️ This browser folds the old NaN test (x == x) → H82 cause confirmed.")
              : csen("Starý test NaN funguje → H82 má jinou příčinu.", "The old NaN test works → H82 has another cause.")) +
      "\n" + (newOk ? csen("✅ Nový test (bity) funguje.", "✅ New bit test works.") : csen("❌ Nový test (bity) NEfunguje!", "❌ New bit test FAILS!")) +
      csen("\n(klepni pro zavření)", "\n(tap to close)");
    window.__H82NAN__ = r;
  } catch (e) { box.textContent = "H82 NaN test failed: " + e; console.log("H82NAN error " + e); }
}
if (new URLSearchParams(location.search).get("nantest") === "1" && navigator.gpu) void nanTest();
/* Kick the probe off immediately and reflect it in the UI as soon as it lands. */
gpuAck.addEventListener("change", refreshStartGate);
const gpuProbe = probeGpu().then(applyGpuStatus);

/* ---- Download the asset tar + engine wasm CONCURRENTLY (one combined
 * progress bar), then zstd-decompress both. `assetProvider` (the zero-copy tar
 * FsProvider) and `wasmBytes` are consumed when the user clicks Launch. ---- */
setUiPhase("loading");
/* H52: kopie v Cache API mohla být useknutá (iOS zabil tab uprostřed zápisu) → rozbalení selže nebo má špatnou velikost:
 * kopii smazat a stáhnout znovu (jednou) místo startu s poškozenými daty (chybějící fonty apod.). */
async function loadZst(url, key, msg) {
  const size = manifest[url]; let workerDied = false;
  for (let attempt = 0; ; attempt++) {
    dl[key].done = false;
    const z = await fetchZst(url, key, attempt > 0 && !workerDied); workerDied = false;
    dl[key].done = true;
    if (dl.assets.done && dl.wasm.done) setProgress({ phase: "decompressing", percent: 1, message: msg }); /* the other file is still coming: the bar stays with it */
    try {
      const out = await zstdDecode(z, size);
      if (out.length !== size) throw new Error(`size ${out.length} != ${size}`);
      return out;
    } catch (e) {
      if (/^Error: zstd worker/.test(String(e)) && attempt < 2) { console.warn("zstd worker died, decoding again", url, String(e)); workerDied = true; continue; } /* G15 #9: the downloaded copy is fine */
      console.warn("bin cache corrupt, refetching", url, String(e));
      try { await (await caches.open(BIN_CACHE)).delete(url); } catch {}
      dl[key].loaded = 0; dl[key].total = 0;
      if (attempt >= 1) throw e;
    }
  }
}
let assetIndex = null, cjkLoading = null;
/* Vloží CJK font do indexu /assets (provider backend čte index při každém stat/readdir, BLF ho najde při znovunačtení fontů). */
let cjkBytes = null;
const isFont = async (r) => new TextDecoder().decode((await r.clone().arrayBuffer()).slice(0, 4)) === "wOF2"; /* a wifi login page is "200 OK" too */
const fetchCjk = () => cjkBytes || (cjkBytes = (async () => {
  let cache = null; try { cache = await caches.open(BIN_CACHE); } catch {}
    let r = cache && await cache.match("font-cjk.woff2").catch(() => null);
    if (!r) {
      for (let i = 0; ; i++) {
        try { r = await fetch("font-cjk.woff2", { signal: AbortSignal.timeout(120000) }); if (!r.ok || !(await isFont(r))) throw new Error("HTTP " + r.status + " / not a font"); break; }
        catch (e) { if (i >= 2) throw e; await new Promise((res) => setTimeout(res, 1000 * (i + 1))); }
      }
      if (cache) await cache.put("font-cjk.woff2", r.clone()).catch(() => {});
    }
    return new Uint8Array(await r.arrayBuffer());
  })().catch((e) => { cjkBytes = null; throw e; }));
function loadCjkFont(why) {
  if (assetIndex.files.has(CJK_PATH)) return Promise.resolve(true); /* starý assets.tar ho ještě obsahuje */
  if (!cjkLoading) cjkLoading = (async () => {
    const t = performance.now();
    const b = await fetchCjk();
    assetIndex.files.set(CJK_PATH, b); addToTree(assetIndex.dirs, CJK_PATH.split("/"), false);
    window.__CJK_FONT__ = { why, mb: +(b.length / 1048576).toFixed(1), ms: Math.round(performance.now() - t) };
    console.log("WEB_CJK font loaded", JSON.stringify(window.__CJK_FONT__));
    return true;
  })().catch((e) => { cjkLoading = null; console.warn("WEB_CJK font failed", String(e)); return false; });
  return cjkLoading;
}
if (cjkEager()) fetchCjk().catch(() => {}); /* souběžně se stažením wasm */
/* P0: jinak font za 90 s po startu jen stáhnout na disk (Cache API, ne do RAM) → přepnutí na ja/zh/ko funguje i offline. */
else setTimeout(async () => {
  try { const c = await caches.open(BIN_CACHE); if (!(await c.match("font-cjk.woff2"))) { const r = await fetch("font-cjk.woff2"); if (!r.ok || !(await isFont(r))) throw new Error("not a font"); await c.put("font-cjk.woff2", r); console.log("WEB_CJK font cached (disk)"); } }
  catch (e) { console.warn("WEB_CJK cache failed", String(e)); }
}, +(new URLSearchParams(location.search).get("cjkcache_ms") ?? 90000));
/* P0 (28. 11.): výsledné pole z `await Promise.all` drží generátor modulu (top-level await) navždy → 144 MB wasm bajtů
 * zůstalo v paměti i po `wasmBytes = null` (heap snapshot). Proto se hodnoty přiřadí uvnitř a await vrátí jen undefined. */
/* L6: status list (ⓘ popover since L6b: build date, edition, network, storage used) + brand placeholder. */
const BRAND = "Blender Web (unofficial)"; /* L1: the one place to rename once Lukáš picks the name */
{
  const set = (id, t) => { const e = document.getElementById(id); if (e) e.textContent = t; };
  document.querySelectorAll("[data-brand]").forEach((e) => { e.textContent = BRAND; });
  set("sp-edition", wasmName() === "blender-pc" ? csen("Plná", "Full") : csen("Lite (méně paměti)", "Lite (low memory)"));
  const net = () => { set("sp-net", navigator.onLine ? "Online" : "Offline"); const b = document.getElementById("sp-offline"); if (b) b.hidden = navigator.onLine; };
  net(); addEventListener("online", net); addEventListener("offline", net);
  (window.__buildCheck || Promise.resolve()).finally(() => set("sp-build", window.__BUILD_V__
    ? new Date(window.__BUILD_V__).toLocaleString(csen("cs-CZ", "en-GB"), { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" }) : "dev"));
  (window.__buildCheck || Promise.resolve()).finally(() => { const b = buildSrc(), e = document.getElementById("sp-src"); if (!e) return;
    for (const [repo, c, t] of [["blender-wasm", b.page, "page "], ["blender", b.fork, "Blender "]]) { const a = document.createElement("a"); a.href = srcUrl(repo, c); a.target = "_blank"; a.rel = "noreferrer"; a.textContent = t + (c.slice(0, 7) || "–") + (c.endsWith("-dirty") ? "+" : ""); if (e.childNodes.length) e.append(" · "); else e.textContent = ""; e.append(a); } });
  window.__spStorage = () => navigator.storage && navigator.storage.estimate
    ? navigator.storage.estimate().then((e) => set("sp-storage", Math.round((e.usage || 0) / 1048576) + csen(" MB obsazeno", " MB used"))).catch(() => set("sp-storage", "–"))
    : set("sp-storage", "–");
  window.__spStorage();
}
/* P0: přepínače na úvodní obrazovce (jen iPad; od L6b v ⚙ Nastavení). Plná verze = jiný wasm → uložit a načíst stránku znovu. */
if (IPAD_DEVICE && Math.min(screen.width, screen.height) < 600) { const n = document.getElementById("al-note"); if (n && n.hidden) { n.hidden = false; n.textContent = csen("Tahle stránka je pro iPad a počítač. Na telefonu je Blender drobný a snadno mu dojde paměť.", "This page is made for iPad and computers. On a phone Blender is tiny and easily runs out of memory."); } }
if (IPAD_DEVICE || LOW_RAM) {
  const box = document.getElementById("exp-opts"), full = document.getElementById("exp-full"), cjk = document.getElementById("exp-cjk");
  if (box && manifest["blender-pc.wasm.zst"]) {
    box.hidden = false;
    full.checked = wasmName() === "blender-pc";
    cjk.checked = full.checked || cjkEager(); cjk.disabled = full.checked;
    full.onchange = () => {
      _lsSet("full_exp", full.checked);
      const u = new URL(location.href); u.searchParams.delete("full"); location.replace(u.href);
    };
    cjk.onchange = () => { _lsSet("cjk_exp", cjk.checked); if (cjk.checked && assetIndex) loadCjkFont("option"); };
  }
}
let assetsTar, wasmBytes;
await gpuProbe; /* G15 #8: no WebGPU = do not download 50–80 MB for nothing */
if (gpuStatus.fatal) { statusEl.textContent = csen("Blender tady nejde spustit", "Blender cannot start here"); await new Promise(() => {}); }
await orFail(Promise.all([
  loadZst("assets.tar.zst", "assets", "Decompressing assets").then((b) => { assetsTar = b; }),
  loadZst(wasmName() + ".wasm.zst", "wasm", "Decompressing Blender").then((b) => { wasmBytes = b; }),
]));
/* G15 #6: what Launch loads next, so that losing the network in between does not matter */
if (_swWanted && navigator.serviceWorker && navigator.serviceWorker.controller) navigator.serviceWorker.controller.postMessage({ type: "precache", urls: [wasmName() + ".js", "wgsl-cache.json", ...(manifest["pipe-seed.json"] && wasmName() === "blender-pc" ? ["pipe-seed.json"] : [])] });
if (zstdWorker) zstdWorker.terminate();
window.__spStorage(); /* L6: downloads now cached */
assetIndex = await orFail((async () => indexTar(assetsTar))());
const assetsTarMB = (assetsTar.length / 1048576) | 0;
/* RAM: ?tardisk=1 keeps the decompressed asset tar (~64 MB) in an OPFS FILE instead of an ArrayBuffer in the tab;
 * provider reads slice the disk-backed File (provider_read is async). Default on for WebKit (iPad: the tab's footprint
 * is what Jetsam kills), ?tardisk=0 = old in-memory tar. Any failure/timeout falls back to memory. */
async function tarToDisk(bytes, index, tok) {
  const t0 = performance.now();
  const root = await navigator.storage.getDirectory();
  /* One file per page load, held by a Web Lock while the page lives: a second tab (or a duplicated tab) rewriting a
   * shared file makes the first tab's File unreadable (NotReadableError, tardisk2tab_test SAME=1). Files nobody holds
   * belong to closed/reloaded pages → removed (no Web Locks: only files older than 6 h). */
  const name = "__assets_" + Math.random().toString(36).slice(2, 10) + ".tar";
  if (navigator.locks) {
    let granted; const g = new Promise((r) => { granted = r; });
    navigator.locks.request("tardisk:" + name, () => { granted(); return new Promise(() => {}); }).catch(() => {});
    await Promise.race([g, new Promise((r) => setTimeout(r, 1000))]); /* hold it before the file exists (other tabs' cleanup) */
  }
  try {
    const held = navigator.locks ? new Set(((await navigator.locks.query()).held || []).map((l) => l.name)) : null;
    for await (const [n, h] of root.entries()) {
      if (n === name || !/^__assets(_\w+)?\.tar$/.test(n) || h.kind !== "file") continue;
      if (held ? !held.has("tardisk:" + n) : Date.now() - (await h.getFile()).lastModified > 6 * 3600e3) await root.removeEntry(n).catch(() => {});
    }
  } catch {}
  const fh = await root.getFileHandle(name, { create: true });
  if (fh.createWritable) {
    const w = await fh.createWritable(); await w.write(bytes); await w.close();
  } else {
    /* Older WebKit: no createWritable on the main thread → sync access handle in a throwaway worker. */
    const src = "onmessage = async (e) => { try { const r = await navigator.storage.getDirectory(); const h = await (await r.getFileHandle(e.data.name, { create: true })).createSyncAccessHandle(); h.truncate(0); h.write(e.data.bytes, { at: 0 }); h.flush(); h.close(); postMessage('ok'); } catch (x) { postMessage('err ' + x); } };";
    const wk = new Worker(URL.createObjectURL(new Blob([src], { type: "text/javascript" })));
    const r = await new Promise((res) => { wk.onmessage = (e) => res(e.data); wk.postMessage({ name, bytes }); });
    wk.terminate(); if (r !== "ok") throw new Error(r);
  }
  const file = await fh.getFile();
  if (file.size !== bytes.length) throw new Error(`tardisk size ${file.size} != ${bytes.length}`);
  const probe = new Uint8Array(await file.slice(0, 512).arrayBuffer());
  for (let i = 0; i < 512; i++) if (probe[i] !== bytes[i]) throw new Error("tardisk content mismatch");
  if (tok.dead) throw new Error("tardisk cancelled"); /* timed out meanwhile: the caller kept the memory tar */
  for (const [p, v] of index.files) if (v.buffer === bytes.buffer) index.files.set(p, { off: v.byteOffset, byteLength: v.byteLength });
  index.disk = file;
  log(`tardisk: assets tar on disk (${(bytes.length / 1048576) | 0} MB) in ${Math.round(performance.now() - t0)} ms`);
}
{
  const _td = new URLSearchParams(location.search).get("tardisk");
  const _wk = new URLSearchParams(location.search).get("webkit_sim") === "1" ||
    /AppleWebKit/.test(navigator.userAgent) && !/Chrome|Chromium|CriOS|Edg|Firefox|FxiOS/.test(navigator.userAgent);
  if (_td === "1" || (_td !== "0" && _wk)) {
    const tok = { dead: false };
    try {
      await Promise.race([tarToDisk(assetsTar, assetIndex, tok), new Promise((_, rej) => setTimeout(() => rej(new Error("timeout")), 8000))]);
      assetsTar = null; /* the views were replaced: the 64 MB buffer is garbage now */
    } catch (e) {
      tok.dead = true;
      console.warn("tardisk failed, keeping assets in memory:", String(e));
      assetIndex.disk = null;
    }
  }
}
const assetProvider = makeAssetProvider(assetIndex);
let cjkLate = false; /* a stalled font must not hold the start; _cjk_tick then asks for it at once and reloads the UI fonts when it is here */
if (cjkEager()) cjkLate = !(await Promise.race([loadCjkFont("start"), new Promise((r) => setTimeout(r, 10000))]));
log(`assets indexed ${assetIndex.disk ? "on disk" : "zero-copy"}: ${assetsTarMB} MB · wasm ${(wasmBytes.length / 1048576) | 0} MB`);
setProgress({ phase: "ready", percent: 1, message: "Ready to launch" });
setUiPhase("ready");
assetsReady = true;
refreshStartGate();
/* O1d: reload kvůli aktualizaci za běhu → Blender spustit sám (uživatel nic neklikal, práce se obnoví z autosave) */
if (sessionStorage.getItem("upd_autostart")) { sessionStorage.removeItem("upd_autostart"); if (!startBtn.disabled) void start(); }

/* H50: ?memstage=1 — ruční měření paměti po krocích (Mac Safari: Monitor aktivity → „Safari Web Content“ / WebContent této karty).
 * Kroky: A po stažení a rozbalení (assets + wasm bajty), B po WebAssembly.compile (strojový kód JSC), C po zahození bajtů + gc. */
if (new URLSearchParams(location.search).has("memstage")) {
  const box = document.createElement("div");
  box.style.cssText = "position:fixed;left:8px;bottom:8px;z-index:99999;background:#000c;color:#fff;font:13px monospace;padding:8px;max-width:520px;white-space:pre-wrap";
  const out = document.createElement("div"); out.textContent = `KROK A: stránka načtena, drží se assets ${assetIndex.disk ? 0 : assetsTarMB} MB + wasm bajty ${(wasmBytes.length / 1048576) | 0} MB.\nZapiš paměť procesu této karty (Monitor aktivity), pak klikni B.`;
  let mod = null;
  const btn = (t, fn) => { const b = document.createElement("button"); b.textContent = t; b.style.margin = "4px 4px 0 0"; b.onclick = async () => { try { await fn(); } catch (e) { out.textContent += "\nCHYBA " + e; } }; box.appendChild(b); };
  btn("B: compile", async () => { const t = performance.now(); mod = await WebAssembly.compile(wasmBytes); out.textContent += `\nKROK B: compile hotov za ${Math.round(performance.now() - t)} ms. Zapiš paměť, pak klikni C.`; });
  btn("C: zahodit bajty", async () => { wasmBytes = new Uint8Array(0); await new Promise((r) => setTimeout(r, 3000)); out.textContent += `\nKROK C: bajty zahozeny (modul ${mod ? "drží" : "nemá"}). Zapiš paměť. Pak obnov stránku bez ?memstage a spusť Blender normálně (Launch).`; });
  box.appendChild(out); document.body.appendChild(box);
}

/* ---- boot ---- */
/* ---- ?perf=1: performance overlay (FPS, ms/frame, draw stats, wasm heap). Samples come from the
 * render pthread via BroadcastChannel (webgpu_context.cc wgpu_perf_post). ---- */
if (new URLSearchParams(location.search).get("perf") === "1") {
  const box = document.createElement("div");
  box.style.cssText = "position:fixed;top:4px;right:4px;z-index:99999;background:rgba(0,0,0,.7);" +
    "color:#9f9;font:12px/1.35 monospace;padding:4px 8px;border-radius:4px;pointer-events:none;white-space:pre";
  box.textContent = "perf: waiting for frames…";
  if (document.body) document.body.appendChild(box);
  else document.addEventListener("DOMContentLoaded", () => document.body.appendChild(box));
  let last = 0;
  new BroadcastChannel("blender-perf").onmessage = (e) => {
    const d = e.data; last = performance.now();
    window.__PERF__ = d;
    box.textContent =
      `${(1000 / d.dt_avg_ms).toFixed(0)} FPS  ${d.dt_avg_ms.toFixed(1)} ms (max ${d.dt_max_ms.toFixed(0)})\n` +
      `submits ${d.submits}  passes ${d.passes}  bindgroups ${d.bindgroups}\n` +
      `WebGPU draw/submit ${d.api_ms.toFixed(1)} ms   immediate bufs ${d.imm_bufs} (${d.imm_kb} KB)\n` +
      `textures ${d.tex} / ${d.tex_mb} MB   wasm heap ${d.heap_mb.toFixed(0)} MB`;
  };
  setInterval(() => { if (last && performance.now() - last > 2500) box.style.opacity = ".4"; else box.style.opacity = "1"; }, 1000);
}

/* "Kompiluji shadery" overlay: the render pthread blocks for seconds while the browser compiles big
 * WebGPU pipelines (first Material Preview / Rendered switch). It posts to "blender-compile" before
 * each compile (webgpu_context.cc wgpu_note_compile); the main thread is free, so show a message
 * when compiles keep coming for > 700 ms, hide after 2.5 s of silence. */
{
  const note = document.createElement("div");
  note.style.cssText = "position:fixed;left:50%;bottom:48px;transform:translateX(-50%);z-index:99998;" +
    "background:rgba(20,20,20,.88);color:#fff;font:14px/1.3 system-ui,sans-serif;padding:8px 16px;" +
    "border-radius:8px;pointer-events:none;display:none";
  note.textContent = "⏳ Compiling shaders… (first time only, may take a few seconds)";
  const attach = () => document.body.appendChild(note);
  if (document.body) attach(); else document.addEventListener("DOMContentLoaded", attach);
  const COMPILE_TXT = note.textContent, BUSY_TXT = "⏳ Blender is working…";
  let first = 0, hideT = 0, lastCompile = -1e9;
  const hide = () => { note.style.display = "none"; first = 0; window.__COMPILE_SHOWN__ = false; };
  /* 2 = one compile that alone blocks for seconds starts now (H78: live WGSL translation of a big
   * shader) → show at once and keep it until the next message (or 60 s). */
  new BroadcastChannel("blender-compile").onmessage = (e) => {
    const now = performance.now();
    lastCompile = now;
    if (!first) first = now;
    if (now - first > 700 || e.data === 2) { note.textContent = COMPILE_TXT; note.style.display = "block"; }
    clearTimeout(hideT);
    hideT = setTimeout(hide, e.data === 2 ? 60000 : 2500);
    if (note.style.display === "block") window.__COMPILE_SHOWN__ = true;
  };
  /* H78: the browser compiles WebGPU pipelines in its GPU process; Blender's rAF-driven loop then simply stops for
   * seconds (first Shading / Material Preview / Rendered: 5–8 s cold on PC, ~0.5 s once the browser cached them)
   * and posts nothing. Watch its loop counter: no iteration for 1 s while visible → show the note until it runs.
   * Automated tests only with ?stallnote=1 (screenshots). */
  const qn = new URLSearchParams(location.search).get("stallnote");
  if (qn === "1" || (qn !== "0" && !navigator.webdriver)) {
    let lastSteps = -1, stillSince = 0, stalled = false;
    setInterval(() => {
      const f = window.Module && window.Module._blender_web_main_steps;
      if (!f || document.hidden || !(window.__BGUI__ && window.__BGUI__.window)) { stillSince = 0; lastSteps = -1; return; }
      const steps = f(), now = performance.now();
      if (steps !== lastSteps || !stillSince) {
        lastSteps = steps; stillSince = now;
        if (stalled) { stalled = false; clearTimeout(hideT); hideT = setTimeout(hide, 800); }
        return;
      }
      if (!stalled && now - stillSince > 1000) {
        stalled = true; clearTimeout(hideT);
        note.textContent = now - lastCompile < 5000 ? COMPILE_TXT : BUSY_TXT;
        note.style.display = "block"; window.__COMPILE_SHOWN__ = true;
        window.__STALLS__ = (window.__STALLS__ || 0) + 1;
      }
    }, 250);
  }
}

window.__BGUI__ = { booted: false, device: false, window: false };
/* G13.6: never promise an autosave that does not work (?safe=1, no space) */
const asWorks = () => !SAFE_MODE && !window.__AS_FAIL__;
const asWhere = () => asWorks() ? "unsaved work is in <code>" + (window.__AS_FILE__ || "/opfs/home/_autosave.blend") + "</code> (📁)" : "the automatic save did not work, unsaved work is lost";
const showAutosaveFail = (why) => {
  window.__AS_FAIL__ = true;
  document.getElementById("autosave-bad")?.remove();
  const n = document.createElement("div"); n.id = "autosave-bad";
  n.style.cssText = "position:fixed;left:50%;top:10px;transform:translateX(-50%);z-index:99997;background:rgba(179,38,30,.96);color:#fff;font:15px system-ui,sans-serif;padding:8px 14px;border-radius:8px;max-width:92vw";
  n.append("⚠️ " + (SAFE_MODE ? "Started without saving: there is no autosave." : "The autosave does not work (browser storage full?).") + " A crash would lose your work. ");
  const b = document.createElement("button"); b.id = "autosave-copy"; b.textContent = "⬇ Download a copy now"; b.style.cssText = "margin-left:8px;font-size:15px";
  b.onclick = () => { try { window.__fsw("/tmp/copy_req.txt", "1"); } catch (_) { /* not running */ } };
  const x = document.createElement("button"); x.textContent = "✕"; x.style.cssText = "margin-left:6px;font-size:15px"; x.onclick = () => n.remove();
  n.append(b, x); document.body.appendChild(n);
  telEvent("autosave_fail", { why });
};
const showGpuLost = (reason, msg) => {
  telEvent("lost", { reason, msg: msg || "" });
  if (document.getElementById("gpu-lost")) return;
  window.__GPU_LOST__ = reason;
  const b = document.createElement("div");
  b.id = "gpu-lost";
  b.style.cssText = "position:fixed;left:0;right:0;top:0;z-index:99999;padding:14px 18px;background:#b3261e;color:#fff;font:16px system-ui;text-align:center";
  b.innerHTML = "The GPU was lost (" + reason + "). Reload the page — " + asWhere() + ". <button style='margin-left:12px;font-size:16px' onclick='location.reload()'>" + "Reload" + "</button>";
  document.body.appendChild(b);
};
/* Stage 6 (23. 12.): when Blender dies while it runs (memory full, abort, a dead thread) the last picture stayed with "working…" for ever.
 * Shown when its main loop stands still for 3 s after the error, taken back when it moves again. */
const OOM_LINE = /^(Malloc|Calloc|Realloc)\b.* returns null: /; /* not in the condition: minified it starts a statement, vite's lexer takes the / for a division and the release build fails */
let _oomAt = 0;
/* Blender goes on after a refused allocation, but the last step is missing (no mesh, no undo step…) and nothing said why. */
let _oomSaid = -1e9;
const warnOom = () => {
  if (performance.now() - _oomSaid < 60000) return;
  _oomSaid = performance.now(); telEvent("oom_refused", {});
  setTimeout(() => {
    if (document.getElementById("blender-died")) return;
    document.getElementById("oom-warn")?.remove();
    const n = document.createElement("div"); n.id = "oom-warn"; n.style.cssText = "position:fixed;left:50%;top:10px;transform:translateX(-50%);z-index:99997;background:rgba(179,38,30,.96);color:#fff;font:15px system-ui,sans-serif;padding:8px 14px;border-radius:8px;max-width:92vw";
    n.append("⚠️ The memory is full, Blender could not finish the last step. Save your work now, then undo or make the scene smaller (lower Subdivision, smaller textures) and reload the page. ");
    const x = document.createElement("button"); x.textContent = "✕"; x.style.cssText = "margin-left:6px;font-size:15px"; x.onclick = () => n.remove(); n.append(x); document.body.appendChild(n);
  }, 500);
};
const showDied = (why) => {
  telEvent("died", { why, oom: _oomAt ? 1 : 0 });
  const f = () => { try { return window.Module._blender_web_main_steps(); } catch (_) { return -1; } };
  let last = f(), still = 0;
  let moved = 0;
  const t = setInterval(() => {
    const s = f(), old = document.getElementById("blender-died");
    if (window.__BLENDER_QUIT__ || window.__GPU_LOST__) { clearInterval(t); old?.remove(); return; }
    if (s !== last) { last = s; still = 0; if (old) { old.remove(); clearInterval(t); } else if (++moved > 30) clearInterval(t); return; }
    if (++still < 3 || old) return;
    window.__BLENDER_DIED__ = _oomAt ? "memory" : "error"; log("Blender stopped: " + window.__BLENDER_DIED__ + " (" + why + ")");
    const b = document.createElement("div"); b.id = "blender-died";
    b.style.cssText = "position:fixed;left:0;right:0;top:0;z-index:99999;padding:14px 18px;background:#b3261e;color:#fff;font:16px system-ui;text-align:center";
    b.innerHTML = (_oomAt ? "<b>Blender ran out of memory and stopped.</b> This scene needs more than a browser can give (" + (IPAD_DEVICE ? "the iPad allows even less than a computer" : "at most 4 GB") + "). Make it smaller on a computer: lower Subdivision, fewer or hidden heavy objects, smaller textures. "
      : "<b>Blender stopped because of an internal error.</b> ") + "Reload the page — " + asWhere() + ". <button style='margin-left:12px;font-size:16px' onclick='__leave(() => location.reload())'>Reload</button>";
    document.body.appendChild(b);
  }, 1000);
};
addEventListener("error", (e) => { if (window.__rtInit) showDied(String(e.message || e.error || e).slice(0, 120)); });
/* The iPad kills the whole tab instead, no message is possible then: remember what was being opened, say it at the next start. */
const OPENING_KEY = "opening_file";
const noteOpening = (name, bytes) => { try { localStorage.setItem(OPENING_KEY, JSON.stringify({ name, mb: Math.round(bytes / 1048576 * 10) / 10 })); } catch (_) { /* no storage */ } };
const openedFine = () => { const f = () => { try { return window.Module._blender_web_main_steps(); } catch (_) { return 0; } }, a = f(); /* 10 s later it still draws */
  setTimeout(() => { if (f() > a && !window.__BLENDER_DIED__) try { localStorage.removeItem(OPENING_KEY); } catch (_) { /* no storage */ } }, 10000); };
addEventListener("pagehide", () => { try { localStorage.removeItem(OPENING_KEY); } catch (_) { /* no storage */ } }); /* a normal reload / leave, a killed tab does not send it */
const showOpeningCrashed = () => {
  let o = null; try { o = JSON.parse(localStorage.getItem(OPENING_KEY) || "null"); localStorage.removeItem(OPENING_KEY); } catch (_) { /* no storage */ }
  if (!o || !o.name) return;
  const n = document.createElement("div"); n.id = "opening-crashed-note";
  n.style.cssText = "position:fixed;left:50%;bottom:60px;transform:translateX(-50%);z-index:99997;background:rgba(110,50,10,.95);color:#fff;font:15px system-ui,sans-serif;padding:8px 14px;border-radius:8px;max-width:92vw";
  n.append("⚠️ Last time Blender stopped while it was opening “" + o.name + "” (" + o.mb + " MB). " + (o.mb >= 30 ? "The file is probably too big for the memory of this " : "Maybe the scene needs more memory than this ") + (IPAD_DEVICE ? "iPad" : "browser") + (o.mb >= 30 ? "" : " can give") + ": make it smaller on a computer (smaller textures, lower Subdivision, fewer objects). ");
  const x = document.createElement("button"); x.textContent = "OK"; x.style.cssText = "margin-left:8px;font-size:15px"; x.onclick = () => n.remove(); n.append(x); document.body.appendChild(n);
};
/* File ▸ Quit / Ctrl+Q: Blender prints "Blender quit" and the runtime halts, leaving the LAST FRAME frozen
 * on the canvas with no hint. Say so and offer a reload. */
const showQuit = () => {
  if (document.getElementById("blender-quit")) return;
  window.__BLENDER_QUIT__ = true;
  const b = document.createElement("div");
  b.id = "blender-quit";
  b.style.cssText = "position:fixed;left:0;right:0;top:0;z-index:99999;padding:14px 18px;background:#444;color:#fff;font:16px system-ui;text-align:center";
  b.innerHTML = "Blender quit (File ▸ Quit / Ctrl+Q). Saved files stay in 📁; " + asWhere() + ". <button style='margin-left:12px;font-size:16px' onclick='__leave(() => location.reload())'>" + "Start again" + "</button>";
  document.body.appendChild(b);
};
/* Memory guard: the wasm heap only grows (never shrinks). Safari on iPad kills the tab somewhere around 1.5–2 GB,
 * and heavy ops (Subsurf 5+, big Remesh/Array) can jump there in seconds → warn while the autosave (30 s) still can run. */
const MEM_WARN_MB = +(new URLSearchParams(location.search).get("memwarn") || 1500);
let memWarnLevel = 0;
/* Jen iPad/iPhone (Safari zabíjí tab); na PC je limit 4 GB a hláška jen straší (Lukáš 4.11.). ?memwarn=N vynutí i na PC. */
const MEM_WARN_ON = new URLSearchParams(location.search).has("memwarn") ||
  new URLSearchParams(location.search).get("ipad") === "1" ||
  (navigator.maxTouchPoints > 1 && /Macintosh|iPad|iPhone|Android/.test(navigator.userAgent));
const checkMem = (mb) => {
  try {
    if (!MEM_WARN_ON) { window.__HEAP_MB__ = Math.round(mb); return; }
    mb = Math.round(mb); window.__HEAP_MB__ = mb;
    const level = mb >= MEM_WARN_MB + 500 ? 2 : mb >= MEM_WARN_MB ? 1 : 0;
    if (level <= memWarnLevel) return;
    memWarnLevel = level;
    let n = document.getElementById("mem-warn");
    if (!n) {
      n = document.createElement("div"); n.id = "mem-warn";
      n.style.cssText = "position:fixed;left:50%;top:10px;transform:translateX(-50%);z-index:99996;color:#fff;font:15px system-ui,sans-serif;padding:8px 14px;border-radius:8px;max-width:92vw";
      document.body.appendChild(n);
    }
    n.style.background = level === 2 ? "rgba(179,38,30,.95)" : "rgba(160,100,0,.95)";
    n.textContent = (level === 2 ? "⚠️ Memory " + mb + " MB — the iPad may kill this tab! " : "Memory " + mb + " MB — close to the iPad limit. ") +
      "Save your work" + (asWorks() ? " (autosave is on)" : "") + " and delete heavy objects / lower Subdivision. ";
    const b = document.createElement("button"); b.textContent = "OK"; b.style.cssText = "margin-left:8px;font-size:15px";
    b.onclick = () => { n.style.display = "none"; }; n.append(b); n.style.display = "block";
  } catch (_) {}
};
/* The render pthread reports heap_mb with its perf sample (WGPU_PERF is always on, see preRun). */
new BroadcastChannel("blender-perf").addEventListener("message", (e) => { if (e.data && e.data.heap_mb) { checkMem(e.data.heap_mb); memHud(e.data); } });
/* M2: ukazatel RAM (odhad). Safari neřekne skutečnou paměť procesu (Jetsam počítá WebContent), proto
 * odhad = základ (kalibrace z Jetsam: Blender ~4 GB při malé scéně) + použitá malloc paměť wasm + GPU textury.
 * Na iPadu zapnuto, jinde ?memhud=1 (vypnout ?memhud=0). ?membase=MB, ?memlimit=MB přepíší kalibraci (testy).
 * Zelená < 70 %, žlutá < 85 %, červená = autosave hned + lišta „Hrozí pád“. */
const _mq = new URLSearchParams(location.search);
const MEMHUD_ON = _mq.get("memhud") === "1" || (_mq.get("memhud") !== "0" && MEM_WARN_ON);
/* P0: plná verze (blender-pc) na iPadu má vyšší základ (větší wasm = víc strojového kódu, CJK font): sim 29. 11. (h50e, pool 8)
 * renderer WS lean 778 / plná 865 MB → +90 (odhad pro Safari). */
const FULL_BASE_EXTRA_MB = 90;
const MEM_BASE_MB = +(_mq.get("membase") || (2250 + (IPAD_DEVICE && wasmName() === "blender-pc" ? FULL_BASE_EXTRA_MB : 0))), MEM_LIMIT_MB = +(_mq.get("memlimit") || 4300);
let memHudAsAt = 0;
const memHud = (d) => {
  try {
    if (!MEMHUD_ON) return;
    const est = Math.round(MEM_BASE_MB + (d.heap_used_mb || 0) + (d.tex_mb || 0)), pct = est / MEM_LIMIT_MB;
    const level = pct >= 0.85 ? 2 : pct >= 0.7 ? 1 : 0;
    window.__MEMHUD__ = { est, limit: MEM_LIMIT_MB, pct: Math.round(pct * 100), level, used: Math.round(d.heap_used_mb || 0), tex: d.tex_mb || 0 };
    let h = document.getElementById("mem-hud");
    if (!h) {
      h = document.createElement("div"); h.id = "mem-hud";
      h.style.cssText = "position:fixed;right:6px;bottom:2px;z-index:99990;font:11px system-ui,sans-serif;padding:1px 6px;border-radius:6px;color:#fff;pointer-events:none;opacity:.85";
      document.body.appendChild(h);
    }
    h.style.background = ["rgba(30,110,50,.9)", "rgba(160,100,0,.95)", "rgba(179,38,30,.95)"][level];
    h.textContent = "RAM ~" + (est / 1000).toFixed(1) + " / " + (MEM_LIMIT_MB / 1000).toFixed(1) + " GB" + (level === 1 ? " · save, leave Rendered" : "");
    let w = document.getElementById("mem-hud-warn");
    if (level === 2) {
      if (!w) {
        w = document.createElement("div"); w.id = "mem-hud-warn";
        w.style.cssText = "position:fixed;left:50%;bottom:24px;transform:translateX(-50%);z-index:99995;background:rgba(179,38,30,.96);color:#fff;font:15px system-ui,sans-serif;padding:8px 14px;border-radius:8px;max-width:92vw";
        w.append("⚠️ Crash likely — save your work" + (asWorks() ? " (autosave is running now)" : "") + " and simplify the scene. ");
        const b = document.createElement("button"); b.textContent = "OK"; b.style.cssText = "margin-left:8px;font-size:15px"; b.onclick = () => { w.style.display = "none"; };
        w.append(b); document.body.appendChild(w);
      }
      const now = Date.now();
      try { FS.writeFile("/tmp/mem_red.txt", "1"); } catch (_) {}
      if (now - memHudAsAt > 60000) { memHudAsAt = now; try { window.__fsw("/tmp/autosave_req.txt", "mem-red"); window.__MEMHUD_AS__ = (window.__MEMHUD_AS__ || 0) + 1; } catch (_) {} }
    } else if (w) w.remove();
  } catch (_) {}
};
/* Kontrola odhadu na PC (Chrome): skutečná paměť stránky; jen s ?memhud=1, čte se z window.__UASM_MB__. */
if (_mq.get("memhud") === "1" && performance.measureUserAgentSpecificMemory) {
  setInterval(async () => { try { window.__UASM_MB__ = Math.round((await performance.measureUserAgentSpecificMemory()).bytes / 1048576); } catch (_) {} }, 20000);
}
/* "Where did my file go?": when Blender reports a written file, say where and offer the file manager. */
/* R1a: Python opened the previous session's autosave; tell the user and let them throw it away (reload without restore). */
const showRestored = (epoch) => {
  const d = new Date(Number(epoch) * 1000), hm = d.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });
  const n = document.createElement("div"); n.id = "restored-note";
  n.style.cssText = "position:fixed;left:50%;top:10px;transform:translateX(-50%);z-index:99997;background:rgba(20,50,80,.94);color:#fff;font:15px system-ui,sans-serif;padding:8px 14px;border-radius:8px;max-width:92vw";
  n.append("↩️ Restored from " + hm + " (unsaved work) ");
  const b = document.createElement("button"); b.textContent = "Discard"; b.style.cssText = "margin-left:8px;font-size:15px";
  /* G10 #13: "discard" = Python moves the autosave aside; start() drops the parameter again (a sticky ?restore=no lost the NEXT restore) */
  b.onclick = async () => {
    if (!confirm("Throw the restored work away and start again? (A copy stays in 📁 as _autosave_discarded.blend.)")) return;
    b.textContent = "Saving a copy…"; await saveForQuit(); /* the bar may be hours old */
    sessionStorage.setItem("restore_once", "discard"); window.__leave(() => location.reload());
  };
  const k = document.createElement("button"); k.textContent = "OK"; k.style.cssText = "margin-left:6px;font-size:15px"; k.onclick = () => n.remove();
  n.append(b, k); document.body.appendChild(n);
  window.__RESTORED_AT__ = Number(epoch);
};
/* O1c: previous start with the automatic restore crashed → offer the autosave instead of opening it. */
const showRestoreCrashed = () => {
  const n = document.createElement("div"); n.id = "restore-crashed-note";
  n.style.cssText = "position:fixed;left:50%;top:10px;transform:translateX(-50%);z-index:99997;background:rgba(110,50,10,.95);color:#fff;font:15px system-ui,sans-serif;padding:8px 14px;border-radius:8px;max-width:92vw";
  n.append("⚠️ It crashed last time — open the autosave? ");
  const b = document.createElement("button"); b.textContent = "Open"; b.style.cssText = "margin-left:8px;font-size:15px";
  b.onclick = () => { n.remove(); try { window.__fsw("/tmp/restore_req.txt", "1"); } catch (_) { /* not running */ } }; /* in place: a reload would offer what was made since */
  const k = document.createElement("button"); k.textContent = "No"; k.style.cssText = "margin-left:6px;font-size:15px"; k.onclick = () => { localStorage.removeItem("restoring"); n.remove(); };
  n.append(b, k); document.body.appendChild(n);
};
const showSaved = (path) => {
  let n = document.getElementById("saved-note");
  if (!n) {
    n = document.createElement("div");
    n.id = "saved-note";
    n.style.cssText = "position:fixed;left:50%;top:10px;transform:translateX(-50%);z-index:99997;background:rgba(20,60,20,.94);" +
      "color:#fff;font:15px system-ui,sans-serif;padding:8px 14px;border-radius:8px;max-width:92vw";
    document.body.appendChild(n);
  }
  if (document.getElementById("save-error")) { n.style.display = "none"; return; } /* G10 #4: it did not reach the user */
  n.innerHTML = "";
  n.append("💾 Saved: " + path + " ");
  const again = lastDl && Date.now() - lastDl.at < 5000;
  if (again) {
    const a = document.createElement("button"); a.id = "save-again"; a.textContent = "⬇ Download again"; a.style.cssText = "margin-left:8px;font-size:15px";
    a.onclick = () => { if (lastDl) clickDownload(lastDl.url, lastDl.name); };
    n.append(a);
  }
  const b = document.createElement("button");
  b.textContent = "📁 Download / folder";
  b.style.cssText = "margin-left:8px;font-size:15px";
  b.onclick = () => { n.style.display = "none"; if (window.__openFileManager) window.__openFileManager(); };
  n.append(b);
  n.style.display = "block";
  clearTimeout(n._t); n._t = setTimeout(() => { n.style.display = "none"; }, again ? 25000 : 9000);
};
/* U1a: „z počítače“ na iPadu nesedí. */
const FROM_DEV = navigator.maxTouchPoints > 1 && /Macintosh|iPad|iPhone|Android/.test(navigator.userAgent) ? "from device" : "from computer";
const showMpBlocked = () => {
  let n = document.getElementById("mp-note");
  if (!n) {
    n = document.createElement("div");
    n.id = "mp-note";
    n.style.cssText = "position:fixed;left:50%;top:10px;transform:translateX(-50%);z-index:99997;background:rgba(90,50,10,.95);" +
      "color:#fff;font:15px system-ui,sans-serif;padding:8px 14px;border-radius:8px;max-width:92vw";
    n.textContent = "Material Preview is off (?mp=0) — you get “MP Lite” (Solid with textures, light and shadows). Remove ?mp=0 from the address for full MP.";
    document.body.appendChild(n);
  }
  n.style.display = "block";
  clearTimeout(n._t); n._t = setTimeout(() => { n.style.display = "none"; }, 9000);
};
/* H19: import operators (File ▸ Import, Image ▸ Open, Append…) open Blender's own file browser, which sees only the wasm FS.
 * Python (_import_assist) prints WEB_FILE_IMPORT when such a browser opens; we offer the real file picker, copy the files to
 * /uploads and hand the directory back to Python via /tmp/web_pick.txt (the browser then lists them). */
const hideImportBar = () => { const n = document.getElementById("import-bar"); if (n) n.style.display = "none"; };
const showImportBar = () => {
  let n = document.getElementById("import-bar");
  if (!n) {
    n = document.createElement("div");
    n.id = "import-bar";
    n.style.cssText = "position:fixed;left:50%;top:10px;transform:translateX(-50%);z-index:99997;background:rgba(20,50,90,.95);" +
      "color:#fff;font:15px system-ui,sans-serif;padding:8px 14px;border-radius:8px;max-width:92vw";
    const inp = document.createElement("input");
    inp.type = "file"; inp.multiple = true; inp.id = "import-input"; inp.style.display = "none";
    const b = document.createElement("button");
    b.id = "import-btn"; b.textContent = "📂 Pick files " + FROM_DEV + "…"; b.style.cssText = "margin-left:8px;font-size:15px";
    b.onclick = () => inp.click();
    const upload = async (files, btn, label) => {
      try {
        const FS = window.Module.FS;
        const mk = (dir) => { let cur = ""; for (const part of dir.split("/").filter(Boolean)) { cur += "/" + part; try { FS.mkdir(cur); } catch (e) { /* exists */ } } };
        mk("/uploads"); files = await window.__upFiles(files);
        let first = null; const up = await window.__upDir(files);
        const MODEL = /\.(blend|obj|fbx|glb|gltf|stl|ply|usd[acz]?|abc|dae|svg|x3d|wrl)$/i;
        for (const f of files) {
          btn.textContent = "Uploading “" + f.name + "”…";
          const rel = f.webkitRelativePath || f.name;
          const path = up + "/" + rel;
          mk(path.slice(0, path.lastIndexOf("/")));
          window.__upl(FS, path, new Uint8Array(await f.arrayBuffer()));
          if (!first || (!MODEL.test(first) && MODEL.test(path))) first = path;
        }
        if (first) {
          const i = first.lastIndexOf("/");
          /* U3: ze souborů přímo (ne složka) spusť operátor rovnou, bez druhého kliknutí v Blenderově prohlížeči: 3. řádek = jména všech souborů */
          const direct = btn === b ? [...files].map((f) => f.name).join("\t") : "";
          window.__fsw("/tmp/web_pick.txt", new TextEncoder().encode(first.slice(0, i + 1) + "\n" + first.slice(i + 1) + (direct ? "\n" + direct : "")));
          n.style.display = "none";
        }
      } catch (err) { btn.textContent = "Error: " + (err && err.message || err); return; }
      btn.textContent = label;
    };
    inp.onchange = async () => { await upload(inp.files, b, "📂 Pick files " + FROM_DEV + "…"); inp.value = ""; };
    const dinp = document.createElement("input");
    dinp.type = "file"; dinp.id = "import-dir-input"; dinp.style.display = "none"; dinp.setAttribute("webkitdirectory", "");
    const db = document.createElement("button");
    db.id = "import-dir-btn"; db.textContent = "📁 Whole folder (model + textures)…"; db.style.cssText = "margin-left:8px;font-size:15px";
    db.onclick = () => dinp.click();
    dinp.onchange = async () => { await upload(dinp.files, db, "📁 Whole folder (model + textures)…"); dinp.value = ""; };
    n.append("File " + FROM_DEV + ": ", b, inp, db, dinp);
    document.body.appendChild(n);
  }
  n.style.display = "block";
};
/* U4 (Lukáš 13. 12.): "open a file from the device" operators (Import, Image ▸ Open, …) open the system picker AT ONCE, like
 * File ▸ Open — no extra tap on the bar. Needs the menu click's transient user activation (Chrome 5 s; Safari may have dropped
 * it by the time Blender reports the browser → the bar stays as the fallback). Cancel = cancel Blender's browser too.
 * Not under automation unless ?u4=1 (old tests drive the bar); ?u4=0 = off. Append/Link (browse inside a .blend) keep the bar. */
const U4 = _mq.get("u4") === "1" || (_mq.get("u4") !== "0" && !navigator.webdriver);
const importAutoPick = (op, direct, glob) => {
  const inp = document.getElementById("import-input");
  if (!inp) return;
  const ext = glob.split(";").map((g) => g.replace(/^\*/, "")).filter((g) => /^\.[a-z0-9]+$/i.test(g));
  inp.accept = direct && !IPAD_DEVICE ? ext.join(",") : "";   /* iOS greys out files whose extension it has no type for */
  if (!U4 || !direct) return;
  const act = navigator.userActivation;
  console.log("U4 auto pick " + op + " accept=" + inp.accept + " active=" + (act ? act.isActive : "n/a"));
  if (act && !act.isActive) return;   /* activation gone → the bar's button (a fresh tap) does it */
  if (!inp._u4) {
    inp._u4 = true;
    inp.addEventListener("cancel", () => {
      try { window.__fsw("/tmp/web_pick.txt", new TextEncoder().encode("CANCEL\n")); console.log("U4 picker cancelled"); } catch (_) {}
    });
  }
  try { inp.click(); } catch (_) {}
};
/* L6c: Help ▸ Launcher & settings… / key bar ⋯ ▸ Launcher → reload to the launch screen (?splash=1 beats auto-launch). */
window.__openLauncher = () => {
  if (!confirm("Back to the launcher? The page reloads — unsaved work is lost (autosave offers it after start).")) return;
  const u = new URL(location.href); u.searchParams.set("splash", "1"); u.searchParams.delete("autostart"); window.__leave(() => { location.href = u.href; });
};
let _offerFolder = false; /* a picked single file: offer its folder when textures or libraries are missing */
const scan = (t) => {
  telLog(t);
  if (/^WEB_LAUNCHER\b/.test(t.trim())) window.__openLauncher();
  autoScan(t);
  const sv = /Writing to (\/\S+)|^Saved "([^"]+)"/.exec(t.trim());
  if (sv) showSaved(sv[1] || sv[2]);
  { const m = /^WEB_SAVED_UPLOAD (\/uploads\/.+)$/.exec(t.trim()); if (m) saveToOrigin(m[1]); }
  /* File ▸ Save from the menu writes to memory only (Ctrl+S = invoke downloads by itself and removes the file) */
  { const m = /^WEB_SAVED_MEM (\/.+)$/.exec(t.trim()); if (m) setTimeout(() => { try { window.Module.FS.stat(m[1]); } catch (_) { return; } window.__blenderSaveDownload(m[1]); }, 500); }
  { const m = /^OPEN_DONE (\/uploads\/.+)$/.exec(t.trim()); if (m) for (const p of [...openedBlends]) if (p !== m[1]) forgetBlend(p); } /* copies of files that are not open any more */
  if (/^Blender quit\b/.test(t.trim())) { showQuit(); keepAwake(false); }
  { const m = /^WEB_BUSY ([01])/.exec(t.trim()); if (m) keepAwake(m[1] === "1"); }
  { const m = /^WEB_UPIMG (.+)$/.exec(t.trim()); if (m) try { usedPics = JSON.parse(m[1]); } catch (_) { /* cut line */ } }
  { const m = /^WEB_AUTOSAVE_FAIL ?(.*)$/.exec(t.trim()); if (m) showAutosaveFail(m[1]); }
  if (/^WEB_AUTOSAVE_OK\b/.test(t.trim())) { window.__AS_FAIL__ = false; document.getElementById("autosave-bad")?.remove(); }
  { const m = /^WEB_COPY_READY (\/tmp\/webcopy\/.+)$/.exec(t.trim()); if (m) window.__blenderSaveDownload(m[1]); }
  { const m = /^WEB_RESTORED (\d+)/.exec(t.trim()); if (m) showRestored(m[1]); }
  if (/^WEB_CJK_NEED\b/.test(t.trim())) (function want() { loadCjkFont("lang").then((ok) => { if (!ok) setTimeout(want, 30000); /* no network now */ else try { FS.writeFile("/tmp/cjk_ready.txt", "1"); } catch (_) {} }); })();
  /* H62: the first BLF stack entry of the font sometimes stays glyph-less for the whole session (a fresh load of the same
   * bytes under another path renders fine) → offer the bytes under a 2nd name; the next font reinit loads it as a new entry. */
  if (t.trim() === "WEB_CJK_ALT" && cjkBytes) cjkBytes.then((b) => {
    const p = CJK_PATH.replace(".woff2", " Web.woff2");
    assetIndex.files.set(p, b); addToTree(assetIndex.dirs, p.split("/"), false);
    try { FS.writeFile("/tmp/cjk_alt.txt", "1"); } catch (_) {}
  }).catch(() => {});
  if (/^WEB_FONT (BAD|ERR)\b/.test(t.trim()) && !document.getElementById("font-bad")) {
    const n = document.createElement("div"); n.id = "font-bad";
    n.style.cssText = "position:fixed;left:50%;top:10px;transform:translateX(-50%);z-index:99998;background:rgba(179,38,30,.96);color:#fff;font:15px system-ui,sans-serif;padding:8px 14px;border-radius:8px;max-width:92vw";
    n.append("⚠️ UI fonts did not load (text missing). Reload the page" + (asWorks() ? " — your work is in the autosave. " : " (save your work first). "));
    const b = document.createElement("button"); b.textContent = "Reload"; b.style.cssText = "margin-left:8px;font-size:15px"; b.onclick = () => location.reload();
    n.append(b); document.body.appendChild(n);
  }
  if (t.includes("anim stepper: cannot open movie writer")) {
    document.getElementById("movie-bad")?.remove();
    const n = document.createElement("div"); n.id = "movie-bad";
    n.style.cssText = "position:fixed;left:50%;top:10px;transform:translateX(-50%);z-index:99998;background:rgba(179,38,30,.96);color:#fff;font:15px system-ui,sans-serif;padding:8px 14px;border-radius:8px;max-width:90vw";
    n.textContent = "⚠️ The video could not be written (no file). Odd resolution with H.264 (desktop too) or a codec the web build lacks (WebM, AV1…)? Try an even resolution and MP4/Matroska with H.264.";
    document.body.appendChild(n); setTimeout(() => n.remove(), 15000);
  }
  /* 4. 12.: import přetaženého souboru selhal (např. .usd/.abc — web build je bez USD/Alembic) — dřív jen řádek v konzoli. */
  { const m = /^DROP_REQ failed (.+?) \| (.*)$/.exec(t.trim());
    if (m && !document.getElementById("drop-bad")) {
      const n = document.createElement("div"); n.id = "drop-bad";
      n.style.cssText = "position:fixed;left:50%;top:10px;transform:translateX(-50%);z-index:99998;background:rgba(179,38,30,.96);color:#fff;font:15px system-ui,sans-serif;padding:8px 14px;border-radius:8px;max-width:90vw";
      const name = m[1].split("/").pop(), ext = (name.split(".").pop() || "").toLowerCase();
      n.textContent = "⚠️ Could not import " + name + "." + (/^(usd|usda|usdc|usdz|abc)$/.test(ext) ? " The web build cannot read USD and Alembic yet — export as FBX, glTF or OBJ from the other app."
        : ext === "zip" ? " A .zip dropped here has to be an add-on. Textures or a model: unpack it first (iPad: tap it in the Files app) and drop the files."
        : m[2] === "unknown type" ? " Blender takes .blend, models (OBJ, FBX, glTF, STL, PLY, SPZ, SVG, BVH), pictures, VDB and add-ons (.zip)." : "");
      console.log("WEB_DROP_BAD_BAR shown");
      document.body.appendChild(n); setTimeout(() => n.remove(), 15000);
    } }
  if (OOM_LINE.test(t.trim())) { _oomAt = performance.now(); warnOom(); }
  { const m = /^OPEN_MISSING (\d+)$/.exec(t.trim()); if (m) { openedFine(); if (+m[1] && _offerFolder) offerOpenFolder(+m[1]); _offerFolder = false; } }
  if (/^OPEN_REQ failed/.test(t.trim())) try { localStorage.removeItem(OPENING_KEY); } catch (_) { /* no storage */ }
  /* 4. 12.: otevření .blend (File ▸ Open bez prohlížeče) / import přes systémový výběr (U3) selhal — výjimka z Pythonu, Blender ji v UI neukáže. */
  { const m = /^(OPEN_REQ|U3_DIRECT) failed (.*)$/.exec(t.trim());
    if (m && !document.getElementById("open-bad")) {
      const n = document.createElement("div"); n.id = "open-bad";
      n.style.cssText = "position:fixed;left:50%;top:10px;transform:translateX(-50%);z-index:99998;background:rgba(179,38,30,.96);color:#fff;font:15px system-ui,sans-serif;padding:8px 14px;border-radius:8px;max-width:90vw";
      n.textContent = "⚠️ " + (m[1] === "OPEN_REQ" ? "Could not open the file" : "Import failed") + ": " + m[2].replace(/^Error:\s*/, "").slice(0, 200);
      console.log("WEB_OPEN_BAD_BAR shown");
      document.body.appendChild(n); setTimeout(() => n.remove(), 15000);
    } }
  /* V2g: zápis F12/animace selhal (např. AVIF: web nemá libheif). Odložený zápis (async film) to v UI neukáže;
     synchronní (H74) hlásí Blender jako desktop, ale jen "No such file or directory" → lišta s důvodem v obou případech. */
  { const m = /WGPU_FILM deferred write (\S+) ok=0/.exec(t) || /Render error \(.*\) cannot save: '([^']+)'/.exec(t);
    if (m && !document.getElementById("write-bad")) {
      const n = document.createElement("div"); n.id = "write-bad";
      n.style.cssText = "position:fixed;left:50%;top:10px;transform:translateX(-50%);z-index:99998;background:rgba(179,38,30,.96);color:#fff;font:15px system-ui,sans-serif;padding:8px 14px;border-radius:8px;max-width:90vw";
      const ext = (m[1].split(".").pop() || "").toUpperCase();
      n.textContent = "⚠️ Could not save the image (" + m[1] + ")." + (ext === "AVIF" ? " The web build cannot write AVIF." : "") + " Try PNG, JPEG, WebP or OpenEXR.";
      document.body.appendChild(n); setTimeout(() => n.remove(), 15000);
    } }
  if (/^RESTORE_AUTO\b/.test(t.trim())) { localStorage.setItem("restoring", "1"); const ok = () => localStorage.removeItem("restoring"); setTimeout(ok, 60000); addEventListener("pagehide", ok); /* a normal reload is not a crash */ }
  if (/^RESTORE_CRASHED_OFFER\b/.test(t.trim()) && window.__RESTORE_CRASHED__ && !document.getElementById("restore-crashed-note")) showRestoreCrashed();
  if (t.includes("WEB_MP_BLOCKED")) showMpBlocked();
  if (t.startsWith("WEB_EXPORT /")) noteExport(t.slice(11).trim());
  if (t.includes("WEB_FILE_IMPORT_END")) hideImportBar();
  else if (t.includes("WEB_FILE_IMPORT")) { showImportBar(); const m = /WEB_FILE_IMPORT (\S+) ([01]) ?(\S*)/.exec(t); if (m) importAutoPick(m[1], m[2] === "1", m[3]); }
  if (t.startsWith("WEB_OPEN_URL ")) {
    const u = t.slice(13).trim();
    if (/^https?:\/\//.test(u)) { window.__LAST_OPEN_URL__ = u; window.open(u, "_blank", "noopener"); }
  }
  { const m = /^(?:\[err\] )?WEBGPU_LOST (\w+)(.*)/.exec(t.trim()); if (m) showGpuLost(m[1], m[1] + m[2]); } /* only our own line: any text (file names, print) comes through here */
  if (t.includes("WEBGPU_CONTEXT") && t.includes("real device acquired")) window.__BGUI__.device = true;
  /* First frame that actually drew something (not the black startup clear):
   * swap the splash/console for the live canvas. */
  if (t.includes("WGPU_FIRST_CONTENT") && !window.__BGUI__.window) {
    window.__BGUI__.window = true;
    splashEl.classList.add("done"); consoleHidden = true;
    canvas.classList.add("ready");
  }
};
window.__scan = scan;
const canvas = document.getElementById("canvas");
/* H12: optional sharper UI. `?dpr=2` renders at CSS px * 2 (GHOST scales window size/mouse/UI by window.__DPR__);
 * default 1 = unchanged (4x GPU memory at 2, iPad may not survive it). */
window.__DPR__ = Math.min(3, Math.max(1, parseFloat(new URLSearchParams(location.search).get("dpr")) || 1));
const fitCanvas = () => {
  if (canvas.width !== window.innerWidth || canvas.height !== window.innerHeight) {
    /* After transferControlToOffscreen() the main thread may not resize the
     * canvas (InvalidStateError on every rotate/resize); emscripten resizes the
     * offscreen canvas itself, so this only matters before the transfer. */
    try {
      canvas.width = window.innerWidth;
      canvas.height = window.innerHeight;
    } catch (_) { /* offscreen already */ }
  }
};
fitCanvas();
window.addEventListener("resize", fitCanvas);
window.addEventListener("contextmenu", (e) => e.preventDefault());

/* Keep pinch-to-zoom inside Blender instead of zooming the browser page.
 * Under PROXY_TO_PTHREAD emscripten forwards wheel events to the Blender render
 * thread ASYNChronously and, on that proxied path, never calls preventDefault
 * (libhtml5 skips it when a targetThread is set) — so GHOST returning "handled"
 * can't cancel the browser's default in time and a trackpad pinch (ctrl+wheel)
 * zooms the page. We cancel the default here on the main thread, synchronously;
 * the event still reaches emscripten's listener, so Blender receives the wheel
 * and zooms its viewport. `passive:false` is required for preventDefault on
 * wheel to take effect. touch-action:none (CSS) covers touchscreen pinch/pan;
 * gesture* covers Safari's trackpad pinch. */
installTouch(canvas);
const eatGesture = (e) => e.preventDefault();
canvas.addEventListener("wheel", eatGesture, { passive: false });
/* G8 probe (19. 12.): GHOST web turns EVERY wheel event into one full Blender step and ignores deltaX — a trackpad
 * (Mac, iPad Magic Keyboard) may zoom far too fast / not pan. Before changing that, record what the device sends:
 * first 40 wheel events → window.__WHEEL__ + telemetry "wheel" (?tel=1), once per session. */
{
  const W = (window.__WHEEL__ = []); let t0 = 0, sent = false, tq = 0;
  canvas.addEventListener("wheel", (e) => {
    if (sent) return;
    if (!t0) t0 = performance.now();
    if (W.length < 40) W.push([Math.round(performance.now() - t0), +e.deltaY.toFixed(2), +e.deltaX.toFixed(2), e.deltaMode, e.wheelDeltaY || 0, e.ctrlKey ? 1 : 0]);
    clearTimeout(tq);
    tq = setTimeout(() => { if (W.length >= 5 && !sent) { sent = true; try { telEvent("wheel", { ev: W }); } catch (_) {} } }, 1500);
  }, { passive: true });
}
/* H43: wheel anywhere on the page (overlays, bars, gaps around the canvas) must not scroll the host page of an iframe (itch.io): eat it unless
 * the target sits inside one of our own scrollable panels. The canvas listener above still lets Blender see the event. */
document.addEventListener("wheel", (e) => {
  for (let n = e.target; n && n !== document.documentElement; n = n.parentElement) {
    if (n.scrollHeight > n.clientHeight + 1 && /auto|scroll/.test(getComputedStyle(n).overflowY)) return;
  }
  e.preventDefault();
}, { passive: false });
/* Safari sends a trackpad pinch (Mac, iPad + Magic Keyboard) ONLY as gesture* events, no ctrl+wheel like
 * Chrome, so after eating them nothing zoomed. Turn each 1.2x scale step into one wheel notch (= one Blender zoom step, so the view follows the fingers; desktop
 * Blender zooms on pinch too). */
let pinchScale = 1, touchesDown = 0;
/* iOS fires gesture* for a touchscreen pinch too; touch.js already zooms from the touches, so only a
 * pinch with no finger on the screen (trackpad) is handled here. */
for (const t of ["touchstart", "touchend", "touchcancel"]) canvas.addEventListener(t, (e) => { touchesDown = e.touches.length; }, { passive: true, capture: true });
const pinchGesture = (e) => {
  e.preventDefault();
  if (touchesDown > 0) return;
  if (e.type === "gesturestart" || typeof e.scale !== "number" || !(e.scale > 0)) { pinchScale = 1; return; }
  if (e.type !== "gesturechange") return;
  while (e.scale / pinchScale > 1.2 || e.scale / pinchScale < 1 / 1.2) {
    const zoomIn = e.scale > pinchScale;
    pinchScale *= zoomIn ? 1.2 : 1 / 1.2;
    canvas.dispatchEvent(new WheelEvent("wheel", { deltaY: zoomIn ? -100 : 100, clientX: e.clientX, clientY: e.clientY, bubbles: true, cancelable: true }));
  }
};
canvas.addEventListener("gesturestart", pinchGesture);
canvas.addEventListener("gesturechange", pinchGesture);
canvas.addEventListener("gestureend", pinchGesture);
/* Middle-mouse over the canvas triggers the browser's autoscroll widget, which
 * steals MMB (Blender's orbit/pan). Same proxied-event reason emscripten can't
 * cancel it; do it here. dragstart would otherwise start a browser drag during
 * a Blender click-drag. Both still propagate to emscripten -> Blender. */
canvas.addEventListener("mousedown", (e) => { if (e.button === 1) e.preventDefault(); });
canvas.addEventListener("dragstart", eatGesture);

/* Route keyboard shortcuts to Blender, not the browser. Same PROXY_TO_PTHREAD
 * problem as the wheel above: emscripten forwards keydown to the render thread
 * asynchronously and never calls preventDefault on that proxied path, so a
 * Ctrl/Cmd shortcut that Blender handles (Ctrl+S save, Ctrl+O open, Ctrl+A
 * select-all, Ctrl+Z undo, …) ALSO triggers the browser default (the "save
 * webpage" dialog for Ctrl+S, etc.). We cancel the default here on the main
 * thread, synchronously, once Blender is running and focus isn't in a form
 * field; preventDefault doesn't stop propagation, so the key still reaches
 * emscripten's listener and Blender receives the shortcut. Plain (unmodified)
 * keys have no meaningful browser default over the canvas, so they're left
 * alone. Browser-reserved combos (Ctrl+W/T/N, Ctrl+Shift+I) ignore
 * preventDefault anyway, so eating them is a harmless no-op. */
/* G5: #kbd-input (touch.js) is only the soft-keyboard sink for Blender's own text fields, so it is NOT
 * an editable target: Cmd+A/C/V/Z → Ctrl, the paste bridge and Tab must behave as over the canvas. */
const isEditableTarget = (el) =>
  !!el && el.id !== "kbd-input" && (el.tagName === "INPUT" || el.tagName === "TEXTAREA" ||
           el.tagName === "SELECT" || el.isContentEditable);
/* Keys whose STANDALONE (no-modifier) browser default we must also cancel:
 * Tab moves focus off the canvas (after which no key reaches Blender at all),
 * the whitespace/navigation keys scroll the page, Backspace navigates back. */
const NAV_KEYS = new Set([
  "Tab", " ", "Spacebar", "ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight",
  "PageUp", "PageDown", "Home", "End", "Backspace", "/",
]);
/* I1: iPad/Mac keyboards send Cmd as `metaKey`; Blender (GHOST/SDL) wants Ctrl for undo/save/copy/….
 * Swallow the Meta key and re-send Cmd+<key> as Ctrl+<key>. Safari also eats the keyup of keys pressed
 * with Cmd, so the chord's keyup is synthesized here. Browser-owned combos are left alone. */
/* I4: Blender (via SDL/Emscripten) takes the PHYSICAL key (`code`); desktop Blender uses the character. On QWERTZ/AZERTY/
 * Dvorak keyboards Ctrl+Z / G Z would hit the wrong key. Map the code to the letter in `key`. */
const heldRemap = new Map(); /* original code -> remapped code, so the keyup matches */
/* G14 #11: with Alt the letter is lost on a Mac layout (Alt+Z = "°") → remember it from the plain presses. Punctuation goes by its character
 * too (Czech "-" sits on the US "/" key: G X -2 did 1/x), except on the digit row, like Blender on desktop; not while typing text. */
const learnedCode = new Map(), PUNCT = { "-": "Minus", "=": "Equal", "/": "Slash", ".": "Period", ",": "Comma", ";": "Semicolon", "'": "Quote", "[": "BracketLeft", "]": "BracketRight", "\\": "Backslash", "`": "Backquote" };
const fixCode = (e) => {
  if (PUNCT[e.key] && !e.altKey && !/^(Digit|Numpad|Key)/.test(e.code) && e.code && !(window.__touchTextEditing && window.__touchTextEditing())) return PUNCT[e.key];
  if (!/^Key[A-Z]$/.test(e.code)) return e.code;
  if (e.altKey) return learnedCode.get(e.code) || (/^[a-zA-Z]$/.test(e.key) ? "Key" + e.key.toUpperCase() : e.code);
  if (!/^[a-zA-Z]$/.test(e.key)) return e.code;
  const c = "Key" + e.key.toUpperCase(); learnedCode.set(e.code, c); return c;
};
const CMD_KEEP = new Set(["KeyR", "KeyT", "KeyW", "KeyN", "KeyQ", "KeyL", "KeyH", "KeyM", "Tab"]);
let cmdCtrlDown = false;
const cmdKey = (type, code, key, shiftKey, altKey, repeat) =>
  window.dispatchEvent(new KeyboardEvent(type, { code, key, bubbles: true, cancelable: true, ctrlKey: true, shiftKey, altKey, repeat: !!repeat }));
/* Cmd + click / tap = Ctrl + click: press Ctrl like for a Cmd chord, so that letting go of Cmd releases it (cmdRelease) */
const cmdPress = (e) => {
  if (!e.metaKey || e.ctrlKey || cmdCtrlDown || !window.Module) return;
  cmdCtrlDown = true;
  window.dispatchEvent(new KeyboardEvent("keydown", { code: "ControlLeft", key: "Control", ctrlKey: true, bubbles: true, cancelable: true }));
};
for (const n of ["pointerdown", "mousedown"]) window.addEventListener(n, (e) => { if (e.target && e.target.id === "canvas") cmdPress(e); }, true);
const cmdRelease = () => {
  window.__touchMods && window.__touchMods("Meta");
  if (!cmdCtrlDown) return;
  cmdCtrlDown = false;
  window.dispatchEvent(new KeyboardEvent("keyup", { code: "ControlLeft", key: "Control", bubbles: true, cancelable: true }));
};
window.addEventListener(
  "keydown",
  (e) => {
    if (!window.Module || !e.isTrusted || isEditableTarget(document.activeElement)) return;
    if (e.code === "MetaLeft" || e.code === "MetaRight") { e.stopImmediatePropagation(); return; }
    if (!e.metaKey || e.ctrlKey || !e.code || CMD_KEEP.has(e.code)) return;
    e.stopImmediatePropagation();
    if (e.code !== "KeyV") e.preventDefault(); /* keep the native paste event for the clipboard bridge */
    if (!cmdCtrlDown) {
      cmdCtrlDown = true;
      window.dispatchEvent(new KeyboardEvent("keydown", { code: "ControlLeft", key: "Control", ctrlKey: true, bubbles: true, cancelable: true }));
    }
    const fc = fixCode(e);
    if (fc === "KeyV") window.__lastCtrlV = performance.now(); /* G5: touch.js must not paste a 2nd time */
    cmdKey("keydown", fc, e.key, e.shiftKey, e.altKey, e.repeat);
    setTimeout(() => cmdKey("keyup", fc, e.key, e.shiftKey, e.altKey), 40);
  },
  { capture: true },
);
window.addEventListener(
  "keyup",
  (e) => {
    if (!e.isTrusted) return;
    if (e.code === "MetaLeft" || e.code === "MetaRight") { e.stopImmediatePropagation(); setTimeout(cmdRelease, 60); return; }
    if (e.metaKey && cmdCtrlDown) e.stopImmediatePropagation(); /* real keyup of a translated chord */
  },
  { capture: true },
);
window.addEventListener(
  "keydown",
  (e) => {
    if (!window.Module || !e.isTrusted || isEditableTarget(document.activeElement)) return;
    const fc = fixCode(e);
    if (fc === e.code) return;
    e.stopImmediatePropagation();
    e.preventDefault();
    heldRemap.set(e.code, fc);
    window.dispatchEvent(new KeyboardEvent("keydown", { code: fc, key: e.key, bubbles: true, cancelable: true, ctrlKey: e.ctrlKey, shiftKey: e.shiftKey, altKey: e.altKey, metaKey: e.metaKey, repeat: e.repeat }));
  },
  { capture: true },
);
window.addEventListener(
  "keyup",
  (e) => {
    if (!e.isTrusted || !heldRemap.has(e.code)) return;
    const fc = heldRemap.get(e.code);
    heldRemap.delete(e.code);
    e.stopImmediatePropagation();
    window.dispatchEvent(new KeyboardEvent("keyup", { code: fc, key: e.key, bubbles: true, cancelable: true, ctrlKey: e.ctrlKey, shiftKey: e.shiftKey, altKey: e.altKey, metaKey: e.metaKey }));
  },
  { capture: true },
);
window.addEventListener(
  "keydown",
  (e) => {
    if (!window.Module) return; /* Blender not started yet — leave the browser alone. */
    if (isEditableTarget(document.activeElement)) return;
    /* Ctrl/Cmd shortcuts (save/open/undo/…) + focus/scroll/history keys. Plain
     * character keys have no page default over the canvas, so leave them be. */
    /* Ctrl/Cmd+V must keep its default or the browser never fires `paste` (clipboard bridge below). */
    if ((e.ctrlKey || e.metaKey) && !e.altKey && (e.key === "v" || e.key === "V")) return;
    /* F1-F12 (Shift+F5 = reload, F3 = find, F12 = devtools) and Alt+ASCII letter (Alt+D = address bar) are Blender shortcuts too.
     * Alt with a non-ASCII `key` is Mac Option typing a character: leave it alone. */
    if (e.ctrlKey || e.metaKey || NAV_KEYS.has(e.key) || /^F([1-9]|1[0-2])$/.test(e.key) || (e.altKey && /^[a-zA-Z]$/.test(e.key))) e.preventDefault();
  },
  { capture: true },
);

/* Clipboard bridge: text copied outside Blender reaches Blender's (sync) clipboard via the page's
 * `paste` event (trusted, no permission prompt). Blender -> outside goes through putClipboard in C++. */
window.addEventListener("paste", (e) => {
  if (!window.Module || !Module.ccall || isEditableTarget(document.activeElement)) return;
  const t = e.clipboardData && e.clipboardData.getData("text/plain");
  if (typeof t === "string") { try { Module.ccall("blender_web_set_clipboard", null, ["string"], [t]); } catch (_) {} }
}, true);

/* Held keys: when the window loses focus (app switch, Cmd/Alt+Tab, iPad multitasking, devtools) the
 * keyup never arrives and Blender keeps Shift/Ctrl/Alt "stuck" until the key is pressed again.
 * Track keydowns and replay a keyup for each on blur / page hidden. */
const heldKeys = new Map();
window.addEventListener("keydown", (e) => { if (e.isTrusted) heldKeys.set(e.code, { code: e.code, key: e.key, keyCode: e.keyCode }); }, true);
window.addEventListener("keyup", (e) => { heldKeys.delete(e.code); }, true);
const releaseHeldKeys = () => {
  for (const k of heldKeys.values()) {
    window.dispatchEvent(new KeyboardEvent("keyup", { code: k.code, key: k.key, keyCode: k.keyCode, bubbles: true, cancelable: true }));
  }
  if (heldKeys.size) log("KEYS_RELEASED_ON_BLUR " + [...heldKeys.keys()].join(","));
  heldKeys.clear();
  /* G14 #6: these were sent to Blender under another code, so heldKeys does not know them (Cmd+Tab left Ctrl pressed) */
  for (const code of heldRemap.values()) window.dispatchEvent(new KeyboardEvent("keyup", { code, bubbles: true, cancelable: true }));
  heldRemap.clear(); cmdRelease();
};
window.addEventListener("blur", releaseHeldKeys);
document.addEventListener("visibilitychange", () => { if (document.hidden) releaseHeldKeys(); });

/* H32: GHOST listens for mouseup on the canvas only. A release over another element (toast, key bar) or outside the
 * window is lost and Blender stays in its header drag-toggle: every horizontal move anywhere flips shading/Snap/Proportional
 * and blocks the viewport. Replay the release; `?mouserelease=0` turns this off. */
if (new URLSearchParams(location.search).get("mouserelease") !== "0") {
  const heldBtns = new Set();
  const BTN_BIT = { 0: 1, 1: 4, 2: 2, 3: 8, 4: 16 };
  let lastX = 0, lastY = 0;
  const releaseBtn = (b, why, target) => {
    heldBtns.delete(b);
    const msg = `H32_RELEASE why=${why} button=${b} target=${target ? target.id || target.tagName : "-"}`;
    console.log(msg); telEvent("h32_release", { why, button: b, target: target ? target.id || target.tagName : "" });
    canvas.dispatchEvent(new MouseEvent("mouseup", { bubbles: true, cancelable: true, view: window, clientX: lastX, clientY: lastY, button: b, buttons: 0 }));
  };
  const releaseAllBtns = (why) => { for (const b of [...heldBtns]) releaseBtn(b, why); };
  canvas.addEventListener("mousedown", (e) => { if (e.isTrusted) { heldBtns.add(e.button); lastX = e.clientX; lastY = e.clientY; } }, true);
  window.addEventListener("mouseup", (e) => {
    if (!e.isTrusted) return;
    lastX = e.clientX; lastY = e.clientY;
    if (e.target === canvas) heldBtns.delete(e.button);
    else if (heldBtns.has(e.button)) releaseBtn(e.button, "offcanvas", e.target);
  }, true);
  window.addEventListener("mousemove", (e) => {
    if (!e.isTrusted) return;
    lastX = e.clientX; lastY = e.clientY;
    for (const b of [...heldBtns]) if (!(e.buttons & BTN_BIT[b])) releaseBtn(b, "move_nobtn", e.target);
  }, true);
  window.addEventListener("pointercancel", (e) => { if (e.isTrusted && e.pointerType === "mouse") releaseAllBtns("pointercancel"); }, true);
  window.addEventListener("blur", () => releaseAllBtns("blur"));
  document.addEventListener("visibilitychange", () => { if (document.hidden) releaseAllBtns("hidden"); });
}

/* ---- File ▸ Open hijack: a REAL, lazy mount (no copying) of a folder the
 * user picks on their machine. Blender's wm_open_mainfile invoke (wasm build)
 * calls window.__blenderFileOpenHook() on every File ▸ Open press and forces
 * its file dialog to /mnt. We show the browser's directory picker, enumerate
 * the folder's tree (names only, no file contents), stash the
 * FileSystemDirectoryHandle in IndexedDB, and hand the tree to the custom
 * wasmfs "localdir" backend (localdir_backend.cpp) via wasmfs_mount_localdir.
 * Blender then reads file bytes on demand straight from disk through the
 * backend's async JS hooks (localdir_lib.js). Read-only. Blender's file
 * browser stays hidden until the mount lands; then we call
 * blender_web_file_open_at("/mnt/<folder>") to open it right at the folder. ---- */
const MOUNT_ROOT = "/mnt";

/* Persist the picked handle where the wasmfs proxy worker can read it back
 * (a dedicated DB so we don't touch the wgsl/files schema). One record per
 * mount point; "current" is kept as a legacy fallback key. */
const mountIdbPut = (key, handle) => new Promise((res, rej) => {
  const rq = indexedDB.open("blender-localmount", 1);
  rq.onupgradeneeded = () => {
    const db = rq.result;
    if (!db.objectStoreNames.contains("handles")) db.createObjectStore("handles", { keyPath: "key" });
  };
  rq.onsuccess = () => {
    const db = rq.result;
    const tx = db.transaction("handles", "readwrite");
    tx.objectStore("handles").put({ key, handle });
    tx.objectStore("handles").put({ key: "current", handle });
    tx.oncomplete = () => res();
    tx.onerror = () => rej(tx.error);
  };
  rq.onerror = () => rej(rq.error);
});

/* Read a stored directory handle back from IDB (by mount-point key). */
const mountIdbGet = (key) => new Promise((res) => {
  const rq = indexedDB.open("blender-localmount", 1);
  rq.onupgradeneeded = () => {
    const db = rq.result;
    if (!db.objectStoreNames.contains("handles")) db.createObjectStore("handles", { keyPath: "key" });
  };
  rq.onsuccess = () => {
    try {
      const g = rq.result.transaction("handles").objectStore("handles").get(key);
      g.onsuccess = () => res(g.result ? g.result.handle : null);
      g.onerror = () => res(null);
    } catch (e) { res(null); }
  };
  rq.onerror = () => res(null);
});

/* Serve read-write permission promotions for the localdir mount. The backend's
 * write hook runs on a wasmfs proxy worker with NO user activation, so it can't
 * call requestPermission itself; it asks here over a BroadcastChannel. The page
 * still has transient activation for ~5s after the user's Save click, so the
 * prompt (if any) succeeds. Set up once, before any mount. */
const permChannel = new BroadcastChannel("localdir-perm");
permChannel.onmessage = async (e) => {
  const d = e.data;
  if (!d || d.type !== "request") return;
  let granted = false;
  try {
    const dir = (await mountIdbGet(d.mountPoint)) || (await mountIdbGet("current"));
    if (dir && dir.requestPermission) {
      let p = await dir.queryPermission({ mode: "readwrite" });
      if (p !== "granted") p = await dir.requestPermission({ mode: "readwrite" });
      granted = p === "granted";
    }
  } catch (err) {
    log("localdir readwrite promotion failed: " + (err && err.message || err));
  }
  permChannel.postMessage({ type: "response", id: d.id, granted });
};

/* Walk the directory handle, collecting "<D|F>\t<relative/path>" lines. This
 * only lists entries (and getFile() is NOT called) — no bytes are read. */
async function enumerateTree(dirHandle) {
  const lines = [];
  const walk = async (dir, prefix) => {
    for await (const [name, handle] of dir.entries()) {
      const rel = prefix ? prefix + "/" + name : name;
      if (handle.kind === "directory") {
        lines.push("D\t" + rel);
        await walk(handle, rel);
      } else {
        lines.push("F\t" + rel);
      }
    }
  };
  await walk(dirHandle, "");
  return lines;
}

const mountedDirs = new Map(); /* name under /mnt -> FileSystemDirectoryHandle */
const mountBlends = new Map(); /* folder name -> top-level .blend names (H29b) */
let pickerBusy = false;

/* H17: File System Access pickers (showDirectoryPicker & co.) throw SecurityError in a cross-origin iframe
 * (itch.io runs the game from html-classic.itch.zone). When framed, behave like Safari/Firefox: file
 * <input> for Open (drop modal), blob download for Save. A button offers the full page in a new tab. */
const IS_FRAMED = (() => { try { return window.self !== window.top; } catch (e) { return true; } })();
const HAS_FSACCESS = !!window.showDirectoryPicker && !IS_FRAMED && new URLSearchParams(location.search).get("webkit_sim") !== "1"; /* A1: Safari File System Access nemá */
if (IS_FRAMED) {
  const b = document.createElement("a");
  b.id = "open-new-window";
  b.href = location.href; b.target = "_blank"; b.rel = "noopener";
  b.textContent = "↗ Open in a new window";
  b.style.cssText = "position:fixed;right:8px;bottom:8px;z-index:900;padding:6px 10px;border-radius:6px;" +
    "background:#222c;color:#ddd;font:13px system-ui,sans-serif;text-decoration:none;";
  document.addEventListener("DOMContentLoaded", () => document.body.appendChild(b));
  if (document.readyState !== "loading") document.body.appendChild(b);
}

/* Primary path (Chromium): File System Access lazy mount. Returns the mount
 * point (e.g. "/mnt/proj") or null if the user cancelled. */
async function mountViaFileSystemAccess() {
  const dir = await window.showDirectoryPicker({ mode: "read" });
  /* G10 #18: another folder of the same name (GameA/scenes, GameB/scenes) gets its own mount; keyed by the name only,
   * saves for the second one went into the first. */
  let name = dir.name;
  for (let i = 2; mountedDirs.has(name) && !(await mountedDirs.get(name).isSameEntry(dir)); i++) name = dir.name + "_" + i;
  const mountPoint = MOUNT_ROOT + "/" + name;
  const blends = []; /* read again for a folder that is mounted already: other programs add files (the backend lists live, G13.3) */
  for await (const [n, h] of dir.entries()) if (h.kind === "file" && /\.blend$/i.test(n)) blends.push(n);
  mountBlends.set(name, blends);
  if (!mountedDirs.has(name)) {
    await mountIdbPut(mountPoint, dir);
    const lines = await enumerateTree(dir);
    /* Spawns a detached helper pthread and returns immediately; the mount
     * itself must not block the main thread (it creates a proxy worker). */
    const rc = window.Module.ccall(
      "wasmfs_mount_localdir", "number",
      ["string", "string"], [mountPoint, lines.join("\n")]);
    if (rc !== 0) throw new Error("mount spawn failed (" + rc + ")");
    let status = 0;
    for (let i = 0; i < 300 && status === 0; i++) {
      await new Promise((r) => setTimeout(r, 50));
      status = window.Module.ccall("wasmfs_localdir_mount_status", "number", [], []);
    }
    if (status !== 1) throw new Error("mount did not complete (status " + status + ")");
    mountedDirs.set(name, dir);
    log("mounted " + lines.length + " entries at " + mountPoint);
  }
  return mountPoint;
}

/* Fallback (Firefox/Safari — no showDirectoryPicker): pop an HTML modal asking
 * the user to drag & drop a folder, then read it via the drag-and-drop entry
 * API (webkitGetAsEntry). The dropped tree is exposed as an on-demand
 * FsProvider (same ProviderBackend as /assets): only the directory listing is
 * walked up front; each file's bytes are read lazily from its File object when
 * Blender actually opens it — no copy. Read-only (drag-drop can't write back;
 * saves go through the blob-download path). Returns the mount point or null. */
function dropModalPick() {
  return new Promise((resolve) => {
    const ov = document.createElement("div");
    ov.style.cssText = "position:fixed;inset:0;z-index:1000;display:flex;align-items:center;" +
      "justify-content:center;background:rgba(0,0,0,.6);font:14px system-ui,sans-serif;color:#ddd;";
    const zone = document.createElement("div");
    zone.id = "localdir-dropzone";
    zone.style.cssText = "width:440px;max-width:86vw;padding:26px;border-radius:10px;background:#1c1c1c;" +
      "border:2px dashed #555;text-align:center;transition:border-color .12s,background .12s;";
    zone.innerHTML =
      "<div style='font-size:17px;font-weight:600;margin-bottom:8px'>Open a folder</div>" +
      "<div style='color:#aaa;line-height:1.5'>Your browser doesn't support the folder picker.<br>" +
      "<b>Drag &amp; drop a folder here</b> to open it.<br>(iPad: choose a file instead)</div>" +
      "<button id='dz-files' style='margin-top:14px;padding:12px 22px;border:0;border-radius:8px;" +
      "background:#e87d0d;color:#111;font:600 16px system-ui;cursor:pointer'>Choose file(s)…</button>" +
      "<input id='dz-input' type='file' multiple style='display:none'>" +
      "<div id='dz-status' style='margin-top:14px;color:#e87d0d;min-height:18px'></div>" +
      "<button id='dz-cancel' style='margin-top:16px;padding:6px 16px;border:0;border-radius:5px;" +
      "background:#333;color:#ddd;cursor:pointer'>Cancel</button>";
    ov.appendChild(zone);
    document.body.appendChild(ov);
    const statusEl = zone.querySelector("#dz-status");
    let done = false;
    const finish = (val) => { if (done) return; done = true; ov.remove(); resolve(val); };

    zone.querySelector("#dz-cancel").onclick = () => finish(null);

    /* File picker (works on iPad Safari / Files app): copy the chosen files into /uploads in the
     * wasm FS and let Blender's file browser open that directory. */
    const fileInput = zone.querySelector("#dz-input");
    zone.querySelector("#dz-files").onclick = () => fileInput.click();
    const takeFiles = async (list) => {
      try {
        const FS = window.Module.FS;
        try { FS.mkdir("/uploads"); } catch (e) { /* exists */ }
        list = await window.__upFiles(list); if (!list.length) return;
        let one = null; const up = await window.__upDir(list); try { FS.mkdir(up); } catch (_) { /* exists */ }
        for (const f of list) {
          statusEl.textContent = "Loading “" + f.name + "”…";
          if (list.length === 1 && /\.blend$/i.test(f.name)) one = uploadBlend(f.name, new Uint8Array(await f.arrayBuffer()));
          else window.__upl(FS, up + "/" + f.name, new Uint8Array(await f.arrayBuffer()));
        }
        const fl = [...list];
        if (one) finish("file:" + one);
        else if (fl.length) finish(up);
      } catch (err) {
        statusEl.textContent = "Failed: " + (err && err.message || err);
      }
    };
    fileInput.onchange = () => takeFiles(fileInput.files);
    ov.addEventListener("click", (e) => { if (e.target === ov) finish(null); });

    const hl = (on) => { zone.style.borderColor = on ? "#e87d0d" : "#555"; zone.style.background = on ? "#242018" : "#1c1c1c"; };
    ["dragenter", "dragover"].forEach((t) => zone.addEventListener(t, (e) => { e.preventDefault(); e.stopPropagation(); hl(true); }));
    ["dragleave", "dragend"].forEach((t) => zone.addEventListener(t, (e) => { e.preventDefault(); hl(false); }));

    zone.addEventListener("drop", async (e) => {
      e.preventDefault(); e.stopPropagation(); hl(false);
      const items = e.dataTransfer && e.dataTransfer.items;
      let rootEntry = null;
      for (let i = 0; items && i < items.length; i++) {
        const entry = items[i].webkitGetAsEntry && items[i].webkitGetAsEntry();
        if (entry && entry.isDirectory) { rootEntry = entry; break; }
      }
      /* Dropped file(s) instead of a folder: same as "Choose file(s)…" (one .blend opens right away). */
      if (!rootEntry) { if (e.dataTransfer.files.length) takeFiles(e.dataTransfer.files); else statusEl.textContent = "Please drop a folder or a file."; return; }
      try {
        statusEl.textContent = "Reading “" + rootEntry.name + "”…";
        const mountPoint = await mountDropEntry(rootEntry);
        finish(mountPoint);
      } catch (err) {
        statusEl.textContent = "Failed: " + (err && err.message || err);
      }
    });
  });
}

/* mountId 1.. = dropped-folder providers (0 = /assets). G10 #22: every drop gets its own id and path; with one shared id the files of
 * the first folder were read from the second one. */
let dropMountNext = 1;
const dropMountPaths = new Set();

/* Walk the dropped tree (names only — NO byte reads) and expose it as an
 * on-demand FsProvider backed by the FileSystemFileEntry objects, then mount it
 * read-only at /mnt/<name> via the ProviderBackend. Bytes are pulled lazily
 * (File.arrayBuffer) only when Blender opens a file. */
async function mountDropEntry(rootEntry) {
  const taken = (p) => { if (dropMountPaths.has(p)) return true; try { window.Module.FS.stat(p); return true; } catch { return false; } }; /* no FS call into a dropped folder: Blender may be reading it */
  let mountPoint = MOUNT_ROOT + "/" + rootEntry.name;
  for (let i = 2; taken(mountPoint); i++) mountPoint = MOUNT_ROOT + "/" + rootEntry.name + "_" + i;
  const readDir = (dirEntry) => new Promise((res, rej) => {
    const reader = dirEntry.createReader();
    const out = [];
    const step = () => reader.readEntries((batch) => {
      if (!batch.length) return res(out);   // readEntries returns in batches
      out.push(...batch); step();
    }, rej);
    step();
  });
  const getFile = (fileEntry) => new Promise((res, rej) => fileEntry.file(res, rej));

  const files = new Map();               // relpath -> FileSystemFileEntry
  const dirs = new Map([["", new Set()]]);
  const walk = async (dirEntry, prefix) => {
    for (const ent of await readDir(dirEntry)) {
      const rel = prefix ? prefix + "/" + ent.name : ent.name;
      const parts = rel.split("/").filter(Boolean);
      if (ent.isDirectory) { addToTree(dirs, parts, true); await walk(ent, rel); }
      else { files.set(rel, ent); addToTree(dirs, parts, false); }
    }
  };
  await walk(rootEntry, "");

  const provider = {
    async stat(path) {
      const p = normalizeAssetPath(path);
      const entry = files.get(p);
      if (entry) { const f = await getFile(entry); return { size: f.size, isDir: false }; }
      if (dirs.has(p)) return { size: 0, isDir: true };
      return null;
    },
    readdir(path) {
      const children = dirs.get(normalizeAssetPath(path));
      if (!children) throw new Error(`drop-fs: no such directory ${path}`);
      return [...children];
    },
    async readFile(path) {
      const entry = files.get(normalizeAssetPath(path));
      if (!entry) throw new Error(`drop-fs: no such file ${path}`);
      const f = await getFile(entry);           // lazy: only when opened
      return new Uint8Array(await f.arrayBuffer());
    },
    /* The browser cannot write into a dropped folder: an export there is kept in memory (Blender sees it) and offered for download. */
    writeFile(path, data) {
      const p = normalizeAssetPath(path), name = p.split("/").pop(), full = mountPoint + "/" + p;
      files.set(p, { file: (ok) => ok(new File([data], name)) }); addToTree(dirs, p.split("/"), false);
      exportBytes.set(full, data); noteExport(full);
    },
  };

  Module.geckoProviders = Module.geckoProviders || {};
  const mountId = dropMountNext++;
  Module.geckoProviders[mountId] = provider;
  const rc = window.Module.ccall("blender_web_mount_provider", "number",
                                 ["number", "string"], [mountId, mountPoint]);
  if (rc !== 0) throw new Error("provider mount failed (" + rc + ")");
  dropMountPaths.add(mountPoint);
  log("mounted " + files.size + " files at " + mountPoint + " (drag-drop, on-demand)");
  return mountPoint;
}

/* Save (Chromium, no folder mounted yet): pick a destination folder, mount it,
 * then tell Blender to open its save browser there (blender_web_file_save_at →
 * phase 2). Mirrors the Open folder picker. */
window.__blenderSaveHook = async () => {
  if (pickerBusy) return;
  if (!window.Module || !window.Module.ccall) return;
  pickerBusy = true;
  try {
    const mountPoint = await mountViaFileSystemAccess();
    if (mountPoint) {
      window.Module.ccall("blender_web_file_save_at", null, ["string"], [mountPoint + "/"]);
    }
  } catch (e) {
    if (!(e && e.name === "AbortError")) log("Save folder pick failed: " + (e && e.message || e));
  } finally {
    pickerBusy = false;
  }
};

/* G10 #1/#4: getting a finished save to the user's disk. A save that did not make it there shows a red bar with a retry and
 * counts as unsaved work (beforeunload) until it does. */
const openHandles = new Map(); /* "/uploads/x.blend" → FileSystemFileHandle of the file the user picked / dropped */
let lastDl = null; /* last downloaded save { url, name, at }: "Download again" for 5 min, then the Blob is freed */
const clickDownload = (url, name) => {
  const a = document.createElement("a");
  a.href = url; a.download = name;
  document.body.appendChild(a); a.click(); a.remove();
};
const showSaveError = (text, btn, retry) => {
  document.getElementById("save-error")?.remove();
  const sn = document.getElementById("saved-note"); if (sn) sn.style.display = "none";
  const n = document.createElement("div"); n.id = "save-error";
  n.style.cssText = "position:fixed;left:50%;top:10px;transform:translateX(-50%);z-index:99998;background:rgba(179,38,30,.96);color:#fff;font:15px system-ui,sans-serif;padding:8px 14px;border-radius:8px;max-width:92vw";
  n.append("⚠️ " + text + " ");
  const b = document.createElement("button"); b.id = "save-retry"; b.textContent = btn; b.style.cssText = "margin-left:8px;font-size:15px"; b.onclick = () => { n.remove(); retry(); };
  const x = document.createElement("button"); x.textContent = "✕"; x.style.cssText = "margin-left:6px;font-size:15px"; x.onclick = () => n.remove();
  n.append(b, x); document.body.appendChild(n);
};
/* Returns true when the browser took the download. */
const downloadSave = (blob, name) => {
  try {
    if (lastDl) { clearTimeout(lastDl.t); URL.revokeObjectURL(lastDl.url); lastDl = null; }
    const dl = { url: URL.createObjectURL(blob), name, at: Date.now() };
    dl.t = setTimeout(() => { URL.revokeObjectURL(dl.url); if (lastDl === dl) lastDl = null; }, 300000);
    lastDl = dl;
    const act = navigator.userActivation; /* a long save outlives the key press / tap; Safari then may ignore the click */
    clickDownload(dl.url, name);
    log("downloaded " + name + " (" + blob.size + " bytes)");
    document.getElementById("save-error")?.remove();
    if (act && !act.isActive) {
      diskPending.add(name);
      showSaveError("“" + name + "” is ready. If the download did not start:", "⬇ Download " + name, () => { diskPending.delete(name); downloadSave(blob, name); });
    } else { diskPending.delete(name); showSaved(name); }
    return true;
  } catch (e) {
    log("save download failed: " + (e && e.message || e));
    diskPending.add(name);
    showSaveError("“" + name + "” was NOT downloaded (" + (e && e.message || e) + ").", "⬇ Try again", () => downloadSave(blob, name));
    return false;
  }
};
/* Save (Firefox/Safari): Blender wrote the .blend to an in-memory temp path; read it and download as a blob. */
window.__blenderSaveDownload = (path) => {
  const name = path.split("/").pop() || "untitled.blend";
  let blob;
  try { blob = new Blob([window.Module.FS.readFile(path)], { type: "application/octet-stream" }); } catch (e) {
    log("save download failed: " + (e && e.message || e));
    diskPending.add(name);
    showSaveError("“" + name + "” was NOT saved (" + (e && e.message || e) + ").", "Try again", () => window.__blenderSaveDownload(path));
    return;
  }
  try { window.Module.FS.unlink(path); } catch (e) { /* the Blob has the bytes */ }
  downloadSave(blob, name);
};
/* U3 opens a COPY in /uploads (memory): a save there must reach the picked file, else it is gone with the tab. No handle
 * (<input type=file>) or no permission → download. */
let _originBusy = Promise.resolve();
const saveToOrigin = (path) => { _originBusy = _originBusy.then(() => saveToOriginNow(path)); };
async function saveToOriginNow(path) {
  const name = path.split("/").pop();
  let blob;
  try {
    const data = window.Module.FS.readFile(path);
    pageWrote.set(path, data.length); /* no "Export done" bar for it */
    blob = new Blob([data], { type: "application/octet-stream" });
  } catch (e) { diskPending.add(name); showSaveError("“" + name + "” was NOT saved (" + (e && e.message || e) + ").", "Try again", () => saveToOrigin(path)); return; }
  const h = openHandles.get(path);
  if (!h) { downloadSave(blob, name); return; }
  diskPending.add(name);
  try {
    if ((await h.queryPermission({ mode: "readwrite" })) !== "granted" && (await h.requestPermission({ mode: "readwrite" })) !== "granted") throw new Error("no permission to write");
    const w = await h.createWritable();
    try { await w.write(blob); await w.close(); } catch (e) { try { await w.abort(); } catch (_) { /* closed */ } throw e; }
    diskPending.delete(name);
    document.getElementById("save-error")?.remove();
    log("saved to the opened file " + name + " (" + blob.size + " bytes)");
    showSaved(name + " (the file you opened)");
  } catch (e) {
    log("writing the opened file failed: " + (e && e.message || e));
    downloadSave(blob, name); diskPending.add(name);
    showSaveError("The original “" + name + "” was NOT changed (" + (e && e.message || e) + "). A copy went to Downloads.", "Write the original again", () => saveToOrigin(path));
  }
}

/* H20: exporters (File ▸ Export, Image ▸ Save As, render save …) write into the wasm FS and nobody hands the file over.
 * WASMFS bypasses the JS FS, so Python (_export_watch) polls /uploads, /tmp, /opfs/home and prints WEB_EXPORT <path> for every new/changed
 * file; after a short quiet period we offer "⬇ Stáhnout" for each. */
let _expT = 0;
/* G8: files the PAGE wrote (uploads for import/open/drop, Files panel) are not exports → no "Export done" bar for them
 * (the watcher sees every new file in /uploads). Path → size; Blender rewriting the file (other size) still counts. */
const pageWrote = new Map();
window.__upl = (FS, path, bytes) => { window.__fsw(path, bytes); openHandles.delete(path); pageWrote.set(path, bytes.length); };
/* Photos of an iPhone / iPad (.heic) and .avif pictures from web pages: this Blender has no decoder for them (desktop reads AVIF), the browser has one
 * (HEIC: Safari only). They become a .jpg (photo) / .png (AVIF, transparency) of the same name. Told by content: a "photo.jpg" can be HEIC as well.
 * A .gif becomes a still picture (iPad build: no video code; PC build: its ffmpeg has no GIF parser yet, the frames are empty). iPad build: a video is refused before it fills the memory.
 * Returns the files to use, without the ones nobody can read (with a message). Two files of one name in one go (photos are often all "image.jpg"): the second gets "_2". */
window.__upFiles = async (list) => {
  const out = [], bad = [], lean = wasmName() === "blender"; let video = "";
  for (const f of list) {
    if (lean && /\.(mp4|mov|m4v|avi|mkv|webm|mpe?g|wmv|flv|ogv|mts|m2ts)$/i.test(f.name)) { video = video || f.name; continue; }
    const h = String.fromCharCode(...new Uint8Array(await f.slice(0, 12).arrayBuffer())), gif = h.startsWith("GIF8"), k = gif ? [] : /^....ftyp(?:(avi[fs])|hei[cxms]|hev[cmsx]|mif1|msf1)/s.exec(h);
    if (!k) { out.push(f); continue; }
    const avif = gif || !!k[1] || /\.avif$/i.test(f.name), src = URL.createObjectURL(new Blob([f], { type: gif ? "image/gif" : avif ? "image/avif" : "image/heic" })), c = document.createElement("canvas");
    try {
      const im = new Image(); im.src = src; await im.decode();
      let png = avif, b = null;
      if (!png) { c.width = c.height = 64; const x = c.getContext("2d"); x.drawImage(im, 0, 0, 64, 64); png = x.getImageData(0, 0, 64, 64).data.some((v, i) => i % 4 === 3 && v < 250); }
      for (let s = 1; !b && s > .2; s *= .7) { /* Safari gives nothing for a canvas over its limit (48 MP photo): smaller */
        c.width = Math.round(im.naturalWidth * s); c.height = Math.round(im.naturalHeight * s); c.getContext("2d").drawImage(im, 0, 0, c.width, c.height);
        b = await new Promise((r) => c.toBlob(r, png ? "image/png" : "image/jpeg", .95));
      }
      if (!b) throw new Error("no memory for the picture");
      const name = f.name.replace(/\.(hei[cf]s?|hif|avifs?|gif)$/i, "") + (/\.(jpe?g|png)$/i.test(f.name) ? "" : png ? ".png" : ".jpg"), n = new File([b], name, { type: b.type });
      if (f.webkitRelativePath) Object.defineProperty(n, "webkitRelativePath", { value: f.webkitRelativePath.replace(/[^/]*$/, name) });
      console.log("WEB_PIC converted " + f.name + " -> " + name + " " + c.width + "x" + c.height); out.push(n);
    } catch (e) { console.log("WEB_PIC cannot read " + f.name + ": " + (e && e.message || e)); bad.push(f.name); }
    URL.revokeObjectURL(src); c.width = c.height = 0;
  }
  if (bad.length || video) {
    document.getElementById("pic-bad")?.remove(); const n = document.createElement("div"); n.id = "pic-bad";
    const bar = document.getElementById("import-bar"), y = bar && bar.style.display !== "none" ? bar.getBoundingClientRect().bottom + 8 : 10; /* below "Pick files": the next step */
    n.style.cssText = "position:fixed;left:50%;top:" + y + "px;transform:translateX(-50%);z-index:99998;background:rgba(179,38,30,.96);color:#fff;font:15px system-ui,sans-serif;padding:8px 14px;border-radius:8px;max-width:90vw";
    n.textContent = video ? "⚠️ " + video + " was not opened: this version of Blender has no video. Pictures and image sequences (PNG, JPEG) work." : "⚠️ This browser cannot read " + bad.slice(0, 3).join(", ") + (bad.length > 3 ? " …" : "") + ". Save the photo as JPEG or PNG and open that.";
    document.body.append(n); setTimeout(() => n.remove(), 15000);
  }
  const have = new Set(out.map((f) => f.webkitRelativePath || f.name)), seen = new Set();
  return out.map((f) => {
    const p = f.webkitRelativePath || f.name; if (!seen.has(p)) { seen.add(p); return f; }
    for (let i = 2; ; i++) { const name = f.name.replace(/(\.[^.]*)?$/, "_" + i + "$1"); if (!have.has(name)) { have.add(name); return new File([f], name, { type: f.type }); } }
  });
};
/* Pictures from the device all land in /uploads, on desktop two folders = two pictures. A picture that the project uses is only replaced when the
 * user says so ("BaseColor.png" of a second texture set, "image.jpg" of the iPad camera, or the same picture painted further in another app?).
 * Returns the folder for these files: /uploads, or /uploads/2 ... (keep both, or replace the one that lives there). */
let usedPics = []; /* [path, name in Blender] from Python (WEB_UPIMG) */
window.__upDir = async (files) => {
  const FS = window.Module.FS, names = [...files].map((f) => f.webkitRelativePath || f.name), dirs = new Map(); /* folder → pictures that would change there */
  for (const [path, name] of usedPics) {
    const m = /^(\/uploads(?:\/\d+)?)\/(.+)$/.exec(path), i = m ? names.indexOf(m[2]) : -1; if (i < 0) continue;
    let same = false; const f = files[i];
    try { const old = FS.readFile(path); if (old.length === f.size) { const now = new Uint8Array(await f.arrayBuffer()); same = now.every((x, k) => x === old[k]); } }
    catch (_) { /* after a restore the picture is only in the .blend: ask */ }
    const d = dirs.get(m[1]) || dirs.set(m[1], []).get(m[1]); if (!same) d.push(name);
  }
  if (!dirs.size) return "/uploads";
  for (const [dir, d] of dirs) if (!d.length) return dir; /* the same files again */
  const free = () => { for (let i = 2; ; i++) { const dir = "/uploads/" + i; if (!dirs.has(dir) && names.every((n) => { try { FS.stat(dir + "/" + n); return false; } catch (_) { return true; } })) return dir; } };
  return new Promise((done) => {
    const ov = document.createElement("div"); ov.id = "same-name";
    ov.style.cssText = "position:fixed;inset:0;z-index:99998;background:rgba(0,0,0,.55);display:flex;align-items:center;justify-content:center;font:15px/1.4 system-ui,sans-serif;color:#eee";
    const box = document.createElement("div"); box.style.cssText = "width:460px;max-width:90vw;max-height:80vh;overflow:auto;padding:18px;border-radius:12px;background:#1c1c1c;border:1px solid #555;display:flex;flex-direction:column;gap:10px";
    const first = [...dirs.values()][0], msg = document.createElement("div");
    msg.textContent = (first.length > 1 ? "Pictures with these names are" : "A picture with this name is") + " already in the project: " + first.slice(0, 3).join(", ") + (first.length > 3 ? " …" : "") + ". Is this a new version, or another picture?";
    const end = (dir) => { ov.remove(); removeEventListener("keydown", key, true); done(dir); }, key = (e) => { e.stopPropagation(); if (e.key === "Escape") { e.preventDefault(); end(free()); } };
    const btn = (text, main, dir) => { const b = document.createElement("button"); b.textContent = text; b.style.cssText = "padding:11px 16px;border:0;border-radius:8px;font:600 15px system-ui;text-align:left;" + (main ? "background:#e87d0d;color:#111" : "background:#333;color:#eee"); b.onclick = () => end(dir()); return b; };
    box.append(msg, btn("Another picture: Keep both", true, free));
    for (const [dir, d] of [...dirs].slice(-6)) box.append(btn("New version: Replace “" + d[0] + "”" + (d.length > 1 ? " and " + (d.length - 1) + " more" : ""), false, () => dir));
    ov.append(box); document.body.append(ov); addEventListener("keydown", key, true);
  });
};
/* Where an opened .blend goes. A path that is taken (the open file, an earlier one of this name) stays as it is: Ctrl+S finds the
 * file on the user's disk by it (openHandles), a second "level.blend" would send the save into the wrong file. */
const openedBlends = new Set();
const uploadBlend = (name, bytes) => {
  const FS = window.Module.FS;
  for (let i = 1; ; i++) {
    const dir = i > 1 ? "/uploads/" + i : "/uploads", p = dir + "/" + name;
    try { FS.stat(p); continue; } catch (_) { /* free */ }
    for (const d of ["/uploads", dir]) try { FS.mkdir(d); } catch (_) { /* exists */ }
    window.__upl(FS, p, bytes); openedBlends.add(p); return p;
  }
};
const forgetBlend = (p) => { openedBlends.delete(p); openHandles.delete(p); try { window.Module.FS.unlink(p); } catch (_) { /* gone */ } };
const noteExport = (path) => {
  if (!exportBytes.has(path)) try { if (pageWrote.get(path) === window.Module.FS.stat(path).size) return; } catch (_) {} /* no FS call for a dropped folder: this runs inside its write */
  undelivered.delete(path); undelivered.add(path);
  clearTimeout(_expT); _expT = setTimeout(showExportBar, 800);
};
const downloadFSFile = (path) => {
  const data = exportBytes.get(path) || window.Module.FS.readFile(path), name = path.split("/").pop() || "export";
  const url = URL.createObjectURL(new Blob([data], { type: "application/octet-stream" }));
  clickDownload(url, name);
  setTimeout(() => URL.revokeObjectURL(url), 300000); /* G10 #4: 15 s was too short for a big file / a slow Save dialog */
  undelivered.delete(path);
  log("downloaded " + name + " (" + data.length + " bytes)");
};
/* Several files as one ZIP, btn shows the progress. */
window.__zipDownload = async (paths, btn) => {
  const text = btn.textContent, { names, zip } = zipNames(paths); btn.disabled = true;
  try {
    const blob = await zipBlob(paths.map((p, i) => ({ name: names[i], read: () => exportBytes.get(p) || window.Module.FS.readFile(p) })), (i) => { btn.textContent = "ZIP " + (i + 1) + " / " + paths.length; });
    const url = URL.createObjectURL(blob); clickDownload(url, zip); setTimeout(() => URL.revokeObjectURL(url), 300000);
    for (const p of paths) undelivered.delete(p);
    log("downloaded " + zip + " (" + paths.length + " files, " + blob.size + " bytes)"); btn.textContent = "✓ " + zip;
  } catch (e) { btn.textContent = "Error: " + (e && e.message || e); setTimeout(() => { btn.textContent = text; }, 5000); }
  btn.disabled = false;
};
const showExportBar = () => {
  let n = document.getElementById("export-bar");
  if (!n) {
    n = document.createElement("div");
    n.id = "export-bar";
    n.style.cssText = "position:fixed;left:50%;top:52px;transform:translateX(-50%);z-index:99997;background:rgba(20,60,20,.95);" +
      "color:#fff;font:15px system-ui,sans-serif;padding:8px 14px;border-radius:8px;max-width:92vw";
    document.body.appendChild(n);
  }
  n.innerHTML = "";
  const FS = window.Module.FS;
  for (const p of [...undelivered]) if (!exportBytes.has(p)) try { if (!(FS.stat(p).size > 0)) undelivered.delete(p); } catch (e) { undelivered.delete(p); }
  const files = [...undelivered].reverse(); /* newest first; an older batch stays until it is downloaded or dismissed */
  if (!files.length) { n.style.display = "none"; return; }
  n.append("💾 Export done: ");
  if (files.length > 1) {
    const all = document.createElement("button"); all.className = "export-all"; all.textContent = "⬇ All " + files.length + " files (.zip)"; all.style.cssText = "margin:0 4px;font-size:15px;font-weight:600";
    all.onclick = () => window.__zipDownload([...files].reverse(), all);
    n.append(all);
  }
  for (const p of files.slice(0, 6)) {
    const b = document.createElement("button");
    b.className = "export-dl"; b.dataset.path = p; b.textContent = "⬇ Download " + p.split("/").pop();
    b.style.cssText = "margin:0 4px;font-size:15px";
    b.onclick = () => { try { downloadFSFile(p); b.dataset.done = "1"; } catch (e) { b.textContent = "Error: " + (e && e.message || e); } };
    n.append(b);
  }
  if (files.length > 6) n.append("+" + (files.length - 6) + " more in 📁 ");
  const x = document.createElement("button");
  x.textContent = "✕"; x.style.cssText = "margin-left:8px;font-size:15px";
  x.onclick = () => { undelivered.clear(); n.style.display = "none"; };
  n.append(x);
  n.style.display = "block";
};
/* H29: File ▸ Open on Chromium used to show only the Windows "select FOLDER" dialog; people expected a file picker. Ask first. */
function openChooser() {
  return new Promise((resolve) => {
    const ov = document.createElement("div");
    ov.id = "open-chooser";
    ov.style.cssText = "position:fixed;inset:0;z-index:1000;display:flex;align-items:center;justify-content:center;" +
      "background:rgba(0,0,0,.6);font:14px system-ui,sans-serif;color:#ddd;";
    ov.innerHTML = "<div style='width:460px;max-width:88vw;padding:24px;border-radius:10px;background:#1c1c1c;text-align:center'>" +
      "<div style='font-size:17px;font-weight:600;margin-bottom:10px'>" + "Open .blend" + "</div>" +
      "<div style='color:#aaa;line-height:1.5'>" + "Pick the <b>FOLDER</b> that contains your .blend (Blender then sees the whole folder, textures included)." + "</div>" +
      "<button id='oc-folder' style='margin-top:16px;padding:12px 22px;border:0;border-radius:8px;background:#e87d0d;color:#111;font:600 16px system-ui;cursor:pointer'>" + "Choose folder…" + "</button>" +
      "<div style='margin-top:14px;color:#aaa'>" + "or" + "</div>" +
      "<button id='oc-file' style='margin-top:10px;padding:10px 20px;border:0;border-radius:8px;background:#333;color:#ddd;font:15px system-ui;cursor:pointer'>" + "Just one file…" + "</button>" +
      "<div style='margin-top:6px;color:#888;font-size:12px'>" + "(textures next to the file will not load)" + "</div>" +
      "<div><button id='oc-cancel' style='margin-top:16px;padding:6px 16px;border:0;border-radius:5px;background:#2a2a2a;color:#ddd;cursor:pointer'>" + "Cancel" + "</button></div></div>";
    document.body.appendChild(ov);
    const done = (v) => { ov.remove(); resolve(v); };
    ov.querySelector("#oc-folder").onclick = () => done("folder");
    ov.querySelector("#oc-file").onclick = () => done("file");
    ov.querySelector("#oc-cancel").onclick = () => done(null);
    ov.addEventListener("click", (e) => { if (e.target === ov) done(null); });
  });
}

/* One .blend via <input type=file> -> /uploads. Returns "file:/uploads/<name>" or null (cancel). Must run under user activation. */
function pickSingleBlend() {
  return new Promise((resolve) => {
    const inp = document.createElement("input");
    inp.type = "file"; inp.accept = ".blend"; inp.id = "open-single-input"; inp.style.display = "none";
    document.body.appendChild(inp);
    inp.addEventListener("cancel", () => { inp.remove(); resolve(null); });
    inp.onchange = async () => {
      const f = inp.files[0]; inp.remove();
      if (!f) return resolve(null);
      /* G10 #20: an unreadable file (iCloud offline, too big) left the promise open → no other picker ever opened again */
      try {
        resolve("file:" + uploadBlend(f.name, new Uint8Array(await f.arrayBuffer())));
      } catch (e) {
        console.log("OPEN_SINGLE read failed", String(e)); alert("Could not read “" + f.name + "”: " + (e && e.message || e));
        resolve(null);
      }
    };
    inp.click();
  });
}

const OPEN_CHOOSER = new URLSearchParams(location.search).get("openchooser") === "1"; /* starý dialog „složka / jeden soubor“ */
/* U3: File System Access: showOpenFilePicker → kopie do /uploads → "file:/uploads/<name>". null = zrušeno. Chyba pickeru → <input type=file>. */
async function pickSingleBlendFS() {
  try {
    const [h] = await window.showOpenFilePicker({ multiple: false, types: [{ description: "Blender .blend", accept: { "application/x-blender": [".blend"] } }] });
    const f = await h.getFile();
    const p = uploadBlend(f.name, new Uint8Array(await f.arrayBuffer()));
    openHandles.set(p, h);
    return "file:" + p;
  } catch (e) {
    if (e && e.name === "AbortError") return null;
    log("showOpenFilePicker failed, fallback: " + (e && e.message || e));
    return pickSingleBlend();
  }
}
/* U3: po přímém otevření nabídnout původní cestu (celá složka → textury vedle souboru). */
function offerOpenFolder(missing) {
  let n = document.getElementById("open-folder-offer");
  if (n) n.remove();
  n = document.createElement("div"); n.id = "open-folder-offer";
  n.style.cssText = "position:fixed;left:50%;bottom:14px;transform:translateX(-50%);z-index:99997;background:rgba(20,50,90,.95);color:#fff;font:15px system-ui,sans-serif;padding:8px 14px;border-radius:8px;max-width:92vw";
  n.append(missing + (missing === 1 ? " texture or library is" : " textures or libraries are") + " missing. ");
  const b = document.createElement("button"); b.id = "open-folder-btn"; b.textContent = "📁 Open the whole folder…"; b.style.cssText = "margin-left:8px;font-size:15px";
  b.onclick = async () => {
    if (pickerBusy) return; /* one mount at a time (a single pending key in localdir_backend.cpp) */
    pickerBusy = true;
    n.remove();
    try {
      const mp = await mountViaFileSystemAccess();
      if (mp) window.Module.ccall("blender_web_file_open_at", null, ["string"], [mp + "/"]);
    } catch (e) { if (!(e && e.name === "AbortError")) log("folder pick failed: " + (e && e.message || e)); } finally { pickerBusy = false; }
  };
  const x = document.createElement("button"); x.textContent = "✕"; x.style.cssText = "margin-left:6px;font-size:15px"; x.onclick = () => n.remove();
  n.append(b, x); document.body.appendChild(n);
  setTimeout(() => n.remove(), 20000);
}
/* Open a .blend right away (no Blender file browser). Asks first if the current scene has unsaved changes. */
function openBlendDirect(path) {
  const FS = window.Module.FS;
  if (isDirty() && !window.confirm("The current scene has unsaved changes. Open the file and discard them?")) { if (openedBlends.has(path)) forgetBlend(path); return; }
  try { noteOpening(path.split("/").pop(), FS.stat(path).size); } catch (_) { /* only for the note */ }
  window.__fsw("/tmp/open_req.txt", path);
  log("open .blend directly: " + path);
}

/* H41: browser Back (iPad: swipe from the left edge, Mac: two-finger swipe, Android back) left the page and the
 * scene was gone. Keep one extra history entry; on Back with unsaved changes ask like desktop's quit does. */
try {
  history.pushState({ blender: 1 }, "");
  window.addEventListener("popstate", () => {
    if (!isDirty() || window.confirm("Leave Blender? Unsaved changes will be lost.")) window.__leave(() => history.back());
    else history.pushState({ blender: 1 }, "");
  });
} catch (_) { /* sandboxed iframe without history */ }

/* H38: a file dropped onto Blender (outside the Open dialog) had no handler, so the browser opened the
 * file instead of the page (unsaved work gone). Like desktop: one .blend opens, meshes/scenes import,
 * images load; everything lands in /uploads. The Open dialog's own drop zone stops propagation first. */
const hasFiles = (e) => !!e.dataTransfer && [...(e.dataTransfer.types || [])].includes("Files");
window.addEventListener("dragover", (e) => { if (hasFiles(e)) e.preventDefault(); });
window.addEventListener("drop", async (e) => {
  if (!hasFiles(e)) return;
  e.preventDefault();
  let files = [...e.dataTransfer.files];
  /* must be asked for synchronously, the DataTransfer is dead after the first await */
  const one = files.length === 1 && HAS_FSACCESS && [...e.dataTransfer.items].find((i) => i.kind === "file" && i.getAsFileSystemHandle);
  const handle = one ? one.getAsFileSystemHandle().catch(() => null) : null;
  if (!files.length || !window.Module || !window.Module.FS) return;
  const FS = window.Module.FS;
  try { FS.mkdir("/uploads"); } catch (_) { /* exists */ }
  const orig = files[0]; files = await window.__upFiles(files); if (!files.length) return;
  const blend = files.length === 1 && /\.blend$/i.test(files[0].name) ? uploadBlend(files[0].name, new Uint8Array(await files[0].arrayBuffer())) : null;
  const up = blend ? "" : await window.__upDir(files); if (up) try { FS.mkdir(up); } catch (_) { /* exists */ }
  if (!blend) for (const f of files) window.__upl(FS, up + "/" + f.name, new Uint8Array(await f.arrayBuffer()));
  { const h = await handle; if (h && h.kind === "file" && files[0] === orig /* not over the .heic */) openHandles.set(blend || up + "/" + files[0].name, h); }
  log("dropped " + files.map((f) => f.name).join(", "));
  if (blend) openBlendDirect(blend);
  else { /* where: an image becomes a reference in the 3D View, a texture node in the Shader Editor … Blender does not see the cursor during the drag */
    const c = document.getElementById("canvas"), r = c.getBoundingClientRect(), x = e.clientX, y = e.clientY;
    c.dispatchEvent(new MouseEvent("mousemove", { clientX: x, clientY: y, bubbles: true }));
    window.__fsw("/tmp/drop_req.txt", ["@" + (x - r.left) / r.width + "," + (y - r.top) / r.height, ...files.map((f) => up + "/" + f.name)].join("\n"));
  }
});

window.__blenderFileOpenHook = async () => {
  if (pickerBusy) return;
  if (!window.Module || !window.Module.ccall) return;
  pickerBusy = true;
  try {
    /* Relies on transient user activation of the File ▸ Open click (FS-Access
     * path) / the chooser button click. Cancel (AbortError / null) → do nothing. */
    let mountPoint = null;
    if (HAS_FSACCESS && !OPEN_CHOOSER) {
      /* U3: rovnou systémový výběr SOUBORU (Stažené povoluje; blokuje jen výběr celé složky). Složka s texturami = nabídka po otevření. */
      mountPoint = await pickSingleBlendFS();
      _offerFolder = !!mountPoint;
    } else if (HAS_FSACCESS) {
      const choice = await openChooser();
      if (choice === "folder") {
        mountPoint = await mountViaFileSystemAccess();
        const blends = mountBlends.get(mountPoint.slice(MOUNT_ROOT.length + 1)) || [];
        if (blends.length === 1) mountPoint = "file:" + mountPoint + "/" + blends[0];
      } else if (choice === "file") mountPoint = await pickSingleBlend();
    } else {
      mountPoint = await dropModalPick();
    }
    if (mountPoint && mountPoint.startsWith("file:")) {
      openBlendDirect(mountPoint.slice(5));
    } else if (mountPoint) {
      /* Only NOW open Blender's file browser, pointed at the folder. */
      window.Module.ccall("blender_web_file_open_at", null, ["string"], [mountPoint + "/"]);
    }
  } catch (e) {
    if (!(e && e.name === "AbortError")) {
      log("File ▸ Open mount failed: " + (e && e.message || e));
    }
  } finally {
    pickerBusy = false;
  }
};

/* ---- Launch: build Module (all the boot wiring) and load blender.js. Gated on
 * the Launch button, which is enabled once both downloads finished above. The
 * WebGPU device itself is acquired on the render pthread (creator.cc bootstrap),
 * so we only sanity-check WebGPU availability here. ---- */
/* M6: after a GPU loss / killed tab iOS can keep the dead page's OPFS file locks, so the next start hangs
 * on "Loading Blender…" with no explanation. If no frame arrives in time, say what to do and offer a
 * start without persistent storage (?safe=1: HOME in memory, no OPFS). */
let SAFE_MODE = new URLSearchParams(location.search).get("safe") === "1";
/* A private window (Safari) or blocked site data has no OPFS: Blender would wait for it for ever → start without it and say so. */
const opfsWorks = () => Promise.race([(async () => { try { const d = await navigator.storage.getDirectory(); await d.getDirectoryHandle("home", { create: true }); return true; } catch (e) { console.warn("no browser storage (OPFS):", String(e)); return false; } })(), new Promise((r) => setTimeout(() => r(true), 5000))]); /* no answer in 5 s = locked after a crash, the watchdog handles it */
function startWatchdog() {
  const ms = +(window.__WATCHDOG_MS || 45000);
  setTimeout(() => {
    if (window.__BGUI__.window || document.getElementById("start-hang")) return;
    const b = document.createElement("div");
    b.id = "start-hang";
    b.style.cssText = "position:fixed;left:0;right:0;top:0;z-index:99999;padding:14px 18px;background:#8a5a00;color:#fff;font:16px system-ui;text-align:center";
    b.innerHTML = !IPAD_DEVICE ? csen("Start trvá nezvykle dlouho. Načti stránku znovu; když to nepomůže, restartuj prohlížeč. ", "Starting takes unusually long. Reload the page; if that does not help, restart the browser. ") +
      "<button style='margin-left:12px;font-size:16px' onclick='location.reload()'>" + csen("Načíst znovu", "Reload") + "</button>" : csen("Start trvá nezvykle dlouho. Po pádu může iPad držet zámek souborů: <b>zavři tento tab úplně</b> (přepínač aplikací) a otevři stránku znovu. ", "Starting takes unusually long. After a crash the iPad may keep a file lock: <b>close this tab completely</b> (app switcher) and open the page again. ") +
      "<button style='margin-left:12px;font-size:16px' onclick=\"location.search='?safe=1'\">" + csen("Spustit bez ukládání", "Start without saving") + "</button>";
    document.body.appendChild(b);
    telEvent("start_hang", { ms });
    const t = setInterval(() => { if (window.__BGUI__.window) { b.remove(); clearInterval(t); } }, 1000);
  }, ms);
}

/* M3: another page asked us to close → save the scene into the autosave like O1d (no idle wait: we are in the background). */
async function saveForQuit() {
  const FS = window.Module && window.Module.FS;
  if (!FS || !window.__rtInit) return "clean"; /* still booting: nothing to lose */
  try { window.__fsw("/tmp/upd_state.txt", ""); window.__fsw("/tmp/upd_req.txt", _keepReq()); } catch (_) { return "err"; }
  for (let i = 0; i < 40; i++) {
    await new Promise((r) => setTimeout(r, 500));
    let st = ""; try { st = new TextDecoder().decode(FS.readFile("/tmp/upd_state.txt")).trim(); } catch (_) { /* nic */ }
    if (/^(saved|clean|err)/.test(st)) return st.split(" ")[0];
  }
  return "timeout";
}

/* G13.5: every running Blender of this browser has its own autosave file: _autosave.blend, the 2nd tab _autosave_2.blend… The Web Lock
 * lives as long as the page → a free lock = that session is over, its file may be moved and offered (_as_rotate in Python). */
async function autosaveSlot() {
  const file = (n) => "/opfs/home/_autosave" + (n > 1 ? "_" + n : "") + ".blend", lock = (n) => "blender-autosave|" + n;
  const times = {}; /* name → s; WasmFS does not know the real ones */
  if (!SAFE_MODE) try {
    const home = await (await navigator.storage.getDirectory()).getDirectoryHandle("home");
    for await (const [n, h] of home.entries()) if (/^_autosave.*\.blend$/.test(n)) times[n] = Math.floor((await h.getFile()).lastModified / 1000);
  } catch (_) { /* first start, no OPFS */ }
  if (!navigator.locks) return { file: file(1), dead: [file(1)], times };
  const take = (n) => new Promise((res) => navigator.locks.request(lock(n), { ifAvailable: true }, (l) => { res(!!l); return l ? new Promise(() => {}) : null; }).catch(() => res(false)));
  let slot = 0;
  for (let i = 0; i < 8 && !slot; i++) if (await take(1)) slot = 1; else await new Promise((r) => setTimeout(r, 200)); /* our own reload: the old page may still be going away */
  for (let n = 2; n < 9 && !slot; n++) if (await take(n)) slot = n;
  slot = slot || 9;
  const held = new Set(((await navigator.locks.query()).held || []).map((l) => l.name)), dead = [];
  for (let n = 1; n < 10; n++) if (n === slot || !held.has(lock(n))) dead.push(file(n));
  window.__AS_FILE__ = file(slot);
  if (slot > 1) console.log("G13 autosave file", file(slot));
  return { file: file(slot), dead, times };
}

async function start() {
  if (start.busy) return; start.busy = true;
  await window.__swCheck;
  startBtn.disabled = true;
  if (alChip) alChip.hidden = true;
  document.getElementById("h82nan")?.remove();
  if (autoLaunch.auto) { /* L6b crash guard (see autoLaunch) */
    _lsSet("al_pending", true);
    addEventListener("pagehide", () => _lsSet("al_pending", false));
    setTimeout(() => _lsSet("al_pending", false), 60000);
    console.log("L6B auto-launch");
  }
  await instanceGate({ blocking: IPAD_DEVICE, tel: telEvent });
  window.__blenderStarted = true;
  /* G10 #16: this build runs → sw.js may drop the previous one it keeps for an update that ends offline */
  { const t = setInterval(() => { if (!(window.__BGUI__ || {}).window) return; clearInterval(t);
      setTimeout(() => navigator.serviceWorker && navigator.serviceWorker.controller && navigator.serviceWorker.controller.postMessage({ type: "ready" }), 10000); }, 1000); }
  instanceRunning({ version: window.__BUILD_V__, save: saveForQuit, tel: telEvent });
  /* O1d: po automatické aktualizaci jen informace (bez klikání), 4 s */
  { const un = sessionStorage.getItem("upd_note"); if (un) { sessionStorage.removeItem("upd_note");
    const n = document.createElement("div"); n.id = "upd-note";
    n.style.cssText = "position:fixed;left:50%;top:10px;transform:translateX(-50%);z-index:99996;background:rgba(20,60,20,.94);color:#fff;font:15px system-ui,sans-serif;padding:8px 14px;border-radius:8px;max-width:92vw";
    n.textContent = "✅ Updated" + ((document.getElementById("build-version") || {}).textContent ? " to " + document.getElementById("build-version").textContent : "") + (un === "saved" ? " · your work will be restored" : "");
    document.body.appendChild(n); setTimeout(() => n.remove(), 4000); } }
  /* WebGPU availability + software-renderer state were already probed and
   * surfaced (probeGpu / the Launch gate); a fatal GPU state keeps the button
   * disabled, so reaching here means we're clear to boot. */
  if (gpuStatus && gpuStatus.fatal) {
    console.error(gpuStatus.message.replace(/<[^>]+>/g, ""));
    return;
  }
  if (gpuStatus && gpuStatus.software) {
    console.warn("WebGPU is using a SOFTWARE renderer — Blender will be extremely slow.");
  }
  setUiPhase("console");
  startBtn.disabled = true;
  startBtn.textContent = "Starting…";
  startWatchdog();

// EEVEE Shadow Pool: výchozí 512 MB (jen shadow atlas) + sondy ≈ 1 GB GPU paměti při Material Preview (měřeno ?perf=1: 1080 MB).
// iPad Safari má malý limit na tab → pro nové soubory / startup scénu 128 MB (-380 MB). Přepsat: ?shadowpool=512 (hodnoty enumu v MB).
const SHADOW_POOL = (new URLSearchParams(location.search).get("shadowpool") || "128").replace(/[^0-9]/g, "") || "128";
const AUTOSAVE_S = (new URLSearchParams(location.search).get("autosave") || "30").replace(/[^0-9]/g, "") || "30";
if (!SAFE_MODE && !(await opfsWorks())) { SAFE_MODE = true; const t = setInterval(() => { if ((window.__BGUI__ || {}).window) { clearInterval(t); showAutosaveFail("no opfs"); } }, 1000); }
const AS = await autosaveSlot(); /* G13.5 */
/* R1a: after a killed tab the autosave of the last session opens by itself (banner "Obnoveno z HH:MM · Zahodit"). ?restore=ask = old popup,
 * ?restore=no = nothing. Automation (?auto=, __BARGS) keeps the popup so tests stay deterministic. */
/* "discard" comes from our own button only (sessionStorage, valid for one start), never from the address: a link must not drop work. */
let _restoreQ = new URLSearchParams(location.search).get("restore");
if (_restoreQ === "discard") _restoreQ = null;
if (sessionStorage.getItem("restore_once")) { _restoreQ = sessionStorage.getItem("restore_once"); sessionStorage.removeItem("restore_once"); }
/* O1c: the last automatic restore never got through 60 s (crash) → don't open the autosave again by itself, just offer it (banner). */
const RESTORE_CRASHED = localStorage.getItem("restoring") === "1" && _restoreQ !== "auto" && _restoreQ !== "ask";
const RESTORE_MODE = (() => { if (RESTORE_CRASHED) return "crashed"; const q = _restoreQ; return q === "no" || q === "ask" || q === "auto" || q === "discard" ? q : (new URLSearchParams(location.search).get("auto") || window.__BARGS ? "ask" : "auto"); })();
if (RESTORE_CRASHED) window.__RESTORE_CRASHED__ = true; /* the flag stays until the user answers the banner */
/* P0.5 (Lukáš 28. 11.): iPad 256 MB + 16 undo kroků (PC beze změny 300 MB / 32). ?undomem=N, ?undosteps=N přepíše. */
const _undoIpad = (navigator.maxTouchPoints > 1 && /Macintosh|iPad|iPhone|Android/.test(navigator.userAgent)) || new URLSearchParams(location.search).get("ipad") === "1";
const UNDO_MB = (new URLSearchParams(location.search).get("undomem") || (_undoIpad ? "256" : "300")).replace(/[^0-9]/g, "") || "300"; // ?undomem=N limit paměti undo v MB (0 = bez limitu)
const UNDO_STEPS = (new URLSearchParams(location.search).get("undosteps") || (_undoIpad ? "16" : "")).replace(/[^0-9]/g, "");
let RESET_PREFS = "0";
if (new URLSearchParams(location.search).get("resetprefs") === "1") {
  if (navigator.webdriver || confirm("Reset Blender's saved Preferences?")) RESET_PREFS = "1";
  const u = new URL(location.href); u.searchParams.delete("resetprefs"); history.replaceState(history.state, "", u.href);
} // ?resetprefs=1 smaže uložené Preferences
const EMU_NUMPAD = (new URLSearchParams(location.search).get("emunumpad") || _alLs("emu_numpad") || "").replace(/[^01]/g, ""); // T9f: ⚙ Keyboard without numpad
const UI_SCALE = (new URLSearchParams(location.search).get("uiscale") || "").replace(/[^0-9.]/g, ""); // ?uiscale=1.3 → větší UI pro prsty (uloží se do Preferences)
/* H7: Material Preview/Rendered crashes the iPad GPU process (790 MB textures, H6). iPad = touch + Macintosh/iPad UA
 * (iPadOS Safari sends a Mac UA). ?mp=1 opts out, ?ipad=1 forces the guard on (PC test). */
const _qp = new URLSearchParams(location.search);
/* I2: na iPadu je MP/EEVEE (lite profil) ZAPNUTÝ jako výchozí (soak 10 min PASS 30.10); ?mp=0 vrátí „MP Lite“ (Solid), ?ipad=1 vynutí iPad profil na PC. */
const _isIpadQ = _qp.get("ipad") === "1" || (_qp.get("ipad") !== "0" && navigator.maxTouchPoints > 1 && /Macintosh|iPad|iPhone|Android/.test(navigator.userAgent));
const MP_GUARD = (_isIpadQ && _qp.get("mp") === "0") ? "1" : "0";
/* H22b: EEVEE „lite“ profil pro MP na iPadu (výchozí) nebo na PC (?mplite=1): menší obrazovkové buffery, bez AA akumulace/GI/volumetrik/stínů. */
const MP_LITE = (_qp.get("mplite") === "1" || (_isIpadQ && _qp.get("mp") !== "0")) ? "1" : "0";
const MP_LITE_PX = (_qp.get("mppx") || "2").replace(/[^0-9]/g, "") || "2"; // ?mppx=1|2|4|8 = preview_pixel_size
const SHADOW_POOL_PY = `import bpy
from bpy.app.handlers import persistent
def _cap_pool():
    try:
        for sc in bpy.data.scenes: sc.eevee.shadow_pool_size = '${SHADOW_POOL}'
    except Exception as e: print('shadowpool', e)
_pool_orig = {}
def _pool_save_pre(*a):
    # G10 #25: the cap is for this device only, the saved file keeps the user's value
    for sc in bpy.data.scenes:
        if sc.session_uid in _pool_orig and sc.eevee.shadow_pool_size == '${SHADOW_POOL}': sc.eevee.shadow_pool_size = _pool_orig[sc.session_uid]
def _pool_save_post(*a):
    if _pool_orig: _cap_pool_opened()
def _cap_pool_opened():
    # iPad: soubor otevřený z disku nese 512 MB shadow pool (+384 MB) → zastropovat jen když je větší než cíl
    try:
        cap = int('${SHADOW_POOL}')
        for sc in bpy.data.scenes:
            if int(sc.eevee.shadow_pool_size) > cap:
                _pool_orig[sc.session_uid] = sc.eevee.shadow_pool_size
                sc.eevee.shadow_pool_size = '${SHADOW_POOL}'; print('SHADOWPOOL capped')
    except Exception as e: print('shadowpool', e)
@persistent
def _on_new(*a):
    _pool_orig.clear()
    if not bpy.data.filepath: _cap_pool()
    elif '${MP_GUARD}' == '1' and '${_qp.has("shadowpool") ? "1" : ""}' == '': _cap_pool_opened()
# Preferences: --factory-startup nečte userpref a na webu není „quit“, který by je uložil → UI scale, navigace,
# klávesové zkratky apod. se po každém načtení stránky ztrácely. Načíst při startu, ukládat při změně.
import os as _os
_UP = bpy.utils.user_resource('CONFIG') + '/userpref.blend'
try:
    if '${RESET_PREFS}' == '1' and _os.path.exists(_UP): _os.remove(_UP); print('USERPREF reset')
    if _os.path.exists(_UP): bpy.ops.wm.read_userpref(); print('USERPREF loaded')
except Exception as e: print('USERPREF load ERR', e)
try:
    if '${UI_SCALE}': bpy.context.preferences.view.ui_scale = max(0.5, min(3.0, float('${UI_SCALE}'))); print('UISCALE set ${UI_SCALE}', flush=True)
except Exception as e: print('UISCALE ERR', e)
try:
    if '${EMU_NUMPAD}': bpy.context.preferences.inputs.use_emulate_numpad = '${EMU_NUMPAD}' == '1'; print('EMUNUMPAD ${EMU_NUMPAD}', flush=True)
except Exception as e: print('EMUNUMPAD ERR', e)
# Undo paměť: každý undo krok s velkou změnou meshe drží plnou kopii (fuzz: halda 1→3,7 GB za 40 těžkých kroků).
# iPad to nepřežije → výchozí limit ${UNDO_MB} MB (Preferences ▸ System ▸ Undo Memory Limit; ?undomem=0 = bez limitu).
try:
    # 300 = náš dřívější výchozí (uložený v Preferences) → na iPadu ho přepsat na nový výchozí
    _ul = bpy.context.preferences.edit.undo_memory_limit
    if float('${UNDO_MB}') > 0 and (_ul == 0 or (_ul == 300 and int('${UNDO_MB}') != 300)): bpy.context.preferences.edit.undo_memory_limit = int(float('${UNDO_MB}'))
    # výchozí 32 kroků → na iPadu 16 (jen když uživatel počet nezměnil)
    if '${UNDO_STEPS}' and bpy.context.preferences.edit.undo_steps == 32: bpy.context.preferences.edit.undo_steps = int('${UNDO_STEPS}')
except Exception as e: print('UNDOMEM ERR', e)
# H7: na iPadu zatím Material Preview/Rendered shazuje GPU → místo toho Solid „MP Lite“ (H22a) + hláška (JS ji zachytí z WEB_MP_BLOCKED).
def _mp_lite_colors(*a):
    # H22g: Workbench kreslí barvu Viewport Display (diffuse_color), ne Base Color z uzlů → u výchozí šedé ji vezmi z Principled BSDF.
    try:
        for m in bpy.data.materials:
            if not m.use_nodes or not m.node_tree or tuple(round(c, 3) for c in m.diffuse_color) != (0.8, 0.8, 0.8, 1.0): continue
            bsdf = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if not bsdf: continue
            bc = bsdf.inputs['Base Color']
            if bc.is_linked: continue
            m.diffuse_color = tuple(bc.default_value)
            m.metallic = bsdf.inputs['Metallic'].default_value; m.roughness = bsdf.inputs['Roughness'].default_value
    except Exception as e: print('MPLITE_COLORS ERR', e)
def _mp_guard():
    try:
        for win in bpy.context.window_manager.windows:
            for a in win.screen.areas:
                if a.type == 'VIEW_3D':
                    for sp in a.spaces:
                        if sp.type == 'VIEW_3D' and sp.shading.type in {'MATERIAL', 'RENDERED'}:
                            _mp_lite_colors()
                            sh = sp.shading; sh.type = 'SOLID'
                            # H22a „MP Lite“: Workbench s texturami z materiálů, studiové světlo, bez EEVEE
                            sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_specular_highlight = True
                            sh.show_shadows = True; sh.show_cavity = True; sh.use_dof = False
                            print('WEB_MP_BLOCKED', flush=True)
    except Exception as e: print('MPGUARD ERR', e)
    return 0.5
if '${MP_GUARD}' == '1': bpy.app.timers.register(_mp_guard, first_interval=1.0, persistent=True)
# Add-ons packed with LZMA (LoopTools, Magic UV …): the web's Python has no lzma module, zipfile gets ours (web_lzma.py).
try: import lzma
except ImportError:
    import sys, types, zipfile
    sys.modules['lzma'] = zipfile.lzma = types.ModuleType('lzma'); exec(${JSON.stringify(WEB_LZMA)}, zipfile.lzma.__dict__)
# H24: bl_pkg (Extensions ▸ Install from Disk / Install) spouští blender_ext.py jako podproces → na webu OSError 138
# (emscripten nepodporuje procesy). Nahraď command_output_from_json_0 verzí, která CLI spustí V PROCESU a vrátí stejné zprávy.
def _bl_pkg_inproc(args, use_idle, *, python_args):
    import io, json, contextlib
    import bl_pkg.bl_extension_utils as U
    E = U._web_ext
    buf = io.StringIO(); code = 1
    import shutil
    _o_rename, _o_replace = _os.rename, _os.replace
    def _mv(src, dst, *a, _orig=_o_rename, **k):
        # OPFS (wasmfs) neumí přejmenovat adresář („Resource busy“) → zkopíruj a smaž.
        try: return _orig(src, dst, *a, **k)
        except OSError:
            if _os.path.isdir(src):
                shutil.copytree(src, dst); shutil.rmtree(src)
            else:
                shutil.copy2(src, dst); _os.remove(src)
    _os.rename = _os.replace = _mv
    try:
        with contextlib.redirect_stdout(buf):
            code = E.main([*args, '--output-type=JSON_0'])
    except SystemExit as e: code = e.code
    except BaseException as e:
        buf.write(json.dumps(['ERROR', 'blender_ext in-process: ' + repr(e)]) + chr(0))
    finally:
        _os.rename, _os.replace = _o_rename, _o_replace
    msgs = []
    for part in buf.getvalue().split(chr(0)):
        if part.strip():
            j = json.loads(part); msgs.append((j[0], j[1]))
    print('BL_PKG inproc', args[0] if args else '', 'exit', code, 'msgs', len(msgs), flush=True)
    for m in msgs: print('BL_PKG msg', str(m)[:130], flush=True)
    yield msgs
def _patch_bl_pkg():
    try:
        import importlib.util, sys as _sys
        import bl_pkg.bl_extension_utils as U
        if getattr(U, '_web_ext', None) is not None: return None
        path = _os.path.join(U.BASE_DIR, 'cli', 'blender_ext.py')
        spec = importlib.util.spec_from_file_location('blender_ext_inproc', path)
        mod = importlib.util.module_from_spec(spec); _sys.modules['blender_ext_inproc'] = mod; spec.loader.exec_module(mod)
        U._web_ext = mod; U.command_output_from_json_0 = _bl_pkg_inproc
        print('BL_PKG patched (in-process blender_ext)', flush=True)
        return None
    except ImportError: return 2.0
    except Exception as e:
        print('BL_PKG patch ERR', e, flush=True); return None
bpy.app.timers.register(_patch_bl_pkg, first_interval=1.0, persistent=True)
# H19: import operátory (File ▸ Import, Image ▸ Open, Append…) otevřou vnitřní file browser, který vidí jen wasm FS.
# Pokud takový browser vznikne, řekni stránce (WEB_FILE_IMPORT → tlačítko „Vybrat soubory z počítače“); stránka nahraje
# soubory do /uploads a zapíše /tmp/web_pick.txt (adresář + jména) → tady je nastavíme do file browseru.
_imp = {'seen': set()}
def _is_import_op(idn):
    # H23: SpaceFileBrowser.active_operator.bl_idname je ve tvaru 'IMAGE_OT_open' (ne 'image.open') → normalizuj.
    idn = idn.lower().replace('_ot_', '.')
    # H24: Preferences ▸ Add-ons/Extensions ▸ Install from Disk (extensions.package_install_files, preferences.addon_install,
    # theme/studiolight/app_template_install) je taky čtecí file browser → stejná lišta „Vybrat soubory z počítače“.
    # H42 (Lukáš 9.11.): seznam povolených operátorů pořád něco vynechal (Add ▸ Image ▸ Reference, ikonka složky u cesty
    # v poli = buttons.file_browse, sequencer strip_add, node.add_file…). Obráceně: KAŽDÝ souborový prohlížeč je "čtecí"
    # (ukáže lištu „Vybrat soubory ze zařízení“), KROMĚ těch, co ukládají. Zbytečná lišta nevadí, chybějící zablokuje uživatele.
    # H42a (17. 11., h42_win.sh): wm.recover_auto_save ČTE soubor (název obsahuje 'save'), sound.mixdown ZAPISUJE zvuk.
    if 'recover' in idn: return True
    if any(w in idn for w in ('export', 'save', 'render.', 'bake', 'write', 'screenshot', 'directory_browse', 'mixdown')):
        return False
    return True
_u3 = {'close': None}
def _u3_cleanup():
    # po file.execute zůstal Blenderův prohlížeč otevřený → zavřít (cancel), když tentýž areál po chvíli pořád existuje
    c = _u3['close']
    if not c: return
    for win in bpy.context.window_manager.windows:
        for a in win.screen.areas:
            if a.type == 'FILE_BROWSER' and a.as_pointer() == c[0]:
                _u3['close'] = (c[0], c[1] - 1)
                if c[1] <= 4:
                    try:
                        with bpy.context.temp_override(window=win, area=a, region=[r for r in a.regions if r.type == 'WINDOW'][0]):
                            try: bpy.ops.file.cancel()
                            except Exception: bpy.ops.screen.back_to_previous()
                        print('U3_CLOSED', flush=True)
                    except Exception as e: print('U3_CLOSE failed', e, flush=True)
                    _u3['close'] = None
                return
    _u3['close'] = None
_DIRECT_OK = ('image.open', 'object.empty_image_add', 'node.add_file', 'wm.obj_import', 'wm.stl_import', 'wm.ply_import', 'wm.usd_import',
              'wm.alembic_import', 'wm.collada_import', 'wm.fbx_import', 'wm.grease_pencil_import_svg', 'wm.spz_import', 'wm.otio_import', 'object.volume_import', 'image.replace', 'image.import_as_mesh_planes',
              'font.open', 'sound.open', 'sound.open_mono', 'text.open', 'clip.open', 'cachefile.open', 'sequencer.sound_strip_add', 'sequencer.image_strip_add', 'sequencer.movie_strip_add',
              'extensions.package_install_files', 'preferences.addon_install', 'preferences.theme_install', 'preferences.studiolight_install', 'preferences.app_template_install', 'preferences.keyconfig_import')
def _add_on_import(op): # operator of an add-on made with Blender's ImportHelper (Node Wrangler: Principled Texture Setup ...), not when it wants a folder
    from bpy_extras.io_utils import ImportHelper
    c = getattr(bpy.types, op.bl_idname, None); k = op.properties.bl_rna.properties
    return isinstance(c, type) and issubclass(c, ImportHelper) and ('files' in k or 'directory' not in k)
def _direct_ok(op): idn = op.bl_idname.lower().replace('_ot_', '.'); return idn in _DIRECT_OK or idn.startswith('import_') or _add_on_import(op) # not Append / Link (choose inside of the .blend), path fields (can be an output path)
def _same_kind(names, first): # the picked files that belong to the operator: all pictures (a texture set can be .png + .jpg + .exr), else the ones with the same extension
    x = lambda n: '.' + n.lower().rpartition('.')[2]; e = bpy.path.extensions_image; return [n for n in names if x(n) == x(first) or (x(n) in e and x(first) in e)]
# Several picked files: select them in the browser (it needs a moment to list the folder) and confirm. An operator for one file only runs once per file.
def _pick_many():
    m = _imp.get('many')
    if not m: return
    m['n'] += 1
    if m['n'] < 3: return
    for win in bpy.context.window_manager.windows:
        for a in win.screen.areas:
            sp = a.spaces.active
            if a.type != 'FILE_BROWSER' or sp.as_pointer() != m['sp'] or sp.active_operator is None: continue
            with bpy.context.temp_override(window=win, area=a, region=[r for r in a.regions if r.type == 'WINDOW'][0], space_data=sp):
                if m['files']:
                    sp.deselect_all()
                    for n in m['names']: sp.activate_file_by_relative_path(relative_path=n)
                    if len(bpy.context.selected_files) < len(m['names']) and m['n'] < 12: return
                _imp['many'] = None; print('U3_DIRECT ' + str(len(m['names'])) + ' files ' + str(bpy.ops.file.execute()), flush=True); _u3['close'] = (a.as_pointer(), 6)
            if not m['files']:
                mod, fn = m['op'].split('.')
                for n in m['names'][1:]:
                    try:
                        with bpy.context.temp_override(window=win): getattr(getattr(bpy.ops, mod), fn)('EXEC_DEFAULT', filepath=m['dir'] + n)
                    except Exception as e: print('U3_DIRECT failed', n, e, flush=True)
            return
    _imp['many'] = None
def _import_assist():
    try:
        _u3_cleanup(); _pick_many()
        cur = set()
        pick = None
        if _os.path.exists('/tmp/web_pick.txt'):
            pick = open('/tmp/web_pick.txt').read().split('\\n'); _os.remove('/tmp/web_pick.txt')
        for win in bpy.context.window_manager.windows:
            for a in win.screen.areas:
                if a.type != 'FILE_BROWSER': continue
                for sp in a.spaces:
                    if sp.type != 'FILE_BROWSER' or sp.active_operator is None or not _is_import_op(sp.active_operator.bl_idname): continue
                    key = sp.as_pointer(); cur.add(key)
                    if key not in _imp['seen']:
                        _imp['seen'].add(key)
                        # U4: + direct flag + filter (*.obj;*.mtl) → the page opens the system picker at once for direct ops
                        _fg = getattr(sp.params, 'filter_glob', '') or ''
                        print('WEB_FILE_IMPORT ' + sp.active_operator.bl_idname.lower().replace('_ot_', '.') + ' ' + ('1' if _direct_ok(sp.active_operator) else '0') + ' ' + _fg.replace(' ', ''), flush=True)
                    if pick and pick[0] == 'CANCEL':
                        # U4: the user cancelled the system picker → cancel Blender's browser too (like a desktop OS dialog)
                        # (an immediate file.cancel from a timer often leaves the browser up → also the U3 cleanup, next tick)
                        try:
                            with bpy.context.temp_override(window=win, area=a, region=[r for r in a.regions if r.type == 'WINDOW'][0]):
                                bpy.ops.file.cancel()
                        except Exception as e: print('U4_CANCEL failed', e, flush=True)
                        _u3['close'] = (a.as_pointer(), 4); print('U4_CANCELLED', flush=True)
                        continue
                    if pick and len(pick) > 1:
                        sp.params.directory = pick[0].encode(); sp.params.filename = pick[1]
                        print('WEB_FILE_IMPORT_PICKED ' + pick[0] + ' ' + str(len(pick) - 1), flush=True)
                        if len(pick) > 2 and pick[2] and _direct_ok(sp.active_operator):
                            # U3: rovnou spustit (jako tlačítko Import), uživatel nemusí v Blenderově prohlížeči klikat znovu
                            try:
                                reg = [r for r in a.regions if r.type == 'WINDOW'][0]
                                with bpy.context.temp_override(window=win, area=a, region=reg, space_data=sp):
                                    names = pick[2].split('\t')
                                    if len(names) > 1 and sp.active_operator.bl_idname.lower().replace('_ot_', '.') == 'image.open':
                                        op = sp.active_operator
                                        for n in names: bpy.data.images.load(pick[0] + n, check_existing=True)
                                        print('U3_DIRECT images ' + str(len(names)), flush=True)
                                        bpy.ops.file.cancel(); _u3['close'] = (a.as_pointer(), 6)
                                    elif len(same := _same_kind(names, pick[1])) > 1: # without .mtl, textures …
                                        _imp['many'] = {'sp': key, 'names': same, 'dir': pick[0], 'n': 0, 'op': sp.active_operator.bl_idname.lower().replace('_ot_', '.'), 'files': 'files' in sp.active_operator.properties.bl_rna.properties}
                                    else:
                                        r = bpy.ops.file.execute(); print('U3_DIRECT ' + str(r), flush=True); _u3['close'] = (a.as_pointer(), 6)
                            except Exception as e: print('U3_DIRECT failed', e, flush=True)
        if _imp['seen'] - cur:
            _imp['seen'] &= cur
            if not cur: print('WEB_FILE_IMPORT_END', flush=True)
    except Exception as e: print('IMPORT_ASSIST ERR', e)
    return 0.4
bpy.app.timers.register(_import_assist, first_interval=2.0, persistent=True)
# H20: export watcher — WASMFS obchází JS FS, proto Python hlídá adresáře a hlásí nové/změněné soubory (WEB_EXPORT <cesta>).
_ew = {'snap': None, 'pend': {}, 'render_t': 0.0}
import time as _time
@bpy.app.handlers.persistent
def _ew_render_evt(*a): _ew['render_t'] = _time.time()
def _busy(on): # the page keeps the screen of an iPad on
    if on != _ew.get('busy', False): _ew['busy'] = on; print('WEB_BUSY ' + str(int(on)), flush=True)
@bpy.app.handlers.persistent
def _busy_init(*a): _busy(True)
bpy.app.handlers.render_init.append(_busy_init)
for _h in (bpy.app.handlers.render_init, bpy.app.handlers.render_post, bpy.app.handlers.render_complete, bpy.app.handlers.render_cancel): _h.append(_ew_render_evt)
_EW_VIDEO = ('.mp4', '.avi', '.mkv', '.mov')
_EW_EXT = ('.obj', '.mtl', '.fbx', '.glb', '.gltf', '.bin', '.stl', '.ply', '.usd', '.usda', '.usdc', '.usdz', '.abc', '.dae', '.svg', '.x3d', '.wrl', '.png', '.jpg', '.jpeg', '.exr', '.tif', '.tiff', '.bmp', '.tga', '.hdr', '.webp', '.dds', '.mp4', '.avi', '.mkv', '.mov', '.wav', '.mp3', '.flac', '.ogg', '.pdf', '.json', '.csv', '.zip', '.vdb', '.bvh', '.blend')
def _ew_scan():
    out = {}
    for root, depth in (('/uploads', 3), ('/tmp', 4), ('/opfs/home', 2), ('/home', 2), (_os.getcwd(), 1)):
        stack = [(root, 0)]
        while stack:
            d, k = stack.pop()
            try: it = list(_os.scandir(d))
            except Exception: continue
            for e in it:
                try:
                    if e.is_dir(follow_symlinks=False):
                        if k + 1 < depth and e.name not in ('.config', '__pycache__', '.cache') and not e.path.startswith(('/tmp/blender_', '/tmp/webcopy')): stack.append((e.path, k + 1))
                    elif (e.name.lower().endswith(_EW_EXT) or (root in ('/opfs/home', '/home', '/uploads') and e.name.lower().endswith(('.py', '.txt', '.xml')))) and 'autosave' not in e.name and not e.name.endswith(('.blend1', '.blend@')) and e.name != 'quit.blend' and not e.name.startswith('copybuffer') and not (root == '/tmp' and k and e.name.lower().endswith(('.blend', '.zip', '.json'))):   # /tmp/websave/render/ = '//render/' of a file saved on an iPad
                        st = e.stat(); out[e.path] = (st.st_mtime_ns, st.st_size)
                except Exception: pass
    return out
def _export_watch():
    _busy(bpy.app.is_job_running('RENDER') or bpy.app.is_job_running('OBJECT_BAKE'))
    try:
        cur = _ew_scan()
        if _ew['snap'] is None: _ew['snap'] = cur; return 0.5
        rendering = bpy.app.is_job_running('RENDER') or _time.time() - _ew['render_t'] < 5.0   # V2: video se zapisuje po snímcích → nenabízet rozepsaný soubor
        for p, v in cur.items():
            if _ew['snap'].get(p) == v: continue
            if rendering and p.lower().endswith(_EW_VIDEO): _ew['pend'].pop(p, None); continue
            if _ew['pend'].get(p) == v:
                _ew['snap'][p] = v; del _ew['pend'][p]
                if v[1] > 0: print('WEB_EXPORT ' + p, flush=True)
            else: _ew['pend'][p] = v
        for p in list(_ew['snap']):
            if p not in cur: del _ew['snap'][p]
    except Exception as e: print('EXPORT_WATCH ERR', e)
    return 0.5
bpy.app.timers.register(_export_watch, first_interval=3.0, persistent=True)
def _save_prefs():
    try:
        if bpy.context.preferences.is_dirty: bpy.ops.wm.save_userpref(); print('USERPREF saved')
    except Exception as e: print('USERPREF save ERR', e)
    return 5.0
bpy.app.timers.register(_save_prefs, first_interval=10.0, persistent=True)
# Help ▸ Manual, odkazy v dialozích: webbrowser.open() na webu nic nedělá → pošli URL stránce (main.js scan → window.open).
import webbrowser as _wb, sys as _sys
class _WebBrowser(_wb.BaseBrowser):
    def open(self, url, new=0, autoraise=True):
        print('WEB_OPEN_URL ' + url); _sys.stdout.flush(); return True
_wb.register('blender-web', None, _WebBrowser('blender-web'), preferred=True)
_cap_pool()
bpy.app.handlers.load_post.append(_on_new)
# The iPad build has no Cycles, so nobody updated the Cycles settings of an old file, but the saved file says "5.3": the next desktop Blender then
# used its new defaults (samples 128 → 4096 …). Same rules as intern/cycles/blender/addon/version_update.py, for files from 2.79 on.
def _cy_props(id):
    p = id.bl_system_properties_get(do_create=True)
    if 'cycles' not in p: p['cycles'] = {}
    return p['cycles']
def _cy_ver(fp='', *_):
    v = tuple(bpy.data.version)
    if not fp or v > (5, 0, 77) or v < (2, 79, 0) or hasattr(bpy.types.Scene, 'cycles'): return
    try:
        for sc in bpy.data.scenes:
            if sc.library: continue
            c = _cy_props(sc); d = lambda k, x: k in c or c.__setitem__(k, x)
            if not c.get('use_auto_tile', True): c['use_auto_tile'] = True; c['tile_size'] = 8192
            if v <= (2, 79, 0): d('blur_glossy', 0.0); d('sample_clamp_indirect', 0.0)
            if v <= (2, 92, 4) and sc.render.engine == 'CYCLES':
                for vl in sc.view_layers:
                    g = _cy_props(vl); vl.use_pass_cryptomatte_object = bool(g.get('use_pass_crypto_object', False)); vl.use_pass_cryptomatte_material = bool(g.get('use_pass_crypto_material', False))
                    vl.use_pass_cryptomatte_asset = bool(g.get('use_pass_crypto_asset', False)); vl.pass_cryptomatte_depth = g.get('pass_crypto_depth', 6)
            if v <= (2, 93, 7) and sc.render.engine == 'CYCLES':
                for vl in sc.view_layers:
                    for o in _cy_props(vl).get('aovs', []):
                        n = o.get('name', 'AOV')
                        if n not in vl.aovs: x = vl.aovs.add(); x.name = n; x.type = 'COLOR' if o.get('type', 1) == 1 else 'VALUE'
            if v <= (2, 93, 16):
                x, y = c.get('ao_bounces', 0), c.get('ao_bounces_render', 0)
                if sc.render.use_simplify and (x or y): c['use_fast_gi'] = True; c['ao_bounces'] = x; c['ao_bounces_render'] = y
                else: c['ao_bounces'] = 1; c['ao_bounces_render'] = 1
            if v <= (3, 0, 25):
                d('samples', 128); d('preview_samples', 32)
                if 'use_adaptive_sampling' not in c: c['use_adaptive_sampling'] = False; c['use_preview_adaptive_sampling'] = False
                d('use_denoising', False); d('use_preview_denoising', False)
                if c.get('use_square_samples', False):
                    c['samples'] = c['samples'] ** 2; c['preview_samples'] = c['preview_samples'] ** 2; c['use_square_samples'] = False
                    for vl in sc.view_layers: vl.samples *= vl.samples
            if v <= (3, 5, 3): d('use_light_tree', False)
            if v <= (4, 2, 52): c['sampling_pattern'] = 1 # TABULATED_SOBOL
        for w in bpy.data.worlds:
            if not w.library and (v <= (2, 79, 4) or (2, 80, 0) <= v <= (2, 80, 18)):
                c = _cy_props(w)
                if 'sampling_method' not in c: c['sampling_method'] = 2 if c.get('sample_as_light', True) else 0
        for m in bpy.data.materials:
            if m.library or v > (3, 5, 3): continue
            c = _cy_props(m)
            if v <= (2, 79, 6) or (2, 80, 0) <= v <= (2, 80, 41):
                if c.get('displacement_method', -1) == -1: c['displacement_method'] = 0 if v <= (2, 79, 2) else 1
            if v <= (3, 5, 3) and not c.get('sample_as_light', True): c['emission_sampling'] = 0
    except Exception as e: print('CYCLES_VERSION ERR', e)
bpy.app.handlers.load_post.append(persistent(_cy_ver))
bpy.app.handlers.save_pre.append(persistent(_pool_save_pre)); bpy.app.handlers.save_post.append(persistent(_pool_save_post))
# B3k: lite platí i po File ▸ New / otevření souboru (persistent). Původní hodnoty si pamatuje a do .blend je při ukládání
# vrátí (save_pre), po uložení zase lite (save_post), takže soubor z iPadu má na PC svoje stíny / vzorky.
_ml_orig = {}
# H80 (12. 12.): taa_samples 1 → 16 (= desktop). With 1 EEVEE never accumulated → static MP kept dots + jagged edges on iPad.
# Measured (h80_taa_win): 16 redraws after a change, then idle (0 frames); GPU tex MB unchanged; noise vs 64 n40 1599 → 11.
def _ml_items(sc):
    return ((sc.render, 'render', 'preview_pixel_size', '${MP_LITE_PX}'), (sc.eevee, 'eevee', 'taa_samples', 16), (sc.eevee, 'eevee', 'use_shadows', False),
            (sc.eevee, 'eevee', 'use_raytracing', False), (sc.eevee, 'eevee', 'use_volumetric_shadows', False), (sc.eevee, 'eevee', 'use_gtao', False))
def _mp_lite_eevee(*a):
    if '${MP_LITE}' != '1': return
    ok = []
    for sc in bpy.data.scenes:
        for obj, grp, name, val in _ml_items(sc):
            try:
                if hasattr(obj, name):
                    k = (sc.session_uid, grp, name) # G10 #25: not sc.name, a renamed scene lost its values
                    if k not in _ml_orig: _ml_orig[k] = getattr(obj, name)
                    setattr(obj, name, val); ok.append(name)
            except Exception as e: print('MPLITE_EEVEE', name, e)
    print('MPLITE_EEVEE applied ' + ','.join(sorted(set(ok))), flush=True)
def _ml_load(*a):
    _ml_orig.clear(); _mp_lite_eevee()
def _ml_save_pre(*a):
    for sc in bpy.data.scenes:
        for obj, grp, name, val in _ml_items(sc):
            k = (sc.session_uid, grp, name)
            try:
                if k in _ml_orig and getattr(obj, name) == val: setattr(obj, name, _ml_orig[k])
            except Exception as e: print('MPLITE_EEVEE save', name, e)
_mp_lite_eevee()
if '${MP_LITE}' == '1':
    bpy.app.handlers.load_post.append(bpy.app.handlers.persistent(_ml_load))
    bpy.app.handlers.save_pre.append(bpy.app.handlers.persistent(_ml_save_pre))
    bpy.app.handlers.save_post.append(bpy.app.handlers.persistent(_mp_lite_eevee))
# Autosave: Blenderův vlastní autosave timer na webu nezapíše nic (ověřeno 3 min, 1 min interval) a /tmp je v paměti.
# iPad Safari zabíjí tab na pozadí → vlastní kopie do /opfs/home/_autosave.blend (viditelná v 📁), jen když je scéna změněná.
import os, time
_AS = '${AS.file}'
_AS_EVERY = float('${AUTOSAVE_S}')
_as = {'wait': _AS_EVERY, 'src': None, 'fail': 0}
_RESTORE = '${RESTORE_MODE}'
_AS_T = ${JSON.stringify(AS.times)}   # real times: WasmFS gives a file in the browser storage the time of this page load
_PREV = '/opfs/home/_autosave_prev.blend'
_PREV_OK = '/opfs/home/.autosave_prev_done'   # exists = the work in _PREV lives on in a newer autosave
if ${HAS_FSACCESS ? "False" : "True"}:   # a restored file has its old path: File ▸ Save must work (and download); with File System Access Ctrl+S asks for a place
    for _d in ('/tmp/websave', '/uploads'): os.makedirs(_d, exist_ok=True)
_as_old = []   # G13.4: autosaves nobody opened yet, newest first
def _as_time(p): return int(_AS_T.get(os.path.basename(p)) or os.path.getmtime(p))
def _as_name(t):
    while True:
        q = '/opfs/home/_autosave_old_' + time.strftime('%Y%m%d_%H%M%S', time.localtime(t)) + '.blend'
        if not os.path.exists(q): return q
        t += 1
def _as_rotate():
    dead = sorted((p for p in ${JSON.stringify(AS.dead)} if os.path.exists(p)), key=_as_time)
    # G10 #13: Discard = the previous autosave moves aside (still in 📁), so it is never offered again
    if _RESTORE == 'discard':
        for p in (_PREV, *dead[-1:]):
            if os.path.exists(p): os.replace(p, '/opfs/home/_autosave_discarded.blend'); print('AUTOSAVE discarded', p)
        dead = dead[:-1]
    if dead:
        # G13.4: work that was offered but not opened used to be overwritten here
        done = os.path.exists(_PREV_OK)
        for p in ([] if done or not os.path.exists(_PREV) else [_PREV]) + dead[:-1]:
            q = _as_name(_as_time(p)); os.replace(p, q); print('AUTOSAVE kept as', q)
        if done: os.remove(_PREV_OK)
        _AS_T[os.path.basename(_PREV)] = _as_time(dead[-1])
        os.replace(dead[-1], _PREV); print('AUTOSAVE previous session kept as ' + _PREV)
    _as_old[:] = sorted(('/opfs/home/' + f for f in os.listdir('/opfs/home') if f.startswith('_autosave_old_')), reverse=True)
    while len(_as_old) > 8: os.remove(_as_old.pop())
try: _as_rotate()
except Exception as e: print('AUTOSAVE rotate ERR', e)
_offer = {'tries': 0}
def _offer_restore():
    # Po pádu/zavření tabu nabídnout poslední autosave (popup v Blenderu, funguje i prstem).
    _offer['tries'] += 1
    try:
        wm = bpy.context.window_manager
        if not wm.windows:
            return 2.0 if _offer['tries'] < 30 else None
        if bpy.data.filepath or not os.path.exists(_PREV) or os.path.getsize(_PREV) < 1000: return None
        if os.path.exists(_PREV_OK): return None   # another tab opened it already
        if _RESTORE in ('no', 'discard'): return None
        if _RESTORE == 'crashed': print('RESTORE_CRASHED_OFFER', os.path.getsize(_PREV), flush=True); return None
        if bpy.data.is_dirty and any(len(w.modal_operators) for w in wm.windows): return 1.0
        if _RESTORE == 'auto' and not bpy.data.is_dirty:   # G13.7: something was made in the first seconds → ask (popup below)
            mt = _as_time(_PREV); print('RESTORE_AUTO', os.path.getsize(_PREV), flush=True)
            # G10 #11: recover (not open): the file keeps its original path, a never saved scene stays unsaved, so Ctrl+S
            # does not write into _autosave_prev.blend (the next start would overwrite that)
            bpy.ops.wm.recover_auto_save(filepath=_PREV)
            print('WEB_RESTORED', mt, flush=True); return None
        def _draw(self, ctx):
            self.layout.operator_context = 'EXEC_DEFAULT'
            op = self.layout.operator('wm.web_restore', text='Restore last work', icon='FILE_REFRESH')
            op.filepath = _PREV
            self.layout.label(text='File: _autosave_prev.blend (also in 📁)')
        print('RESTORE_OFFER', os.path.getsize(_PREV), flush=True)
        wm.popup_menu(_draw, title='Found unsaved work', icon='INFO')
    except Exception as e: print('RESTORE_OFFER ERR', e)
    return None
class WM_OT_web_restore(bpy.types.Operator):
    """Open an autosave. Unsaved work of the open scene is kept as another autosave (File menu)"""
    bl_idname = 'wm.web_restore'; bl_label = 'Restore autosave'
    filepath: bpy.props.StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    def execute(self, ctx):
        fp = self.filepath
        try:
            if bpy.data.is_dirty:
                _as_save(); q = _as_name(time.time()); os.replace(_AS, q); _as_old.insert(0, q); print('AUTOSAVE open scene kept as', q)
            if fp == _PREV and os.path.exists(_PREV_OK): os.remove(_PREV_OK)
        except Exception as e:
            self.report({'ERROR'}, 'Not opened, the open scene could not be kept: ' + str(e)); return {'CANCELLED'}
        bpy.ops.wm.recover_auto_save(filepath=fp)
        return {'FINISHED'}
bpy.utils.register_class(WM_OT_web_restore)
def _file_menu_restore(self, ctx):
    if os.path.exists(_PREV) and os.path.getsize(_PREV) > 1000:
        self.layout.separator()
        c = self.layout.column(); c.operator_context = 'EXEC_DEFAULT'
        c.operator('wm.web_restore', text='Restore last work (autosave)', icon='FILE_REFRESH').filepath = _PREV
        for p in _as_old:
            t = time.strptime(p[-21:-6], '%Y%m%d_%H%M%S')
            c.operator('wm.web_restore', text='Restore autosave from ' + time.strftime('%d %b %H:%M', t), icon='FILE_REFRESH').filepath = p
try: bpy.types.TOPBAR_MT_file.append(_file_menu_restore)
except Exception as e: print('RESTORE menu ERR', e)
bpy.app.timers.register(_offer_restore, first_interval=5.0, persistent=True)
def _as_write():
    # C++ treats this path as a recovery file: no thumbnail (H74c: must not render one), no .blend1, original path kept.
    # relative_remap off: '//' paths stay relative to the original file, not to /opfs/home.
    bpy.ops.wm.save_as_mainfile(filepath=_AS, copy=True, compress=True, relative_remap=False)
def _as_save():
    try:
        try: _as_write()
        except Exception:
            # G13.6: 2nd failure in a row, most likely no space → the oldest set-aside autosaves go (max 3), the current work is worth more
            if _as['fail'] != 1 or not _as_old: raise
            for i in range(3):
                os.remove(_as_old.pop())
                try: _as_write(); break
                except Exception:
                    if i == 2 or not _as_old: raise
    except Exception as e:
        _as['fail'] += 1
        if _as['fail'] == 2: print('WEB_AUTOSAVE_FAIL', str(e).replace(chr(10), ' '), flush=True)
        raise
    if _as['fail'] >= 2: print('WEB_AUTOSAVE_OK', flush=True)
    _as['fail'] = 0
    if _as['src'] == _PREV:
        with open(_PREV_OK, 'w') as f: f.write('1')
    _as['src'] = None
def _as_busy():
    # G10 #15: like desktop's autosave timer, not in the middle of a modal operator / render / bake (max 60 s, some modals never end)
    wm = bpy.context.window_manager
    if not (bpy.app.is_job_running('RENDER') or bpy.app.is_job_running('OBJECT_BAKE') or any(len(w.modal_operators) for w in wm.windows)):
        _as['busy'] = None; return False
    if not _as.get('busy'): _as['busy'] = time.time()
    return time.time() - _as['busy'] < 60.0
def _autosave():
    try:
        if bpy.data.is_dirty and bpy.context.window_manager.windows:
            if _as_busy(): return 2.0
            t = time.time()
            _as_save()
            dt = time.time() - t
            _as['wait'] = max(_AS_EVERY, min(dt * 20, 300.0)); _as['last'] = time.time()
            print('AUTOSAVE', os.path.getsize(_AS), round(dt, 2))
    except Exception as e: print('AUTOSAVE ERR', e)
    return 5.0 if _as['fail'] == 1 else _as['wait']
bpy.app.timers.register(_autosave, first_interval=_AS_EVERY, persistent=True)
# B3-POJISTKA: iPad padá typicky 0,2–2 s po přepnutí na Material Preview / jiný workspace (tvorba shaderů). msgbus zavolá
# uložení hned po přepnutí, ještě před vykreslením, takže se neztratí práce od posledního 30s autosave.
_as['last'] = 0.0
def _autosave_now(reason):
    try:
        if bpy.data.is_dirty and time.time() - _as['last'] > 3.0:
            t = time.time()
            _as_save()
            _as['last'] = time.time()
            print('AUTOSAVE', reason, os.path.getsize(_AS), round(_as['last'] - t, 2), flush=True)
    except Exception as e: print('AUTOSAVE ERR', reason, e)
# G10 #13: after a manual save the autosave would hold an OLDER state than the saved file (and a reload restores it) → refresh it.
# Saves under /uploads live in memory only → JS writes them to the opened file / downloads them.
def _as_after_save():
    try:
        if _as_busy(): return 2.0
        _as_save(); _as['last'] = time.time()
        print('AUTOSAVE after save', os.path.getsize(_AS), flush=True)
    except Exception as e: print('AUTOSAVE ERR after save', e)
    return None
def _on_saved(fp='', *_):
    fp = str(fp or bpy.data.filepath)
    if fp.startswith('/opfs/home/_autosave'): return
    if fp.startswith('/uploads/') and fp.lower().endswith('.blend'): print('WEB_SAVED_UPLOAD ' + fp, flush=True)
    elif fp.startswith('/tmp/websave/') or (fp.startswith('/mnt/') and fp.count('/') == 2): print('WEB_SAVED_MEM ' + fp, flush=True)
    if not bpy.app.timers.is_registered(_as_after_save): bpy.app.timers.register(_as_after_save, first_interval=1.0, persistent=True)
bpy.app.handlers.save_post.append(bpy.app.handlers.persistent(_on_saved))
def _mark_unsaved():
    try: bpy.ops.ed.undo_push(message='Restored autosave')
    except Exception as e: print('RESTORE mark ERR', e)
    return None
def _as_loaded(fp='', *_):
    # "Save" in the "Save changes?" dialog, then a new file: the refresh of the autosave would write the new scene over the saved one
    if bpy.app.timers.is_registered(_as_after_save): bpy.app.timers.unregister(_as_after_save)
    _as['wait'] = _AS_EVERY; _as['busy'] = None; _as['src'] = str(fp or '')
    # restored from the autosave = not in any file of the user yet → counts as unsaved (asks before leaving, gets autosaved)
    if str(fp or '').startswith('/opfs/home/_autosave'): bpy.app.timers.register(_mark_unsaved, first_interval=0.5)
bpy.app.handlers.load_post.append(bpy.app.handlers.persistent(_as_loaded))
# G10 #17: Blender's own quit.blend goes to /tmp (memory) → the quit banner's "unsaved work is in _autosave.blend" was not true
def _as_quit(*_):
    try:
        if bpy.data.is_dirty: _as_save(); print('AUTOSAVE quit', os.path.getsize(_AS), flush=True)
    except Exception as e: print('AUTOSAVE ERR quit', e)
bpy.app.handlers.exit_pre.append(bpy.app.handlers.persistent(_as_quit))
_as_owner = object()
def _as_subscribe(*_):
    bpy.msgbus.clear_by_owner(_as_owner)
    bpy.msgbus.subscribe_rna(key=(bpy.types.View3DShading, 'type'), owner=_as_owner, args=('shading',), notify=_autosave_now)
    bpy.msgbus.subscribe_rna(key=(bpy.types.Window, 'workspace'), owner=_as_owner, args=('workspace',), notify=_autosave_now)
# H52: kontrola UI fontu po startu (BLF měří text na CPU; nulová šířka = font se nenačetl → JS ukáže lištu).
def _font_probe():
    try:
        import blf
        w = blf.dimensions(0, 'Hello World')[0]
        print('WEB_FONT', 'OK' if w > 10 else 'BAD', round(w, 1), flush=True)
    except Exception as e: print('WEB_FONT ERR', e, flush=True)
    return None
bpy.app.timers.register(_font_probe, first_interval=12.0, persistent=True)
# G13.6: "Download a copy now" in the red bar of a failing autosave
def _web_copy():
    os.remove('/tmp/copy_req.txt'); os.makedirs('/tmp/webcopy', exist_ok=True)
    p = '/tmp/webcopy/' + (os.path.basename(bpy.data.filepath) or 'untitled.blend')
    bpy.ops.wm.save_as_mainfile(filepath=p, copy=True, relative_remap=False); print('WEB_COPY_READY ' + p, flush=True)
# M2: JS (ukazatel RAM, červená) napíše /tmp/autosave_req.txt → uložit hned.
def _autosave_req():
    try:
        # H53: červený ukazatel RAM zastaví přehrávání (soft body/cloth/částice cache roste ~24 B/vrchol/snímek)
        if os.path.exists('/tmp/mem_red.txt'):
            os.remove('/tmp/mem_red.txt')
            for w in bpy.context.window_manager.windows:
                if w.screen.is_animation_playing:
                    with bpy.context.temp_override(window=w, screen=w.screen): bpy.ops.screen.animation_cancel(restore_frame=False)
                    print('WEB_MEM_STOP playback stopped (RAM red)', flush=True)
        if os.path.exists('/tmp/copy_req.txt'): _web_copy()
        if os.path.exists('/tmp/restore_req.txt'):
            os.remove('/tmp/restore_req.txt'); mt = _as_time(_PREV); print('RESTORE_AUTO', os.path.getsize(_PREV), flush=True)
            try: bpy.ops.wm.web_restore(filepath=_PREV); print('WEB_RESTORED', mt, flush=True)
            except Exception as e: print('OPEN_REQ failed', str(e).replace(chr(10), ' ') + ' The autosave is still in the File menu (Restore last work).', flush=True)
            return 0.5
        # žádost zůstává, dokud není co uložit (scéna nezměněná = nic nehrozí ztratit)
        # G10 #6: 'hidden' = stránka šla na pozadí; ukládá se i uprostřed modalu (iPad může tab hned zabít)
        if os.path.exists('/tmp/autosave_req.txt') and bpy.data.is_dirty and bpy.context.window_manager.windows:
            with open('/tmp/autosave_req.txt') as f: why = f.read().strip() or 'mem-red'
            os.remove('/tmp/autosave_req.txt')
            _as['last'] = 0.0
            _autosave_now(why)
    except Exception as e: print('AUTOSAVE REQ ERR', e)
    return 0.5
bpy.app.timers.register(_autosave_req, first_interval=5.0, persistent=True)
# G13.1: a finished render is in no file and is_dirty stays False → tell JS (it does not reload by itself then). 'keep' = the page goes
# away for sure (the user tapped Update / closed this tab from another one) → write the render to the browser files first.
def _rr_save(p):
    # False = there is no render (there is no other way to ask: the Render Result image always exists, a viewport render has no handler)
    im = next((i for i in bpy.data.images if i.type == 'RENDER_RESULT'), None)
    r = bpy.context.scene.render; s = r.image_settings; old = (s.media_type, s.file_format) if r.is_movie_format else None
    try:
        if old: s.media_type = 'IMAGE'
        p += r.file_extension
        if im: im.save_render(p)
        return p if os.path.exists(p) and os.path.getsize(p) else None
    except Exception: return None
    finally:
        if old: s.media_type, s.file_format = old
def _keep_file(p, q):
    import shutil
    if not os.path.isfile(p): return
    while os.path.exists(q) and os.path.getsize(q) != os.path.getsize(p): q = '_'.join(os.path.splitext(q))   # another file of this name: a_.obj
    shutil.copyfile(p, q); print('WEB_KEPT', q, flush=True)
def _rr_check(keep):
    p = _rr_save('/tmp/_rr')
    if not p: return False
    try:
        if keep and _rr_check.kept != os.path.getsize(p):
            _keep_file(p, '/opfs/home/render_' + time.strftime('%Y%m%d_%H%M%S') + p[8:]); _rr_check.kept = os.path.getsize(p)
    finally: os.remove(p)
    return True
_rr_check.kept = None
# O1d: JS našel novou verzi a uživatel 2 s nic nedělá → když neběží modal operátor / render / přehrávání: uložit (je-li co) a říct JS.
def _upd_tick():
    try:
        if not os.path.exists('/tmp/upd_req.txt'): return 1.0
        wm = bpy.context.window_manager
        busy = (bpy.app.is_job_running('RENDER') or bpy.app.is_job_running('OBJECT_BAKE') or
                any(len(w.modal_operators) for w in wm.windows) or any(w.screen.is_animation_playing for w in wm.windows))
        if busy: return 1.0
        # an export that was just written is not on the page's list yet
        if _ew['pend'] or (_ew['snap'] is not None and any(_ew['snap'].get(p) != v for p, v in _ew_scan().items())): return 1.0
        with open('/tmp/upd_req.txt') as f: keep = f.read().strip().split(chr(10))
        os.remove('/tmp/upd_req.txt')
        st = 'clean'
        if bpy.data.is_dirty:
            try:
                _as_save(); _as['last'] = time.time(); st = 'saved'
                print('AUTOSAVE update', os.path.getsize(_AS), flush=True)
            except Exception as e: st = 'err'; print('AUTOSAVE ERR update', e, flush=True)
        try:
            if _rr_check(keep[0] == 'keep'): st += ' render'
            for p in keep[1:]: _keep_file(p, '/opfs/home/' + os.path.basename(p))
        except Exception as e: st = 'err ' + st; print('O1D keep ERR', e, flush=True)
        with open('/tmp/upd_state.txt', 'w') as f: f.write(st)
        print('O1D state', st, flush=True)
    except Exception as e: print('O1D ERR', e, flush=True)
    return 1.0
bpy.app.timers.register(_upd_tick, first_interval=5.0, persistent=True)
_as_subscribe()
bpy.app.handlers.load_post.append(bpy.app.handlers.persistent(_as_subscribe))`;
/* H22d: počet pthread workerů se čte při startu (link: PTHREAD_POOL_SIZE=Module.poolSize||32). Každý worker v Safari = vlastní JS VM
 * → iPad 8, jinde 32. Přepsat ?pool=N. */
const _isIpadUA = navigator.maxTouchPoints > 1 && /Macintosh|iPad|iPhone|Android/.test(navigator.userAgent);
/* S1b: obchvaty chyb WebKitu platí pro Safari na Macu i iPadu; _isIpadUA dál řídí jen paměťová opatření (lite, pool, bp, memwarn). */
const _isWebKit = _qp.get("webkit_sim") === "1" || /AppleWebKit/.test(navigator.userAgent) && !/Chrome|Chromium|CriOS|Edg|Firefox|FxiOS/.test(navigator.userAgent);
/* WEEKEND P0 (H50i): ?ipad=1 also gets the iPad pool (Mac Safari otherwise runs 48 workers, iPad 8 → Mac footprint ≠ iPad). */
const POOL_N = parseInt(_qp.get("pool") || (_isIpadUA || _qp.get("ipad") === "1" ? "8" : "32"), 10) || 32;
/* H29b: File ▸ Open of a single .blend skips Blender's file browser: JS writes the path to /tmp/open_req.txt, this timer
 * opens it; /tmp/dirty.txt tells JS whether the current scene has unsaved changes (JS asks before discarding). */
const OPEN_REQ_PY = `import bpy, os
_dirty = [None]
try:
    # C1: uložené uživatelské nastavení z doby před Cycles nemá add-on zapnutý
    if bpy.app.build_options.cycles and 'cycles' not in bpy.context.preferences.addons:
        import addon_utils; addon_utils.enable('cycles', default_set=True)
except Exception: pass
def _drop_media(fp, pos):
    # image, movie, .vdb: Blender's own drop operator finds the handler of the editor under the cursor. False = this editor has none.
    win = bpy.context.window_manager.windows[0]; x, y = pos[0] * win.width, (1 - pos[1]) * win.height
    for a in win.screen.areas:
        if not (a.x <= x < a.x + a.width and a.y <= y < a.y + a.height): continue
        with bpy.context.temp_override(window=win, area=a, region=next(r for r in a.regions if r.type == 'WINDOW')):
            d, n = os.path.split(fp); r = bpy.ops.wm.drop_import_file(directory=d + '/', files=[{'name': n}]); print('DROP_REQ', fp, a.type, r)
            return r == {'FINISHED'}
    return False
def _drop_one(fp, pos=None, alone=False):
    # H38: soubor přetažený na plátno (main.js): import jako FileHandlery desktopu, obrázky načíst
    ext = os.path.splitext(fp)[1].lower()
    imp = {'.obj': 'wm.obj_import', '.stl': 'wm.stl_import', '.ply': 'wm.ply_import', '.fbx': 'wm.fbx_import',
           '.glb': 'import_scene.gltf', '.gltf': 'import_scene.gltf', '.usd': 'wm.usd_import', '.usda': 'wm.usd_import',
           '.usdc': 'wm.usd_import', '.usdz': 'wm.usd_import', '.abc': 'wm.alembic_import', '.svg': 'import_curve.svg', '.bvh': 'import_anim.bvh', '.spz': 'wm.spz_import'}
    try:
        if ext in imp:
            mod, op = imp[ext].split('.'); r = getattr(getattr(bpy.ops, mod), op)(filepath=fp)
        elif pos and (ext in bpy.path.extensions_image or ext == '.vdb') and _drop_media(fp, pos): return
        elif ext in bpy.path.extensions_image:
            r = bpy.data.images.load(fp, check_existing=True).name
        elif ext == '.zip': # like desktop: the dialog that installs an add-on or extension, an error for any other .zip
            win = bpy.context.window_manager.windows[0]; a = max(win.screen.areas, key=lambda a: a.width * a.height)
            with bpy.context.temp_override(window=win, area=a, region=next(r for r in a.regions if r.type == 'WINDOW')): r = bpy.ops.extensions.package_install_files('INVOKE_DEFAULT', url=fp)
        elif alone: raise ValueError('unknown type')
        else:
            r = 'only uploaded to /uploads' # .mtl, .bin ... next to a model
        print('DROP_REQ', fp, r, flush=True)
    except Exception as e: print('DROP_REQ failed ' + fp + ' | ' + str(e).replace(chr(10), ' '), flush=True)
_pack_fail = {}
_MNT_GONE = '${HAS_FSACCESS ? "0" : "1"}' == '1'
def _pack_uploads():
    # H54: obrázek ze zařízení leží v /uploads (MEMFS, po reloadu/obnově autosave pryč) → zabalit do .blend, jinak je růžový
    # G10 #12: also UDIM, sounds, fonts and dropped folders where the browser cannot keep them (Safari: /mnt is gone after a reload);
    # not when the .blend itself is from that folder (a project keeps its external textures, like on desktop). 5 tries per file.
    mnt = '/'.join(bpy.data.filepath.split('/')[:3]) + '/' if bpy.data.filepath.startswith('/mnt/') else None
    for d in (*bpy.data.images, *bpy.data.sounds, *bpy.data.fonts):
        if d.library or not d.filepath or d.packed_file is not None: continue
        if isinstance(d, bpy.types.Image) and (d.source not in {'FILE', 'TILED'} or len(d.packed_files)): continue
        k = (d.session_uid, d.filepath)
        if _pack_fail.get(k, 0) >= 5: continue
        try: ap = bpy.path.abspath(d.filepath)
        except Exception: continue
        if not (ap.startswith('/uploads/') or (_MNT_GONE and ap.startswith('/mnt/') and not (mnt and ap.startswith(mnt)))): continue
        if isinstance(d, bpy.types.Image) and d.source == 'TILED': ap = ap.replace('<UDIM>', str(d.tiles[0].number))
        if not os.path.isfile(ap): continue
        _pack_fail[k] = _pack_fail.get(k, 0) + 1
        try: d.pack(); print('H54 packed', d.name)
        except Exception as e: print('H54 pack failed', d.name, e)
_up_sig = {}; _up_list = ['[]']
def _up_path(d): # absolute path of an image that came from the device, None = another one. A saved project keeps relative paths ('//../../uploads/x.png').
    if d.library or d.source != 'FILE' or not d.filepath: return None
    fp = os.path.normpath(bpy.path.abspath(d.filepath)); return fp if fp.startswith('/uploads/') else None
def _reload_uploads():
    # A picture picked again under the same name (painted further in another app): Blender keeps the image it has, on the desktop "Reload" helps,
    # here the file only changes when somebody picks it, so reload at once (packed: packs the new one). Not when it has unsaved painting.
    seen = {}; l = []
    for d in bpy.data.images:
        fp = _up_path(d)
        if not fp: continue
        try: st = os.stat(fp); sig = (st.st_mtime_ns, st.st_size)
        except OSError: sig = None
        k = (d.session_uid, fp); seen[k] = sig; l.append([fp, d.name])
        if sig and k in _up_sig and _up_sig[k] != sig and not d.is_dirty:
            try: d.reload(); print('WEB_RELOADED', d.name)
            except Exception as e: print('WEB_RELOADED failed', d.name, e)
    _up_sig.clear(); _up_sig.update(seen)
    from json import dumps; l = dumps(l)
    if l != _up_list[0]: _up_list[0] = l; print('WEB_UPIMG ' + l, flush=True) # the page asks before a picture of the same name replaces one of these
def _missing():
    # textures / libraries outside of the file that are not there (the page offers to open the whole folder)
    ex = lambda i: os.path.exists(bpy.path.abspath(i.filepath, library=i.library).replace('<UDIM>', '1001').replace('<UVTILE>', 'u1_v1'))
    try: return len([i for i in bpy.data.images if i.source in {'FILE', 'SEQUENCE', 'MOVIE', 'TILED'} and i.filepath and not i.packed_files and not ex(i)]) + len([i for i in bpy.data.libraries if not i.packed_file and not ex(i)])
    except Exception: return 0
def _open_tick():
    try:
        _reload_uploads(); _pack_uploads()
        d = '1' if bpy.data.is_dirty else '0'
        if d != _dirty[0]:
            _dirty[0] = d
            with open('/tmp/dirty.txt', 'w') as f: f.write(d)
        p = '/tmp/open_req.txt'
        if os.path.exists(p):
            with open(p) as f: fp = f.read().strip()
            os.remove(p)
            print('OPEN_REQ', fp)
            # like desktop File ▸ Open: "Allow Execution" for an earlier file does not count for this one
            bpy.ops.wm.open_mainfile(filepath=fp, use_scripts=bpy.context.preferences.filepaths.use_scripts_auto_execute)
            print('OPEN_DONE', fp, flush=True); print('OPEN_MISSING', _missing(), flush=True)
        p = '/tmp/drop_req.txt'
        if os.path.exists(p):
            with open(p) as f: fps = [x for x in f.read().split('\\n') if x]
            os.remove(p)
            pos = [float(x) for x in fps.pop(0)[1:].split(',')] if fps and fps[0].startswith('@') else None
            for fp in fps: _drop_one(fp, pos, len(fps) == 1)
    except Exception as e: print('OPEN_REQ failed', str(e).replace('\\n', ' '))
    return 0.3
bpy.app.timers.register(_open_tick, first_interval=1.0, persistent=True)
# 4. 12.: Safari/iPad Ctrl+S = stažení přes /tmp/websave (MEMFS) → po reloadu v Open Recent mrtvé položky; /mnt složky (Chrome) se po reloadu
# musí vybrat znovu. Při startu odstranit neexistující (= desktop File ▸ Open Recent ▸ Clear Recent Files List ▸ Items Not Found).
def _prune_recent():
    try: bpy.ops.wm.clear_recent_files(remove='MISSING')
    except Exception as e: print('RECENT prune failed', e)
    return None
bpy.app.timers.register(_prune_recent, first_interval=1.5)
# P0: CJK font se načítá líně (main.js loadCjkFont): požádat JS, po /tmp/cjk_ready.txt znovu načíst fonty UI. The web build has no UI languages
# (WITH_INTERNATIONAL=OFF) → ask when a name in the file is Chinese / Japanese / Korean, or when the font did not make it to the start (cjkLate).
_CJK_FONT = os.path.join(bpy.utils.system_resource('DATAFILES'), 'fonts', 'Noto Sans CJK Regular.woff2')
_cjk = {'asked': False, 'done': os.path.exists(_CJK_FONT), 'ready': False, 'tries': 0}
def _cjk_w():
    import blf
    blf.size(0, 20.0); return blf.dimensions(0, '日本語')[0]
# H62 cause = Blender bug (docs/UPSTREAM.md #14, desktop too): FreeType's character cache is keyed by the address of the font. A font whose face
# was evicted (more than 8 in use) is freed without clearing its entries, the next font at that address gets the old "no glyph" answers = squares.
# A new size opens the face again, then the unload clears them.
def _fonts_reload():
    import blf
    d = os.path.dirname(_CJK_FONT)
    for f in sorted(os.listdir(d)):
        p = os.path.join(d, f)
        if not f.endswith('.woff2') or f in ('Inter.woff2', 'DejaVuSansMono.woff2'): continue
        blf.size(blf.load(p), 33.0)
        for _ in range(3): blf.unload(p)
    blf.size(0, 33.0); blf.size(1, 33.0)
    v = bpy.context.preferences.view
    v.font_path_ui = v.font_path_ui  # update = BLF_cache_clear + reinit_font → BLF_load_font_stack najde nový soubor
bpy.app.driver_namespace['_web_fonts_reload'] = _fonts_reload  # for scripts/cjk_test.py
def _is_cjk(t):
    return not t.isascii() and any('\\u1100' <= c <= '\\u11ff' or '\\u2e80' <= c <= '\\u9fff' or '\\uac00' <= c <= '\\ud7af' or '\\uf900' <= c <= '\\ufaff' or '\\uff00' <= c <= '\\uffef' for c in t)
def _cjk_names():
    d, o = bpy.data, bpy.context.view_layer.objects.active
    lists = (d.objects, d.collections, d.materials, d.meshes, d.scenes, d.images, d.actions, d.node_groups, d.texts)
    m = o and o.active_material
    sig = (d.filepath, o and o.name, m and m.name, o.data.body if o and o.type == 'FONT' else '', *map(len, lists))
    if sig == _cjk.get('sig'): return False  # look through all names only when something changed
    _cjk['sig'] = sig
    return any(_is_cjk(t) for t in sig[:4] if t) or any(_is_cjk(i.name) for l in lists for i in l) or any(_is_cjk(c.body) for c in d.curves if hasattr(c, 'body'))
def _cjk_tick():
    try:
        if _cjk['done']: return None
        if not _cjk['asked'] and (${cjkLate ? "True" : "False"} or _cjk_names()):
            _cjk['asked'] = True; print('WEB_CJK_NEED', flush=True)
        if os.path.exists('/tmp/cjk_ready.txt'):
            os.remove('/tmp/cjk_ready.txt'); _cjk['ready'] = True; _cjk['w0'] = _cjk_w()
        if _cjk['ready']:
            _fonts_reload()
            _cjk['tries'] += 1
            # H62: the reload sometimes doesn't pick the new font up (width = tofu) → retry next tick (max 10×)
            if _cjk_w() != _cjk['w0'] or _cjk['tries'] >= 10:
                _cjk['done'] = True; print('WEB_CJK_LOADED', os.path.exists(_CJK_FONT), 'tries', _cjk['tries'], flush=True)
            else:
                # the font face came up without glyphs (its own width = tofu too): unload so the next reinit reopens it
                import blf; blf.unload(_CJK_FONT); print('WEB_CJK_RETRY', _cjk['tries'], flush=True)
                # H62: if that keeps failing, JS adds the same font under a 2nd name (fresh stack entry renders fine)
                if _cjk['tries'] == 3: print('WEB_CJK_ALT', flush=True)
        if os.path.exists('/tmp/cjk_alt.txt'):
            os.remove('/tmp/cjk_alt.txt'); print('WEB_CJK_ALTOK', flush=True)
    except Exception as e: print('WEB_CJK ERR', e, flush=True)
    return 1.0
bpy.app.timers.register(_cjk_tick, first_interval=2.0, persistent=True)
# P0: iPad (lean) build je bez Mantaflow → srozumitelná hláška místo „Built without Fluid modifier“ / tichého nic.
if not bpy.app.build_options.fluid:
    _FLUID_MSG = 'Fluid simulation is only in the full version (experimental)'
    def _fluid_draw(self, ctx):
        col = self.layout.column(align=True)
        col.label(text=_FLUID_MSG, icon='INFO')
        col.label(text='Turn it on on the launch screen: ⚙ Settings ▸ “Full version (experimental)”')
    try: bpy.types.PHYSICS_PT_fluid.draw = _fluid_draw
    except Exception as e: print('FLUID msg ERR', e)
    try:
        import bl_operators.object_quick_effects as _qe
        def _fluid_cancel(self, ctx):
            self.report({'ERROR'}, _FLUID_MSG); return {'CANCELLED'}
        _qe.QuickSmoke.execute = _fluid_cancel; _qe.QuickLiquid.execute = _fluid_cancel
    except Exception as e: print('FLUID quick ERR', e)`;
/* H30 sonda (jen s telemetrií): každá změna snap/proportional jde do logu s posledními klávesami v telemetrii; zjistí příčinu, až se to stane Lukášovi. */
const H30_PROBE_PY = `import bpy
_h30 = {'v': None}
def _h30_tick():
    try:
        ts = bpy.context.scene.tool_settings
        v = (ts.use_snap, ts.use_proportional_edit, ts.use_proportional_edit_objects, bpy.data.filepath)
        if v != _h30['v']:
            _h30['v'] = v; print('H30_STATE snap=%d prop=%d prop_obj=%d file=%s' % v, flush=True)
    except Exception: pass
    return 0.5
bpy.app.timers.register(_h30_tick, first_interval=1.0, persistent=True)`;
/* U2: credit + zdroje natively in Blender (GPL: source links stay reachable), no HTML over the canvas. L7: links lead to the commits of the running build (buildSrc). */
const creditPy = () => `import bpy
_WEB_LINKS = (
    ("About Blender Web (unofficial)", "https://github.com/GGlukyy/blender-wasm#readme"),
    ("Source code (GPL): blender-wasm ${buildSrc().page.slice(0, 10)}", "${srcUrl("blender-wasm", buildSrc().page)}"),
    ("itch.io: ggluki", "https://ggluki.itch.io/blender-web-unofficial-test"),
    ("Source code (GPL): Blender fork ${buildSrc().fork.slice(0, 10)}", "${srcUrl("blender", buildSrc().fork)}"),
    ("Licences", "${new URL("licenses/index.html", document.baseURI)}"),
    ("Based on HeyPuter/blender-wasm", "https://github.com/heyputer/blender-wasm"),
)
def _web_status(self, context):
    self.layout.operator("wm.url_open", text="Unofficial web port \u00b7 GGluki", emboss=False).url = "https://github.com/GGlukyy/blender-wasm"
class WM_OT_web_launcher(bpy.types.Operator):
    """Back to the launch screen (settings, auto-launch, clear data). Reloads the page"""
    bl_idname = "wm.web_launcher"
    bl_label = "Launcher & settings\u2026"
    def execute(self, context):
        print("WEB_LAUNCHER", flush=True)
        return {'FINISHED'}
bpy.utils.register_class(WM_OT_web_launcher)
def _web_help(self, context):
    self.layout.separator()
    self.layout.operator("wm.web_launcher", icon='HOME')
    for t, u in _WEB_LINKS:
        self.layout.operator("wm.url_open", text=t, icon='URL').url = u
bpy.types.STATUSBAR_HT_header.append(_web_status)
bpy.types.TOPBAR_MT_help.append(_web_help)`;
/* H50f (Lukáš 23. 11.): na iPadu výchozí 4 vlákna Blenderu (méně pthread workerů = méně paměti pro Jetsam); PC beze změny. ?threads=N přepíše, ?threads=0 = výchozí počet Blenderu. */
const THREADS_N = _qp.has("threads") ? (parseInt(_qp.get("threads"), 10) || 0) : (_isIpadUA || _qp.get("ipad") === "1" ? 4 : 0);
const _mcp = mcpConfig(_qp);
window.Module = {
  poolSize: POOL_N,
  arguments: ["--factory-startup", ...(THREADS_N > 0 ? ["-t", String(THREADS_N)] : []) /* H50e: ?threads=N omezí vlákna Blenderu (−15 MB/worker) */, "--python-expr", SHADOW_POOL_PY, "--python-expr", OPEN_REQ_PY, "--python-expr", creditPy(), ...autoArgs(), ...mcpPyArgs(_mcp), ...(telEnabled ? ["--python-expr", H30_PROBE_PY] : []), ...(window.__BARGS || [])],
  canvas,
  print: (t) => { log(t); scan(t); },
  printErr: (t) => { log("[err] " + t); scan(t); },
  instantiateWasm: (imports, cb) => {
    /* The 197 MB decompressed wasm is only needed to compile; drop it afterwards (M4: -197 MB on iPad). */
    WebAssembly.instantiate(wasmBytes, imports).then((o) => { wasmBytes = null; cb(o.instance, o.module); });
    return {};
  },
  preRun: [function () {
    try {
      if (!SAFE_MODE) ENV.BLENDER_WEB_OPFS = "1";
      ENV.HOME = SAFE_MODE ? "/tmp" : "/opfs/home";
      /* Assets are mounted zero-copy at /assets (provider backend), not
       * extracted to OPFS. BLENDER_SYSTEM_RESOURCES holds scripts/ + datafiles/;
       * BLENDER_SYSTEM_PYTHON expects <dir>/lib/python3.13. */
      ENV.BLENDER_SYSTEM_RESOURCES = "/assets/5.3";
      ENV.BLENDER_SYSTEM_PYTHON = "/assets";
      ENV.PYTHONHOME = "/assets";
      ENV.WGSL_SEED_URL = new URL("wgsl-cache.json", location.href).href; /* H22f: worker si relativní URL neumí složit */
      if (window.__CAPENV) for (const k in window.__CAPENV) ENV[k] = window.__CAPENV[k];
      ENV.WGPU_PERF = "1"; /* cheap; also feeds the memory guard */
      { const _q = new URLSearchParams(location.search), _tr = _q.get("track"); /* P7/P14: GPU counters + API timers only for telemetry / ?perf=1; ?track=0/1 to compare */
        if (_tr === "1" || (_tr !== "0" && (telEnabled || _q.get("perf") === "1"))) ENV.WGPU_TRACK = "1";
        if (_tr !== "0" && (ENV.WGPU_TRACK || navigator.webdriver)) ENV.WGPU_STATS = "1"; } /* stats line for every slow frame (tests read it) */
      /* P0: OIIO si výchozí thread pool vytvoří podle počtu jader (16 → 15 workerů) a až pak ho Blender zmenší na -t N;
       * workery emscriptenu ale zůstanou (každý = JS realm). S env je pool hned malý. */
      if (THREADS_N > 0) ENV.OPENIMAGEIO_THREADS = String(THREADS_N);
      { const _q = new URLSearchParams(location.search); /* T3: max 2 snímky v GPU frontě; iPad default zapnuto, ?bp=0 vypne, ?bp=1 zapne na PC */
        if (_q.get("bgpurge") === "0") ENV.WGPU_BG_PURGE = "0"; /* B3: A/B, bind groupy zničených textur zůstanou v cache */
        const _bp = _q.get("bp"); if (_bp === "1" || (_bp !== "0" && (_q.get("ipad") === "1" || _isIpadUA))) ENV.WGPU_BP = "1";
        /* R1 (RAM 4. 12.): EEVEE sphere probe atlas 1024² instead of 2048² on iPad (Probes + lookdev world copy −64 MB in MP); ?probe1k=0/1 */
        const _p1 = _q.get("probe1k"); if (_p1 === "1" || (_p1 !== "0" && (_q.get("ipad") === "1" || _isIpadUA))) ENV.BLENDER_WEB_PROBE_1K = "1";
        /* H74c (8. 12.): .blend thumbnail on save in Solid on iPad (in Material Preview it would start a 2nd EEVEE, ~+100 MB GPU while saving); ?thumbsolid=0/1 */
        const _ts = _q.get("thumbsolid"); if (_ts === "1" || (_ts !== "0" && (_q.get("ipad") === "1" || _isIpadUA))) ENV.BLENDER_WEB_THUMB_SOLID = "1"; }
      telEvent("flags", { bp: ENV.WGPU_BP || "0", mp_lite: MP_LITE, pool: POOL_N, ipad_ua: _isIpadUA }); /* D1: co se na zařízení opravdu zapnulo */
      if (new URLSearchParams(location.search).get("perf") === "1" && new URLSearchParams(location.search).get("reglog") === "1") ENV.WGPU_REGIONLOG = "1";
      if (new URLSearchParams(location.search).get("passlog") === "1") ENV.WGPU_PASSLOG = "1";
      if (new URLSearchParams(location.search).get("nocompute") === "1") ENV.WGPU_NO_COMPUTE = "1";
      { const _nd = new URLSearchParams(location.search).get("nodualsrc"); if (_nd === "1" || (_nd !== "0" && (_isIpadUA || _isWebKit || window.__noDualSrc))) ENV.WGPU_NO_DUALSRC = "1"; } /* H26-B: Safari neumí pipeline s dual-source blendem (GP kompozice) */
      console.log("WEB_FLAGS " + JSON.stringify({ nodualsrc: ENV.WGPU_NO_DUALSRC || "0", mp_lite: MP_LITE, pool: POOL_N, bp: ENV.WGPU_BP || "0", webkit: _isWebKit, ipad_ua: _isIpadUA }));
      { const _db = new URLSearchParams(location.search).get("depthbias"); if (_db === "1" || (_db !== "0" && (_isIpadUA || _isWebKit || new URLSearchParams(location.search).get("ipad") === "1"))) ENV.BLENDER_WEB_DEPTH_BIAS = "1"; } /* H82: dark dots, WebKit loses "depth equal" samples; ?depthbias=0/1 to compare */
      if (new URLSearchParams(location.search).get("compilelog") === "1") ENV.WGPU_LOG_COMPILE = "1";
      if (new URLSearchParams(location.search).get("drawlog") === "1") ENV.WGPU_LOG_DRAWS = "1";
      if (new URLSearchParams(location.search).get("iconprev") === "1") ENV.BLENDER_WEB_ICON_PREVIEWS = "1";
      { const _env = new URLSearchParams(location.search).get("env"); if (_env) for (const kv of _env.split(",")) { const [k, v] = kv.split("="); if (/^[A-Z0-9_]+$/.test(k)) ENV[k] = v ?? "1"; } } /* dev: ?env=WGPU_LOG_STENCIL=1,WGPU_LOG_DRAWS=1 */
    } catch (e) { log("preRun ENV: " + e); }

    /* Register the in-memory tar FsProvider for the WasmFS ProviderBackend
     * (demo/provider_backend.cpp + provider-fs.js). Its hooks run on the
     * runtime main thread and read Module.geckoProviders[mountId] here. The
     * mount itself is done in C (creator.cc) once the runtime is up, gated on
     * BLENDER_WEB_ASSET_PROVIDER — mirrors gecko's embed-init.cpp. mountId 0. */
    Module.geckoProviders = { 0: assetProvider };
    ENV.BLENDER_WEB_ASSET_PROVIDER = "1";

    /* WEEKEND P0 (H50i): the WGSL cache lives only in the Blender pthread (webgpu_shader.cc loads the seed there via
     * WGSL_SEED_URL and applies the WebKit 275010 override fix itself). The old main-thread copy (seed JSON + IndexedDB
     * rows) was never read and its PUT hook never reached from the worker → dropped (−4 MB JS strings on main). */
  }],
  onRuntimeInitialized: () => {
    autoStart(); showOpeningCrashed();
    startMcp(_mcp, canvas, log);
    window.__rtInit = true; /* telemetry heartbeat waits for this (calledRun is set BEFORE initRuntime) */
    /* Parent of the local-folder mount points (wm_open_mainfile also creates
     * it wasm-side; this covers sessions where the dialog never opened). */
    try { window.Module.FS.mkdir(MOUNT_ROOT); } catch (e) { /* exists */ }
    /* Tell the wasm side whether the File System Access API is available, so
     * Save can pick a folder (Chromium) or fall back to a blob download
     * (Firefox/Safari). */
    try {
      window.Module.ccall("blender_web_set_has_fsaccess", null, ["number"],
                          [HAS_FSACCESS ? 1 : 0]);
    } catch (e) { log("set_has_fsaccess: " + e); }
  },
  onAbort: (w) => {
    let st = ""; try { st = String(new Error().stack).slice(0, 1500); } catch (e) {}
    const ws = String(w), i = ws.indexOf(" @@STACK@@ ");
    telEvent("abort", { what: ws.slice(0, i < 0 ? 200 : Math.min(i, 200)), stack: i < 0 ? st : ws.slice(i + 11, i + 4011) });
    log("ABORT: " + w); if (window.__rtInit) showDied("abort " + w); else status("Failed to start: " + w);
  },
};

  /* H14: Safari fails pipelines with "Failed to evaluate override value". Never send it an
   * `override`: at pipeline creation, rewrite the module's WGSL so every override becomes a
   * `const` with the value from `constants` (or its default), and drop `constants`.
   * ?overrides=1 keeps the original path. */
  const ovrPatch = function () {
    /* S1 (Mac Safari 5.11.): Safari vynucuje i nové limity `max{Storage,}*In{Fragment,Vertex}Stage` (výchozí 8),
     * které emdawnwebgpu (WGPULimits) neumí poslat -> EEVEE shader s 9 SSBO = neplatná pipeline, MP nic nekreslí.
     * Doplň je do requiredLimits z adapteru. Ověřeno v konzoli na Macu: s tímhle MP kreslí. Běží i ve workerech. */
    /* A1 (VELKA_ZKOUSKA): ?webkit_sim=1 = omezení Safari v Chrome. Featury a limity adaptéru změřené na Macu a iPadu (telemetrie, 234 záznamů),
     * jen to, co je v Safari HORŠÍ než v Chrome. Neumí chyby překladu WebKitu (např. location(115)). Testovací přepínač &sim_nos1=1 vrátí chybu S1. */
    const simQ = globalThis.__PT_SEARCH || location.search;
    const sim = /[?&]webkit_sim=1/.test(simQ), simNoS1 = sim && /[?&]sim_nos1=1/.test(simQ);
    if (sim && globalThis.GPUAdapter && !GPUAdapter.prototype.__sim) {
      const A = GPUAdapter.prototype; A.__sim = true;
      const NO = new Set(["atomic-vec2u-min-max", "clip-distances", "dual-source-blending", "primitive-index", "subgroup-size-control", "subgroups",
                          "texture-component-swizzle", "texture-compression-unaligned", "texture-formats-tier2"]);
      const CAP = { maxBufferSize: 1073741824, maxStorageBufferBindingSize: 1073741824, maxColorAttachmentBytesPerSample: 64, maxSampledTexturesPerShaderStage: 44 };
      if (simNoS1) CAP.maxStorageBuffersPerShaderStage = 8; /* Dawn In*Stage nevynucuje, chyba S1 jde vyvolat jen přes limit na stage */
      /* H44 bisect switches: &sim_keep=feat1,feat2 keeps those features; &sim_nocap=limit1,limit2 drops those caps. */
      const _sk = (/[?&]sim_keep=([^&]*)/.exec(simQ) || [])[1], _sc = (/[?&]sim_nocap=([^&]*)/.exec(simQ) || [])[1];
      if (_sk) for (const f of _sk.split(",")) NO.delete(f);
      if (_sc) for (const k of _sc.split(",")) delete CAP[k];
      const fd = Object.getOwnPropertyDescriptor(A, "features"), ld = Object.getOwnPropertyDescriptor(A, "limits");
      Object.defineProperty(A, "features", { get() { return new Set([...fd.get.call(this)].filter((f) => !NO.has(f) && !f.startsWith("chromium-"))); } });
      Object.defineProperty(A, "limits", { get() { const l = ld.get.call(this), o = {}; for (const k in l) o[k] = k in CAP ? Math.min(l[k], CAP[k]) : l[k]; return o; } });
      console.log("WEBKIT_SIM on");
    }
    if (globalThis.GPUAdapter && !GPUAdapter.prototype.__s1) {
      const A = GPUAdapter.prototype, orig = A.requestDevice;
      A.__s1 = true;
      A.requestDevice = function (d) {
        d = Object.assign({}, d || {});
        const r = Object.assign({}, d.requiredLimits || {});
        for (const k of ["maxStorageBuffersInFragmentStage", "maxStorageBuffersInVertexStage",
                         "maxStorageTexturesInFragmentStage", "maxStorageTexturesInVertexStage"])
          if (k in this.limits && !(k in r)) r[k] = simNoS1 ? 8 : this.limits[k];
        d.requiredLimits = r;
        return orig.call(this, d);
      };
    }
    if (!globalThis.GPUDevice) return;
    const P = GPUDevice.prototype;
    const srcOf = new WeakMap(), specCache = new Map();
    /* dev: ?wgslsub=<file in demo/public> = [["text", "replacement"], ...] on every shader, to try a change without a build */
    const subFile = globalThis.__PT_BASE && (/[?&]wgslsub=([\w.-]+)/.exec(simQ) || [])[1];
    if (subFile) {
      const x = new XMLHttpRequest(); x.open("GET", new URL(subFile, globalThis.__PT_BASE), false); x.send(); const subs = JSON.parse(x.responseText), o = P.createShaderModule;
      P.createShaderModule = function (d) { let c = d.code; for (const [f, t] of subs) if (c.includes(f)) { c = c.replaceAll(f, t); console.log("WGSLSUB " + f.slice(0, 60)); } return o.call(this, { ...d, code: c }); };
    }
    /* Pipeline seed (24. 12.): the built-in EEVEE pipelines compile in the background a few seconds after the start (PC build, Chrome); the first
     * Material Preview in a cold browser froze for 6-8 s. The list is pipe-seed.json (scripts/pipe_seed_win.sh), the code comes from the shader seed.
     * Not in WebKit: it compiles inside the call, that would be many small stalls while somebody works. ?pipewarm=0 = off, ?piperec=1 = record. */
    const pipeRec = /[?&]piperec=1/.test(simQ), pipeWarm = globalThis.__PT_WARM && !sim && !pipeRec && !/[?&]pipewarm=0/.test(simQ);
    const warm = new Map(), codeOf = new WeakMap(), layoutOf = new WeakMap(); let warmCh = null, lastPipe = 0;
    const codeHash = (t) => { let a = 0x811c9dc5, b = 5381; for (let i = 0; i < t.length; i++) { const c = t.charCodeAt(i); a = Math.imul(a ^ c, 16777619); b = Math.imul(b, 33) ^ c; } return (a >>> 0).toString(36) + "." + (b >>> 0).toString(36) + "." + t.length; };
    const pipeKey = (d) => {
      const st = (x) => x ? { m: codeOf.get(x.module), e: x.entryPoint, c: x.constants, b: x.buffers, t: x.targets && Array.from(x.targets, (y) => y || null) } : 0;
      return JSON.stringify([d.label, layoutOf.get(d.layout), st(d.vertex), st(d.fragment), st(d.compute), d.primitive, d.depthStencil, d.multisample]);
    };
    if (pipeRec || pipeWarm) {
      const oBGL = P.createBindGroupLayout, oPL = P.createPipelineLayout, oCSM = P.createShaderModule;
      P.createBindGroupLayout = function (d) { const l = oBGL.call(this, d); layoutOf.set(l, JSON.stringify(Array.from(d.entries))); return l; };
      P.createPipelineLayout = function (d) { const l = oPL.call(this, d); layoutOf.set(l, Array.from(d.bindGroupLayouts, (g) => layoutOf.get(g))); return l; };
      const posted = new Set();
      P.createShaderModule = function (d) {
        const m = oCSM.call(this, d);
        if (d && typeof d.code === "string") {
          const h = codeHash(d.code); codeOf.set(m, h);
          if (pipeRec && !posted.has(h)) { posted.add(h); (warmCh || (warmCh = new BroadcastChannel("blender-piperec"))).postMessage({ code: h, text: d.code }); }
        }
        return m;
      };
    }
    /* Runs in the realm that draws (the Blender pthread). */
    const warmRun = async (dev) => {
      const t0 = performance.now(), seed = globalThis.__WGSL_CACHE__, base = globalThis.__PT_BASE;
      if (!seed || !base) return;
      const list = await (await fetch(new URL("pipe-seed.json", base))).json(), mods = new Map(), layouts = new Map(); let i = 0, ok = 0, miss = 0;
      const mod = (h) => {
        if (mods.has(h)) return mods.get(h);
        const c = list.codes[h]; let t = c && seed.get(c[0]);
        if (t !== undefined && c.length > 1) t = t.slice(0, c[1]) + c[3] + t.slice(c[1] + c[2]);
        const m = t !== undefined && codeHash(t) === h ? P.createShaderModule.call(dev, { code: t }) : null; mods.set(h, m); return m;
      };
      const layout = (l) => {
        const k = JSON.stringify(l);
        if (!layouts.has(k)) layouts.set(k, dev.createPipelineLayout({ bindGroupLayouts: l.map((g) => dev.createBindGroupLayout({ entries: JSON.parse(g) })) }));
        return layouts.get(k);
      };
      const next = async () => {
        while (i < list.pipes.length) {
          const key = list.pipes[i++]; if (warm.has(key)) continue;
          const [label, l, v, f, c, primitive, depthStencil, multisample] = JSON.parse(key);
          const st = (x) => { if (!x) return undefined; const m = mod(x.m); if (!m) throw 0; const r = { module: m, entryPoint: x.e }; if (x.c) r.constants = x.c; if (x.b) r.buffers = x.b; if (x.t) r.targets = x.t; return r; };
          try {
            const d = { label, layout: layout(l) }; if (c) d.compute = st(c); else { d.vertex = st(v); if (f) d.fragment = st(f); if (primitive) d.primitive = primitive; if (depthStencil) d.depthStencil = depthStencil; if (multisample) d.multisample = multisample; }
            for (const x of [d.vertex, d.fragment, d.compute]) specialize(dev, x);
            const pl = await (c ? origCPA : origRPA).call(dev, d); warm.set(key, pl); ok++;
          } catch (e) { miss++; }
        }
      };
      await Promise.all([next(), next(), next(), next()]);
      console.log("PIPE_WARM " + ok + " of " + list.pipes.length + " pipelines in " + Math.round(performance.now() - t0) + " ms, not usable: " + miss);
    };
    let warmTimer = 0;
    const warmHit = (dev, d) => {
      if (pipeRec) { if (!/^MA/.test(d.label || "")) (warmCh || (warmCh = new BroadcastChannel("blender-piperec"))).postMessage({ pipe: pipeKey(d) }); return null; }
      if (!pipeWarm) return null;
      lastPipe = performance.now();
      /* Starts when Blender made no new pipeline for 3 s. */
      if (!warmTimer) warmTimer = setInterval(() => { if (performance.now() - lastPipe > 3000) { clearInterval(warmTimer); warmRun(dev).catch((e) => console.log("PIPE_WARM failed " + e)); } }, 500);
      const w = warm.size ? warm.get(pipeKey(d)) : null;
      if (w) stats.warm = (stats.warm || 0) + 1;
      return w;
    };
    const codeIds = new Map(); /* P13: WGSL text -> id: specCache keys stay short (they used to copy the whole WGSL) */
    const stats = (globalThis.__OVR_STATS = { specialized: 0, leftover: 0, modules: 0, ovModules: 0, pipes: 0 });
    const rep = () => { if (stats.specialized <= 3 || stats.specialized % 100 === 0) console.log("OVR_SPEC " + JSON.stringify(stats)); };
    const origCSM = P.createShaderModule;
    /* G19 P1: a module with specialization constants is never used itself (specialize() makes the real one): the browser gets an empty one instead of
     * compiling and keeping both. ?lazymod=0 = off. ?dropmod=<s>: specialized modules are forgotten when no pipeline was made for s seconds. */
    const lazyMod = !/[?&]lazymod=0/.test(simQ), dropMod = +(/[?&]dropmod=(\d+)/.exec(simQ) || [])[1] || 0; let dropTimer = 0;
    P.createShaderModule = function (desc) {
      const ov = desc && typeof desc.code === "string" && /\boverride\b/.test(desc.code), m = origCSM.call(this, ov && lazyMod ? { label: desc.label, code: "const unused = 0;" } : desc);
      stats.modules++;
      if (ov) {
        let id = codeIds.get(desc.code); if (id === undefined) codeIds.set(desc.code, id = codeIds.size);
        srcOf.set(m, { desc, id }); stats.ovModules++;
      }
      /* H15b: Safari (tier1, no tier2) only allows read_write storage textures for r32float/r32uint/r32sint;
       * anything else voids the whole command buffer ("Storage texture layout not valid"). Flag it on every
       * browser so the PC tests catch it too (shading_test fails on this line). */
      if (desc && typeof desc.code === "string") {
        for (const x of desc.code.matchAll(/(\w+)\s*:\s*texture_storage_\w+<(\w+),\s*read_write>/g)) {
          if (!/^r32(float|uint|sint)$/.test(x[2])) console.log("WGPU_RW_STORAGE_BAD '" + (desc.label || "?") + "' var=" + x[1] + " fmt=" + x[2]);
        }
      }
      return m;
    };
    const lit = (t, v) => {
      if (t === "bool") return v ? "true" : "false";
      if (t === "u32") return String(v >>> 0);
      if (t === "i32") return String(v | 0);
      return Number.isInteger(v) ? v.toFixed(1) : String(v);
    };
    const specialize = (dev, stage) => {
      if (!stage) return;
      const src = srcOf.get(stage.module);
      if (!src) return;
      const desc = src.desc;
      const consts = stage.constants || {};
      const key = src.id + " " + JSON.stringify(consts);
      let mod = specCache.get(key);
      if (!mod) {
        const code = desc.code.replace(
          /(?:@id\((\d+)\)\s*)?override\s+(\w+)\s*:\s*(\w+)\s*(?:=\s*([^;]+))?;/g,
          (all, id, name, type, def) => {
            let v = consts[name];
            if (v === undefined && id !== undefined) v = consts[id];
            if (v !== undefined) return `const ${name} : ${type} = ${lit(type, v)};`;
            if (def !== undefined) return `const ${name} : ${type} = ${def.trim()};`;
            return all;
          });
        if (/\boverride\b/.test(code)) { stats.leftover++; if (sim) console.log("WEBKIT_SIM_BAD override zůstal: '" + (desc.label || "?") + "'"); }
        stats.specialized++;
        mod = origCSM.call(dev, { ...desc, code });
        specCache.set(key, mod);
        rep();
      }
      stage.module = mod;
      if (dropMod) { clearTimeout(dropTimer); dropTimer = setTimeout(() => { console.log("MOD_DROP " + specCache.size); specCache.clear(); if (globalThis.gc) globalThis.gc(); }, dropMod * 1000); }
      delete stage.constants;
    };
    const origRP = P.createRenderPipeline, origCP = P.createComputePipeline;
    /* H26: sparse colour slots arrive as `undefined` in fragment.targets; Safari throws "TypeError: Type error"
     * for that (Chrome accepts it) and the throw kills the render pthread inside the proxied call -> frozen
     * Blender. Spec says null. A throw must never escape: log it and return an invalid pipeline instead. */
    const failTest = /[?&]pipethrow=(\w+)/.exec(globalThis.__PT_SEARCH || location.search); /* test hook: "sparse" = act like Safari, "all" = always throw */
    let badMod = null;
    let noteCh = null; /* -> telemetry "gpuerr" record (visible in out/ipad even if the thread dies) */
    const note = (m) => { console.log("WGPU_NOTE " + m); try { (noteCh || (noteCh = new BroadcastChannel("blender-gpuerr"))).postMessage(m); } catch (_) {} };
    /* B3: stopa před každou pipeline. iPad může spadnout bez jediné chyby, tohle je pak poslední, co PC vidí. */
    const crumbOn = /[?&]tel=1/.test(globalThis.__PT_SEARCH || location.search);
    let crumbCh = null;
    const crumb = (d) => { try {
      const vb = ((d.vertex && d.vertex.buffers) || []).map((b) => b ? b.arrayStride + ":" + [...b.attributes].map((a) => a.shaderLocation + "=" + a.format).join(",") : "-").join("|");
      (crumbCh || (crumbCh = new BroadcastChannel("blender-pipe"))).postMessage({ label: d.label, vb, n: stats.pipes });
    } catch (_) {} };
    /* B3: kolik MB textur vzniklo a kolik se zničilo za celou relaci (živé počítadlo tex_mb tohle nevidí) */
    if (crumbOn) {
      const BPP = { rgba32float: 16, rg32float: 8, rgba16float: 8, "depth32float-stencil8": 8, r8unorm: 1, r8uint: 1, r8snorm: 1, rg8unorm: 2, r16float: 2, r16uint: 2, rg16float: 4 };
      const texMB = new WeakMap(), churn = { alloc: 0, freed: 0 };
      let churnCh = null;
      const post = () => { try { (churnCh || (churnCh = new BroadcastChannel("blender-churn"))).postMessage(churn); } catch (_) {} };
      const origCT = P.createTexture, TP = globalThis.GPUTexture && GPUTexture.prototype, origD = TP && TP.destroy;
      if (TP) {
        P.createTexture = function (d) {
          const t = origCT.call(this, d);
          const mb = t.width * t.height * t.depthOrArrayLayers * (BPP[t.format] || 4) * (t.mipLevelCount > 1 ? 1.33 : 1) / 1048576;
          texMB.set(t, mb); churn.alloc += mb; post();
          return t;
        };
        TP.destroy = function () {
          const mb = texMB.get(this);
          if (mb) { churn.freed += mb; texMB.delete(this); post(); }
          return origD.call(this);
        };
      }
    }
    /* RAM P0 (4. 12.): ?memtop=1 = živé GPU textury/buffery s labelem/velikostí/formátem + počty pipeline/bind group/modulů.
     * Čte scripts/ram_top_test.mjs přes globalThis.__MEMTOP__() v realmu, který volá WebGPU (Blender pthread). */
    if (/[?&]memtop=1/.test(globalThis.__PT_SEARCH || location.search) && globalThis.GPUTexture && !P.__memtop) {
      P.__memtop = true;
      const bpp = (f) => { f = String(f);
        if (/^(bc1|bc4|etc2-rgb8|etc2-rgb8a1|eac-r11)/.test(f)) return 0.5;
        if (/^(bc|etc2|eac|astc)/.test(f)) return 1;
        if (f === "depth32float-stencil8") return 8; if (f === "depth24plus-stencil8" || f === "depth24plus" || f === "depth32float") return 4;
        if (f === "depth16unorm") return 2; if (f === "stencil8") return 1;
        if (/^(rgb10a2|rg11b10|rgb9e5|bgra8|rgba8)/.test(f)) return 4;
        const m = /^(r|rg|rgba)(8|16|32)/.exec(f); return m ? m[1].length * (+m[2] / 8) : 4; };
      const live = new Map(); let nextId = 1; const cnt = { cpipes: 0, bindGroups: 0, bgLayouts: 0, samplers: 0, modules: 0, wgslBytes: 0 };
      const reg = new FinalizationRegistry((id) => live.delete(id));
      const track = (o, rec) => { const id = nextId++; rec.ref = new WeakRef(o); live.set(id, rec); reg.register(o, id); o.__mtid = id; };
      const untrack = (o) => { if (o.__mtid) { live.delete(o.__mtid); o.__mtid = 0; } };
      const ct = P.createTexture, cb = P.createBuffer, td = GPUTexture.prototype.destroy, bd = GPUBuffer.prototype.destroy;
      P.createTexture = function (d) {
        const t = ct.call(this, d);
        try { let px = 0; const D = t.dimension === "3d";
          for (let l = 0; l < t.mipLevelCount; l++) px += Math.max(1, t.width >> l) * Math.max(1, t.height >> l) * (D ? Math.max(1, t.depthOrArrayLayers >> l) : t.depthOrArrayLayers);
          track(t, { k: "tex", label: t.label || (d && d.label) || "", fmt: t.format, dim: t.width + "x" + t.height + "x" + t.depthOrArrayLayers + (t.mipLevelCount > 1 ? " m" + t.mipLevelCount : "") + (t.sampleCount > 1 ? " s" + t.sampleCount : ""),
                      bytes: px * bpp(t.format) * t.sampleCount, usage: t.usage }); } catch (_) {}
        return t;
      };
      P.createBuffer = function (d) {
        const b = cb.call(this, d);
        try { track(b, { k: "buf", label: b.label || (d && d.label) || "", fmt: "usage" + b.usage, dim: String(b.size), bytes: b.size, usage: b.usage }); } catch (_) {}
        return b;
      };
      GPUTexture.prototype.destroy = function () { untrack(this); return td.call(this); };
      GPUBuffer.prototype.destroy = function () { untrack(this); return bd.call(this); };
      for (const [fn, key] of [["createBindGroup", "bindGroups"], ["createBindGroupLayout", "bgLayouts"], ["createSampler", "samplers"]]) {
        const o = P[fn]; P[fn] = function (d) { cnt[key]++; return o.call(this, d); };
      }
      /* live (not yet garbage-collected) JS wrappers: bind groups and texture views — the soak's renderer growth suspects */
      cnt.bgLive = 0; cnt.viewLive = 0;
      const liveReg = new FinalizationRegistry((k) => { cnt[k]--; });
      { const o = P.createBindGroup; P.createBindGroup = function (d) { const r = o.call(this, d); cnt.bgLive++; liveReg.register(r, "bgLive"); return r; }; }
      { const o = GPUTexture.prototype.createView; GPUTexture.prototype.createView = function (d) { const r = o.call(this, d); cnt.viewLive++; liveReg.register(r, "viewLive"); return r; }; }
      const csm = P.createShaderModule;
      /* modules by identical WGSL (dupes = same code compiled twice) */
      const modCode = new Map(); cnt.modDup = 0;
      P.createShaderModule = function (d) { cnt.modules++; if (d && typeof d.code === "string") { cnt.wgslBytes += d.code.length;
        const n = (modCode.get(d.code) || 0) + 1; modCode.set(d.code, n); if (n > 1) cnt.modDup++; } return csm.call(this, d); };
      /* pipelines per label + identical descriptors (module identity + targets + depth + primitive + vertex layout) */
      const pipeLbl = new Map(), pipeKey = new Map(), modId = new WeakMap(); let nMod = 0; cnt.pipeDup = 0;
      const mid = (m) => { if (!m) return 0; let i = modId.get(m); if (!i) { i = ++nMod; modId.set(m, i); } return i; };
      globalThis.__MEMTOP_PIPE__ = (d, compute) => { try {
        const l = (compute ? "C:" : "") + String((d && d.label) || "?"); pipeLbl.set(l, (pipeLbl.get(l) || 0) + 1);
        const k = compute ? l + "|" + mid(d.compute && d.compute.module) + "|" + JSON.stringify(d.compute && d.compute.constants || {}) :
          l + "|" + mid(d.vertex && d.vertex.module) + "|" + mid(d.fragment && d.fragment.module) + "|" + JSON.stringify([d.vertex && d.vertex.constants, d.fragment && d.fragment.constants,
          d.fragment && d.fragment.targets, d.depthStencil, d.primitive, d.multisample, (d.vertex && d.vertex.buffers || []).map((b) => b && [b.arrayStride, b.stepMode, [...b.attributes]])]);
        const n = (pipeKey.get(k) || 0) + 1; pipeKey.set(k, n); if (n > 1) cnt.pipeDup++; } catch (_) {} };
      globalThis.__MEMTOP_PIPES__ = (n = 30) => JSON.stringify([...pipeLbl.entries()].sort((a, b) => b[1] - a[1]).slice(0, n));
      /* The Blender pthread rarely yields to its event loop -> CDP evaluate there times out. Push the report from inside GPU calls instead. */
      let lastPost = 0, ch = null;
      const tick = () => { const t = performance.now(); if (t - lastPost < 3000) return; lastPost = t;
        try { (ch || (ch = new BroadcastChannel("blender-memtop"))).postMessage(globalThis.__MEMTOP__(40)); } catch (_) {} };
      for (const fn of ["createBindGroup", "createBuffer", "createTexture", "createCommandEncoder"]) { const o = P[fn]; P[fn] = function (d) { const r = o.call(this, d); tick(); return r; }; }
      const qs = GPUQueue.prototype.submit; GPUQueue.prototype.submit = function (c) { const r = qs.call(this, c); tick(); return r; };
      globalThis.__MEMTOP__ = (n = 20) => {
        const all = []; for (const r of live.values()) if (r.ref.deref()) all.push(r);
        const tot = { tex: 0, buf: 0, ntex: 0, nbuf: 0 };
        const byLabel = new Map();
        for (const r of all) { tot[r.k] += r.bytes; tot["n" + r.k]++; const key = r.k + "|" + r.label + "|" + r.fmt + "|" + r.dim;
          const g = byLabel.get(key) || { k: r.k, label: r.label, fmt: r.fmt, dim: r.dim, n: 0, bytes: 0 }; g.n++; g.bytes += r.bytes; byLabel.set(key, g); }
        const top = [...byLabel.values()].sort((a, b) => b.bytes - a.bytes).slice(0, n).map((g) => ({ ...g, mb: +(g.bytes / 1048576).toFixed(2) }));
        return JSON.stringify({ tex_mb: +(tot.tex / 1048576).toFixed(1), buf_mb: +(tot.buf / 1048576).toFixed(1), ntex: tot.ntex, nbuf: tot.nbuf,
          pipes: stats.pipes, ...cnt, cpipes: stats.cpipes || 0, wgsl_mb: +(cnt.wgslBytes / 1048576).toFixed(1), specCache: specCache.size,
          pipeLabels: JSON.parse(globalThis.__MEMTOP_PIPES__(40)), top });
      };
    }
    /* G18 #10: one draw with an invalid pipeline drops the whole command buffer (black view). WebGPUContext::drop_bad_pipelines() asks for the count
     * at every frame and stops using the marked ones. */
    const bad = (pl) => { pl.__bad = true; globalThis.__badPipes = (globalThis.__badPipes | 0) + 1; return pl; };
    /* test hook ?pipethrow=internal: the driver refuses the grid of the 3D view (an invalid pipeline without a validation error) */
    const pipeInternal = (dev, d) => { if (!failTest || failTest[1] !== "internal" || !/grid/.test(d.label)) return null;
      dev.pushErrorScope("validation"); const pl = origRP.call(dev, { ...d, vertex: { ...d.vertex, entryPoint: "nope" } }); dev.popErrorScope(); if (!/[?&]pipeold=1/.test(globalThis.__PT_SEARCH || location.search)) pl.__fakeInternal = { message: "simulated internal error" }; return pl; };
    P.createRenderPipeline = function (d) {
      const w = warmHit(this, d); if (w) return w;
      stats.pipes++;
      if (globalThis.__MEMTOP_PIPE__) globalThis.__MEMTOP_PIPE__(d, false);
      try {
        if (crumbOn) crumb(d);
        specialize(this, d.vertex); specialize(this, d.fragment);
        const t = d.fragment && d.fragment.targets;
        if (t) {
          for (let i = 0; i < t.length; i++) {
            if (t[i] === undefined) {
              if (failTest && failTest[1] === "sparse") throw new TypeError("Type error (simulated sparse target)");
              t[i] = null; stats.sparse = (stats.sparse || 0) + 1;
              if (stats.sparse <= 10) note("PIPE_SPARSE '" + d.label + "' slot=" + i + " of " + t.length + " fmts=" + t.map((x) => x ? x.format : "null"));
            }
          }
        }
        if (failTest && failTest[1] === "all") throw new TypeError("Type error (simulated)");
        /* H26-C: name the shader whose pipeline Safari rejects (the plain gpuerr has no label) */
        const dev = this;
        dev.pushErrorScope("internal"); /* the driver refuses a valid pipeline: invalid object, but no validation error */
        dev.pushErrorScope("validation");
        const pl = pipeInternal(dev, d) || origRP.call(this, d);
        Promise.all([dev.popErrorScope(), dev.popErrorScope()]).then(([v, n]) => {
          const er = v || n || pl.__fakeInternal;
          if (er) bad(pl);
          if (er && (stats.pipeInvalid = (stats.pipeInvalid || 0) + 1) <= 10)
            note("PIPE_INVALID '" + d.label + "' tgts=" + (d.fragment && d.fragment.targets ? d.fragment.targets.map((x) => x ? x.format + (x.blend ? "+blend" : "") : "null") : "-") + " " + er.message.slice(0, 160));
        }, () => {});
        return pl;
      } catch (e) {
        stats.pipeThrown = (stats.pipeThrown || 0) + 1;
        console.log("WGPU_PIPE_THROW '" + (d && d.label) + "' " + e);
        if (stats.pipeThrown <= 10) note("PIPE_THROW '" + (d && d.label) + "' " + e);
        if (!badMod) badMod = origCSM.call(this, { code: "@vertex fn main() -> @builtin(position) vec4f { return vec4f(0); }" });
        return bad(origRP.call(this, { label: "invalid_after_throw", layout: "auto", vertex: { module: badMod, entryPoint: "nope" } }));
      }
    };
    /* Stage 6 (23. 12.): pipelines of materials in the viewport compile in the background (webgpu_async_pipeline.hh). Chrome compiles
     * them in parallel; WebKit (Safari 26, sim too) compiles inside the call and answers later: one at a time, Blender draws in between. */
    const origRPA = P.createRenderPipelineAsync, origCPA = P.createComputePipelineAsync, serial = sim || /AppleWebKit/.test(navigator.userAgent) && !/Chrome|Chromium|Edg|Firefox/.test(navigator.userAgent);
    const pq = [], pMax = +(new URLSearchParams(globalThis.__PT_SEARCH || location.search).get("pmax")) || 12, pSlow = +(/[?&]pipeslow=(\d+)/.exec(simQ) || [])[1] || 0; /* test hook: every pipeline takes so many ms more */ let pRun = 0;
    const pNext = () => {
      while (pq.length && pRun < (serial ? 1 : pMax)) {
        const q = pq.shift(); pRun++;
        const done = () => { pRun--; if (serial) setTimeout(pNext, 30); else pNext(); };
        let r;
        try {
          stats.pipes++; stats.async = (stats.async || 0) + 1;
          specialize(q.dev, q.d.vertex); specialize(q.dev, q.d.fragment); specialize(q.dev, q.d.compute);
          const t = q.d.fragment && q.d.fragment.targets;
          if (t) for (let i = 0; i < t.length; i++) if (t[i] === undefined) t[i] = null;
          if (failTest && failTest[1] === "all") throw new TypeError("Type error (simulated)");
          r = q.d.compute ? (sim ? Promise.resolve(origCP.call(q.dev, q.d)) : origCPA.call(q.dev, q.d)) : sim ? Promise.resolve(origRP.call(q.dev, q.d)) : origRPA.call(q.dev, q.d);
        } catch (e) { r = Promise.reject(e); }
        if (pSlow) r = r.then((pl) => new Promise((res) => setTimeout(() => res(pl), pSlow)));
        r.then((pl) => { q.res(pl); done(); }, (e) => { note("PIPE_ASYNC '" + q.d.label + "' " + String(e && e.message || e).slice(0, 160)); q.rej(typeof GPUPipelineError === "function" && !(e instanceof GPUPipelineError) ? new GPUPipelineError(String(e), { reason: "validation" }) : e); done(); });
      }
    };
    P.createRenderPipelineAsync = P.createComputePipelineAsync = function (d) { const w = warmHit(this, d); if (w) return Promise.resolve(w); return new Promise((res, rej) => { pq.push({ dev: this, d, res, rej }); pNext(); }); };
    P.createComputePipeline = function (d) {
      const w = warmHit(this, d); if (w) return w;
      stats.cpipes = (stats.cpipes || 0) + 1;
      if (globalThis.__MEMTOP_PIPE__) globalThis.__MEMTOP_PIPE__(d, true);
      specialize(this, d.compute);
      this.pushErrorScope("internal"); this.pushErrorScope("validation");
      const pl = origCP.call(this, d);
      Promise.all([this.popErrorScope(), this.popErrorScope()]).then(([v, n]) => { const er = v || n; if (er) { bad(pl); note("PIPE_INVALID '" + d.label + "' compute " + er.message.slice(0, 160)); } }, () => {});
      return pl;
    };
  };
  if (!new URLSearchParams(location.search).has("overrides")) {
    ovrPatch(); /* GPU calls run in a pthread worker: patch workers too */
    const OrigWorker = globalThis.Worker;
    globalThis.Worker = class extends OrigWorker {
      constructor(url, opts) {
        if (opts && String(opts.name).startsWith("em-pthread") && !opts.type) {
          const abs = new URL(String(url), location.href).href;
          url = URL.createObjectURL(new Blob(["globalThis.__PT_SEARCH=" + JSON.stringify(location.search) + ";globalThis.__PT_BASE=" + JSON.stringify(location.href) + ";globalThis.__PT_WARM=" + !!(manifest["pipe-seed.json"] && wasmName() === "blender-pc" && (navigator.deviceMemory || 8) >= 8) + ";(" + ovrPatch + ")();importScripts(" + JSON.stringify(abs) + ");"],
                                              { type: "text/javascript" }));
        }
        super(url, opts);
      }
    };
  }

  log("loading Blender…");
  const s = document.createElement("script");
  s.src = wasmName() + ".js" + (window.__BUILD_V__ ? "?v=" + window.__BUILD_V__ : ""); /* G15 #5: never the glue of another build from the HTTP cache */
  s.onerror = () => showFatalPanel(csen("Blender se nepodařilo načíst", "Blender could not be loaded"), csen("Zkontroluj připojení k internetu a načti stránku znovu.", "Check your internet connection and reload the page."), { label: csen("Načíst znovu", "Reload"), onclick: () => location.reload() });
  document.body.appendChild(s);
}

startBtn.onclick = () => { void start(); };
/* The button's enabled state is driven by refreshStartGate() (asset readiness +
 * GPU status + software-ack), not toggled unconditionally here. */
refreshStartGate();
