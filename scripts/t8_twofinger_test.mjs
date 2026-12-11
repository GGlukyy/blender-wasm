// T8(0): 2-finger pan + pinch at the same time (touch.js → blender_web_touch_nav → GHOST trackpad events).
// Synthetic CDP touch in the biggest area: 3D View (pure pinch = exact finger ratio, pure pan = content follows the
// fingers 1:1, pinch+pan together = both change), then the same area as UV editor and Shader node editor (pan + zoom
// together). Output "T8 <case> ... ok|BAD" lines + "T8 PASS|FAIL". Q = page query (default lean sim iPad).
const { chromium } = await import(process.env.PW || "playwright");
const Q = process.env.Q || "cycles=0&webkit_sim=1&ipad=1";
const expr = `import bpy, sys
from bpy_extras import view3d_utils
st = {'i': 0, 't': 0.0}
STAGES = [('VIEW_3D', None, 30), ('VIEW_3D', 'CAMERA', 8), ('IMAGE_EDITOR', 'UV', 14), ('NODE_EDITOR', 'ShaderNodeTree', 14)]
def big():
    s = bpy.context.window_manager.windows[0].screen
    return max(s.areas, key=lambda a: a.width * a.height)
def probe():
    w = bpy.context.window_manager.windows[0]; a = big()
    r = [x for x in a.regions if x.type == 'WINDOW'][0]
    cx, cy = r.x + r.width / 2, w.height - (r.y + r.height / 2)
    if a.type == 'VIEW_3D':
        rv = a.spaces[0].region_3d; l = rv.view_location
        p = view3d_utils.location_3d_to_region_2d(r, rv, (0, 0, 0))
        out = 'v3d dist=%.4f loc=%.4f,%.4f,%.4f cube=%.1f,%.1f camzoom=%.4f' % (rv.view_distance, l.x, l.y, l.z, p.x, p.y, rv.view_camera_zoom)
    else:
        v0 = r.view2d.region_to_view(r.width / 2, r.height / 2); v1 = r.view2d.region_to_view(r.width / 2 + 100, r.height / 2)
        out = 'v2d scale=%.4f ctr=%.4f,%.4f' % (100 / max(1e-6, v1[0] - v0[0]), v0[0], v0[1])
    print('T8PROBE %s area=%s c=%.0f,%.0f' % (out, a.type, cx, cy)); sys.stdout.flush()
    return 0.25
def stage():
    if st['i'] >= len(STAGES):
        print('T8STAGE done'); sys.stdout.flush(); return None
    t, ui, dur = STAGES[st['i']]
    a = big(); a.type = t
    if ui == 'CAMERA': a.spaces[0].region_3d.view_perspective = 'CAMERA'
    elif ui: a.ui_type = ui
    if t == 'IMAGE_EDITOR':
        bpy.ops.object.mode_set(mode='EDIT') if bpy.context.object and bpy.context.object.mode != 'EDIT' else None
    print('T8STAGE %s' % ('CAMERA' if ui == 'CAMERA' else t)); sys.stdout.flush()
    if ${process.env.T8DBG ? 1 : 0} and t == 'IMAGE_EDITOR': bpy.app.debug_handlers = True; bpy.app.debug_events = True
    st['i'] += 1
    return float(dur)
def setup():
    bpy.app.timers.register(probe, first_interval=0.5)
    bpy.app.timers.register(stage, first_interval=1.0)
    return None
bpy.app.timers.register(setup, first_interval=4.0)`;
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME,
  args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const ctx = await browser.newContext({ viewport: { width: 1400, height: 850 } });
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
const P = () => {
  const m = last.match(/ c=([-\d.]+),([-\d.]+)/), o = { cx: +m[1] / DPR, cy: +m[2] / DPR };
  let k; if ((k = last.match(/dist=([-\d.]+) loc=([-\d.,]+) cube=([-\d.]+),([-\d.]+) camzoom=([-\d.]+)/))) Object.assign(o, { dist: +k[1], loc: k[2].split(",").map(Number), cube: [+k[3], +k[4]], camzoom: +k[5] });
  if ((k = last.match(/scale=([-\d.]+) ctr=([-\d.]+),([-\d.]+)/))) Object.assign(o, { scale: +k[1], ctr: [+k[2], +k[3]] });
  return o;
};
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

