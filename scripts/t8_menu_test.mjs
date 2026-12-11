// T8 (11. 12.): long popup menu (100 items, iPad-size window) over the 3D View: 2 fingers scroll it (needs fork: popups = holes
// in the published viewports, else the 3D View's tapped Shift blocks menu scrolling), 1 finger drags like LMB (no orbit); a popover's number field drags with 1 finger.
// Tap at the same spot before/after → item index (each item sets frame = 1000 + i). Output T8 ... ok|BAD + T8 PASS|FAIL.
const { chromium } = await import(process.env.PW || "playwright");
const Q = process.env.Q || "cycles=0&webkit_sim=1&ipad=1";
const expr = `import bpy, sys
class T8_MT_long(bpy.types.Menu):
    bl_label = 'T8 long'
    def draw(self, context):
        for i in range(100):
            op = self.layout.operator('wm.context_set_int', text='Item %03d' % i); op.data_path = 'scene.frame_current'; op.value = i + 1000
bpy.utils.register_class(T8_MT_long)
class T8_PT_pop(bpy.types.Panel):
    bl_label = 'T8 pop'; bl_space_type = 'VIEW_3D'; bl_region_type = 'HEADER'; bl_ui_units_x = 12
    def draw(self, context):
        self.layout.prop(context.scene, 'frame_current', text='T8 field')
        for i in range(3): self.layout.label(text='row %d' % i)
bpy.utils.register_class(T8_PT_pop)
def probe():
    w = bpy.context.window_manager.windows[0]
    print('T8PROBE frame=%d h=%d' % (bpy.context.scene.frame_current, w.height)); sys.stdout.flush()
    return 0.25
def setup():
    km = bpy.context.window_manager.keyconfigs.addon.keymaps.new(name='Window', space_type='EMPTY')
    kmi = km.keymap_items.new('wm.call_menu', 'Q', 'PRESS', ctrl=True, alt=True, shift=True); kmi.properties.name = 'T8_MT_long'
    kmi = km.keymap_items.new('wm.call_panel', 'W', 'PRESS', ctrl=True, alt=True, shift=True); kmi.properties.name = 'T8_PT_pop'; kmi.properties.keep_open = True
    bpy.app.timers.register(probe, first_interval=0.5)
    print('T8STAGE ready'); sys.stdout.flush()
    return None
bpy.app.timers.register(setup, first_interval=4.0)`;
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME,
  args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1280,950"] });
const ctx = await browser.newContext({ viewport: { width: 1180, height: 820 } });
const page = await ctx.newPage();
let last = "", stages = [];
page.on("console", (m) => { const t = m.text(); let i = t.indexOf("T8PROBE"); if (i >= 0) last = t.slice(i + 8);
  i = t.indexOf("T8STAGE"); if (i >= 0) stages.push(t.slice(i + 8).trim()); });
