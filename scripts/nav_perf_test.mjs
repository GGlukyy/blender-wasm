// T8(b): navigation smoothness in numbers. Synthetic touch (CDP, 120 Hz like iPad touch sampling) on the default cube:
// 1-finger orbit 4 s, 2-finger pinch+pan 4 s. Per phase: Blender frames/s (presented frames, blender-perf channel),
// avg/max frame ms, synthetic mouse events dispatched per presented frame, view change. Q = page query (default lean sim iPad).
// SHADING=MATERIAL → Material Preview. Output: "NAVPERF <phase> fps=.. avg=.. max=.. ev/frame=.." + "NAVPERF DONE".
const { chromium } = await import(process.env.PW || "playwright");
const Q = process.env.Q || "cycles=0&webkit_sim=1&ipad=1";
const SH = process.env.SHADING || "SOLID";
/* H88=1: a 63k-tri mesh + 2 reference image empties (Lukáš's character scene). Region draws per frame = POST_PIXEL stamps of every
 * editor type; PHASES=orbit1,pinch2 runs only some phases. */
const H88 = process.env.H88 ? `
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
    bpy.ops.mesh.primitive_monkey_add(); m = bpy.context.view_layer.objects.active.modifiers.new('s', 'SUBSURF'); m.levels = 3
    for i in range(2):
        im = bpy.data.images.new('ref%d' % i, 2048, 2048); im.generated_type = 'COLOR_GRID'
        e = bpy.data.objects.new('ref%d' % i, None); e.empty_display_type = 'IMAGE'; e.data = im; e.empty_display_size = 4; e.rotation_euler = (1.57, 0, 1.57 * i); e.location = (0, 2, 0) if i == 0 else (-2, 0, 0)
        bpy.context.scene.collection.objects.link(e)` : "";
const expr = `import bpy, sys
RD = {}
ZS = []
def stamp(n):
    RD[n] = RD.get(n, 0) + 1
    if n == 'View3D': ZS.append(bpy.context.region_data.view_distance if bpy.context.region_data else 0)
for n in ('View3D', 'Properties', 'Outliner', 'DopeSheetEditor'):
    c = getattr(bpy.types, 'Space' + n, None)
    if c: c.draw_handler_add(stamp, (n,), 'WINDOW', 'POST_PIXEL')
def setup():${H88}
    for a in bpy.context.window_manager.windows[0].screen.areas:
        if a.type == 'VIEW_3D': a.spaces[0].shading.type = '${SH}'
    return None
bpy.app.timers.register(setup, first_interval=4.0)
I = bpy.context.preferences.inputs
if ${process.env.DEPTHNAV ? 1 : 0}: I.use_mouse_depth_navigate = I.use_zoom_to_mouse = True
print('NAVPERF prefs depth_navigate=%s zoom_to_mouse=%s' % (I.use_mouse_depth_navigate, I.use_zoom_to_mouse)); sys.stdout.flush()
def probe():
    for a in bpy.context.window_manager.windows[0].screen.areas:
        if a.type == 'VIEW_3D':
            r = a.spaces[0].region_3d; q = r.view_rotation; l = r.view_location
            import math; z = ZS[:]; ZS.clear(); d = [abs(math.log(b / a)) for a, b in zip(z, z[1:]) if a > 0 and b > 0]
            print('TZOOM %d %d %.5f' % (len(d), sum(1 for v in d if v > 1e-6), sum(d)))
            print('TDRAWS ' + ' '.join('%s=%d' % k for k in RD.items()))
            print('TPROBE rot=%.4f,%.4f,%.4f,%.4f dist=%.4f loc=%.3f,%.3f,%.3f' % (q.w, q.x, q.y, q.z, r.view_distance, l.x, l.y, l.z)); sys.stdout.flush()
    return 0.3
bpy.app.timers.register(probe, first_interval=5.0)`;
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME,
  args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const ctx = await browser.newContext({ viewport: { width: 1400, height: 850 } });
