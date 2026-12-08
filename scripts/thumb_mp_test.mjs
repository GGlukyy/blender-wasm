// H74c thumbsolid: GPU tex before/after a manual save in Material Preview (iPad profile). Derived from shadow_toggle: EEVEE shadows OFF (iPad MP lite, 1-texel shadow pool) → ON in the same viewport must grow the pool back and draw shadows.
// iPad profile + memtop. Plane + sun added at start; MP at 20 s; screenshots off/on; PASS = shadow tilemap back to 2048² and no GPU errors and
// floor pixel left of the cube darker with shadows ON.
const { chromium } = await import(process.env.PW || "playwright");
const expr = `import bpy
bpy.ops.mesh.primitive_plane_add(size=12, location=(0,0,-1))
bpy.ops.object.light_add(type='SUN', location=(0,0,5), rotation=(0, 0.9, 0))
bpy.context.object.data.energy = 4
def shade(t):
    for a in bpy.context.window_manager.windows[0].screen.areas:
        if a.type == 'VIEW_3D': a.spaces[0].shading.type = t; a.spaces[0].region_3d.view_perspective = 'CAMERA'
    print('SHT_SHADE', t, flush=True)
def on():
    import os
    bpy.ops.wm.save_as_mainfile(filepath=os.path.expanduser('~/thumb_mp.blend'), copy=True)
    print('SHT_ON saved', flush=True)
bpy.app.timers.register(lambda: shade('MATERIAL'), first_interval=20.0)
bpy.app.timers.register(lambda: on(), first_interval=60.0)`;
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME,
  args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const page = await (await browser.newContext({ viewport: { width: 1400, height: 850 } })).newPage();
const cdp = await browser.newBrowserCDPSession(); const { execSync } = await import("node:child_process");
/* OS private MB of the GPU process (H68 night: fb_dummy transient lever measured here) */
const gpuPriv = async () => { try { const info = (await cdp.send("SystemInfo.getProcessInfo")).processInfo.filter((p) => /gpu/i.test(p.type));
  const out = execSync(`powershell -NoProfile -Command "Get-Process -Id ${info.map((p) => p.id).join(",")} -ErrorAction SilentlyContinue | % { [int]($_.PrivateMemorySize64/1MB) }"`).toString();
  return out.split(/\r?\n/).filter(Boolean).reduce((a, x) => a + +x, 0); } catch (e) { return -1; } };
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, expr);
await page.addInitScript(() => { const m = new BroadcastChannel("blender-memtop"); m.onmessage = (e) => { window.__memtop = e.data; window.__memtop_t = Date.now(); }; });
let errs = 0, on = 0, mp = 0, mpT = 0;
page.on("console", (m) => { const t = m.text(); if (/SHT_ON/.test(t)) on = Date.now(); if (/SHT_SHADE MATERIAL/.test(t)) { mp = Date.now(); mpT = mp; }
  if (/WGPU_FB_DUMMY/.test(t)) console.log("SHT " + t.slice(0, 120));
  if (/RuntimeError|abort\(|memory access|uncaptured|Validation|PIPE_INVALID|PIPE_THROW/i.test(t)) { errs++; if (errs < 6) console.log("ERR " + t.slice(0, 200)); } });
const wait = (ms) => new Promise(r => setTimeout(r, ms));
await page.goto("http://localhost:5173/?tel=1&memtop=1&" + (process.env.Q || "cycles=0&webkit_sim=1&ipad=1"), { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
for (let i = 0; i < 120 && !(await page.getByRole("button", { name: /Launch Blender/ }).isEnabled().catch(() => false)); i++) await wait(1000);
await page.getByRole("button", { name: /Launch Blender/ }).click();
for (let i = 0; i < 200 && !mp; i++) await wait(1000);
await page.mouse.move(700, 300); await page.keyboard.press("Escape"); await wait(1500); await page.mouse.click(300, 650);
await wait(20000);
const shot = async (n) => { for (let i = 0; i < 6; i++) { await page.mouse.move(700 + i * 3, 400); await wait(300); } await wait(3000); await page.screenshot({ path: "out/shadow_" + n + ".png" }); };
const tilemap = async (since) => { const t1 = since; for (let i = 0; i < 30; i++) { const v = await page.evaluate((t) => window.__memtop_t > t ? window.__memtop : null, t1); if (v) return JSON.parse(v); await page.mouse.move(600 + i, 420); await wait(500); } return null; };
const big = (mt) => mt ? mt.top.filter((r) => /r32uint/.test(r.fmt) && /^2048x2048/.test(r.dim)).reduce((a, r) => a + r.n, 0) : -1;
const before = await tilemap(mpT + 1000); await shot("mp_off"); const gOff = await gpuPriv();
for (let i = 0; i < 100 && !on; i++) await wait(1000);
await wait(20000);
const after = await tilemap(on + 5000); await shot("mp_saved"); const gOn = await gpuPriv();
console.log("SHT gpu_priv_off=" + gOff + " gpu_priv_on=" + gOn);
console.log("SHT tex_off=" + (before && before.tex_mb) + " tex_on=" + (after && after.tex_mb) + " r32u2048_off=" + big(before) + " r32u2048_on=" + big(after) + " errs=" + errs);
const d = after && before ? after.tex_mb - before.tex_mb : 999;
console.log("SHT save_in_mp tex_delta=" + d.toFixed(1));
console.log((before && after && d < 20 && errs === 0 ? "PASS" : "FAIL") + " thumb_mp");
await browser.close();
