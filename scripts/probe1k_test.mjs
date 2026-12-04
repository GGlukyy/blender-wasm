// R1 (4. 12.): MP screenshot of a glossy metal monkey + rough sphere, for ?probe1k=0 vs 1 comparison (probe1k_win.sh compares).
const { chromium } = await import(process.env.PW || "playwright");
const tag = process.argv[2] || "x";
const expr = `import bpy
for o in list(bpy.data.objects):
    if o.type == 'MESH': bpy.data.objects.remove(o, do_unlink=True)
def mat(name, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF'); b.inputs['Metallic'].default_value = 1.0; b.inputs['Roughness'].default_value = rough
    return m
bpy.ops.mesh.primitive_monkey_add(location=(-1.2,0,0)); o = bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(mat('M1', 0.05))
bpy.ops.mesh.primitive_uv_sphere_add(location=(1.2,0,0)); o = bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(mat('M2', 0.4))
def go():
    for a in bpy.context.window_manager.windows[0].screen.areas:
        if a.type == 'VIEW_3D':
            a.spaces[0].shading.type = 'MATERIAL'
            a.spaces[0].region_3d.view_perspective = 'CAMERA'
    print('P1K_MP', flush=True)
bpy.app.timers.register(lambda: go(), first_interval=15.0)`;
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME,
  args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const page = await (await browser.newContext({ viewport: { width: 1400, height: 850 } })).newPage();
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, expr);
let mp = 0, errs = 0;
page.on("console", (m) => { const t = m.text(); if (/P1K_MP/.test(t)) mp = 1; if (/PIPE_INVALID|RuntimeError|abort\(|uncaptured/i.test(t)) { errs++; console.log("ERR " + t.slice(0, 200)); } if (/WGPU_PROBE1K/.test(t) && !page.__p) { page.__p = 1; console.log("P1K " + t); } });
const wait = (ms) => new Promise(r => setTimeout(r, ms));
await page.goto("http://localhost:5173/?tel=1&" + (process.env.Q || ""), { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
for (let i = 0; i < 120 && !(await page.getByRole("button", { name: /Launch Blender/ }).isEnabled().catch(() => false)); i++) await wait(1000);
await page.getByRole("button", { name: /Launch Blender/ }).click();
for (let i = 0; i < 200 && !mp; i++) await wait(1000);
await page.mouse.move(700, 300); await page.keyboard.press("Escape"); await wait(1500); await page.mouse.click(300, 600); await wait(25000);
await page.screenshot({ path: "out/p1k_" + tag + ".png" });
console.log("P1K_SHOT " + tag + " errs=" + errs);
await browser.close();
