// T9a (12. 12.): latency of the first 1-finger orbit drag = touchStart → Blender's 3D view rotation changes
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
bpy.app.timers.register(_probe, first_interval=2.0)`;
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
  await wait(1500);
  return views.length ? views[0] - t0 : -1;
}
const res = {};
const run = async (name, ms) => { const a = []; for (let k = 0; k < 3; k++) { a.push(await drag(k % 2 ? -1 : 1)); await wait(300); } res[name] = Math.min(...a); console.log(`T9A ${name} latency_ms=${a.map(x => x.toFixed(0)).join(",")} ${ms || ""}`); };
await drag(1); await wait(500);
await run("hot");
await wait(IDLE_S * 1000);
res.idle = await drag(-1); console.log(`T9A idle(${IDLE_S}s) latency_ms=${res.idle.toFixed(0)}`);
await wait(500);
await cdp.send("Page.setWebLifecycleState", { state: "frozen" }); await wait(10000);
await cdp.send("Page.setWebLifecycleState", { state: "active" });
res.frozen = await drag(1); console.log(`T9A frozen(10s) latency_ms=${res.frozen.toFixed(0)}`);
await wait(1000);
res.after = await drag(-1); console.log(`T9A after_frozen latency_ms=${res.after.toFixed(0)}`);
console.log("T9A wake_probe " + JSON.stringify(await page.evaluate(() => window.__WAKE__ || null)));
const ok = res.hot > 0 && res.idle > 0 && res.frozen > 0 && res.idle <= res.hot + TOL && res.frozen <= res.hot + TOL;
console.log("T9A " + (ok ? "PASS" : "FAIL"));
await browser.close();
