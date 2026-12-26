// docs/side/01 #1 (depth of the whole viewport), #4 (driver refuses a pipeline), #5 (GPUTexture.read of every format). TEST=s1_gpu scripts/asyncpipe_win.sh, ONLY=section.
import { newTab, url, wait, until, check, finish } from "./g13_lib.mjs";
const t = await newTab(), { page } = t, only = process.env.ONLY, sec = (n) => !only || only.split(" ").includes(n);
const start = async (q = "") => { await t.go(url("autosave=900&restore=no" + q)); await wait(3000); await t.input(); await page.keyboard.press("Escape"); await wait(500); };
await start();
const CT = "w = bpy.context.window_manager.windows[0]; a = max((a for a in w.screen.areas if a.type == 'VIEW_3D'), key=lambda a: a.width * a.height); rg = next(x for x in a.regions if x.type == 'WINDOW'); s = bpy.context.scene\n";
const OV = "with bpy.context.temp_override(window=w, area=a, region=rg): ";
const pt = async (co) => { const P = await t.py(CT + `from bpy_extras.view3d_utils import location_3d_to_region_2d as f\np = f(rg, a.spaces[0].region_3d, ${co}); r = [rg.x + p.x, w.height - rg.y - p.y, w.width]`), b = await page.locator("#canvas").boundingBox(), k = b.width / P[2]; return [b.x + P[0] * k, b.y + P[1] * k]; };
const drag = async (from, to, n = 25) => { await page.mouse.move(...from); await wait(60); await page.mouse.down(); for (let i = 1; i <= n; i++) { await page.mouse.move(from[0] + (to[0] - from[0]) * i / n, from[1] + (to[1] - from[1]) * i / n); await wait(16); } await page.mouse.up(); };
const reset = (x = "") => t.py("if bpy.context.object and bpy.context.object.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')\nfor o in list(bpy.data.objects): bpy.data.objects.remove(o)\n" + CT + "r3 = a.spaces[0].region_3d; r3.view_perspective = 'PERSP'; r3.view_rotation = (.78, .48, .21, .33); r3.view_location = (0, 0, 0); r3.view_distance = 8; a.spaces[0].shading.type = 'SOLID'\n" + x + "\nr = 1");
if (sec("gp")) { // Grease Pencil, Stroke Placement = Surface (desktop 5.3.1: 0.987 .. 1.043, gpsurf); the 2nd stroke starts right after the first
  await reset("bpy.ops.mesh.primitive_cube_add(size=2)\n" + OV + "\n    bpy.ops.object.grease_pencil_add(type='EMPTY'); bpy.ops.object.mode_set(mode='PAINT_GREASE_PENCIL'); s.tool_settings.gpencil_stroke_placement_view3d = 'SURFACE'; s.tool_settings.gpencil_surface_offset = 0"); await wait(2500);
  const p = [await pt("(-.5, -1, .5)"), await pt("(.6, -1, -.5)"), await pt("(-.6, .5, 1)"), await pt("(.6, -.5, 1)")];
  await drag(p[0], p[1]); await drag(p[2], p[3]); await wait(1200);
  const r = await t.py("o = bpy.context.object; d = o.data.layers[0].frames[0].drawing if o.data.layers and o.data.layers[0].frames else None; r = [[round(max(max(abs(c) for c in (o.matrix_world @ p.position)) for p in s.points), 3), round(min(max(abs(c) for c in (o.matrix_world @ p.position)) for p in s.points), 3), len(s.points)] for s in d.strokes] if d else None");
  check("Grease Pencil strokes lie on the cube", r && r.length === 2 && r.every((x) => x[2] > 5 && Math.abs(x[0] - 1) < .05 && Math.abs(x[1] - 1) < .05), r);
}
if (sec("aim")) { // Shift+T
  await reset("bpy.ops.mesh.primitive_cube_add(size=2); bpy.ops.object.light_add(type='SUN', location=(3, -3, 4))"); await wait(2000);
  const q = await pt("(.5, -1, 0)"), q0 = [q[0] + 60, q[1] + 40]; await page.mouse.move(...q0); await wait(300); await page.keyboard.down("Shift"); await page.keyboard.press("t"); await page.keyboard.up("Shift"); await wait(300); for (let i = 1; i <= 10; i++) { await page.mouse.move(q0[0] + (q[0] - q0[0]) * i / 10, q0[1] + (q[1] - q0[1]) * i / 10); await wait(30); } await wait(300); await page.mouse.click(...q); await wait(800);
  const r = await t.py("from mathutils import Vector\no = bpy.context.object; d = -(o.matrix_world.to_3x3().col[2]).normalized(); v = (Vector((.5, -1, 0)) - o.matrix_world.translation).normalized(); r = [round(d.angle(v) * 57.3, 2), o.type]"); check("Shift+T aims the sun at the surface", r && r[0] < 2, r);
}
if (sec("comb")) { // Particle Edit brush without X-ray
  await reset("bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1); o = bpy.context.object; o.modifiers.new('p', 'PARTICLE_SYSTEM'); p = o.particle_systems[0].settings; p.type = 'HAIR'; p.count = 300; p.hair_length = 1\n" + OV + "bpy.ops.object.mode_set(mode='PARTICLE_EDIT'); bpy.ops.wm.tool_set_by_id(name='builtin_brush.Comb')"); await wait(2500);
  const K = "o = bpy.context.object.evaluated_get(bpy.context.evaluated_depsgraph_get()); q = o.particle_systems[0].particles; r = [round(c, 4) for p in q for c in p.hair_keys[-1].co]", a = await t.py(K); const c = await pt("(0, 0, 0)"); await drag([c[0] - 80, c[1]], [c[0] + 80, c[1]], 40); await wait(800); const b = await t.py(K);
  const n = a && b && a.length === b.length ? a.filter((x, i) => Math.abs(x - b[i]) > .01).length : -1; check("Comb moves visible hairs, not the ones behind", n > 20 && n < a.length * .75, [n, a && a.length]);
}
if (sec("read")) { // every format, twice, the heap must survive
  const r = await t.py(`import gpu
r = []; F = 'RGBA8UI RGBA8I RGBA8 RGBA32UI RGBA32I RGBA32F RGBA16UI RGBA16I RGBA16F RGBA16 RG8UI RG8I RG8 RG32UI RG32I RG32F RG16UI RG16I RG16F RG16 R8UI R8I R8 R32UI R32I R32F R16UI R16I R16F R16 R11F_G11F_B10F DEPTH32F_STENCIL8 SRGB8_A8 RGB16F DEPTH_COMPONENT32F DEPTH_COMPONENT16'.split()
import random
keep = []
for n in (0, 1):
    for f in F:
        try:
            t = gpu.types.GPUTexture((256, 256), format=f); b = t.read(); keep.append(bytearray(random.randrange(100, 90000)))
            if n: r.append([f, list(b.dimensions) if hasattr(b, 'dimensions') else len(b)])
        except Exception as e: r.append([f, 'ERR ' + str(e)[:60]])
`, 60); check("GPUTexture.read of every format", r && r.length > 30, r && r.map((x) => x.join(":")).join(" "));
  const z = await t.py("import gpu\nf = gpu.types.GPUTexture((64, 32), format='RGB16F', data=gpu.types.Buffer('FLOAT', 64 * 32 * 3, [.25, .5, .75] * 64 * 32)) if 0 else gpu.types.GPUTexture((64, 32), format='RGBA16F'); f.clear(format='FLOAT', value=(.25, .5, .75, 1)); b = f.read().to_list(); d = gpu.types.GPUTexture((64, 32), format='DEPTH_COMPONENT32F'); fb = gpu.types.GPUFrameBuffer(depth_slot=d)\nwith fb.bind(): fb.clear(depth=.375)\nr = [b[3][5], d.read().to_list()[31][63]]"); check("values arrive (colour, depth)", JSON.stringify(z) === "[[0.25,0.5,0.75,1],0.375]", z);
  await wait(500); await t.py("bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=64); bpy.ops.object.delete(); r = 1"); check("Blender is alive", (await t.py("r = 1")) === 1);
}
if (sec("internal")) { // the driver refuses the grid: the rest of the view must be there
  await start("&pipethrow=internal"); await reset("bpy.ops.mesh.primitive_cube_add(size=2)"); await wait(5000);
  const p = await pt("(0, -1, 0)"), shot = await page.screenshot({ clip: { x: p[0] - 10, y: p[1] - 10, width: 20, height: 20 } }); await page.screenshot({ path: "out/s1_internal.png" });
  const m = await page.evaluate(async (b) => { const i = await createImageBitmap(await (await fetch("data:image/png;base64," + b)).blob()), c = new OffscreenCanvas(20, 20).getContext("2d"); c.drawImage(i, 0, 0); const d = c.getImageData(0, 0, 20, 20).data; let s = 0; for (let j = 0; j < 1600; j += 4) s += d[j]; return s / 400; }, shot.toString("base64")); check("one refused pipeline does not blacken the view", m > 100 && t.saw(/PIPE_INVALID.*grid/), [m, t.lines.filter((l) => /PIPE_BAD|PIPE_INVALID/.test(l)).slice(0, 3)]);
}
check("no Python error", !t.saw(/^Traceback/)); await finish("s1_gpu");
