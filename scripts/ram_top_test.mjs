// RAM P0 (4. 12.): GPU top-20 live textures/buffers + counts (via ?memtop=1 hook in main.js) and OS memory per Chrome process type,
// at Solid (UI up + secs) and after Material Preview (+secs). Env Q = extra query (default iPad profile), Arg1 = secs (default 30), Arg2 = top N.
// CYCLE=1: + Solid again (solid2) + MP again (mp2).
// Output: RAM <stage> {renderer/gpu private+WS MB, wasm heap}  MEMTOP <stage> {...top}  MEMROW <stage> <k> <mb> <n> <fmt> <dim> <label>
const { chromium } = await import(process.env.PW || "playwright");
const { execSync } = await import("node:child_process");
const secs = +(process.argv[2] || 30), N = +(process.argv[3] || 20);
const MP_AT = 75; /* s after Python start: Solid snapshot must happen before this */
const expr = `import bpy
def shade(t):
    for a in bpy.context.window_manager.windows[0].screen.areas:
        if a.type == 'VIEW_3D': a.spaces[0].shading.type = t
    print('RAMTOP_SHADE', t, flush=True)
    return None
# short polling timer + wall clock: long timer intervals do not fire on web (H70), 0.5 s repeats do
import time
_t0 = time.time()
_seq = [(${MP_AT}.0 + 70.0 * i, t) for i, t in enumerate(${process.env.CYCLE ? "['MATERIAL', 'SOLID', 'MATERIAL']" : "['MATERIAL']"})]
def _poll():
    while _seq and time.time() - _t0 >= _seq[0][0]:
        shade(_seq.pop(0)[1])
    if ${process.env.REDRAW ? 1 : 0}: [a.tag_redraw() for a in bpy.context.window_manager.windows[0].screen.areas if a.type == 'VIEW_3D'] # REDRAW=1: texture pool GC needs redraws
    return 0.5 if _seq else None
bpy.app.timers.register(_poll, first_interval=0.5)`;
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME,
  args: ["--js-flags=--expose-gc", "--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950", ...(process.env.CHROME_ARGS ? process.env.CHROME_ARGS.split(" ") : [])] });
const page = await (await browser.newContext({ viewport: { width: 1400, height: 850 } })).newPage();
const cdp = await browser.newBrowserCDPSession();
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, expr);
await page.addInitScript(() => { const m = new BroadcastChannel("blender-memtop"); m.onmessage = (e) => { window.__memtop = e.data; window.__memtop_t = Date.now(); }; });
await page.addInitScript(() => { const c = new BroadcastChannel("blender-perf"); c.onmessage = (e) => { if (e.data && e.data.heap_mb) window.__heap = e.data; }; });
let mpOn = 0; page.on("console", (m) => { const t = m.text(); if (/WGPU_SNAP_|WGPU_PROBE1K|PIPE_INVALID/.test(t)) console.log("SNAP " + t.slice(0, 120)); if (/WGPU_TEXCREATE/.test(t)) console.log("TEXC " + (mpOn ? "mp " : "pre ") + t.slice(0, 160)); if (/RAMTOP_SHADE MATERIAL/.test(t)) mpOn = Date.now(); if (/MEMTOP|Error|abort|WGPU_ENGINES|RAMTOP_SHADE/i.test(t) && !/WGPU_NOTE/.test(t)) console.log("CONSOLE " + t.slice(0, 200)); });
const wait = (ms) => new Promise(r => setTimeout(r, ms));
function osmem(pids) {
  const out = execSync(`powershell -NoProfile -Command "Get-Process -Id ${pids.join(",")} -ErrorAction SilentlyContinue | % { $_.Id.ToString() + ' ' + [int]($_.PrivateMemorySize64/1MB) + ' ' + [int]($_.WorkingSet64/1MB) }"`).toString();
  const r = {}; for (const l of out.split(/\r?\n/)) { const [id, priv, w] = l.trim().split(" "); if (id) r[id] = [+priv, +w]; } return r;
}
let id = 1; const pend = new Map();
cdp.on("Target.receivedMessageFromTarget", (e) => { const m = JSON.parse(e.message); if (m.id && pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); } });
const call = (sessionId, method, params = {}) => new Promise((res) => { const i = id++; pend.set(i, res);
  cdp.send("Target.sendMessageToTarget", { sessionId, message: JSON.stringify({ id: i, method, params }) }).catch((e) => res({ error: String(e) }));
  setTimeout(() => { if (pend.has(i)) { pend.delete(i); res({ error: "timeout" }); } }, 15000); });
