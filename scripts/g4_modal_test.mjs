// G4: one finger must drive ANY running modal operator, not only the 6 key-bar keys: hardware-keyboard G, Ctrl+B (bevel),
// Shift+D (duplicate) and a Python/menu-invoked Move → 1-finger drag moves (view does not orbit), tap confirms. Idle drag
// still orbits, and Blender reports no modal operator when idle. Output "G4 <case> ... ok|BAD" + "G4 PASS|FAIL".
const { chromium } = await import(process.env.PW || "playwright");
const Q = process.env.Q || "cycles=0&webkit_sim=1&ipad=1";
const expr = `import bpy, sys, bmesh
def probe():
    w = bpy.context.window_manager.windows[0]; s = w.screen
    a = max(s.areas, key=lambda a: a.width * a.height); r = [x for x in a.regions if x.type == 'WINDOW'][0]
    cx, cy = r.x + r.width / 2, w.height - (r.y + r.height / 2)
    o = bpy.context.view_layer.objects.active; q = a.spaces[0].region_3d.view_rotation
    bm = bmesh.from_edit_mesh(o.data) if o and o.mode == 'EDIT' else None
    nv = len(bm.verts) if bm else (len(o.data.vertices) if o and o.type == 'MESH' else 0)
    sv = sum(1 for v in bm.verts if v.select) if bm else 0
    mo = ','.join(x.bl_idname for x in w.modal_operators) or '-'
    print('G4PROBE ob=%s:%.3f,%.3f,%.3f n=%d nv=%d rot=%.4f,%.4f,%.4f,%.4f mode=%s modal=%s c=%.0f,%.0f sv=%d' % (o.name if o else '-', *(o.location if o else (0, 0, 0)), len(bpy.data.objects), nv, *q, o.mode if o else '-', mo, cx, cy, sv)); sys.stdout.flush()
    return 0.2
bpy.app.timers.register(probe, first_interval=3.0)`;
const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME,
  args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const ctx = await browser.newContext({ viewport: { width: 1400, height: 850 } });
