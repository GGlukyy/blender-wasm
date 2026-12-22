// H82 (13. 12.): iPad dark dots on the default cube with a Sky Texture world (Lukáš's scene: Multiple Scattering, sun disc,
// size 0.545°, elevation 1.4°, rotation 0°, altitude 100 m, air/aerosol/ozone 1, strength 1). One session (Q default
// lean sim iPad), shading H82SHADE (MATERIAL|RENDERED), H82PY = extra python run after the scene is set (variants).
// After settle: screenshot out/h82_<tag>.png + dark-dot count inside the cube (pixel luminance < 5x5 median - 30,
// i.e. isolated dark specks; silhouette edges are long, so they barely count). Output H82 lines.
const { chromium } = await import(process.env.PW || "playwright");
const Q = process.env.Q || "cycles=0&webkit_sim=1&ipad=1";
const TAG = process.env.H82TAG || "base";
const SETTLE = +(process.env.H82SETTLE || 25);
const expr = `import bpy, sys, math, mathutils
w = bpy.context.scene.world
if w is None: w = bpy.data.worlds.new('World'); bpy.context.scene.world = w
w.use_nodes = True; nt = w.node_tree
bg = nt.nodes.get('Background') or nt.nodes.new('ShaderNodeBackground')
sky = nt.nodes.new('ShaderNodeTexSky')
for k, v in (('sky_type', 'MULTIPLE_SCATTERING'), ('sun_disc', True), ('sun_size', math.radians(0.545)), ('sun_intensity', 1.0),
             ('sun_elevation', math.radians(1.4)), ('sun_rotation', 0.0), ('altitude', 100.0), ('air_density', 1.0),
             ('aerosol_density', 1.0), ('dust_density', 1.0), ('ozone_density', 1.0)):
    try: setattr(sky, k, v)
    except Exception as e: print('H82 skyattr', k, e)
nt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.0
print('H82 sky_type', sky.sky_type)
for a in bpy.context.window_manager.windows[0].screen.areas:
    if a.type == 'VIEW_3D':
        s = a.spaces[0]; s.shading.type = '${process.env.H82SHADE || "MATERIAL"}'; s.overlay.show_overlays = False
        r = s.region_3d; r.view_perspective = 'PERSP'; r.view_location = (0, 0, 0); r.view_distance = 6.5
        r.view_rotation = mathutils.Euler((1.25, 0, 0.75)).to_quaternion()
${process.env.H82PY || ""}
def _rep():
    e = bpy.context.scene.eevee
    print('H82 eevee taa=%d shadows=%s rt=%s sun_thr=%s' % (e.taa_samples, e.use_shadows, e.use_raytracing, getattr(w, 'sun_threshold', '?'))); sys.stdout.flush()
bpy.app.timers.register(_rep, first_interval=${SETTLE - 3})
print('H82READY'); sys.stdout.flush()`;
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const page = await (await browser.newContext({ viewport: { width: 1400, height: 850 } })).newPage();
let ready = false;
page.on("console", (m) => { const t = m.text().trim(); if (t === "H82READY") ready = true;
  if (/^H82 |WGPU_DEPTH_BIAS|MPLITE_EEVEE|RuntimeError|abort\(|Error/.test(t)) console.log("H82LOG " + t.slice(0, 200)); });
page.on("pageerror", (e) => console.log("PAGEERROR", String(e).slice(0, 200)));
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, expr);
await page.goto((process.env.BASE || "http://localhost:5173/") + "?perf=1&tel=0&" + Q, { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
await page.getByRole("button", { name: /Launch Blender|Spustit/ }).click();
const wait = (ms) => new Promise(r => setTimeout(r, ms));
for (let i = 0; i < 300; i++) { if ((await page.evaluate(() => window.__BGUI__ || {})).window) break; await wait(1000); }
await wait(5000); await page.keyboard.press("Escape"); await page.mouse.move(2, 2);
for (let i = 0; i < 600 && !ready; i++) await wait(100);
if (!ready) console.log("H82 FAIL no H82READY");
await wait(SETTLE * 1000);
const png = await page.screenshot({ path: `out/h82_${TAG}.png` });
const r = await page.evaluate(async (b64) => {
  const im = new Image(); await new Promise((res) => { im.onload = res; im.src = "data:image/png;base64," + b64; });
  /* inside the cube's silhouette (fixed view above, 1400x850): sky dither outside would dominate the count */
  const bx = [430, 290, 720, 570], w = bx[2] - bx[0], h = bx[3] - bx[1];
  const c = new OffscreenCanvas(w, h), x = c.getContext("2d"); x.drawImage(im, -bx[0], -bx[1]);
  const d = x.getImageData(0, 0, w, h).data, L = new Float32Array(w * h);
  for (let i = 0; i < w * h; i++) L[i] = 0.3 * d[4 * i] + 0.59 * d[4 * i + 1] + 0.11 * d[4 * i + 2];
  let dots = 0, bright = 0, mean = 0; const nb = [];
  for (let y = 2; y < h - 2; y++) for (let xx = 2; xx < w - 2; xx++) {
    nb.length = 0; for (let j = -2; j <= 2; j++) for (let k = -2; k <= 2; k++) nb.push(L[(y + j) * w + xx + k]);
    nb.sort((a, b) => a - b); const med = nb[12], v = L[y * w + xx]; mean += v;
    if (v < med - 30) dots++; if (v > med + 30) bright++;
  }
  return { dots, bright, mean: mean / ((w - 4) * (h - 4)) };
}, png.toString("base64"));
console.log(`H82 tag=${TAG} shade=${process.env.H82SHADE || "MATERIAL"} dark_dots=${r.dots} bright_dots=${r.bright} mean_L=${r.mean.toFixed(1)}`);
console.log("H82 DONE");
await browser.close();
