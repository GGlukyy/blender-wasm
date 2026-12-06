// Hunt (6. 12.): color eyedropper reads window pixels (WM_window_pixels_read_sample, GPU readback; web has no sync readback, H71).
// Properties ▸ Material ▸ Base Color: hover + E, click on a known UI colour, print the picked colour. STAGE=shot = only screenshot for coords.
const { chromium } = await import(process.env.PW || "playwright");
const expr = `import bpy, time
def setup():
    for a in bpy.context.window_manager.windows[0].screen.areas:
        if a.type == 'PROPERTIES': a.spaces[0].context = 'MATERIAL'
    m = bpy.context.object.active_material; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.2, 0.9, 0.2, 1)
    print('EYE_READY', flush=True)
def report():
    c = bpy.context.object.active_material.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value
    print('EYE_COLOR %.3f %.3f %.3f' % (c[0], c[1], c[2]), flush=True)
st = {'i': 0}; t0 = time.time(); steps = [(5, setup), (45, report)]
def poll():
    while st['i'] < len(steps) and time.time() - t0 >= steps[st['i']][0]:
        try: steps[st['i']][1]()
        except Exception as e: print('EYE_ERR', e, flush=True)
        st['i'] += 1
    return 0.5 if st['i'] < len(steps) else None
bpy.app.timers.register(poll, first_interval=0.5)`;
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const page = await (await browser.newContext({ viewport: { width: 1400, height: 850 } })).newPage();
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, expr);
let ready = false, col = null;
page.on("console", (m) => { const t = m.text(); if (/EYE_|WGPU_MAP/.test(t)) console.log("CONSOLE " + t.slice(0, 200)); if (/EYE_READY/.test(t)) ready = true; const c = /EYE_COLOR (\S+) (\S+) (\S+)/.exec(t); if (c) col = c.slice(1).map(Number); });
const wait = (ms) => new Promise(r => setTimeout(r, ms));
await page.goto("http://localhost:5173/?" + (process.env.Q || "cycles=0&webkit_sim=1&ipad=1"), { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
for (let i = 0; i < 120 && !(await page.getByRole("button", { name: /Launch Blender/ }).isEnabled().catch(() => false)); i++) await wait(1000);
await page.getByRole("button", { name: /Launch Blender/ }).click();
for (let i = 0; i < 300; i++) { if ((await page.evaluate(() => window.__BGUI__ || {})).window) break; await wait(1000); }
await wait(3000); await page.keyboard.press("Escape"); await page.mouse.click(700, 830);
for (let i = 0; i < 60 && !ready; i++) await wait(1000);
await wait(3000);
await page.screenshot({ path: "out/eyedrop_0.png" });
if (process.env.STAGE !== "shot") {
  const [fx, fy] = (process.env.FIELD || "1323,466").split(",").map(Number), [tx, ty] = (process.env.TARGET || "1270,260").split(",").map(Number);
  await page.mouse.move(fx, fy); await wait(800); await page.keyboard.press("e"); await wait(1500);
  await page.mouse.move(tx, ty); await wait(800); await page.screenshot({ path: "out/eyedrop_1.png" }); await page.mouse.click(tx, ty); await wait(2000);
}
for (let i = 0; i < 60 && col === null; i++) { await page.mouse.move(600 + (i % 3), 420); await wait(1000); }
const exp = [0.063, 0.168, 0.451]; /* UI theme blue #4772b3 (selected list row), linear; same theme on desktop 5.3.0 */
const ok = col && col.every((v, i) => Math.abs(v - exp[i]) < 0.02);
console.log(`CONSOLE OPS eyedrop ${ok ? "PASS" : "FAIL"} picked=${col} expected=${exp}`);
await browser.close();