const page = await ctx.newPage();
let last = "";
page.on("console", (m) => { const t = m.text(); const i = t.indexOf("G4PROBE"); if (i >= 0) last = t.slice(i + 8); });
page.on("pageerror", (e) => console.log("PAGEERROR", String(e).slice(0, 200)));
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, expr);
await page.goto("http://localhost:5173/?touch=1&" + Q, { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
await page.getByRole("button", { name: /Launch Blender/ }).click();
for (let i = 0; i < 300; i++) { if ((await page.evaluate(() => window.__BGUI__ || {})).window) break; await new Promise(r => setTimeout(r, 1000)); }
const wait = (ms) => new Promise(r => setTimeout(r, ms));
for (let i = 0; i < 120 && !last; i++) await wait(500);
await wait(4000); await page.keyboard.press("Escape"); await wait(800);
const cdp = await ctx.newCDPSession(page);
const box = await page.locator("#canvas").boundingBox();
const DPR = await page.evaluate(() => window.__DPR__ || 1);
const S = () => { const m = last.match(/ob=(\S+):([-\d.]+),([-\d.]+),([-\d.]+) n=(\d+) nv=(\d+) rot=([-\d.,]+) mode=(\S+) modal=(\S+) c=([-\d.]+),([-\d.]+)/);
  return { name: m[1], ob: [+m[2], +m[3], +m[4]], n: +m[5], nv: +m[6], rot: m[7].split(",").map(Number), mode: m[8], modal: m[9], cx: +m[10] / DPR, cy: +m[11] / DPR }; };
const cppModal = () => page.evaluate(() => (window.Module && window.Module._blender_web_modal_running ? window.Module._blender_web_modal_running() : -1));
const touch = (type, pts) => cdp.send("Input.dispatchTouchEvent", { type, touchPoints: pts.map(([x, y], id) => ({ x: box.x + x, y: box.y + y, id, radiusX: 4, radiusY: 4, force: 1 })) });
async function drag(dx, dy) { const { cx, cy } = S(); const x0 = cx - 60, y0 = cy + 40;
  await touch("touchStart", [[x0, y0]]); await wait(40);
  for (let i = 1; i <= 30; i++) { await touch("touchMove", [[x0 + dx * i / 30, y0 + dy * i / 30]]); await wait(16); }
  await touch("touchEnd", []); await wait(700); }
async function tap() { const { cx, cy } = S(); await touch("touchStart", [[cx + 30, cy + 30]]); await wait(60); await touch("touchEnd", []); await wait(900); }
let bad = 0;
const check = (name, ok, info) => { if (!ok) bad++; console.log(`G4 ${name} ${info} ${ok ? "ok" : "BAD"}`); };
const rotd = (a, b) => Math.max(...a.map((v, i) => Math.abs(v - b[i])));
const pm = (x) => page.mouse.move(box.x + S().cx + x, box.y + S().cy + 20);

check("idle_not_modal", (await cppModal()) === 0, "blender_web_modal_running=" + (await cppModal()));
// 1. idle finger drag still orbits
let s0 = S(); await drag(120, 0); let s1 = S();
check("idle_drag_orbits", rotd(s0.rot, s1.rot) > 0.01 && Math.hypot(...s1.ob) < 1e-3, "rot " + s0.rot + " -> " + s1.rot);
// 2. hardware-keyboard G → finger drag moves the object, view does not orbit, tap confirms
await pm(0); await page.keyboard.press("g"); await wait(500);
s0 = S(); const armed = await cppModal(); await drag(140, 60); s1 = S();
const free = s1.ob.filter((v) => Math.abs(v) > 0.01).length;   /* MMB press inside transform = axis lock: only 1 component moves */
check("hwG_drag_moves", s1.modal.includes("TRANSFORM") && Math.hypot(...s1.ob) > 0.1 && free >= 2 && rotd(s0.rot, s1.rot) < 1e-3, `cpp=${armed} ob ${s1.ob} free_axes ${free} modal ${s1.modal} rotd ${rotd(s0.rot, s1.rot).toFixed(4)}`);
await tap(); let s2 = S();
const jump = Math.hypot(s2.ob[0] - s1.ob[0], s2.ob[1] - s1.ob[1], s2.ob[2] - s1.ob[2]);   /* tap confirms where it is, no jump to the finger */
check("hwG_tap_confirms", s2.modal === "-" && Math.hypot(...s2.ob) > 0.1 && jump < 0.05 && (await cppModal()) === 0, `ob ${s2.ob} jump ${jump.toFixed(3)} modal ${s2.modal}`);
// 3. Shift+D duplicate → drag → tap: a 2nd object, moved away from the first
const n0 = S().n; await pm(0); await page.keyboard.press("Shift+D"); await wait(600);
s0 = S(); await drag(0, 90); await tap(); s1 = S();
check("hwShiftD_dup_moves", s1.n === n0 + 1 && s1.modal === "-" && Math.hypot(s1.ob[0] - s2.ob[0], s1.ob[1] - s2.ob[1], s1.ob[2] - s2.ob[2]) > 0.1, `n ${n0}->${s1.n} ${s1.name} ${s1.ob} vs ${s2.ob} modal ${s1.modal}`);
// 4. Edit Mode, hardware Ctrl+B (bevel, all selected) → drag → tap: more vertices
await pm(0); await page.keyboard.press("Alt+G"); await wait(500);   /* object back to the view centre: bevel width = cursor distance from it */
await page.keyboard.press("Tab"); await wait(800); await page.keyboard.press("a"); await wait(300);
s0 = S(); await pm(-40); await page.keyboard.press("Control+B"); await wait(500);
const armB = await cppModal();
if (process.env.G4MOUSE) { await page.mouse.move(box.x + S().cx - 160, box.y + S().cy + 20, { steps: 10 }); await wait(500); console.log("G4 dbg after mouse " + last); await page.mouse.click(box.x + S().cx - 160, box.y + S().cy + 20); await wait(800); }
else { await drag(-150, 0); await tap(); }
s1 = S();
check("hwCtrlB_bevel", s0.mode === "EDIT" && s1.nv > s0.nv && s1.modal === "-", `cpp=${armB} nv ${s0.nv}->${s1.nv} mode ${s0.mode} modal ${s1.modal}`);
// 5. box select (gesture) is reported as 2
await pm(0); await page.keyboard.press("b"); await wait(500);
const armBox = await cppModal(); s1 = S(); await page.keyboard.press("Escape"); await wait(500);
check("box_select_gesture", armBox === 2, `cpp=${armBox} modal ${s1.modal}`);
check("idle_again", (await cppModal()) === 0 && S().modal === "-", "cpp=" + (await cppModal()));
console.log(bad ? "G4 FAIL" : "G4 PASS");
await browser.close();
