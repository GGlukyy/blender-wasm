// docs/side/02 #1 #3 #4 #5 #7 (Render Animation = one job, like desktop), #2 (Shift + click while Blender is busy), #8 (context after a screenshot). TEST=s2_anim scripts/asyncpipe_win.sh, ONLY=section.
import { newTab, url, wait, until, check, finish, browser, Q } from "./g13_lib.mjs"; import { exec } from "node:child_process";
const t = await newTab(), { page } = t, only = process.env.ONLY, lean = /cycles=0/.test(Q), sec = (n) => !only || only.split(" ").includes(n);
await t.go(url("autosave=900&restore=no")); await wait(3000); await t.input(); await page.keyboard.press("Escape"); await wait(500);
const CT = "w = bpy.context.window_manager.windows[0]; a = max((a for a in w.screen.areas if a.type == 'VIEW_3D' or len(w.screen.areas) < 4), key=lambda a: a.width * a.height); rg = next(x for x in a.regions if x.type == 'WINDOW'); s = bpy.context.scene\n";
const ls = (d) => t.py(`r = sorted(os.listdir('${d}')) if os.path.isdir('${d}') else []`), steps = () => page.evaluate(() => window.Module._blender_web_main_steps());
const files = (d, n, s = 40) => until(async () => { const f = await ls(d); return f && f.length >= n ? f : null; }, s), idle = () => until(async () => (await t.py("r = bpy.app.is_job_running('RENDER')")) === false, 60);
const back = async () => { await t.py("w = bpy.context.window_manager.windows[0]\nif w.screen.show_fullscreen or len(w.screen.areas) == 1:\n    with bpy.context.temp_override(window=w, area=w.screen.areas[0]): bpy.ops.screen.back_to_previous()\nr = 1"); await wait(800); };
const setup = (dir, n, extra = "") => t.py(`s = bpy.context.scene; s.render.resolution_x, s.render.resolution_y = 160, 90; s.eevee.taa_render_samples = 2; s.frame_start, s.frame_end, s.frame_step = 1, ${n}, 1; s.render.filepath = '${dir}/'; m = s.render.image_settings; m.media_type = 'IMAGE'; m.file_format = 'PNG'; s.render.use_overwrite = True; s.render.use_placeholder = False; s.render.use_file_extension = True; s.compositing_node_group = None
for h in ('render_init', 'render_pre', 'render_post', 'render_write', 'render_complete', 'render_cancel'): getattr(bpy.app.handlers, h).clear()
${extra}
r = 1`);
const VID = "m.media_type = 'VIDEO'; m.file_format = 'FFMPEG'; s.render.ffmpeg.format = 'MPEG4'; s.render.ffmpeg.codec = 'H264'";
const go = (op = "render.render", kw = "animation=True") => t.py(CT + `with bpy.context.temp_override(window=w, area=a, region=rg): r = str(bpy.ops.${op}('INVOKE_DEFAULT', ${kw}))`, 60);
const vlen = (d) => t.py(`r = []
for f in sorted(os.listdir('${d}')) if os.path.isdir('${d}') else []:
    try: c = bpy.data.movieclips.load('${d}/' + f); r.append(c.frame_duration); bpy.data.movieclips.remove(c)
    except Exception as e: r.append('ERR ' + str(e)[:80])`);
const mean = (d) => t.py(`import numpy as np
r = []
for f in sorted(os.listdir('${d}')) if os.path.isdir('${d}') else []:
    i = bpy.data.images.load('${d}/' + f); r.append([round(float(x), 3) for x in np.array(i.pixels[:]).reshape(-1, 4)[:, :3].mean(0)]); bpy.data.images.remove(i)`, 30);
