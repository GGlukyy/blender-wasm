// H78 (12. 12.): fresh profile, right after start switch workspaces quickly (default Layout → Texture Paint → Shading),
// count live WGSL translations (WGSL_MISS = seed miss) and Blender-thread stalls (gaps of a 50 ms Python timer).
// Output H78 ... lines + H78 PASS|FAIL (0 misses; stall < 2 s or covered by the "Kompiluji shadery / pracuje" note). Q = page query (default lean sim iPad). H78SEQ = comma list of workspaces (default
// "Texture Paint,Shading"; MP = Material Preview in the current 3D View), H78GAP_S = delay between switches (default 1.0 s).
const { chromium } = await import(process.env.PW || "playwright");
const Q = process.env.Q || "cycles=0&webkit_sim=1&ipad=1";
const SEQ = (process.env.H78SEQ || "Texture Paint,Shading").split(process.env.H78SEP || ",");
const GAP = +(process.env.H78GAP_S || 1.0);
const expr = `import bpy, os, sys, time
_t = [time.time(), 0.0]
def _tick():
    now = time.time(); g = now - _t[0]; _t[0] = now
    if g > 0.35: print('H78GAP %.2f' % g); sys.stdout.flush()
    if int(now) != int(now - g): print('H78TICK'); sys.stdout.flush()
    p = '/tmp/h78cmd'
    if os.path.exists(p):
        name = open(p).read().strip(); os.remove(p)
        w = bpy.context.window_manager.windows[0]
        if name.startswith('py:'):   # py:<code> timed exec (diagnostics)
            a = [a for a in w.screen.areas if a.type == 'VIEW_3D'][0]
            t = time.time()
            try:
                with bpy.context.temp_override(window=w, area=a, region=[r for r in a.regions if r.type == 'WINDOW'][0]):
                    exec(name[3:].replace(';;', chr(10)), {'bpy': bpy})
            except Exception as e: print('H78PYERR', e)
            print('H78PY %.2f s %s' % (time.time() - t, name[3:60])); sys.stdout.flush()
        elif name == 'MP':   # Material Preview in the current workspace's biggest 3D View
            [a for a in w.screen.areas if a.type == 'VIEW_3D'][0].spaces[0].shading.type = 'MATERIAL'
        else: w.workspace = bpy.data.workspaces[name]
        print('H78WS %s' % name); sys.stdout.flush()
    return 0.05
bpy.app.timers.register(_tick, first_interval=1.0)`;
/* H78PROFILE=<dir>: persistent browser profile (2nd run = warm browser caches: GPU shader cache, IDB WGSL rows) */
const launchArgs = { headless: false, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] };
let browser, ctx;
if (process.env.H78PROFILE) { ctx = await chromium.launchPersistentContext(process.env.H78PROFILE, { ...launchArgs, viewport: { width: 1400, height: 850 } }); browser = ctx; }
else { browser = await chromium.launch(launchArgs); ctx = await browser.newContext({ viewport: { width: 1400, height: 850 } }); }
const page = await ctx.newPage();
let nmiss = 0, gaps = [], seedLine = "", wsSeen = [], lastTick = 0;
const missKeys = [], exported = [];
const fs = await import("node:fs"); const await_fs = () => fs;
/* H78EXPORT=1: WGSL of misses → out/h78_export.json. H78ENV='{"K":"v"}' extra Blender env (e.g. WGPU_DUMP_GLSL_STDERR → out/h78_glsl_*.glsl). */
const capenv = Object.assign(process.env.H78EXPORT ? { WGPU_WGSL_EXPORT: "1" } : {}, JSON.parse(process.env.H78ENV || "{}"));
if (Object.keys(capenv).length) await page.addInitScript((c) => { window.__CAPENV = c; }, capenv);
let dump = null, ndump = 0;
page.on("console", (m) => { const t = m.text().replace(/^\[err\] /, "");
  if (dump) { if (t.startsWith("GLSL_DUMP_END")) { (await_fs()).writeFileSync(`out/h78_glsl_${ndump++}.glsl`, dump.join("\n")); dump = null; } else dump.push(t); return; }
  if (t.startsWith("GLSL_DUMP ")) { dump = [t]; return; }
  if (process.env.H78LOG && new RegExp(process.env.H78LOG).test(t)) console.log("H78LOG " + t.slice(0, 300));
  if (t.startsWith("WGSL_MISS ")) { nmiss++; missKeys.push(t.slice(10)); }
  else if (t.startsWith("WGSL_EXPORT ")) { const [k, v] = JSON.parse(t.slice(12)); nmiss++; missKeys.push(k); exported.push([k, v]); }
  else if (t.startsWith("WGSL seed")) seedLine = t;
  let i = t.indexOf("H78GAP "); if (i >= 0) gaps.push([Date.now(), +t.slice(i + 7)]);
  if (t.includes("H78TICK")) lastTick = Date.now();
  i = t.indexOf("H78WS "); if (i >= 0) wsSeen.push(t.slice(i + 6).trim());
  if (t.includes("H78PY ")) { console.log(t.slice(t.indexOf("H78PY "))); wsSeen.push("py"); } });