if (process.env.T8DBG) page.on("console", (m) => { const t = m.text(); if (/MOUSEPAN|TRACKPAD|MOUSEZOOM|handler|Shift/i.test(t)) console.log("T8DBG", t.slice(0, 200)); });
page.on("pageerror", (e) => console.log("PAGEERROR", String(e).slice(0, 200)));
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, expr);
await page.goto("http://localhost:5173/?touch=1&" + Q, { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
await page.getByRole("button", { name: /Launch Blender/ }).click();
for (let i = 0; i < 300; i++) { if ((await page.evaluate(() => window.__BGUI__ || {})).window) break; await new Promise(r => setTimeout(r, 1000)); }
const wait = (ms) => new Promise(r => setTimeout(r, ms));
const hasNav = await page.evaluate(() => !!(window.Module && window.Module._blender_web_touch_nav));
console.log("T8 export blender_web_touch_nav=" + hasNav);
const cdp = await ctx.newCDPSession(page);
const box = await page.locator("#canvas").boundingBox();
const DPR = await page.evaluate(() => window.__DPR__ || 1);   /* Blender window px = CSS px * DPR */
console.log("T8 dpr=" + DPR);
if (process.env.T8DBG) await page.evaluate(() => { window.__t8pm = 0; document.getElementById("canvas").addEventListener("pointermove", () => window.__t8pm++, true); });
const touch = (type, pts) => cdp.send("Input.dispatchTouchEvent", { type, touchPoints: pts.map(([x, y], id) => ({ x: box.x + x, y: box.y + y, id, radiusX: 4, radiusY: 4, force: 1 })) });
const F = () => +last.match(/frame=(\d+)/)[1];
/* 2 fingers on a horizontal line around (cx, cy): half spread s0 → s1, centroid moved by (dx, dy), 60 steps at 60 Hz. */
async function gesture(s0, s1, dx, dy) {
  const cx = MX, cy = MY;
  await touch("touchStart", [[cx - s0, cy], [cx + s0, cy]]); await wait(30);
  for (let i = 1; i <= 60; i++) {
    const f = i / 60, s = s0 + (s1 - s0) * f, x = cx + dx * f, y = cy + dy * f;
    await touch("touchMove", [[x - s, y], [x + s, y]]); await wait(16);
  }
  if (process.env.T8DBG) console.log("T8DBG", JSON.stringify(await page.evaluate(() => [window.__touchDebug && window.__touchDebug(), window.__t8pm])), cx, cy, last);
  await touch("touchEnd", []); await wait(900);
}
const waitStage = async (n) => { for (let i = 0; i < 120 && !stages.includes(n); i++) await wait(500); await wait(1500); };
let bad = 0;
const check = (name, ok, info) => { if (!ok) bad++; console.log(`T8 ${name} ${info} ${ok ? "ok" : "BAD"}`); };

await waitStage("ready"); await wait(3000); await page.keyboard.press("Escape"); await wait(800);
const MX = +(process.env.T8MX || 590), MY = 300;   /* menu opens around the mouse; tap point TX,TY inside the item column */
const open = async () => { await page.mouse.move(MX, MY); await wait(300); await page.keyboard.press("Control+Alt+Shift+KeyQ"); await wait(1200); };
const tap = async (x, y) => { await touch("touchStart", [[x, y]]); await wait(60); await touch("touchEnd", []); await wait(1200); };
const TX = MX + 30, TY = 400;
await open(); if (process.env.T8SHOT) await page.screenshot({ path: process.env.T8SHOT + "_a.png" });
await tap(TX, TY); const f0 = F();
await open(); await gesture(60, 60, 0, -150); await wait(500); if (process.env.T8SHOT) await page.screenshot({ path: process.env.T8SHOT + "_b.png" });
await tap(TX, TY); const f1 = F();
await open(); await gesture(60, 60, 0, -150); await gesture(60, 60, 0, 150); await wait(500);
await tap(TX, TY); const f2 = F();
await open(); await touch("touchStart", [[TX, TY]]); await wait(30);   /* 1 finger: press on item 17, drag down 60 px, lift = activates the item under the finger (LMB), no orbit */
for (let i = 1; i <= 20; i++) { await touch("touchMove", [[TX, TY + i * 3]]); await wait(16); }
await touch("touchEnd", []); await wait(1200); const f3 = F();
check("menu_drag1", f3 >= f0 + 2 && f3 <= f0 + 4, `1-finger drag item ${f0 - 1000} → released on ${f3 - 1000} (want ${f0 - 1000 + 3} = item under the finger)`);
{ /* popover (keep_open, like the Overlays/Shading popovers) over the 3D View: 1 finger drags its number field */
  await page.mouse.move(MX, MY); await wait(300); await page.keyboard.press("Control+Alt+Shift+KeyW"); await wait(1500);
  if (process.env.T8POP) await page.screenshot({ path: process.env.T8POP + "_pop.png" });
  const p0 = F(); await touch("touchStart", [[MX - 40, MY]]); await wait(30);
  for (let i = 1; i <= 25; i++) { await touch("touchMove", [[MX - 40 + i * 5, MY]]); await wait(16); }
  await touch("touchEnd", []); await wait(1200); const p1 = F();
  check("popover_drag", p1 > p0 + 3, `number field ${p0} → ${p1} after 1-finger drag right 125 px (want increased)`);
  await page.keyboard.press("Escape"); await wait(500);
}
console.log(`T8 menu tap item before scroll ${f0 - 1000}, after 2-finger scroll up 150 px ${f1 - 1000}, after up+down ${f2 - 1000}`);
check("menu_scroll", f0 >= 1000 && f1 > f0 + 3 && Math.abs(f2 - f0) <= 1, `items ${f0 - 1000} → ${f1 - 1000} → ${f2 - 1000} (want later item after scroll, same after up+down)`);
console.log("T8 " + (bad ? "FAIL" : "PASS"));
await browser.close();
