/* M0 telemetry: iPad -> dev server (/__telemetry -> out/ipad/tel_<date>.jsonl).
 * On with ?tel=1, or on the Vite dev server in a real browser (?tel=0 turns it off; automated tests keep it off, it perturbs timing). */
const q = new URLSearchParams(location.search).get("tel");
export const telEnabled = !(typeof __RELEASE__ !== "undefined" && __RELEASE__) && (q === "1" || (import.meta.env.DEV && q !== "0" && !navigator.webdriver));

const sid = Math.random().toString(36).slice(2, 8);
const t0 = performance.now();
const ring = (n) => { const a = []; return { push(x) { a.push(x); if (a.length > n) a.shift(); }, all: () => a.slice() }; };
const logs = ring(15), inputs = ring(12), events = [];
let perf = null, gmem = null, adapter = null, queue = [], churn = null;

const send = (o, beacon) => {
  o.sid = sid; o.t = Math.round(performance.now() - t0);
  const line = JSON.stringify(o) + "\n";
  if (beacon && navigator.sendBeacon) { navigator.sendBeacon("/__telemetry", line); return; }
  queue.push(line);
};
const flush = () => {
  if (!queue.length) return;
  const body = queue.join(""); queue = [];
  fetch("/__telemetry", { method: "POST", body, keepalive: true }).catch(() => {});
};

const rpRing = ring(6); let gpuerrs = 0;
/* H9-0: Safari validation messages (uncapturederror) -> own record with the last passes/logs, max 20 per session. */
let lastErr = "", lastErrT = 0;
const gpuErr = (msg) => {
  const n = performance.now(); if (msg === lastErr && n - lastErrT < 1000) return; lastErr = msg; lastErrT = n;
  if (gpuerrs++ < 20) send({ kind: "gpuerr", msg: String(msg).slice(0, 500), passes: rpRing.all(), logs: logs.all() }, true);
};
export function telLog(t) {
  if (!telEnabled) return;
  if (/^WGPU_RP/.test(t)) rpRing.push(String(t).slice(0, 160));
  if (t.startsWith("WGPU_UNCAPTURED")) gpuErr(t.slice(15).trim());
  if (!/^WGPU_(RP|FIRST|BATCH|FLUSH_WHY)/.test(t)) logs.push(String(t).slice(0, 200));
}
export function telEvent(kind, data) { if (telEnabled) send({ kind, ...data }, kind === "lost"); }
export function telAdapterLimits(a) {
  if (!telEnabled || adapter) return;
  adapter = true;
  const limits = {}; for (const k in a.limits) limits[k] = a.limits[k];
  send({ kind: "adapter", info: a.info ? { vendor: a.info.vendor, architecture: a.info.architecture, device: a.info.device, description: a.info.description } : null, limits, features: [...a.features],
    /* fb_dummy lever: memoryless shadow-raster dummy only if the browser knows TRANSIENT_ATTACHMENT */
    transient: typeof GPUTextureUsage !== "undefined" ? (GPUTextureUsage.TRANSIENT_ATTACHMENT | 0) : -1 });
}