page.on("pageerror", (e) => console.log("PAGEERROR", String(e).slice(0, 200)));
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, expr);
await page.goto("http://localhost:5173/?stallnote=1&" + Q, { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
await page.getByRole("button", { name: /Launch Blender/ }).click();
for (let i = 0; i < 300; i++) { if ((await page.evaluate(() => window.__BGUI__ || {})).window) break; await new Promise(r => setTimeout(r, 1000)); }
const wait = (ms) => new Promise(r => setTimeout(r, ms));
await wait(5000); await page.keyboard.press("Escape"); await wait(1500);   /* close splash */
console.log("H78 " + (seedLine || "seed NOT loaded") + " boot_misses=" + nmiss);
/* H78PROF=1: CPU-profile every worker during the sequence, print top self-time functions of the busiest one. */
let prof = null;
if (process.env.H78PROF) {
  const cdp = await (ctx.browser() || browser).newBrowserCDPSession(); let id = 1; const pend = new Map();
  cdp.on("Target.receivedMessageFromTarget", (e) => { const m = JSON.parse(e.message); if (m.id && pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); } });
  const call = (sessionId, method, params = {}) => new Promise((res) => { const i = id++; pend.set(i, res);
    cdp.send("Target.sendMessageToTarget", { sessionId, message: JSON.stringify({ id: i, method, params }) }).catch((e) => res({ error: String(e) }));
    setTimeout(() => { if (pend.has(i)) { pend.delete(i); res({ error: "timeout" }); } }, 30000); });
  const sess = [];
  for (const t of (await cdp.send("Target.getTargets")).targetInfos.filter(t => t.type === "worker")) {
    const { sessionId } = await cdp.send("Target.attachToTarget", { targetId: t.targetId, flatten: false });
    await call(sessionId, "Profiler.enable"); await call(sessionId, "Profiler.setSamplingInterval", { interval: 1000 }); await call(sessionId, "Profiler.start");
    sess.push(sessionId);
  }
  prof = async () => { let best = null;
    for (const sid of sess) { const r = await call(sid, "Profiler.stop"); const p = r.result && r.result.profile; if (!p) continue;
      const byId = new Map(p.nodes.map(n => [n.id, n])), self = new Map(); let busy = 0;
      for (const sId of p.samples) { const n = byId.get(sId); const f = n.callFrame.functionName || "(anon)"; if (/^\((idle|program|garbage collector)\)$/.test(f) || /futex_wait|^wasm-to-js$/.test(f)) continue; busy++; self.set(f, (self.get(f) || 0) + 1); }
      const isMain = p.nodes.some(n => /WM_main|wm_event_do_handlers/.test(n.callFrame.functionName));
      if (!best || (isMain && !best.isMain) || (isMain === best.isMain && busy > best.busy)) best = { busy, self, p, byId, isMain }; }
    if (!best) return;
    console.log(`H78PROF busy_samples=${best.busy} main=${best.isMain}`);
    for (const [f, c] of [...best.self].sort((a, b) => b[1] - a[1]).slice(0, 30)) console.log(`H78PROF self ${c} ${f.slice(0, 120)}`);
    /* inclusive time: count each function once per sample stack */
    const parent = new Map(); for (const n of best.p.nodes) for (const c of (n.children || [])) parent.set(c, n.id);
    const incl = new Map();
    for (const sId of best.p.samples) { const seen = new Set(); for (let x = sId; x; x = parent.get(x)) { const f = best.byId.get(x).callFrame.functionName; if (f && !seen.has(f)) { seen.add(f); incl.set(f, (incl.get(f) || 0) + 1); } } }
    for (const [f, c] of [...incl].sort((a, b) => b[1] - a[1]).slice(0, 60)) console.log(`H78PROF incl ${c} ${f.slice(0, 120)}`);
  };
}
const m0 = nmiss, t0 = Date.now(); gaps = [];
let shown = 0; const shownPoll = setInterval(async () => { if (await page.evaluate(() => !!window.__COMPILE_SHOWN__).catch(() => false)) shown++; }, 250);
for (const ws of SEQ) {
  await page.evaluate((n) => window.Module.FS.writeFile("/tmp/h78cmd", n), ws);
  await wait(GAP * 1000);
}
/* settle: until no new miss and no new gap for 5 s WHILE Blender's 1 s heartbeat keeps coming (a stall prints its gap
 * only when it ends, so silence alone is not "settled"), max 120 s */
let last = [nmiss, gaps.length], quiet = 0;
for (let i = 0; i < 120 && quiet < 5; i++) { await wait(1000); const cur = [nmiss, gaps.length];
  quiet = cur[0] === last[0] && cur[1] === last[1] && Date.now() - lastTick < 1600 ? quiet + 1 : 0; last = cur; }
const settle = (Date.now() - t0) / 1000 - 5;
clearInterval(shownPoll);
if (prof) await prof();
const maxGap = Math.max(0, ...gaps.map(g => g[1])), sumGap = gaps.reduce((a, g) => a + g[1], 0);
console.log(`H78 seq=${SEQ.join(">")} seen=${wsSeen.join(">")} misses=${nmiss - m0} gaps=${gaps.length} max_gap=${maxGap.toFixed(2)}s sum_gap=${sumGap.toFixed(2)}s settle=${settle.toFixed(1)}s compile_note=${(shown / 4).toFixed(1)}s stalls_noted=${await page.evaluate(() => window.__STALLS__ || 0)}`);
if (process.env.H78KEYS) for (const k of missKeys) console.log("H78KEY " + k);
if (process.env.H78EXPORT) (await import("node:fs")).writeFileSync("out/h78_export.json", JSON.stringify(exported));
await page.screenshot({ path: "out/h78_end.png" });
/* A cold first Shading/MP/Rendered waits 5-8 s for the browser's own pipeline compile (0.5 s when cached) — can't be
 * removed here, but it must not look dead: a stall >= 2 s must be covered by the note (main.js stall watcher). */
const noted = await page.evaluate(() => window.__STALLS__ || 0);
const ok = wsSeen.length >= SEQ.length && nmiss - m0 === 0 && (maxGap < 2.0 || (noted > 0 && shown / 4 >= maxGap - 1.5));
console.log("H78 " + (ok ? "PASS" : "FAIL"));
await browser.close();
