// T8 (11. 12.): 2-finger pan + pinch in Edit / Sculpt / Vertex / Weight / Texture Paint / Grease Pencil Draw mode: view moves + zooms by the finger ratio
// and the mode's data stays unchanged (no stray stroke / selection); a Pencil stroke afterwards must change it (control).
// Output "T8 <mode> ... ok|BAD" + "T8 PASS|FAIL". Q = page query (default lean sim iPad).
const { chromium } = await import(process.env.PW || "playwright");
const Q = process.env.Q || "cycles=0&webkit_sim=1&ipad=1";
const expr = `import bpy, sys
from bpy_extras import view3d_utils
st = {'i': 0}
STAGES = [('EDIT', 20), ('SCULPT', 20), ('VERTEX_PAINT', 20), ('WEIGHT_PAINT', 20), ('TEXTURE_PAINT', 20), ('PAINT_GREASE_PENCIL', 20)]
def v3d():
    w = bpy.context.window_manager.windows[0]
    a = max(w.screen.areas, key=lambda a: a.width * a.height)
    return w, a, [x for x in a.regions if x.type == 'WINDOW'][0]
def sig():
    o = bpy.context.object; me = o.data
    if o.mode == 'EDIT':
        import bmesh; bm = bmesh.from_edit_mesh(me); return 'sel=%d' % sum(v.select for v in bm.verts)
    if o.mode == 'SCULPT': return 'co=%.4f' % sum(v.co.x + 2 * v.co.y + 3 * v.co.z for v in me.vertices)
    if o.mode == 'VERTEX_PAINT':
        ca = me.color_attributes.active_color; return 'col=%.3f' % (sum(c.color[0] + c.color[1] for c in ca.data) if ca else -1)
    if o.mode == 'WEIGHT_PAINT':
        g = o.vertex_groups.active.index; return 'w=%.3f' % sum(x.weight for v in me.vertices for x in v.groups if x.group == g)
    if o.mode == 'PAINT_GREASE_PENCIL': return 'gp=%d' % sum(len(st.points) for l in me.layers for f in l.frames for st in f.drawing.strokes)
    if o.mode == 'TEXTURE_PAINT':
        im = bpy.data.images['T8img']; p = im.pixels[:]; return 'px=%.3f' % sum(p[i] for i in range(0, len(p), 4))
    return 'none'
def probe():
    w, a, r = v3d(); cx, cy = r.x + r.width / 2, w.height - (r.y + r.height / 2)
    rv = a.spaces[0].region_3d; l = rv.view_location
    print('T8PROBE v3d dist=%.4f loc=%.4f,%.4f,%.4f mode=%s %s c=%.0f,%.0f' % (rv.view_distance, l.x, l.y, l.z, bpy.context.mode, sig(), cx, cy)); sys.stdout.flush()
    return 0.25
def stage():
    if st['i'] >= len(STAGES):
        print('T8STAGE done'); sys.stdout.flush(); return None
    m, dur = STAGES[st['i']]; o = bpy.context.object
    w, a, r = v3d()
    with bpy.context.temp_override(window=w, screen=w.screen, area=a, region=r):
        if o.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
        if m == 'PAINT_GREASE_PENCIL':
            g = bpy.data.objects['T8gp']; bpy.context.view_layer.objects.active = g; g.select_set(True)
        bpy.ops.object.mode_set(mode=m)
        if m == 'EDIT': bpy.ops.mesh.select_all(action='DESELECT')
    ts = bpy.context.tool_settings
    if m == 'TEXTURE_PAINT': ts.image_paint.mode = 'IMAGE'; ts.image_paint.canvas = bpy.data.images['T8img']
    a.spaces[0].region_3d.view_distance = 6.0; a.spaces[0].region_3d.view_location = (0, 0, 0)
    print('T8STAGE %s' % m); sys.stdout.flush()
    st['i'] += 1
    return float(dur)
def setup():
    for x in list(bpy.data.objects): bpy.data.objects.remove(x, do_unlink=True)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=1.5); o = bpy.context.object
    bpy.ops.object.shade_smooth(); o.vertex_groups.new(name='G')
    o.data.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER'); o.data.color_attributes.active_color = o.data.color_attributes['Col']
    im = bpy.data.images.new('T8img', 64, 64); im.generated_color = (0.5, 0.5, 0.5, 1); mat = bpy.data.materials.new('T8m'); mat.use_nodes = True
    n = mat.node_tree.nodes.new('ShaderNodeTexImage'); n.image = im; mat.node_tree.nodes.active = n; o.data.materials.append(mat)
    bpy.ops.object.grease_pencil_add(type='EMPTY'); bpy.context.object.name = 'T8gp'
    bpy.context.view_layer.objects.active = o; o.select_set(True)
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
const P = () => {
  const m = last.match(/ c=([-\d.]+),([-\d.]+)/), o = { cx: +m[1] / DPR, cy: +m[2] / DPR };
  const k = last.match(/dist=([-\d.]+) loc=([-\d.,]+) mode=(\S+) (\S+)/); Object.assign(o, { dist: +k[1], loc: k[2].split(",").map(Number), mode: k[3], sig: k[4] });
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
async function drag1() {   /* control: Pencil (pointerType pen) stroke across the sphere must change the mode's data (proves the probe sees strokes) */
  const { cx, cy } = P();
  const pen = (type, x, y, buttons) => cdp.send("Input.dispatchMouseEvent", { type, x: box.x + x, y: box.y + y, button: type === "mouseMoved" && !buttons ? "none" : "left", buttons, pointerType: process.env.T8MOUSE ? "mouse" : "pen", force: 0.8, clickCount: type === "mouseMoved" ? 0 : 1 });
  await pen("mouseMoved", cx - 260, cy - 60, 0); await pen("mousePressed", cx - 260, cy - 60, 1);
  for (let i = 1; i <= 40; i++) { await pen("mouseMoved", cx - 260 + i * 6, cy - 60 + i * 3 + Math.sin(i / 3) * 20, 1); await wait(16); }
  await pen("mouseReleased", cx - 20, cy + 60, 0); await wait(1500);
}
for (const st of ["EDIT", "SCULPT", "VERTEX_PAINT", "WEIGHT_PAINT", "TEXTURE_PAINT", "PAINT_GREASE_PENCIL"]) {
  await waitStage(st); await wait(1500); let a = P();
  for (let i = 0; i < 20 && !a.mode.startsWith(st.split("_")[0].replace("VERTEX", "PAINT").replace("WEIGHT", "PAINT").replace("TEXTURE", "PAINT").replace("PAINT_GREASE", "PAINT")); i++) { await wait(500); a = P(); }
  await gesture(80, 120, -150, 60); await wait(600); const b = P();   /* 2 fingers on the mesh: pinch out x1.5 + pan */
  await drag1(); const c = P();
  const locd = Math.hypot(...b.loc.map((v, i) => v - a.loc[i])), ratio = b.dist / a.dist;
  check(st.toLowerCase(), a.mode === b.mode && Math.abs(ratio - 1 / 1.5) < 0.035 && locd > 0.05 && b.sig === a.sig && c.sig !== b.sig,
    `mode ${a.mode}→${b.mode} 2-finger: dist ratio=${ratio.toFixed(3)} want 0.667 locΔ=${locd.toFixed(3)} data ${a.sig}→${b.sig} (want same); Pencil control ${b.sig}→${c.sig} (want changed)`);
}
{ /* fingers lifted one by one (usual on iPad): after the 1st lift the remaining finger must neither orbit nor paint */
  await wait(1000); const a = P(), { cx, cy } = a;
  if (process.env.T8DBG) await page.evaluate(() => { window.__pe = []; const c = document.getElementById("canvas");
    for (const t of ["pointerdown", "pointerup", "pointercancel", "touchend", "touchstart"]) c.addEventListener(t, (e) => window.__pe.push(t + ":" + (e.pointerId ?? [...e.changedTouches].map((x) => x.identifier).join("/"))), true); });
  await touch("touchStart", [[cx - 90, cy], [cx + 90, cy]]); await wait(30);
  for (let i = 1; i <= 30; i++) { await touch("touchMove", [[cx - 90 - i * 2, cy], [cx + 90 + i * 2, cy]]); await wait(16); }
  await wait(300); const b = P();
  /* CDP touchEnd releases the LISTED points (a point missing from a touchMove is NOT released). Left finger (id 0) up, right one (id 1) stays and drags. */
  const t1 = (x, y) => cdp.send("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: [{ x: box.x + x, y: box.y + y, id: 1, radiusX: 4, radiusY: 4, force: 1 }] });
  await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [{ x: box.x + cx - 150, y: box.y + cy, id: 0, radiusX: 4, radiusY: 4, force: 1 }] }); await wait(50);
  for (let i = 1; i <= 30; i++) { await t1(cx + 150 - i * 6, cy + i * 3); await wait(16); }
  if (process.env.T8DBG) console.log("T8 dbg events " + JSON.stringify(await page.evaluate(() => window.__pe)));
  await touch("touchEnd", []); await wait(1200); const c = P();
  check("lift_one", Math.abs(b.dist / a.dist - 1) > 0.05 && Math.abs(c.dist / b.dist - 1) < 0.002 && Math.hypot(...c.loc.map((v, i) => v - b.loc[i])) < 0.002 && c.sig === b.sig,
    `pinch dist ${a.dist}→${b.dist}; after 1st lift drag: dist ${c.dist} loc ${c.loc} data ${b.sig}→${c.sig} (want unchanged)`);
}
console.log("T8 " + (bad ? "FAIL" : "PASS"));
await browser.close();
