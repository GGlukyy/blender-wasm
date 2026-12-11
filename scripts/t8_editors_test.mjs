// T8 (11. 12.): 2-finger pan/pinch in other editors (text, outliner, graph, dopesheet, sequencer, spreadsheet, properties, file browser, NLA, console, info).
// (base: T8(0): 2-finger pan + pinch at the same time (touch.js → blender_web_touch_nav → GHOST trackpad events).
// Synthetic CDP touch in the biggest area: 3D View (pure pinch = exact finger ratio, pure pan = content follows the
// fingers 1:1, pinch+pan together = both change), then the same area as UV editor and Shader node editor (pan + zoom
// together). Output "T8 <case> ... ok|BAD" lines + "T8 PASS|FAIL". Q = page query (default lean sim iPad).
const { chromium } = await import(process.env.PW || "playwright");
const Q = process.env.Q || "cycles=0&webkit_sim=1&ipad=1";
const expr = `import bpy, sys
from bpy_extras import view3d_utils
st = {'i': 0, 't': 0.0}
STAGES = [(t, u, 20) for t, u in [('TEXT_EDITOR', None), ('OUTLINER', None), ('GRAPH_EDITOR', 'FCURVES'), ('DOPESHEET_EDITOR', 'DOPESHEET'), ('SEQUENCE_EDITOR', None), ('SPREADSHEET', None), ('PROPERTIES', None), ('NLA_EDITOR', None), ('CONSOLE', None), ('INFO', None), ('CLIP_EDITOR', None), ('NODE_EDITOR', 'GeometryNodeTree')]]
def big():
    s = bpy.context.window_manager.windows[0].screen
    return max(s.areas, key=lambda a: a.width * a.height)
def probe():
    w = bpy.context.window_manager.windows[0]; a = big()
    r = [x for x in a.regions if x.type == 'WINDOW'][0]
    cx, cy = r.x + r.width / 2, w.height - (r.y + r.height / 2)
    if a.type == 'TEXT_EDITOR':
        out = 'txt top=%d' % a.spaces[0].top
    elif a.type == 'VIEW_3D':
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
    if t == 'TEXT_EDITOR':
        tx = bpy.data.texts.new('t8'); tx.write('\\n'.join('line %d' % i for i in range(400))); a.spaces[0].text = tx; a.spaces[0].top = 0
    if t == 'OUTLINER' and len(bpy.data.objects) < 50:
        for i in range(80): bpy.data.objects.new('t8e%02d' % i, None); bpy.context.scene.collection.objects.link(bpy.data.objects['t8e%02d' % i])
    if t == 'SPREADSHEET':
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=30, y_subdivisions=30)
    if t in ('CONSOLE', 'INFO'):
        w = bpy.context.window_manager.windows[0]
        with bpy.context.temp_override(window=w, screen=w.screen, area=a, region=[x for x in a.regions if x.type == 'WINDOW'][0]):
            if t == 'CONSOLE':
                for i in range(200): bpy.ops.console.scrollback_append(text='t8 line %d' % i, type='OUTPUT')
            else:
                for i in range(120): bpy.ops.object.select_all(action='TOGGLE')
    if t == 'SEQUENCE_EDITOR' and not bpy.context.scene.sequence_editor: bpy.context.scene.sequence_editor_create()
    if t == 'GRAPH_EDITOR' and not bpy.data.objects['Cube'].animation_data:
        c = bpy.data.objects['Cube']
        for f in (1, 40, 120): c.location.x = f / 10; c.keyframe_insert('location', frame=f)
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

await wait(3000); await page.keyboard.press("Escape"); await wait(800);   /* close splash (else it eats the gestures) */
for (const st of ["TEXT_EDITOR", "OUTLINER", "GRAPH_EDITOR", "DOPESHEET_EDITOR", "SEQUENCE_EDITOR", "SPREADSHEET", "PROPERTIES", "NLA_EDITOR", "CONSOLE", "INFO", "CLIP_EDITOR", "NODE_EDITOR"]) {
  await waitStage(st); await wait(1000); const l0 = last;
  await gesture(90, 90, 100, -150); await wait(400); const l1 = last;     /* fingers up+right */
  await gesture(80, 130, 0, 0); await wait(400); const l2 = last;          /* pinch out */
  await gesture(90, 90, 0, 150); await wait(400); const l3 = last;         /* fingers down */
  console.log(`T8E ${st} || start ${l0} || pan ${l1} || pinch ${l2} || down ${l3}`);
  const g = (l) => { last = l; return P(); }, a0 = g(l0), a1 = g(l1), a2 = g(l2), a3 = g(l3);
  if (st === "TEXT_EDITOR") {   /* upstream MOUSEPAN text scroll = 1 line per 4 px (text_ops.cc), not 1:1 */
    const t = [l0, l1, l3].map((l) => +l.match(/top=(\d+)/)[1]);
    check("text", t[0] === 0 && t[1] >= 15 && t[2] <= 2, `top ${t.join("→")} (want 0→>=15→<=2; upstream MOUSEPAN text scroll truncates per event, back-scroll can end 1 line off)`);
    continue;
  }
  const px = (b, c, i) => (c.ctr[i] - b.ctr[i]) * b.scale / DPR, ratio = a2.scale / a1.scale;
  if (["OUTLINER", "SPREADSHEET", "CONSOLE", "INFO"].includes(st)) {   /* lists: vertical scroll 1:1 (console/info start at the bottom) */
    const up = px(a0, a1, 1), dn = px(a2, a3, 1), ok = st === "CONSOLE" || st === "INFO" ? Math.abs(dn - 150) < 12 : Math.abs(up + 150) < 12 && Math.abs(dn - 150) < 12;
    check(st.toLowerCase(), ok, `scroll up ${up.toFixed(1)} down ${dn.toFixed(1)} css px (want -150/+150)`);
  } else if (st === "PROPERTIES") {
    check("properties", Math.abs(ratio - 1.625) < 0.03, `pinch ratio=${ratio.toFixed(3)} want 1.625`);
  } else {
    const dx = px(a0, a1, 0);
    check(st.toLowerCase(), Math.abs(dx + 100) < 12 && Math.abs(ratio - 1.625) < 0.03, `pan x ${dx.toFixed(1)} css px want -100, pinch ratio=${ratio.toFixed(3)} want 1.625`);
  }
}
console.log("T8 " + (bad ? "FAIL" : "PASS"));
await browser.close();
