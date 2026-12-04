// RAM step 2 (Lukáš 4. 12. 15:05): leak/growth tracker. iPad profile, scripted real work loop for N minutes (Python timer, one action
// every 3 s: MP on/off, add/delete objects, subdivide+apply, edit-mode extrude, undo/redo, material edits, F12 once), sample every 30 s.
// Output: SOAK t_s,renderer_priv,gpu_priv,tex_mb,buf_mb,ntex,nbuf,bindGroups,heap_used_mb,js_main_mb ; SLOPE <cat> MB/min (samples after 2 min).
const { chromium } = await import(process.env.PW || "playwright");
const { execSync } = await import("node:child_process");
const MIN = +(process.argv[2] || 15);
const expr = `import bpy, sys
st = {'i': 0, 'f12': False}
def ctx():
    w = bpy.context.window_manager.windows[0]
    a = next(a for a in w.screen.areas if a.type == 'VIEW_3D')
    return dict(window=w, area=a, region=next(r for r in a.regions if r.type == 'WINDOW'))
def shade(t):
    for a in bpy.context.window_manager.windows[0].screen.areas:
        if a.type == 'VIEW_3D': a.spaces[0].shading.type = t
def mode(m):
    with bpy.context.temp_override(**ctx()):
        if bpy.context.object and bpy.context.object.mode != m: bpy.ops.object.mode_set(mode=m)
def act(i):
    k = i % 12
    with bpy.context.temp_override(**ctx()):
        if k == 0: shade('MATERIAL')
        elif k == 1: bpy.ops.mesh.primitive_monkey_add(location=((i % 7) - 3, (i % 5) - 2, 0))
        elif k == 2:
            o = bpy.context.object; m = o.modifiers.new('S', 'SUBSURF'); m.levels = 2; bpy.ops.object.modifier_apply(modifier='S')
        elif k == 3:
            m = bpy.data.materials.new('M%d' % i); m.use_nodes = True
            b = m.node_tree.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value = ((i * 37 % 100) / 100, 0.3, 0.6, 1)
            bpy.context.object.data.materials.append(m)
        elif k == 4:
            mode('EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.extrude_region_shrink_fatten(TRANSFORM_OT_shrink_fatten={'value': 0.05}); mode('OBJECT')
        elif k in (5, 6, 7):
            with bpy.context.temp_override(window=bpy.context.window_manager.windows[0]):
                (bpy.ops.ed.redo if k == 7 else bpy.ops.ed.undo)()
        elif k == 8: shade('SOLID')
        elif k == 9: bpy.ops.view3d.view_orbit(angle=0.3, type='ORBITRIGHT')
        elif k == 10:
            obs = [o for o in bpy.data.objects if o.name.startswith('Suzanne')]
            if len(obs) > 3:
                bpy.ops.object.select_all(action='DESELECT')
                for o in obs[:-2]: o.select_set(True)
                bpy.ops.object.delete(); bpy.ops.outliner.orphans_purge(do_recursive=True)
        elif k == 11 and not st['f12']:
            st['f12'] = True; bpy.ops.render.render(); print('SOAKPY f12 done', flush=True)
def tick():
    try:
        act(st['i'])
    except Exception as e:
        print('SOAKPY err', st['i'] % 12, str(e)[:120], flush=True)
    st['i'] += 1
    if st['i'] % 60 == 0: print('SOAKPY actions', st['i'], flush=True)
    return 3.0
bpy.app.timers.register(tick, first_interval=20.0)`;
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME,
  args: ["--js-flags=--expose-gc", "--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const page = await (await browser.newContext({ viewport: { width: 1400, height: 850 } })).newPage();
const cdp = await browser.newBrowserCDPSession();
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, expr);
await page.addInitScript(() => { const m = new BroadcastChannel("blender-memtop"); m.onmessage = (e) => { window.__memtop = e.data; };
  const c = new BroadcastChannel("blender-perf"); c.onmessage = (e) => { if (e.data && e.data.heap_mb) window.__heap = e.data; }; });