await waitStage("VIEW_3D"); await wait(4000); await page.keyboard.press("Escape"); await wait(800);
if (process.env.T8SHOT) await page.screenshot({ path: process.env.T8SHOT });
let a = P(), b;
await gesture(80, 160, 0, 0); b = P();                         /* pinch out ×2 → distance ×0.5 */
check("3d_pinch", Math.abs(b.dist / a.dist - 0.5) < 0.025 && Math.hypot(b.cube[0] - a.cube[0], b.cube[1] - a.cube[1]) < 4,
  `dist ${a.dist.toFixed(3)}→${b.dist.toFixed(3)} ratio=${(b.dist / a.dist).toFixed(3)} want 0.500`);
a = b; await gesture(90, 90, 150, 60); b = P();                /* pan → cube follows the fingers (region y is up) */
const mx = b.cube[0] - a.cube[0], my = b.cube[1] - a.cube[1];
check("3d_pan", Math.abs(mx / DPR - 150) < 20 && Math.abs(my / DPR + 60) < 12 && Math.abs(b.dist / a.dist - 1) < 0.01,
  `cube moved ${(mx / DPR).toFixed(1)},${(my / DPR).toFixed(1)} css px want 150,-60 dist ratio=${(b.dist / a.dist).toFixed(3)}`);
a = b; await gesture(150, 100, -200, 0); b = P();              /* pinch in ×1.5 while panning left: both at once */
const locd = Math.hypot(...b.loc.map((v, i) => v - a.loc[i]));
check("3d_pinchpan", Math.abs(b.dist / a.dist - 1.5) < 0.075 && locd > 0.05 && b.cube[0] < a.cube[0] - 50,
  `dist ratio=${(b.dist / a.dist).toFixed(3)} want 1.500 locΔ=${locd.toFixed(3)} cube x ${a.cube[0].toFixed(0)}→${b.cube[0].toFixed(0)}`);

/* camera view: frame scale factor (BKE_screen_view3d_zoom_to_fac) follows the fingers too */
const camfac = (z) => ((Math.SQRT2 + z / 50) ** 2) / 4;
await waitStage("CAMERA"); a = P();
await gesture(80, 120, 0, 0); b = P();
check("cam_pinch", Math.abs(camfac(b.camzoom) / camfac(a.camzoom) - 1.5) < 0.06, `camzoom ${a.camzoom.toFixed(2)}→${b.camzoom.toFixed(2)} frame ratio=${(camfac(b.camzoom) / camfac(a.camzoom)).toFixed(3)} want 1.500`);

for (const [st, nm] of [["IMAGE_EDITOR", "uv"], ["NODE_EDITOR", "node"]]) {
  await waitStage(st); a = P();
  await gesture(90, 90, 120, 50); b = P();                     /* pure pan right/down */
  check(`${nm}_pan`, Math.abs(b.scale / a.scale - 1) < 0.01 && b.ctr[0] < a.ctr[0] && b.ctr[1] > a.ctr[1],
    `scale ${a.scale.toFixed(3)}→${b.scale.toFixed(3)} ctr ${a.ctr.map((v) => v.toFixed(2))}→${b.ctr.map((v) => v.toFixed(2))} (want view centre left/up)`);
  a = b; await gesture(80, 130, 120, 50); b = P();                    /* pinch out + pan right/down together */
  check(`${nm}_pinchpan`, Math.abs(b.scale / a.scale - 1.625) < 0.065 && b.ctr[0] < a.ctr[0] && b.ctr[1] > a.ctr[1],
    `scale ${a.scale.toFixed(3)}→${b.scale.toFixed(3)} ctr ${a.ctr.map((v) => v.toFixed(2))}→${b.ctr.map((v) => v.toFixed(2))} ratio=${(b.scale / a.scale).toFixed(3)} (want 1.625 = finger ratio, view centre moves left/up)`);
}
console.log(bad || !hasNav ? "T8 FAIL" : "T8 PASS");
await browser.close();
