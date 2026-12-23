// G12 #10 / #20 measurement (no PASS/FAIL): GPU textures / buffers in MB after Solid -> Material Preview -> Solid -> redraws -> other workspace, and after closing a 2nd window N times.
const { chromium } = await import(process.env.PW || "playwright-core");
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const PY = `
import bpy, os
wm = bpy.context.window_manager
def v3d(): return [a for w in wm.windows for a in w.screen.areas if a.type == 'VIEW_3D']
def shade(t):
    for a in v3d(): a.spaces[0].shading.type = t
def redraw():
    for a in v3d(): a.tag_redraw()
def ws(n): wm.windows[0].workspace = bpy.data.workspaces[n]
def win():
    n = len(wm.windows)
    with bpy.context.temp_override(window=wm.windows[0]): bpy.ops.wm.window_new()
    return len(wm.windows) - n
def tick():
    p = '/tmp/g12_cmd'
    if os.path.exists(p):
        c = open(p).read(); os.remove(p)
        try: r = eval(c)
        except Exception as e: r = repr(e)
        print('G12 done', c, r, flush=True)
    return 0.1
bpy.app.timers.register(tick, first_interval=2.0, persistent=True)
print('G12 ready', flush=True)
`;
const b = await chromium.launch({ headless: true, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist"] });
const page = await (await b.newContext({ viewport: { width: 1180, height: 820 }, deviceScaleFactor: 2 })).newPage();
let done = null; page.on("console", (m) => { const t = m.text(); if (t.startsWith("G12 done")) done = t; });
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, PY);
await page.goto("http://localhost:5173/?cycles=0&webkit_sim=1&ipad=1&tel=1&perf=1", { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
await page.getByRole("button", { name: /Launch Blender/ }).click({ timeout: 120000 });
for (let i = 0; i < 120 && !(await page.evaluate(() => (window.__BGUI__ || {}).window)); i++) await wait(1000);
await wait(6000); await page.keyboard.press("Escape");
const py = async (c) => { done = null; await page.evaluate((c) => Module.FS.writeFile("/tmp/g12_cmd", c), c); for (let i = 0; i < 300 && !done; i++) await wait(100); return done; };
const show = async (n) => { const g = await page.evaluate(() => window.__GPUMEM__ || {}); console.log("G12", n.padEnd(28), "tex MB", g.tex_mb, "tex", g.tex, "buf MB", g.buf_mb, "| largest", Object.entries(g.tlive || {}).sort((a, b) => b[1] - a[1]).slice(0, 4).map(([k, v]) => v + ":" + k).join(" ")); };
await show("start Solid");
await py("shade('MATERIAL')"); await wait(20000); await show("Material Preview 20 s");
await py("shade('SOLID')"); await wait(400); await show("Solid at once");
await wait(5000); await show("Solid 5 s idle");
for (let i = 0; i < 12; i++) { await py("redraw()"); await wait(120); } await wait(1500); await show("Solid after 12 redraws");
await py("shade('MATERIAL')"); await wait(8000); await show("Material Preview again");
console.log(await py("ws('Scripting')")); await wait(6000); await show("Scripting workspace");
await wait(10000); await show("Scripting 10 s later");
console.log(await py("win()")); await wait(2000); await show("2nd window try");
await b.close(); console.log("G12 end");