export function installTelemetry() {
  if (!telEnabled) return;
  /* B3: nav = reload bez pagehide předchozí relace (prev_clean false) => Safari načetlo stránku samo po pádu procesu */
  let prev = null; try { prev = sessionStorage.getItem("tel_prev"); sessionStorage.setItem("tel_prev", sid); } catch (e) {}
  send({ kind: "start", url: location.search, dpr: devicePixelRatio, screen: [screen.width, screen.height], inner: [innerWidth, innerHeight], isolated: crossOriginIsolated, mem: navigator.deviceMemory || null,
    nav: (performance.getEntriesByType("navigation")[0] || {}).type, prev_sid: prev && prev.split(":")[0], prev_clean: !!prev && prev.endsWith(":bye") });
  try {
    new BroadcastChannel("blender-pipe").onmessage = (e) => send({ kind: "pipe", ...e.data }, true);
    new BroadcastChannel("blender-churn").onmessage = (e) => { churn = e.data; };
    new BroadcastChannel("blender-perf").onmessage = (e) => { perf = e.data; };
    new BroadcastChannel("blender-gpuerr").onmessage = (e) => gpuErr(e.data);
    new BroadcastChannel("blender-gpumem").onmessage = (e) => {
      gmem = e.data; window.__GPUMEM__ = gmem;
      if (gmem.lost_reason) send({ kind: "lost_detail", reason: gmem.lost_reason, msg: gmem.lost_message, gpu: gmem }, true);
    };
  } catch (e) {}
  /* Živý test: smyčka (AI na PC) píše instrukci do demo/public/ask.txt ("ASK: ..."), iPad ji ukáže v bance nahoře. Jen s ?tel=1. */
  try {
    const bar = document.createElement("div");
    bar.style.cssText = "position:fixed;top:0;left:0;right:0;z-index:99999;background:#d4a017;color:#000;font:600 15px system-ui;padding:6px 10px;display:none;pointer-events:none;text-align:center";
    document.body.appendChild(bar);
    let lastAsk = "";
    setInterval(async () => {
      try {
        const r = await fetch("/ask.txt?" + Date.now(), { cache: "no-store" });
        const t = r.ok ? (await r.text()).trim() : "";
        const msg = t.startsWith("ASK:") ? t.slice(4).trim() : "";
        if (msg !== lastAsk) { lastAsk = msg; bar.textContent = msg ? "🤖 " + msg : ""; bar.style.display = msg ? "block" : "none"; send({ kind: "ask_shown", msg: msg.slice(0, 200) }); }
      } catch (e) {}
    }, 3000);
  } catch (e) {}
  addEventListener("error", (e) => send({ kind: "error", msg: String(e.message).slice(0, 300), src: e.filename, line: e.lineno }));
  addEventListener("unhandledrejection", (e) => send({ kind: "rejection", msg: String(e.reason && (e.reason.stack || e.reason)).slice(0, 400) }));
  for (const ev of ["keydown", "pointerdown"]) {
    addEventListener(ev, (e) => inputs.push(Math.round(performance.now() - t0) + " " + ev + " " + (e.key || e.pointerType + ":" + e.button)), true);
  }
  /* Kolečko vs trackpad: GHOST dělá z každé wheel události celý zub zoomu. Velikosti deltaY ze Safari (Mac, iPad + trackpad)
   * rozhodnou, jestli sčítat malé kroky (max 1 záznam za 150 ms, ať ring nezaplaví). */
  let wLast = 0;
  addEventListener("wheel", (e) => { const n = performance.now(); if (n - wLast < 150) return; wLast = n;
    inputs.push(Math.round(n - t0) + " wheel dy=" + Math.round(e.deltaY * 10) / 10 + " dx=" + Math.round(e.deltaX * 10) / 10 + " m=" + e.deltaMode + (e.ctrlKey ? " ctrl" : "")); }, { capture: true, passive: true });
  /* D1: render-thread heartbeat (shared wasm memory, see gpu/webgpu/webgpu_heartbeat.hh). Read on the
   * main thread so it is still reported when the render pthread is frozen. */
  const PHASES = ["", "draw", "shader_module", "pipeline", "map_read", "submit", "present", "idle"];
  let hbPtr = 0, hbSeq = -1, hbSince = 0;
  const heartbeat = (o) => {
    const M = window.Module;
    /* Abort-safe: ccall before runtime init does abort() on the whole Module (cannot be caught) -> only after calledRun. */
    if (!M || !M.ccall || !window.__rtInit || !M.HEAPU8) return;
    if (!hbPtr) hbPtr = M.ccall("wgpu_hb_ptr", "number", [], []);
    if (!hbPtr) return;
    const buf = M.HEAPU8.buffer; /* HEAPU8 is exported; M.wasmMemory is not (touching it aborts) */
    const hb = new Uint32Array(buf, hbPtr, 8);
    const seq = Atomics.load(hb, 0), now = performance.now();
    if (seq !== hbSeq) { hbSeq = seq; hbSince = now; }
    o.rt_frame = Atomics.load(hb, 1); o.rt_phase = PHASES[Atomics.load(hb, 2)] || "?";
    o.rt_phase_ms = Math.round(now - hbSince); o.rt_malloc_mb = Math.round(Atomics.load(hb, 4) / 1048576);
    o.main_heap_mb = Math.round(buf.byteLength / 1048576);
  };
  const sample = () => {
    /* M3: build version in every sample (t = page uptime ms) → a Jetsam log can be matched to a build */
    const o = { kind: "sample", vis: document.visibilityState, ver: window.__BUILD_V__, logs: logs.all(), inputs: inputs.all() };
    if (perf) {
      o.fps = Math.round(1000 / perf.dt_avg_ms); o.ms = +perf.dt_avg_ms.toFixed(1); o.msmax = Math.round(perf.dt_max_ms);
      o.submits = perf.submits; o.passes = perf.passes; o.tex = perf.tex; o.tex_mb = perf.tex_mb;
      o.imm_bufs = perf.imm_bufs; o.imm_kb = perf.imm_kb; o.heap_mb = Math.round(perf.heap_mb); o.heap_used_mb = Math.round(perf.heap_used_mb);
    }
    if (gmem) o.gpu = gmem;
    if (churn) { o.tex_alloc_mb = Math.round(churn.alloc); o.tex_freed_mb = Math.round(churn.freed); }
    try { heartbeat(o); } catch (e) { o.rt_err = String(e).slice(0, 80); }
    if (performance.memory) { o.js_used_mb = Math.round(performance.memory.usedJSHeapSize / 1048576); o.js_total_mb = Math.round(performance.memory.totalJSHeapSize / 1048576); }
    /* D5b (JS část): „účetní“ součet toho, co alokujeme my. Jetsam − acct_mb = paměť Safari, kterou neovládáme. */
    const g = o.gpu || {};
    o.acct_mb = (o.main_heap_mb || o.heap_mb || 0) + (g.buf_mb || 0) + (g.tex_mb || o.tex_mb || 0) + (o.js_used_mb || 0);
    o.workers = +(new URLSearchParams(location.search).get("pool") || 0) || undefined;
    send(o);
  };
  setInterval(() => { try { sample(); } catch (e) { send({ kind: 'sample_err', msg: String(e && e.stack || e).slice(0, 300) }); } flush(); }, /[?&]mp=1/.test(location.search) ? 1000 : 2000); // H22e: v MP po 1 s, ať je před případným pádem co nejnovější vzorek
  addEventListener("pagehide", () => { try { sessionStorage.setItem("tel_prev", sid + ":bye"); } catch (e) {} });
  const bye = (why) => () => { sample(); send({ kind: why }, false); flush(); if (navigator.sendBeacon && queue.length === 0) navigator.sendBeacon("/__telemetry", JSON.stringify({ sid, kind: why + "_beacon", t: Math.round(performance.now() - t0) }) + "\n"); };
  addEventListener("pagehide", bye("pagehide"));
  document.addEventListener("visibilitychange", bye("visibility"));
}