const errs = {}; let cN = 0, cB = 0; const cTop = {}; page.on("console", (m) => { const t = m.text(); cN++; cB += t.length; { const k = t.slice(0, 24).replace(/[0-9]+/g, '#'); cTop[k] = (cTop[k] || 0) + 1; } if (/SOAKPY/.test(t)) { const k = t.replace(/\d+/g, "#").slice(0, 80); if ((errs[k] = (errs[k] || 0) + 1) <= 3) console.log("PY " + t.slice(0, 160)); }
  if (/RuntimeError|abort\(|memory access/.test(t)) console.log("ERR " + t.slice(0, 200)); });
const wait = (ms) => new Promise(r => setTimeout(r, ms));
function osmem(pids) {
  const out = execSync(`powershell -NoProfile -Command "Get-Process -Id ${pids.join(",")} -ErrorAction SilentlyContinue | % { $_.Id.ToString() + ' ' + [int]($_.PrivateMemorySize64/1MB) }"`).toString();
  const r = {}; for (const l of out.split(/\r?\n/)) { const [id, priv] = l.trim().split(" "); if (id) r[id] = +priv; } return r;
}
await page.goto("http://localhost:5173/?tel=1&memtop=1&" + (process.env.Q || "cycles=0&webkit_sim=1&ipad=1"), { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
for (let i = 0; i < 120 && !(await page.getByRole("button", { name: /Launch Blender/ }).isEnabled().catch(() => false)); i++) await wait(1000);
await page.getByRole("button", { name: /Launch Blender/ }).click();
for (let i = 0; i < 300; i++) { if ((await page.evaluate(() => window.__BGUI__ || {})).window) break; await wait(1000); }
await wait(5000); await page.keyboard.press("Escape").catch(() => {});
let cid = 1; const pend = new Map();
cdp.on("Target.receivedMessageFromTarget", (e) => { const m = JSON.parse(e.message); if (m.id && pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); } });
const call = (sessionId, method, params = {}) => new Promise((res) => { const i = cid++; pend.set(i, res);
  cdp.send("Target.sendMessageToTarget", { sessionId, message: JSON.stringify({ id: i, method, params }) }).catch((e) => res({ error: String(e) }));
  setTimeout(() => { if (pend.has(i)) { pend.delete(i); res({ error: "timeout" }); } }, 5000); });
const workersMb = async (gc) => { let su = 0, mx = 0;
  for (const t of (await cdp.send("Target.getTargets")).targetInfos.filter((t) => t.type === "worker")) {
    try { const { sessionId } = await cdp.send("Target.attachToTarget", { targetId: t.targetId, flatten: false });
      if (gc) await call(sessionId, "HeapProfiler.collectGarbage");
      const h = await call(sessionId, "Runtime.getHeapUsage"); if (h.result) { const u = h.result.usedSize / 1048576; su += u; mx = Math.max(mx, u); }
      await cdp.send("Target.detachFromTarget", { sessionId }).catch(() => {}); } catch (_) {} }
  return [Math.round(su), Math.round(mx)]; };
const rows = []; const t0 = Date.now();
const tr = []; cdp.on("Tracing.dataCollected", (e) => { for (const v of e.value) tr.push(v); });
let trDone; const trEnd = new Promise((r) => { trDone = r; }); cdp.on("Tracing.tracingComplete", () => trDone());
await cdp.send("Tracing.start", { traceConfig: { includedCategories: ["disabled-by-default-memory-infra"], memoryDumpConfig: { triggers: [] } }, transferMode: "ReportEvents" });
const dump = async () => { try { const r = await cdp.send("Tracing.requestMemoryDump", { deterministic: true, levelOfDetail: "detailed" }); console.log("DUMP " + JSON.stringify(r)); } catch (e) { console.log("DUMP err " + e); } };
await wait(60000); await dump();
console.log("SOAK t_s,renderer_priv,gpu_priv,tex_mb,buf_mb,ntex,nbuf,bindGroups,pipes_modules,heap_used_mb,js_main_mb,workers_js_mb,max_worker_js_mb,bg_live,view_live");
while (Date.now() - t0 < MIN * 60000) {
  await wait(30000);
  const info = (await cdp.send("SystemInfo.getProcessInfo")).processInfo; const m = osmem(info.map(p => p.id));
  let rp = 0, gp = 0; for (const p of info) { if (p.type === "renderer") rp += m[p.id] || 0; if (p.type === "GPU" || p.type === "gpu") gp += m[p.id] || 0; }
  const s = await page.evaluate(() => { const t = window.__memtop ? JSON.parse(window.__memtop) : {}; const h = window.__heap || {};
    return { tex: t.tex_mb, buf: t.buf_mb, ntex: t.ntex, nbuf: t.nbuf, bg: t.bindGroups, bgl: t.bgLive, vl: t.viewLive, mod: t.modules, heap: Math.round(h.heap_used_mb || 0), js: Math.round(performance.memory.usedJSHeapSize / 1048576) }; });
  const wk = await workersMb(false);
  const r = [Math.round((Date.now() - t0) / 1000), rp, gp, s.tex, s.buf, s.ntex, s.nbuf, s.bg, s.mod, s.heap, s.js, wk[0], wk[1], s.bgl, s.vl]; rows.push(r);
  console.log("SOAK " + r.join(","));
}
await dump(); await cdp.send("Tracing.end"); await trEnd;
const rpid = (await cdp.send("SystemInfo.getProcessInfo")).processInfo.filter((p) => p.type === "renderer").map((p) => p.id);
const dumps = tr.filter((e) => e.ph === "v" && e.args && e.args.dumps && e.args.dumps.allocators);
const byPid = {}; for (const e of dumps) (byPid[e.pid] ||= []).push(e);
for (const pid in byPid) { const L = byPid[pid]; if (L.length < 2) continue; const a = L[0].args.dumps.allocators, b = L[L.length - 1].args.dumps.allocators;
  const sz = (x) => x && x.attrs && x.attrs.size ? parseInt(x.attrs.size.value, 16) / 1048576 : 0; const rows = [];
  for (const k in b) { if (k.split("/").length > 2) continue; const d = sz(b[k]) - sz(a[k]); if (Math.abs(d) >= 1) rows.push([k, +sz(a[k]).toFixed(1), +sz(b[k]).toFixed(1), +d.toFixed(1)]); }
  rows.sort((x, y) => Math.abs(y[3]) - Math.abs(x[3])); console.log("ALLOC pid=" + pid + (rpid.includes(+pid) ? " renderer" : "") + " " + JSON.stringify(rows.slice(0, 12))); }
const names = ["renderer_priv", "gpu_priv", "tex_mb", "buf_mb", "ntex", "nbuf", "bindGroups", "modules", "heap_used_mb", "js_main_mb", "workers_js_mb", "max_worker_js_mb", "bg_live", "view_live"];
const use = rows.filter((r) => r[0] >= 120);
for (let c = 1; c < 15; c++) {
  const xs = use.map((r) => r[0] / 60), ys = use.map((r) => +r[c]); const n = xs.length; if (n < 3 || ys.some(isNaN)) { console.log("SLOPE " + names[c - 1] + " n/a"); continue; }
  const mx = xs.reduce((a, b) => a + b) / n, my = ys.reduce((a, b) => a + b) / n;
  const sl = xs.reduce((a, x, i) => a + (x - mx) * (ys[i] - my), 0) / xs.reduce((a, x) => a + (x - mx) ** 2, 0);
  console.log("SLOPE " + names[c - 1] + " " + sl.toFixed(2) + "/min first=" + ys[0] + " last=" + ys[n - 1]);
}
console.log("CONSOLE_STATS n=" + cN + " kb=" + Math.round(cB / 1024) + " top=" + JSON.stringify(Object.entries(cTop).sort((a, b) => b[1] - a[1]).slice(0, 8)));
const g = await workersMb(true); console.log("SOAK_END workers_js_after_gc=" + g[0] + " max=" + g[1]);
await browser.close();
