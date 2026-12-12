// H80 lat (12. 12.): MP lite, orbit latency right after a previous drag (accumulation running) vs after 3 s (idle).
// H80TAA = taa_samples (default 16). Output H80LAT lines. Derived from t9a_wake_test.mjs.
// (orig T9a) latency of the first 1-finger orbit drag = touchStart → Blender's 3D view rotation changes
// (Python 10 ms timer prints T9VIEW on change). Conditions: hot (right after another drag), idle (T9IDLE_S s, default 30,
// no input), frozen (CDP Page.setWebLifecycleState frozen 10 s → active, like Safari suspending a hidden tab).
// Output T9A <cond> latency_ms=... + T9A PASS|FAIL (FAIL if idle/frozen latency > hot + T9TOL_MS, default 150).
// Q = page query (default lean sim iPad).
const { chromium } = await import(process.env.PW || "playwright");
const Q = process.env.Q || "cycles=0&webkit_sim=1&ipad=1";
const IDLE_S = +(process.env.T9IDLE_S || 30), TOL = +(process.env.T9TOL_MS || 150);
const expr = `import bpy, sys
_last = [None]
def _probe():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type == 'VIEW_3D':
                q = tuple(round(x, 4) for x in a.spaces[0].region_3d.view_rotation)
                if q != _last[0]:
                    if _last[0] is not None: print('T9VIEW'); sys.stdout.flush()
                    _last[0] = q
                return 0.01
    return 0.01
bpy.app.timers.register(_probe, first_interval=2.0)
def _mp():
    for a in bpy.context.window_manager.windows[0].screen.areas:
        if a.type == 'VIEW_3D': a.spaces[0].shading.type = 'MATERIAL'
    for sc in bpy.data.scenes: sc.eevee.taa_samples = ${+(process.env.H80TAA || 16)}
    print('H80LAT_MP'); sys.stdout.flush()
bpy.app.timers.register(_mp, first_interval=3.0)`;
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME,
  args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const ctx = await browser.newContext({ viewport: { width: 1400, height: 850 } });
const page = await ctx.newPage();
let views = [];
page.on("console", (m) => { if (m.text().includes("T9VIEW")) views.push(performance.now()); });
page.on("pageerror", (e) => console.log("PAGEERROR", String(e).slice(0, 200)));
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, expr);
await page.goto("http://localhost:5173/?touch=1&" + Q, { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
await page.getByRole("button", { name: /Launch Blender/ }).click();
for (let i = 0; i < 300; i++) { if ((await page.evaluate(() => window.__BGUI__ || {})).window) break; await new Promise(r => setTimeout(r, 1000)); }
const wait = (ms) => new Promise(r => setTimeout(r, ms));
await wait(5000); await page.keyboard.press("Escape"); await wait(1500);   /* close splash */
const cdp = await ctx.newCDPSession(page);
const box = await page.locator("#canvas").boundingBox();
const cx = box.x + 600, cy = box.y + 420;
const touch = (type, pts) => cdp.send("Input.dispatchTouchEvent", { type, touchPoints: pts.map(([x, y], id) => ({ x, y, id, radiusX: 4, radiusY: 4, force: 1 })) });
/* one orbit drag: 30 moves at 60 Hz, 4 px each → latency = first T9VIEW after touchStart */
async function drag(dir) {
  views = []; const t0 = performance.now();
  await touch("touchStart", [[cx, cy]]);
  for (let i = 1; i <= 30; i++) { await touch("touchMove", [[cx + dir * i * 4, cy]]); await wait(16); }
  await touch("touchEnd", []);
  await wait(POST);
  return views.length ? views[0] - t0 : -1;
}
let POST = 1500;
await wait(15000); /* MP shaders compiled */
const busy = [], idle = [];
for (let k = 0; k < 6; k++) {
  POST = 60; await drag(1);                 /* release → accumulation starts; next drag ~100 ms later */
  POST = 3000; busy.push(await drag(-1));   /* latency while the previous change accumulates; then 3 s idle */
  POST = 1500; idle.push(await drag(1));    /* latency from idle */
  await wait(1500);
}
const med = (a) => a.slice().sort((x, y) => x - y)[a.length >> 1].toFixed(0);
console.log(`H80LAT taa=${+(process.env.H80TAA || 16)} busy_ms=${busy.map((x) => x.toFixed(0)).join(",")} med=${med(busy)} idle_ms=${idle.map((x) => x.toFixed(0)).join(",")} med=${med(idle)}`);
await browser.close();
