// T8 (11. 12.): 2-finger pinch+pan in the Image Editor in Paint mode (2D texture painting): view zooms by the finger ratio and
// pans, no stray paint; a Pencil stroke afterwards paints (control). Output T8 ... ok|BAD + T8 PASS|FAIL. Q = page query (default lean sim iPad).
const { chromium } = await import(process.env.PW || "playwright");
const Q = process.env.Q || "cycles=0&webkit_sim=1&ipad=1";
const expr = `import bpy, sys
def big():
    w = bpy.context.window_manager.windows[0]
    a = max(w.screen.areas, key=lambda a: a.width * a.height)
    return w, a, [x for x in a.regions if x.type == 'WINDOW'][0]
def probe():
    w, a, r = big(); cx, cy = r.x + r.width / 2, w.height - (r.y + r.height / 2)
    if a.type != 'IMAGE_EDITOR': return 0.25
    v0 = r.view2d.region_to_view(r.width / 2, r.height / 2); v1 = r.view2d.region_to_view(r.width / 2 + 100, r.height / 2)
    p = bpy.data.images['T8img'].pixels[:]
    print('T8PROBE scale=%.4f ctr=%.4f,%.4f mode=%s px=%.3f c=%.0f,%.0f' % (100 / max(1e-6, v1[0] - v0[0]), v0[0], v0[1], a.spaces[0].ui_mode, sum(p[i] for i in range(0, len(p), 4)), cx, cy)); sys.stdout.flush()
    return 0.25
def setup():
    im = bpy.data.images.new('T8img', 256, 256); im.generated_color = (0.5, 0.5, 0.5, 1)
    w, a, r = big(); a.type = 'IMAGE_EDITOR'; sp = a.spaces[0]; sp.image = im; sp.ui_mode = 'PAINT'
    bpy.app.timers.register(probe, first_interval=0.5)
    print('T8STAGE PAINT'); sys.stdout.flush()
    return None
bpy.app.timers.register(setup, first_interval=4.0)`;
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME,
  args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const ctx = await browser.newContext({ viewport: { width: 1400, height: 850 } });
const page = await ctx.newPage();
let last = "", stages = [];
page.on("console", (m) => { const t = m.text(); let i = t.indexOf("T8PROBE"); if (i >= 0) last = t.slice(i + 8);
  i = t.indexOf("T8STAGE"); if (i >= 0) { stages.push(t.slice(i + 8).trim().split(" ")[0]); } });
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
const P = () => { const m = last.match(/scale=([-\d.]+) ctr=([-\d.]+),([-\d.]+) mode=(\S+) px=([-\d.]+) c=([-\d.]+),([-\d.]+)/);
  return { scale: +m[1], ctr: [+m[2], +m[3]], mode: m[4], sig: m[5], cx: +m[6] / DPR, cy: +m[7] / DPR }; };
/* 2 fingers on a horizontal line around (cx, cy): half spread s0 → s1, centroid moved by (dx, dy), 60 steps at 60 Hz. */
async function gesture(s0, s1, dx, dy) {
  const { cx, cy } = P();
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

await wait(3000); await page.keyboard.press("Escape"); await wait(800);   /* close splash (else it eats the gestures) */
async function drag1() {   /* control: Pencil (pointerType pen) stroke across the sphere must change the mode's data (proves the probe sees strokes) */
  const { cx, cy } = P();
  const pen = (type, x, y, buttons) => cdp.send("Input.dispatchMouseEvent", { type, x: box.x + x, y: box.y + y, button: type === "mouseMoved" && !buttons ? "none" : "left", buttons, pointerType: process.env.T8MOUSE ? "mouse" : "pen", force: 0.8, clickCount: type === "mouseMoved" ? 0 : 1 });
  await pen("mouseMoved", cx - 260, cy - 60, 0); await pen("mousePressed", cx - 260, cy - 60, 1);
  for (let i = 1; i <= 40; i++) { await pen("mouseMoved", cx - 260 + i * 6, cy - 60 + i * 3 + Math.sin(i / 3) * 20, 1); await wait(16); }
  await pen("mouseReleased", cx - 20, cy + 60, 0); await wait(1500);
}
{ await waitStage("PAINT"); await wait(2500); const a = P();
  await gesture(80, 120, -150, 60); await wait(600); const b = P();
  await drag1(); const c = P();
  const ratio = b.scale / a.scale, moved = Math.hypot(b.ctr[0] - a.ctr[0], b.ctr[1] - a.ctr[1]);
  check("image_paint", a.mode === "PAINT" && Math.abs(ratio - 1.5) < 0.06 && moved > 0.01 && b.sig === a.sig && c.sig !== b.sig,
    `mode ${a.mode} 2-finger: scale ratio=${ratio.toFixed(3)} want 1.5 ctrΔ=${moved.toFixed(3)} px ${a.sig}→${b.sig} (want same); Pencil control ${b.sig}→${c.sig} (want changed)`);
}
console.log("T8 " + (bad ? "FAIL" : "PASS"));
await browser.close();