if (sec("nodes")) { // #3 File Output node: one file per frame; Save Output off = only the nodes write
  const tree = (d) => `g = bpy.data.node_groups.new('c', 'CompositorNodeTree'); s.compositing_node_group = g; rl = g.nodes.new('CompositorNodeRLayers'); fo = g.nodes.new('CompositorNodeOutputFile'); fo.directory = '${d}'; fo.file_name = 'n'; fo.file_output_items.new('RGBA', 'Image'); g.links.new(rl.outputs[0], fo.inputs[0])`;
  await setup("/tmp/n0", 3, tree("/tmp/n1/") + "; s.render.use_file_output = True if hasattr(s.render, 'use_file_output') else None"); await go(); await wait(2000); await idle(); await wait(500); let f = await ls("/tmp/n1"); check("File Output node: 3 numbered files", f.length === 3, f); await back();
  await setup("/tmp/n2", 3, tree("/tmp/n3/")); const p = await t.py("r = [p.identifier for p in bpy.types.RenderSettings.bl_rna.properties if 'save' in p.identifier or 'output' in p.identifier]"), k = (p || []).find((x) => /save_output|use_file_output/.test(x));
  if (k) { await t.py(`bpy.context.scene.render.${k} = False; r = 1`); await go(); await wait(2000); await idle(); await wait(500); f = await ls("/tmp/n3"); const main = await ls("/tmp/n2"); check("Save Output off: nodes write, the main output does not", f.length === 3 && main.length === 0, [f, main]); await t.py(`bpy.context.scene.render.${k} = True; r = 1`); await back(); } else check("Save Output property", false, p);
}
if (sec("handlers")) { // one animation = one init + one complete
  await setup("/tmp/h0", 3, "import builtins; builtins.HL = []\nfor h in ('render_init', 'render_pre', 'render_post', 'render_write', 'render_complete', 'render_cancel'): getattr(bpy.app.handlers, h).append(lambda *a, h=h: builtins.HL.append(h[7:]))");
  await go(); await wait(1500); await idle(); await wait(500); const l = await t.py("import builtins; r = builtins.HL"); check("render handlers = desktop", JSON.stringify(l) === JSON.stringify(["init", ...Array(3).fill(["pre", "post", "write"]).flat(), "complete"]), l); await back();
  await setup("/tmp/h0", 3, "s.render.use_overwrite = False\nimport time; time.sleep(1.1)"); const t0 = await t.py("r = [os.stat('/tmp/h0/' + f).st_mtime for f in sorted(os.listdir('/tmp/h0'))]"); await go(); await wait(1500); await idle(); await wait(500); const t1 = await t.py("r = [os.stat('/tmp/h0/' + f).st_mtime for f in sorted(os.listdir('/tmp/h0'))]"); check("Overwrite off keeps the frames", JSON.stringify(t0) === JSON.stringify(t1), [t0, t1]); await back();
}
if (sec("twice")) { // #4 b second start is refused
  await setup("/tmp/t0", 12, "import builtins; builtins.HL = []; bpy.app.handlers.render_post.append(lambda *a: builtins.HL.append(1))"); await go(); await files("/tmp/t0", 2); const s0 = await steps(), r = await go(), s1 = await steps(); await files("/tmp/t0", 12, 60); await idle(); await wait(1500); await idle(); const n = await t.py("import builtins; r = len(builtins.HL)");
  check("second Render Animation is refused, every frame once", /CANCELLED/.test(r || "") && n === 12, [r, n]); check("Blender stays alive while it renders", s1 - s0 > 1, s1 - s0); await back();
}
if (sec("undo")) { // #4 a undo stops the render, the files so far are fine
  await t.py("bpy.ops.object.empty_add(); bpy.ops.ed.undo_push(message='x'); bpy.ops.object.empty_add(); bpy.ops.ed.undo_push(message='y'); r = 1");
  await setup("/tmp/u0", 200, (lean ? "" : VID) + "\nimport builtins; builtins.HL = []; bpy.app.handlers.render_post.append(lambda *a: builtins.HL.append(1))"); await go(); await until(async () => (await t.py("import builtins; r = len(builtins.HL)")) >= 6, 60); await t.py(CT + "with bpy.context.temp_override(window=w, area=a, region=rg): r = str(bpy.ops.ed.undo())", 30); await wait(1500);
  if (lean) { const n = (await ls("/tmp/u0")).length; await wait(2000); check("undo stops the render", n < 200 && n === (await ls("/tmp/u0")).length, n); }
  else { const v = await vlen("/tmp/u0"); check("undo: the video so far can be opened", v && v.length === 1 && v[0] >= 4 && v[0] < 200, v); await back(); await setup("/tmp/u1", 5, VID); await go(); await wait(3000); await idle(); await wait(1000); const v2 = await vlen("/tmp/u1"); check("the next video is complete", JSON.stringify(v2) === "[5]", v2); }
  await back();
}
if (sec("save")) { // an autosave, a changed object and a new object while it renders
  await setup("/tmp/v0", 30, "s.frame_set(1)"); await go(); await files("/tmp/v0", 3); const r = await t.py("bpy.ops.wm.save_as_mainfile(filepath='/tmp/while.blend', copy=True); bpy.data.objects[0].location.x += .1; bpy.data.objects.new('NEW', None); r = os.path.getsize('/tmp/while.blend')", 30); await files("/tmp/v0", 30, 60); await idle(); check("saving while it renders", r > 1000 && (await ls("/tmp/v0")).length === 30, r); await back();
}
if (sec("esc")) { // Esc stops, the frame comes back
  await setup("/tmp/e0", 40, "s.frame_set(7)"); await go(); await files("/tmp/e0", 3); await page.mouse.move(700, 450); await page.keyboard.press("Escape"); await wait(1500); const n = (await ls("/tmp/e0")).length; await wait(1500);
  check("Esc stops the animation", n < 40 && n === (await ls("/tmp/e0")).length, n); check("the current frame comes back", (await t.py("r = bpy.context.scene.frame_current")) === 7); await back();
}
if (sec("script")) { // #5 blocking calls from a script
  await setup("/tmp/s0", 2, "for o in list(bpy.data.objects): o.hide_render = o.type != 'CAMERA'\nwo = s.world; wo.use_nodes = True; bg = next(n for n in wo.node_tree.nodes if n.type == 'BACKGROUND')\nfor i, c in enumerate(((1, 0, 0, 1), (0, 1, 0, 1))):\n    bg.inputs[0].default_value = c; bg.inputs[1].default_value = 1; s.render.filepath = '/tmp/s%d/' % i; bpy.ops.render.render(animation=True)\nbg.inputs[0].default_value = (0, 0, 1, 1); s.render.filepath = '/tmp/s9/'");
  await wait(4000); const a = await mean("/tmp/s0"), b = await mean("/tmp/s1"), z = await ls("/tmp/s9"); check("2 animations from a script", a?.length === 2 && b?.length === 2 && a.every((x) => x[0] > x[1] + .3) && b.every((x) => x[1] > x[0] + .3) && !z.length, [a, b, z]);
  await t.py("for o in bpy.data.objects: o.hide_render = False\nr = 1"); await idle(); await back();
}
if (sec("cloth")) { // #7 cloth never played before
  await setup("/tmp/c0", 10, "bpy.ops.mesh.primitive_grid_add(x_subdivisions=6, y_subdivisions=6, size=2, location=(0, 0, 3)); o = bpy.context.object; o.name = 'CL'; o.modifiers.new('c', 'CLOTH')\nimport builtins; builtins.HL = []\ndef post(sc, dg=None, *a):\n    d = bpy.context.evaluated_depsgraph_get() if dg is None else dg\n    e = sc.objects['CL'].evaluated_get(d); m = e.to_mesh(); builtins.HL.append(round(sum(v.co.z for v in m.vertices) / max(len(m.vertices), 1), 4)); e.to_mesh_clear()\nbpy.app.handlers.frame_change_post.append(post)"); await go(); await wait(3000); await idle(); await wait(500);
  const h = await t.py("import builtins; bpy.app.handlers.frame_change_post.clear(); r = builtins.HL"), m = await t.py("s = bpy.context.scene\ns.frame_set(10)\ne = s.objects['CL'].evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh(); r = round(sum(v.co.z for v in m.vertices) / len(m.vertices), 4); e.to_mesh_clear()");
  check("cloth falls in Render Animation", h && Math.min(...h.slice(0, 10)) < -.2 && h[10] < -.2, h); check("and in the viewport afterwards", m < -.2, m); await t.py("bpy.data.objects.remove(bpy.data.objects['CL']); r = 1"); await back();
}
if (sec("playblast")) { // #1 View > Render Playblast
  await setup("/tmp/p0", 24); const s0 = await steps(); await page.evaluate((c) => window.__fsw("/tmp/g13_cmd", c), CT + "with bpy.context.temp_override(window=w, area=a, region=rg): r = str(bpy.ops.render.opengl('INVOKE_DEFAULT', animation=True))");
  await wait(12000); const s1 = await steps(); check("Playblast: Blender lives", s1 - s0 > 20, s1 - s0); if (s1 - s0 <= 2) await finish("s2_anim");
  await idle(); await wait(800); const f = await mean("/tmp/p0"); check("Playblast: 24 pictures", f?.length === 24 && f.every((x) => x[0] > .05), [f?.length, f?.[0], f?.[23]]); await back();
  if (!lean) { await setup("/tmp/p1", 24, VID); await go("render.opengl"); await wait(5000); await idle(); await wait(800); const v = await vlen("/tmp/p1"); check("Playblast to MP4: 24 frames", JSON.stringify(v) === "[24]", v); await back(); }
  await setup("/tmp/p2", 900); await page.evaluate((c) => window.__fsw("/tmp/g13_cmd", c), CT + "with bpy.context.temp_override(window=w, area=a, region=rg): r = str(bpy.ops.render.opengl('INVOKE_DEFAULT', animation=True))"); await wait(700); await files("/tmp/p2", 5); await page.mouse.move(700, 450); await page.keyboard.press("Escape"); await wait(1500); const n = (await ls("/tmp/p2"))?.length; await wait(1500); check("Esc stops the Playblast", n >= 5 && n < 900 && n === (await ls("/tmp/p2")).length, n); await back();
}
if (sec("shift")) { // #2 the whole click happens while Blender is busy
  await setup("/tmp/x0", 2); await t.py("for o in list(bpy.data.objects): bpy.data.objects.remove(o)\nfor x in (-2, 2): bpy.ops.mesh.primitive_cube_add(location=(x, 0, 0)); bpy.context.object.name = 'A' if x < 0 else 'B'\n" + CT + "r3 = a.spaces[0].region_3d; r3.view_perspective = 'ORTHO'; r3.view_rotation = (1, 0, 0, 0); r3.view_location = (0, 0, 0); r3.view_distance = 12; r = 1"); await wait(1500);
  const P = await t.py(CT + "from bpy_extras.view3d_utils import location_3d_to_region_2d as f\nr = [[rg.x + p.x, w.height - rg.y - p.y] for p in (f(rg, a.spaces[0].region_3d, (x, 0, 0)) for x in (-2, 2))] + [w.width]"), bb = await page.locator("#canvas").boundingBox(), k = bb.width / P[2], pt = (i) => [bb.x + P[i][0] * k, bb.y + P[i][1] * k], sel = () => t.py("r = [sorted(o.name for o in bpy.context.selected_objects), len(bpy.data.objects)]");
  const busy = () => page.evaluate(() => window.__fsw("/tmp/g13_cmd", "import time; time.sleep(1.2); r = 1")).then(() => wait(350));
  await page.mouse.click(...pt(0)); await wait(600); let r = await sel(); check("(click selects A)", JSON.stringify(r[0]) === '["A"]', r);
  await page.mouse.move(...pt(1)); await wait(200); await busy(); await page.keyboard.down("Shift"); await page.mouse.down(); await page.mouse.up(); await page.keyboard.up("Shift"); await wait(2000); r = await sel(); check("Shift + click while busy adds", JSON.stringify(r[0]) === '["A","B"]', r);
  await page.mouse.click(...pt(0)); await wait(600); await page.mouse.move(...pt(1)); await wait(200); await busy(); await page.mouse.down(); await page.mouse.up(); await page.keyboard.down("Shift"); await page.keyboard.press("d"); await page.keyboard.up("Shift"); await wait(2000); await page.keyboard.press("Enter"); await wait(600); r = await sel(); check("click, Shift+D while busy: only B is doubled", r[1] === 3 && JSON.stringify(r[0]) === '["B.001"]', r);
}
if (only === "long") { // by hand: memory of 300 frames, stepped and from a script
  const cdp = await browser.newBrowserCDPSession(), mem = async () => { const inf = (await cdp.send("SystemInfo.getProcessInfo")).processInfo.filter((p) => /renderer|GPU/i.test(p.type)); const s = await new Promise((r) => exec(`powershell -NoProfile -Command "Get-Process -Id ${inf.map((p) => p.id).join(",")} -ErrorAction SilentlyContinue | % { $_.Id.ToString() + ' ' + [int]($_.PrivateMemorySize64/1MB) }"`, (e, so) => r(so || "")));
    const m = Object.fromEntries(s.trim().split(/\r?\n/).map((l) => l.split(" ").map(Number))); let r = 0, g = 0; for (const p of inf) if (/GPU/i.test(p.type)) g += m[p.id] || 0; else r = Math.max(r, m[p.id] || 0); return [r, g, await page.evaluate(() => window.__HEAP_MB__ || 0)]; };
  const big = "s.render.resolution_x, s.render.resolution_y = 1280, 720; s.eevee.taa_render_samples = 8"; await setup("/tmp/l0", 5, big); await go(); await files("/tmp/l0", 5); await idle(); await back(); console.log("mem before", await mem());
  let t0 = Date.now(); await setup("/tmp/l1", 300, big); await go(); let pk = [0, 0, 0]; const smp = async () => { const m = await mem(); pk = pk.map((x, i) => Math.max(x, m[i])); return m; }; while (((await ls("/tmp/l1")) || []).length < 300 && Date.now() - t0 < 200000) { await smp(); await wait(1000); } console.log("stepped", (Date.now() - t0) / 1000, "s, peak", pk, "after", await mem()); await idle(); await back();
  t0 = Date.now(); pk = [0, 0, 0]; await setup("/tmp/l2", 300, big); let done = false; const job = t.py("bpy.ops.render.render(animation=True); r = 1", 300).then(() => { done = true; }); while (!done) { await smp(); await wait(1000); } await job; console.log("script", (Date.now() - t0) / 1000, "s, peak", pk, "after", await mem(), (await ls("/tmp/l2")).length);
}
if (sec("ctx")) { // #8
  const r = await t.py(CT + "with bpy.context.temp_override(window=w, area=a, region=rg):\n    x = w.screenshot(); r = [str(bpy.context.area == a), str(bpy.context.region == rg)]"); check("the context survives a screenshot", JSON.stringify(r) === '["True","True"]', r);
}
check("no Python error", !t.saw(/^Traceback/)); await finish("s2_anim");
