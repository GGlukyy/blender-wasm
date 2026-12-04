// WEEKEND P0 (H50i): JS heap per realm (main + every worker) after Launch → Material Preview.
// Env Q = extra query. Arg1 = mp|solid|f12, Arg2 = seconds after UI up (default 30).
// Output: REALM lines (type, url tail, V8 used/total MB, WGSL cache entries/MB in that realm) + SUM line.
const { chromium } = await import(process.env.PW || "playwright");
const mode = process.argv[2] || "mp", secs = +(process.argv[3] || 30);
const expr = `import bpy
def shade(t):
    for a in bpy.context.window_manager.windows[0].screen.areas:
        if a.type == 'VIEW_3D': a.spaces[0].shading.type = t
    return None
${mode === "mp" ? "bpy.app.timers.register(lambda: shade('MATERIAL'), first_interval=8.0)" : ""}
${mode === "f12" ? "bpy.app.timers.register(lambda: (bpy.ops.render.render('INVOKE_DEFAULT'), None)[1], first_interval=8.0)" : ""}`;
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME,
  args: ["--js-flags=--expose-gc", "--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const page = await (await browser.newContext({ viewport: { width: 1400, height: 850 } })).newPage();
const cdp = await browser.newBrowserCDPSession();
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, expr);
let wmiss = 0; page.on("console", (m) => { if (/^WGSL_MISS/.test(m.text())) wmiss++; if (/WGSL seed loaded|P0JS/.test(m.text())) console.log("CONSOLE " + m.text().slice(0, 200)); });
const wait = (ms) => new Promise(r => setTimeout(r, ms));
await page.goto("http://localhost:5173/?tel=1" + (process.env.Q ? "&" + process.env.Q : ""), { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
for (let i = 0; i < 120 && !(await page.getByRole("button", { name: /Launch Blender/ }).isEnabled().catch(() => false)); i++) await wait(1000);
await page.getByRole("button", { name: /Launch Blender/ }).click();
for (let i = 0; i < 300; i++) { if ((await page.evaluate(() => window.__BGUI__ || {})).window) break; await wait(1000); }
await wait(secs * 1000);
// Old-style (non-flatten) target messaging: works from the browser-level session.
let id = 1; const pend = new Map();
cdp.on("Target.receivedMessageFromTarget", (e) => { const m = JSON.parse(e.message); if (m.id && pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); } });
const call = (sessionId, method, params = {}) => new Promise((res) => { const i = id++; pend.set(i, res);
  cdp.send("Target.sendMessageToTarget", { sessionId, message: JSON.stringify({ id: i, method, params }) }).catch((e) => res({ error: String(e) }));
  setTimeout(() => { if (pend.has(i)) { pend.delete(i); res({ error: "timeout" }); } }, 8000); });
const probe = `(() => { const m = globalThis.__WGSL_CACHE__; let b = 0; if (m) for (const v of m.values()) b += (v && v.length) || 0;
  return JSON.stringify({ wgsl_n: m ? m.size : -1, wgsl_mb: +(b / 1048576).toFixed(1), seedTried: !!globalThis.__WGSL_SEED_TRIED__,
    wgpuObjs: (globalThis.WebGPU && WebGPU.mgrShaderModule) ? "mgr" : (globalThis.WebGPU ? Object.keys(WebGPU).length : -1) }); })()`;
const targets = (await cdp.send("Target.getTargets")).targetInfos.filter(t => t.type === "worker" || (t.type === "page" && /localhost:5173/.test(t.url)));
let su = 0, st = 0;
for (const t of targets) {
  const { sessionId } = await cdp.send("Target.attachToTarget", { targetId: t.targetId, flatten: false });
  await call(sessionId, "HeapProfiler.collectGarbage");
  const h = await call(sessionId, "Runtime.getHeapUsage");
  const p = await call(sessionId, "Runtime.evaluate", { expression: probe, returnByValue: true });
  const used = h.result ? h.result.usedSize / 1048576 : NaN, tot = h.result ? h.result.totalSize / 1048576 : NaN;
  if (!isNaN(used)) { su += used; st += tot; }
  console.log("REALM " + t.type + " " + (t.url || "").split("/").pop().slice(0, 40) + " used=" + used.toFixed(1) + " total=" + tot.toFixed(1) +
    (h.result && h.result.backingStorageSize !== undefined ? " backing=" + (h.result.backingStorageSize / 1048576).toFixed(1) : "") +
    " " + (p.result && p.result.result ? p.result.result.value : JSON.stringify(p.error || p).slice(0, 120)));
  await cdp.send("Target.detachFromTarget", { sessionId }).catch(() => {});
}
console.log("SUM realms=" + targets.length + " used_mb=" + su.toFixed(0) + " total_mb=" + st.toFixed(0) + " q=" + (process.env.Q || "") + " mode=" + mode + " wgsl_runtime_translations=" + wmiss);
await browser.close();
