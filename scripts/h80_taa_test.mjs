// H80 (12. 12.): iPad MP lite static noise vs taa_samples. One session (Q default lean sim iPad), Material Preview of
// monkey (rough metal) + SSS sphere + rough glass cube on a plane; the page sets eevee.taa_samples to each N of H80N
// (default 1,4,8,16,64) every STEP s via /tmp/h80_cmd (no long timers: H70). Per N: screenshot after settle (out/h80_N.png), 3D-view redraws while settling and
// while it should be idle (POST_PIXEL draw handler count), GPU tex MB + wasm heap used. Last N = reference for the noise diff
// (done by h80_taa_win.sh with imgdiff). Output H80 lines.
const { chromium } = await import(process.env.PW || "playwright");
const Q = process.env.Q || "cycles=0&webkit_sim=1&ipad=1";
const NS = (process.env.H80N || "1,4,8,16,64").split(",").map(Number);
const STEP = +(process.env.H80STEP || 16);
const SET0 = 15;   // s after the scene is built: MP compiled
const expr = `import bpy, sys
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
def mat(name, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    for k, v in kw.items(): b.inputs[k].default_value = v
    return m
bpy.ops.mesh.primitive_monkey_add(location=(-1.6, 0, 0)); o = bpy.context.object; bpy.ops.object.shade_smooth()
o.data.materials.append(mat('Metal', **{'Metallic': 1.0, 'Roughness': 0.45, 'Base Color': (0.9, 0.5, 0.2, 1)}))
bpy.ops.mesh.primitive_uv_sphere_add(location=(0.6, 0, 0)); o = bpy.context.object; bpy.ops.object.shade_smooth()
o.data.materials.append(mat('SSS', **{'Subsurface Weight': 1.0, 'Base Color': (0.8, 0.3, 0.3, 1)}))
bpy.ops.mesh.primitive_cube_add(size=1.2, location=(2.4, 0, 0))
bpy.context.object.data.materials.append(mat('Glass', **{'Transmission Weight': 1.0, 'Roughness': 0.3}))
bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 0, -1))
for a in bpy.context.window_manager.windows[0].screen.areas:
    if a.type == 'VIEW_3D':
        s = a.spaces[0]; s.shading.type = '${process.env.H80SHADE || "MATERIAL"}'; s.overlay.show_overlays = False
        r = s.region_3d; r.view_location = (0.4, 0, 0); r.view_distance = 7.5
        import mathutils; r.view_rotation = mathutils.Euler((1.2, 0, 0.35)).to_quaternion()
_fr = [0]
def _draw(): _fr[0] += 1
bpy.types.SpaceView3D.draw_handler_add(_draw, (), 'WINDOW', 'POST_PIXEL')
import os
def poll():
    if os.path.exists('/tmp/h80_cmd'):
        c = open('/tmp/h80_cmd').read().strip(); os.remove('/tmp/h80_cmd')
        if c == '?': print('H80FR %d %d' % (_fr[0], bpy.context.scene.eevee.taa_samples))
        else:
            for sc in bpy.data.scenes: sc.eevee.taa_samples = int(c)
            for a in bpy.context.window_manager.windows[0].screen.areas: a.tag_redraw()
            print('H80SET %s %d' % (c, _fr[0]))
        sys.stdout.flush()
    return 0.2
bpy.app.timers.register(poll, first_interval=1.0)
print('H80READY'); sys.stdout.flush()`;
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const page = await (await browser.newContext({ viewport: { width: 1400, height: 850 } })).newPage();
let ready = false, lastFr = null, taa = null, setAck = null;
page.on("console", (m) => { const t = m.text().trim(); if (t === "H80READY") ready = true; /* exact: the args echo contains it too */
  const f = /^H80FR (\d+) (\d+)$/.exec(t); if (f) { lastFr = +f[1]; taa = +f[2]; }
  const a = /^H80SET (\d+) \d+$/.exec(t); if (a) setAck = +a[1];
  if (/MPLITE_EEVEE|RuntimeError|abort\(/.test(t)) console.log("H80LOG " + t.slice(0, 160)); });
page.on("pageerror", (e) => console.log("PAGEERROR", String(e).slice(0, 200)));
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, expr);
await page.goto("http://localhost:5173/?perf=1&tel=0&" + Q, { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
await page.getByRole("button", { name: /Launch Blender/ }).click();
for (let i = 0; i < 300; i++) { if ((await page.evaluate(() => window.__BGUI__ || {})).window) break; await new Promise(r => setTimeout(r, 1000)); }
const wait = (ms) => new Promise(r => setTimeout(r, ms));
await wait(5000); await page.keyboard.press("Escape"); await page.mouse.move(2, 2);
const cmd = (c) => page.evaluate((c) => { try { Module.FS.unlink("/tmp/h80_cmd"); } catch {} Module.FS.writeFile("/tmp/h80_cmd", c); }, c); /* writeFile appends: an unread "?" became "??" */
const frames = async () => { lastFr = null; await cmd("?"); for (let i = 0; i < 50 && lastFr === null; i++) await wait(100); return lastFr; };
const gpu = () => page.evaluate(() => [(window.__PERF__ || {}).tex_mb, Math.round((window.__PERF__ || {}).heap_used_mb || 0)]);
for (let i = 0; i < 600 && !ready; i++) await wait(100);
if (!ready) console.log("H80 FAIL no H80READY");
await wait(SET0 * 1000); /* MP shaders compiled, first accumulation done */
for (let i = 0; i < 24 && (await frames()) === null; i++); /* loaded PC: Blender still compiles, no answer yet */
await wait(5000); console.log(`H80 default_taa=${taa}`); /* the MP lite value this build applies */
for (const n of NS) {
  const f0 = await frames(); const ts = Date.now(); setAck = null; await cmd(String(n));
  /* the command file holds one command: wait for the ack before the next write (a '?' would overwrite the set) */
  for (let i = 0; i < 50 && setAck !== n; i++) await wait(50);
  if (setAck !== n) { console.log(`H80 FAIL N=${n} not applied`); continue; }
  /* settle_ms: time until the redraw count stops growing (stable for 1 s); poll every 150 ms */
  let last = f0, stableAt = Date.now(), settleMs = null;
  while (Date.now() - ts < STEP * 1000 - 6000) { await wait(150); const f = await frames(); if (f !== last) { last = f; stableAt = Date.now(); } else if (settleMs === null && Date.now() - stableAt > 1000 && f > f0) settleMs = stableAt - ts; }
  const f1 = await frames(); const [tex, heap] = await gpu();
  await page.screenshot({ path: `out/h80_${n}.png` });
  await wait(4000); const f2 = await frames();
  console.log(`H80 N=${n} settle_frames=${f1 - f0} settle_ms=${settleMs} idle_frames_4s=${f2 - f1} tex_mb=${tex} heap_used_mb=${heap}`);
}
console.log("H80 DONE");
await browser.close();
