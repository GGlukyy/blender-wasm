// Hunt (6. 12.): Grease Pencil Fill tool reads back an offscreen render (grease_pencil_image_render.cc). Web has no sync
// readback (H71) -> does Fill add a stroke? Closed square stroke in front view, Fill tool, click inside, count strokes.
const { chromium } = await import(process.env.PW || "playwright");
const expr = `import bpy, time
def setup():
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
    bpy.ops.object.grease_pencil_add(type='EMPTY', location=(0, 0, 0)); ob = bpy.context.object
    gp = ob.data; layer = gp.layers.new('L') if len(gp.layers) == 0 else gp.layers[0]
    fr = layer.frames.new(1) if len(layer.frames) == 0 else layer.frames[0]
    d = fr.drawing; d.add_strokes([5]); s = d.strokes[0]
    for i, (x, z) in enumerate([(-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)]): s.points[i].position = (x, 0, z)
    s.cyclic = True
    for a in bpy.context.window_manager.windows[0].screen.areas:
        if a.type == 'VIEW_3D':
            r = a.spaces[0].region_3d; r.view_perspective = 'ORTHO'; r.view_location = (0, 0, 0); r.view_distance = 6
            import mathutils; r.view_rotation = mathutils.Euler((1.5708, 0, 0)).to_quaternion()
            w = bpy.context.window_manager.windows[0]
            with bpy.context.temp_override(window=w, area=a, region=[x for x in a.regions if x.type == 'WINDOW'][0]):
                bpy.ops.object.mode_set(mode='PAINT_GREASE_PENCIL')
                bpy.ops.wm.tool_set_by_id(name='builtin_brush.Fill')  # 8. 12.: was a toolbar click at fixed pixels (flaky)
    print('GPF_READY strokes=%d tool=%s' % (len(d.strokes), bpy.context.workspace.tools.from_space_view3d_mode('PAINT_GREASE_PENCIL').idname), flush=True)
def count():
    d = bpy.context.object.data.layers[0].frames[0].drawing
    print('GPF_COUNT strokes=%d last_pts=%d tool=%s' % (len(d.strokes), len(d.strokes[len(d.strokes) - 1].points), bpy.context.workspace.tools.from_space_view3d_mode('PAINT_GREASE_PENCIL').idname), flush=True)
st = {'i': 0}; t0 = time.time()
steps = [(6, setup), (40, count)]
def poll():
    while st['i'] < len(steps) and time.time() - t0 >= steps[st['i']][0]:
        try: steps[st['i']][1]()
        except Exception as e: print('GPF_ERR', e, flush=True)
        st['i'] += 1
    return 0.5 if st['i'] < len(steps) else None
bpy.app.timers.register(poll, first_interval=0.5)`;
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const page = await (await browser.newContext({ viewport: { width: 1400, height: 850 } })).newPage();
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, expr);
let ready = false, count = null;
page.on("console", (m) => { const t = m.text(); if (/GPF_|WGPU_MAP/.test(t)) console.log("CONSOLE " + t.slice(0, 200)); if (/GPF_READY/.test(t)) ready = true; const c = /GPF_COUNT strokes=(\d+)/.exec(t); if (c) count = +c[1]; });
const wait = (ms) => new Promise(r => setTimeout(r, ms));
await page.goto("http://localhost:5173/?" + (process.env.Q || "cycles=0&webkit_sim=1&ipad=1"), { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
for (let i = 0; i < 120 && !(await page.getByRole("button", { name: /Launch Blender/ }).isEnabled().catch(() => false)); i++) await wait(1000);
await page.getByRole("button", { name: /Launch Blender/ }).click();
for (let i = 0; i < 300; i++) { if ((await page.evaluate(() => window.__BGUI__ || {})).window) break; await wait(1000); }
await wait(3000); await page.keyboard.press("Escape"); await page.mouse.click(700, 830);
for (let i = 0; i < 60 && !ready; i++) await wait(1000);
await wait(1500); /* Fill tool set in setup() via tool_set_by_id */
await wait(1500);
/* viewport centre ~ (575, 410) in 1400x850 layout; square spans +-1 of 6 BU view -> click the centre */
await page.mouse.move(575, 410); await wait(500); await page.mouse.click(575, 410); await wait(4000);
await page.screenshot({ path: "out/gpfill.png" });
for (let i = 0; i < 60 && count === null; i++) { await page.mouse.move(580 + (i % 3), 420); await wait(1000); }
console.log(`CONSOLE OPS gpfill ${count === 2 ? "PASS" : "FAIL"} strokes_after=${count}`);
await browser.close();