async function snap(stage) {
  console.log("STEP snap " + stage);
  const info = (await cdp.send("SystemInfo.getProcessInfo")).processInfo; const m = osmem(info.map(p => p.id));
  const sum = {}; for (const p of info) if (m[p.id]) { const s = sum[p.type] ||= { priv: 0, ws: 0, n: 0 }; s.priv += m[p.id][0]; s.ws += m[p.id][1]; s.n++; }
  const h = await page.evaluate(() => window.__heap ? { heap_mb: Math.round(window.__heap.heap_mb), heap_used_mb: Math.round(window.__heap.heap_used_mb || 0), tex_mb: window.__heap.tex_mb } : null);
  const r = sum.renderer || {}, g = sum.gpu || sum.GPU || {}; if (stage === "solid") console.log("STEP types " + Object.keys(sum).join(","));
  console.log("RAM " + stage + " " + JSON.stringify({ renderer_priv: r.priv, renderer_ws: r.ws, gpu_priv: g.priv, gpu_ws: g.ws, total_priv: (r.priv || 0) + (g.priv || 0), ...h }));
  for (let i = 0; i < 6; i++) { await page.mouse.move(300 + i * 40, 300 + (i % 2) * 30); await wait(400); } /* redraws -> fresh report */
  const t1 = Date.now(); let top = null;
  while (Date.now() - t1 < 15000) { top = await page.evaluate((t) => window.__memtop && window.__memtop_t > t ? window.__memtop : null, t1 - 1000); if (top) break; await page.mouse.move(350 + Math.random() * 300, 350); await wait(500); }
  if (top) top = JSON.parse(top);
  if (!top) { console.log("MEMTOP " + stage + " none"); return; }
  const rows = top.top; delete top.top;
  console.log("MEMTOP " + stage + " " + JSON.stringify(top));
  for (const x of rows) console.log("MEMROW " + stage + " " + x.k + " " + x.mb.toFixed(2) + " n=" + x.n + " " + x.fmt + " " + x.dim + " '" + x.label + "'");
}
await page.goto("http://localhost:5173/?tel=1&memtop=1&" + (process.env.Q || "cycles=0&webkit_sim=1&ipad=1"), { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
for (let i = 0; i < 120 && !(await page.getByRole("button", { name: /Launch Blender/ }).isEnabled().catch(() => false)); i++) await wait(1000);
console.log("STEP launch");
await page.getByRole("button", { name: /Launch Blender/ }).click();
const t0 = Date.now();
for (let i = 0; i < 300; i++) { if ((await page.evaluate(() => window.__BGUI__ || {})).window) break; await wait(1000); }
console.log("STEP ui_up " + Math.round((Date.now() - t0) / 1000));
await wait(secs * 1000);
if (mpOn) console.log("WARN MP switched before Solid snapshot");
await snap("solid");
for (let i = 0; i < 200 && !mpOn; i++) await wait(1000);
await wait(secs * 1000);
await snap("mp");
if (process.env.CYCLE) { /* CYCLE=1: MP -> Solid -> MP (one-time vs per-entry GPU process growth) */
  /* Python timers only fire while input events arrive (H70) -> keep the mouse moving while waiting */
  const waitMoving = async (ms) => { const e = Date.now() + ms; let i = 0; while (Date.now() < e) { await page.mouse.move(400 + (i++ % 20) * 10, 420); await wait(500); } };
  const t2 = mpOn; let back = 0; page.on("console", (m) => { if (/RAMTOP_SHADE SOLID/.test(m.text())) back = Date.now(); });
  for (let i = 0; i < 120 && !back; i++) await waitMoving(1000);
  console.log("STEP solid2 seen=" + !!back);
  await waitMoving(secs * 1000); await page.screenshot({ path: "out/ramtop_solid2.png" }); await snap("solid2");
  for (let i = 0; i < 120 && mpOn === t2; i++) await waitMoving(1000);
  console.log("STEP mp2 seen=" + (mpOn !== t2));
  await waitMoving(secs * 1000); await snap("mp2");
}
console.log("DONE ui_s=" + Math.round((Date.now() - t0) / 1000) + " q=" + (process.env.Q || "ipad"));
await browser.close();
