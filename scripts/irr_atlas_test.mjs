// RAM lever (6. 12.): small irradiance atlas while no baked volume probe. MP viewport screenshots: default cube (no probe),
// then a scene with an Irradiance Volume before/after bake (red emissive wall bounces on a white cube). TAG names the files.
const { chromium } = await import(process.env.PW || "playwright");
const TAG = process.env.TAG || "x";
const { readFileSync } = await import("node:fs");
const B64 = process.env.BLEND ? readFileSync(process.env.BLEND).toString("base64") : "";
const expr = `import bpy
B64 = '${B64}'
def shade(t):
    for a in bpy.context.window_manager.windows[0].screen.areas:
        if a.type == 'VIEW_3D': a.spaces[0].shading.type = t; a.spaces[0].overlay.show_overlays = False; a.spaces[0].shading.use_scene_world = True; a.spaces[0].shading.use_scene_lights = True
    print('IRR_SHADE', t, flush=True)
def scene():
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0))
    bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 0, 1))
    bpy.ops.mesh.primitive_plane_add(size=6, location=(-2.5, 0, 2), rotation=(0, 1.5708, 0))
    m = bpy.data.materials.new('E'); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes.get('Principled BSDF'); b.inputs['Emission Color'].default_value = (1, 0, 0, 1); b.inputs['Emission Strength'].default_value = 30.0
    b.inputs['Base Color'].default_value = (0, 0, 0, 1)
    bpy.context.object.data.materials.append(m)
    bpy.ops.object.lightprobe_add(type='VOLUME', location=(0, 0, 1.5)); bpy.context.object.scale = (3, 3, 3)
    for a in bpy.context.window_manager.windows[0].screen.areas:
        if a.type == 'VIEW_3D':
            r = a.spaces[0].region_3d; r.view_perspective = 'PERSP'; r.view_location = (0, 0, 1); r.view_distance = 14
            import mathutils; r.view_rotation = mathutils.Euler((1.1, 0, 0.5)).to_quaternion()
    bpy.context.scene.render.engine = 'BLENDER_EEVEE'; w = bpy.context.scene.world; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.05
    print('IRR_SCENE', flush=True)
def bake():
    bpy.ops.object.lightprobe_cache_bake(subset='ALL'); print('IRR_BAKED', flush=True)
def openb():
    import base64; open('/tmp/irr.blend', 'wb').write(base64.b64decode(B64)); bpy.ops.wm.open_mainfile(filepath='/tmp/irr.blend'); print('IRR_OPENED', flush=True)
def camview():
    for a in bpy.context.window_manager.windows[0].screen.areas:
        if a.type == 'VIEW_3D': a.spaces[0].region_3d.view_perspective = 'CAMERA'
st = {'i': 0}
steps = [(5, openb), (9, lambda: shade('MATERIAL')), (10, camview), (30, lambda: print('IRR_SNAP blend', flush=True))] if B64 else [(8, lambda: shade('MATERIAL')), (20, lambda: print('IRR_SNAP cube', flush=True)), (24, scene), (36, lambda: print('IRR_SNAP nobake', flush=True)), (40, bake), (85, lambda: print('IRR_SNAP bake', flush=True))]
import time
t0 = time.time()
def poll():
    while st['i'] < len(steps) and time.time() - t0 >= steps[st['i']][0]:
        try: steps[st['i']][1]()
        except Exception as e: print('IRR_ERR', e, flush=True)
        st['i'] += 1
    return 0.5 if st['i'] < len(steps) else None
bpy.app.timers.register(poll, first_interval=0.5, persistent=True)`;
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const page = await (await browser.newContext({ viewport: { width: 1400, height: 850 } })).newPage();
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, expr);
const snaps = []; let done = false;
page.on("console", (m) => { const t = m.text(); if (/IRR_|Irradiance/.test(t)) console.log("CONSOLE " + t.slice(0, 160)); const s = /IRR_SNAP (\w+)/.exec(t); if (s) snaps.push(s[1]); });
const wait = (ms) => new Promise(r => setTimeout(r, ms));
await page.goto("http://localhost:5173/?" + (process.env.Q || "cycles=0&webkit_sim=1&ipad=1"), { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
for (let i = 0; i < 120 && !(await page.getByRole("button", { name: /Launch Blender/ }).isEnabled().catch(() => false)); i++) await wait(1000);
await page.getByRole("button", { name: /Launch Blender/ }).click();
for (let i = 0; i < 300; i++) { if ((await page.evaluate(() => window.__BGUI__ || {})).window) break; await wait(1000); }
await wait(3000); await page.keyboard.press("Escape"); await page.mouse.click(700, 830); /* close splash */
let taken = 0;
for (let i = 0; i < 400 && taken < (B64 ? 1 : 3); i++) {
  if (snaps.length > taken) { const n = snaps[taken++]; await page.mouse.move(700, 400); await wait(3000); await page.screenshot({ path: `out/irr_${TAG}_${n}.png` }); console.log("SHOT " + n); }
  await page.mouse.move(690 + (i % 3), 400); await wait(500);
}
console.log("DONE shots=" + taken);
await browser.close();