const page = await ctx.newPage();
let last = "", draws = {}, zoom = [0, 0, 0];   /* zoom: draws, draws whose view distance changed, sum |ln ratio| */
page.on("console", (m) => { const t = m.text(); if (t.startsWith("NAVPERF ")) console.log(t); const z = t.indexOf("TZOOM "); if (z >= 0) t.slice(z + 6).split(" ").forEach((v, i) => { zoom[i] += +v; }); const d = t.indexOf("TDRAWS "); if (d >= 0) draws = Object.fromEntries(t.slice(d + 7).split(" ").map((x) => x.split("=")).map(([k, v]) => [k, +v])); const i = t.indexOf("TPROBE"); if (i >= 0) last = t.slice(i + 7); });
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, expr);
await page.goto("http://localhost:5173/?touch=1&perf=1&" + Q, { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
await page.getByRole("button", { name: /Launch Blender/ }).click();
for (let i = 0; i < 300; i++) { if ((await page.evaluate(() => window.__BGUI__ || {})).window) break; await new Promise(r => setTimeout(r, 1000)); }
const wait = (ms) => new Promise(r => setTimeout(r, ms));
await wait(SH !== "SOLID" ? 25000 : 10000); await page.keyboard.press("Escape"); await wait(800);
/* perf samples + count of synthetic mouse events reaching the canvas */
await page.evaluate(() => {
  window.__np = { perf: [], ev: 0 };
  new BroadcastChannel("blender-perf").addEventListener("message", (e) => { if (e.data && e.data.frame) window.__np.perf.push({ t: performance.now(), ...e.data }); });
  document.getElementById("canvas").addEventListener("mousemove", (e) => { if (!e.isTrusted) window.__np.ev++; }, true);
});
console.log("NAVPERF raf_hz=" + await page.evaluate(() => new Promise((res) => { let n = 0; const t0 = performance.now(); const f = () => { n++; if (performance.now() - t0 < 1000) requestAnimationFrame(f); else res(n); }; requestAnimationFrame(f); })));
console.log("NAVPERF dispatch_ms=" + await page.evaluate(() => { const c = document.getElementById("canvas"); const t0 = performance.now();
  for (let i = 0; i < 50; i++) c.dispatchEvent(new MouseEvent("mousemove", { bubbles: true, clientX: 300 + i, clientY: 300, buttons: 0 })); return ((performance.now() - t0) / 50).toFixed(3); }));
const cdp = await ctx.newCDPSession(page);
const box = await page.locator("#canvas").boundingBox();
const P = (x, y, id = 0) => ({ x: box.x + x, y: box.y + y, id, radiusX: 4, radiusY: 4, force: 1 });
/* Moves are NOT awaited: CDP acks a touch only after ~2 frames, awaiting each would feed ~28 moves/s
 * instead of the digitizer's 120 Hz (the browser coalesces them like on a real device). */
let inflight = [];
const touch = (type, pts) => { const p = cdp.send("Input.dispatchTouchEvent", { type, touchPoints: pts });
  if (type === "touchMove") { inflight.push(p); return null; } const all = inflight; inflight = []; return Promise.all(all).then(() => p); };
const parse = (s) => { const m = s.match(/rot=([-\d.,]+) dist=([-\d.]+) loc=([-\d.,]+)/); return m ? { rot: m[1].split(",").map(Number), dist: +m[2], loc: m[3].split(",").map(Number) } : null; };
const diff = (a, b) => Math.hypot(...a.map((v, i) => v - b[i]));
async function phase(name, fn) {
  if (process.env.PHASES && !process.env.PHASES.split(",").includes(name)) return;
  await wait(1500);
  const s0 = parse(last), d0 = { ...draws }, z0 = [...zoom];
  const m0 = await page.evaluate(() => ({ ev: window.__np.ev, n: window.__np.perf.length, t: performance.now() }));
  if (process.env.TRACE) await browser.startTracing(page, { path: `out/nav_${SH}_${name}.json`, categories: ["disabled-by-default-v8.cpu_profiler", "v8"] });
  const tp = Date.now(); await fn(); if (process.env.TRACE) await browser.stopTracing(); console.log(`NAVPERF ${name} phase_s=${((Date.now() - tp) / 1000).toFixed(1)}`);
  const m1 = await page.evaluate(() => ({ ev: window.__np.ev, perf: window.__np.perf.slice(), t: performance.now() }));
  await wait(1200); const s1 = parse(last);
  const ps = m1.perf.slice(m0.n).filter((p) => p.t > m0.t + 300);   /* posts cover ~30 frames each */
  const frames = ps.length > 1 ? ps[ps.length - 1].frame - ps[0].frame : 0, dt = ps.length > 1 ? ps[ps.length - 1].t - ps[0].t : 1;
  const fps = frames / dt * 1000, avg = ps.length ? ps.reduce((s, p) => s + p.dt_avg_ms, 0) / ps.length : 0, max = Math.max(0, ...ps.map((p) => p.dt_max_ms));
  const secs = (m1.t - m0.t + 1200) / 1000, rd = Object.keys(draws).map((k) => `${k}:${((draws[k] - (d0[k] || 0)) / secs).toFixed(0)}/s`).join(" ");
  const evpf = frames ? (m1.ev - m0.ev) / (frames * (m1.t - m0.t) / dt) : 0;
  console.log(`NAVPERF ${SH} ${name} fps=${fps.toFixed(1)} avg=${avg.toFixed(1)}ms max=${max.toFixed(0)}ms ev=${m1.ev - m0.ev} ev/frame=${evpf.toFixed(2)} ` +
    `rotΔ=${s0 && s1 ? diff(s0.rot, s1.rot).toFixed(3) : "?"} distΔ=${s0 && s1 ? (s1.dist - s0.dist).toFixed(3) : "?"} locΔ=${s0 && s1 ? diff(s0.loc, s1.loc).toFixed(3) : "?"} zoomsteps=${zoom[1] - z0[1]}/${zoom[0] - z0[0]} draws ${rd}`);
}
const STEPS = 480, DT = 8.33; /* 4 s at 120 Hz */
const paced = async (n, f) => { const t0 = performance.now(); for (let i = 1; i <= n; i++) { await f(i); const due = t0 + i * DT - performance.now(); if (due > 0) await wait(due); } };
await phase("orbit1", async () => {
  await touch("touchStart", [P(500, 400)]);
  await paced(STEPS, (i) => touch("touchMove", [P(500 + 200 * Math.sin(i / 60), 400 + 80 * Math.sin(i / 40))]));
  await touch("touchEnd", []);
});
await page.keyboard.press("Home"); await wait(1200);
await phase("orbitmouse", async () => {   /* real (CDP) mouse MMB drag: touch.js not involved */
  await page.mouse.move(box.x + 500, box.y + 400); await page.mouse.down({ button: "middle" });
  await paced(STEPS, (i) => page.mouse.move(box.x + 500 + 200 * Math.sin(i / 60), box.y + 400 + 80 * Math.sin(i / 40)));
  await page.mouse.up({ button: "middle" });
});
await page.keyboard.press("Home"); await wait(1200);
await phase("pinchpan2", async () => {
  await touch("touchStart", [P(450, 400, 1), P(650, 400, 2)]);
  await paced(STEPS, (i) => { const s = 100 + 60 * Math.sin(i / 50), cx = 550 + 120 * Math.sin(i / 70), cy = 400 + 60 * Math.sin(i / 45);
    return touch("touchMove", [P(cx - s, cy, 1), P(cx + s, cy, 2)]); });
  await touch("touchEnd", []);
});
await page.keyboard.press("Home"); await wait(1200);
await phase("pan2", async () => {
  await touch("touchStart", [P(450, 400, 1), P(650, 400, 2)]);
  await paced(STEPS, (i) => { const cx = 550 + 120 * Math.sin(i / 70), cy = 400 + 60 * Math.sin(i / 45); return touch("touchMove", [P(cx - 100, cy, 1), P(cx + 100, cy, 2)]); });
  await touch("touchEnd", []);
});
await page.keyboard.press("Home"); await wait(1200);
await phase("pinch2", async () => {
  await touch("touchStart", [P(450, 400, 1), P(650, 400, 2)]);
  await paced(STEPS, (i) => { const s = 100 + 60 * Math.sin(i / 50); return touch("touchMove", [P(550 - s, 400, 1), P(550 + s, 400, 2)]); });
  await touch("touchEnd", []);
});
await page.keyboard.press("Home"); await wait(1200);
/* H88: slow even pinch out (200 -> 320 px in 4 s) while the centroid drifts, like real fingers. Every drawn frame should zoom a bit:
 * zoomsteps = changed/drawn (whole 1/125 magnify units = 59 steps in 240 frames = visible stutter). */
await phase("pinchslow", async () => {
  await touch("touchStart", [P(450, 400, 1), P(650, 400, 2)]);
  await paced(STEPS, (i) => { const s = 100 * Math.exp(0.47 * i / STEPS), cx = 550 + i / 12; return touch("touchMove", [P(cx - s, 400, 1), P(cx + s, 400, 2)]); });
  await touch("touchEnd", []);
});
await page.keyboard.press("Home"); await wait(1200);
/* P5: edit mode, move all with the key bar G + one finger as a trackpad (modal). Q=movecap=33|16|0. GPU objects/s need Q=tel=1 */
await phase("padmove", async () => {
  await page.mouse.move(box.x + 560, box.y + 400); await page.keyboard.press("Tab"); await wait(1500); await page.keyboard.press("a"); await wait(500);
  /* a CDP touch right after a real mouse click lands at the mouse position: tap the key with a finger */
  const gb = await page.locator("#touchbar button", { hasText: /^G$/ }).first().boundingBox(), G = [{ x: gb.x + 15, y: gb.y + 15, id: 0 }];
  await touch("touchStart", G); await wait(60); await touch("touchEnd", []); await wait(800);
  const g0 = await page.evaluate(() => ({ ...window.__GPUMEM__ })), t0 = performance.now(), d0 = draws.View3D || 0;
  await touch("touchStart", [P(560, 400)]);
  await paced(STEPS, (i) => touch("touchMove", [P(560 + 150 * Math.sin(i / 30), 400 + 80 * Math.sin(i / 20))]));
  await touch("touchEnd", []); await wait(400);
  const g1 = await page.evaluate(() => ({ ...window.__GPUMEM__ })), s = (performance.now() - t0) / 1000;
  console.log("NAVPERF padmove view_draws/s=" + ((draws.View3D - d0) / s).toFixed(0) + " " + ["buf_new", "tex_new", "bg_new", "view_new"].map((k) => `${k}/s=${((g1[k] - g0[k]) / s).toFixed(0)}`).join(" ") + ` buf_live=${g0.buf}->${g1.buf}`);
  await page.screenshot({ path: "out/nav_padmove.png" }).catch(() => {});
  await page.keyboard.press("Escape"); await wait(500); await page.keyboard.press("Tab");
});
await phase("idle", async () => { await wait(4000); });
console.log("NAVPERF DONE");
await browser.close();
