// G16 #2 Render Animation from the menu, #3 File > Save of a file whose folder is gone + Save Copy, #5 one finger on the tool settings over the viewport.
import { newTab, url, wait, until, check, finish, ctx, Q } from "./g13_lib.mjs"; import { mkdirSync } from "node:fs"; mkdirSync("out/g16", { recursive: true });
const t = await newTab(() => { window.__picks = 0; window.showDirectoryPicker = async () => { window.__picks++; const r = await navigator.storage.getDirectory(), d = await r.getDirectoryHandle("g16dir", { create: true }); d.queryPermission = d.requestPermission = async () => "granted"; if (window.__nopick) throw new DOMException("mock cancel", "AbortError"); return d; }; }), { page } = t, only = process.env.ONLY;
await t.go(url("touch=1&autosave=900&restore=no")); await wait(3000); await t.input(); await page.keyboard.press("Escape"); await wait(500);
const CT = "w = bpy.context.window_manager.windows[0]; a = max((a for a in w.screen.areas if a.type == 'VIEW_3D'), key=lambda a: a.width * a.height); rg = next(x for x in a.regions if x.type == 'WINDOW')\n";
if (!only || only === "touch") {
  await t.py("bpy.ops.object.mode_set(mode='SCULPT'); r = 1"); await wait(2500);
  const g = await t.py(CT + "r = [(x.type, x.x, w.height - x.y - x.height, x.width, x.height) for x in a.regions]"), b = await page.locator("#canvas").boundingBox(), k = b.width / (await t.py("r = bpy.context.window_manager.windows[0].width")), th = g.find((x) => x[0] === "TOOL_HEADER"), cdp = await ctx.newCDPSession(page);
  await page.screenshot({ path: "out/g16/sculpt.png" });
  const size = () => t.py("u = bpy.context.tool_settings.sculpt.unified_paint_settings if hasattr(bpy.context.tool_settings.sculpt, 'unified_paint_settings') else bpy.context.tool_settings.unified_paint_settings; b = bpy.context.tool_settings.sculpt.brush; r = [u.size, round(u.strength, 3), b.size if b else 0, round(b.strength, 3) if b else 0]"), rot = () => t.py(CT + "r = [round(x, 4) for x in a.spaces[0].region_3d.view_rotation]");
  const s0 = await size(), r0 = await rot(), x0 = b.x + (th[1] + +(process.env.TX || 330)) * k, y0 = b.y + (th[2] + th[4] / 2) * k, T = (type, x) => cdp.send("Input.dispatchTouchEvent", { type, touchPoints: type === "touchEnd" ? [] : [{ x, y: y0, radiusX: 4, radiusY: 4, force: 1 }] });
  await T("touchStart", x0); await wait(60); for (let i = 1; i <= 20; i++) { await T("touchMove", x0 + i * 3); await wait(16); } await T("touchEnd"); await wait(700); await page.screenshot({ path: "out/g16/sculpt2.png" });
  const s1 = await size(); check("one finger drags Strength in the tool settings", JSON.stringify(s0) !== JSON.stringify(s1), [s0, s1]); check("the view did not turn", JSON.stringify(r0) === JSON.stringify(await rot()));
  await t.py("bpy.ops.object.mode_set(mode='OBJECT'); r = 1"); await wait(500);
}
if (!only || only === "anim") {
  await t.py(`s = bpy.context.scene; s.render.resolution_x, s.render.resolution_y = 160, 90; s.render.image_settings.file_format = 'PNG'; s.eevee.taa_render_samples = 4; s.frame_start, s.frame_end = 1, 2; s.render.filepath = '/tmp/ref/'; r = 1`);
  const frames = (d) => t.py(`import numpy as np
r = []
for f in sorted(os.listdir('${d}')) if os.path.isdir('${d}') else []:
    i = bpy.data.images.load('${d}/' + f); r.append(round(float(np.array(i.pixels[:]).reshape(-1, 4)[:, :3].mean()), 4)); bpy.data.images.remove(i)`, 30);
  const run = async (dir, pre) => { await t.py(CT + `bpy.context.scene.render.filepath = '${dir}/'\n${pre}\nwith bpy.context.temp_override(window=w, area=a, region=rg): r = str(bpy.ops.render.render('INVOKE_DEFAULT', animation=True))`, 30); return until(async () => { const f = await frames(dir); return f && f.length === 2 ? f : null; }, 25); };
  const plain = await run("/tmp/a0", ""); check("animation renders", !!plain, plain);
  const n = await t.py("r = sorted(x.type for w in bpy.context.window_manager.windows for x in w.screen.areas)"); check("the Render View opens", (n || []).includes("IMAGE_EDITOR"), n);
  const back = async () => { await t.py("w = bpy.context.window_manager.windows[0]\nif w.screen.show_fullscreen or len(w.screen.areas) == 1:\n    with bpy.context.temp_override(window=w, area=w.screen.areas[0]): bpy.ops.screen.back_to_previous()\nr = 1"); await wait(800); };
  await back(); /* and Esc right before the next one: it must not stop it */ await page.keyboard.press("Escape"); await wait(500);
  const edited = await run("/tmp/a1", `import bmesh
with bpy.context.temp_override(window=w, area=a, region=rg):
    bpy.ops.object.mode_set(mode='EDIT'); b = bmesh.from_edit_mesh(bpy.context.object.data)
    for v in b.verts: v.co *= 1.8
    bmesh.update_edit_mesh(bpy.context.object.data)
    bpy.ops.screen.animation_play()`);
  check("changes made in Edit Mode are in the picture", edited && plain && Math.abs(edited[0] - plain[0]) > .01, [plain, edited]); check("playback was stopped", (await t.py("r = bpy.context.window_manager.windows[0].screen.is_animation_playing")) === false); await back();
  if (/cycles=0/.test(Q)) { const r = await t.py(CT + `m = bpy.context.scene.render.image_settings
try: m.media_type = 'VIDEO'
except Exception: pass
m.file_format = 'FFMPEG'
with bpy.context.temp_override(window=w, area=a, region=rg): r = str(bpy.ops.render.render('INVOKE_DEFAULT', animation=True))`, 30); check("the iPad build does not offer video", /^ERR .*(video|movie|FFmpeg)/i.test(r || ""), r);
    await t.py("m = bpy.context.scene.render.image_settings\ntry: m.media_type = 'IMAGE'\nexcept Exception: pass\nm.file_format = 'PNG'\nr = 1"); }
  await t.py("bpy.ops.object.mode_set(mode='OBJECT') if bpy.context.object and bpy.context.object.mode != 'OBJECT' else 0\nr = 1"); await back();
}
if (!only || only === "save") {
  await page.evaluate(() => { window.__nopick = true; });
  let r = await t.py(`import shutil
os.makedirs('/mnt/lost', exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath='/mnt/lost/a.blend'); shutil.rmtree('/mnt/lost'); bpy.ops.object.empty_add(); r = str(bpy.ops.wm.save_mainfile('EXEC_DEFAULT'))`, 30); await wait(1200);
  /* Safari / Firefox have no folder picker: the file is downloaded */ if (/webkit_sim=1/.test(Q)) check("File > Save, folder gone: downloads", /FINISHED/.test(r || ""), r); else {
  check("File > Save, folder gone: no error, asks for a folder", !/^ERR/.test(r || "") && (await page.evaluate(() => window.__picks)) === 1, [r, await page.evaluate(() => window.__picks)]);
  await page.evaluate(() => { window.__nopick = false; }); await t.py(CT + "with bpy.context.temp_override(window=w, area=a, region=rg): r = str(bpy.ops.wm.save_as_mainfile('INVOKE_DEFAULT', copy=True))", 20);
  const c = await until(() => t.py("r = [(x.spaces[0].active_operator.bl_idname, bool(x.spaces[0].active_operator.properties.copy)) for w in bpy.context.window_manager.windows for x in w.screen.areas if x.type == 'FILE_BROWSER' and x.spaces[0].active_operator]").then((v) => v && v.length ? v : null), 5); check("Save Copy stays Save Copy after the folder is picked", c && c[0][1] === true, c);
  }
  await t.py("for w in bpy.context.window_manager.windows:\n    for a in w.screen.areas:\n        if a.type == 'FILE_BROWSER':\n            with bpy.context.temp_override(window=w, area=a, region=a.regions[-1]): bpy.ops.file.cancel()\nr = 1"); await wait(800);
}
check("no Python error", !t.saw(/^Traceback/)); await finish("g16_ui");
