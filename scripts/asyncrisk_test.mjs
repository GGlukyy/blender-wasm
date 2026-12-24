// What a user does while materials still compile in the background (asyncpipe): F12, viewport render, delete materials, undo, open a file,
// close the view. Blender must go on, a final render must be complete (= the same render after everything is compiled), nothing may stay pending.
import { newTab, url, wait, until, check, finish, Q } from "./g13_lib.mjs"; import { SCENE } from "./asyncpipe_scene.mjs"; import { mkdirSync, writeFileSync } from "node:fs"; mkdirSync("out/ap", { recursive: true });
const sim = /webkit_sim=1/.test(Q), SLOW = sim ? 400 : 200;
const VIEW = (type) => `w = bpy.context.window_manager.windows[0]; a = max((a for a in w.screen.areas if a.type == 'VIEW_3D'), key=lambda a: a.width * a.height); s = a.spaces[0]
s.region_3d.view_perspective = 'CAMERA'; s.overlay.show_overlays = False; s.shading.type = '${type}'; r = 1`;
/* the settings of the materials change, so nothing comes from a cache of the step before */
const FRESH = (n) => `for i, m in enumerate(bpy.data.materials):
    t = m.node_tree
    for k in range(${n}):
        x = t.nodes.new('ShaderNodeHueSaturation'); b = t.nodes.get('Principled BSDF'); l = b.inputs['Base Color'].links if b else ()
        if l: s_ = l[0].from_socket; t.links.new(s_, x.inputs['Color']); t.links.new(x.outputs[0], b.inputs['Base Color'])
r = len(bpy.data.materials)`;
const RENDER = (f, op) => `s = bpy.context.scene; s.render.resolution_x, s.render.resolution_y = 480, 270; s.render.image_settings.file_format = 'PNG'; s.render.filepath = '/tmp/${f}.png'; s.eevee.taa_render_samples = 16
w = bpy.context.window_manager.windows[0]; a = max((a for a in w.screen.areas if a.type == 'VIEW_3D'), key=lambda a: a.width * a.height)
with bpy.context.temp_override(window=w, area=a, region=next(x for x in a.regions if x.type == 'WINDOW')): r = str(${op})`;
const DIFF = (a, b) => `import numpy as np
def px(f):
    i = bpy.data.images.load('/tmp/' + f + '.png'); v = np.array(i.pixels[:]).reshape(-1, 4)[:, :3]; bpy.data.images.remove(i); return v
x, y = px('${a}'), px('${b}'); r = [round(float(np.abs(x - y).mean()) * 255, 2), round(float(x.std()) * 255, 1)]`;
const t = await newTab(), { page } = t, save = async (...n) => { for (const f of n) { const b = await page.evaluate((p) => { let s = ""; for (const c of window.Module.FS.readFile(p)) s += String.fromCharCode(c); return btoa(s); }, `/tmp/${f}.png`).catch(() => null); if (b) writeFileSync(`out/ap/risk_${f}.png`, Buffer.from(b, "base64")); } }, pend = () => page.evaluate(() => window.Module._blender_web_pipelines_pending ? window.Module._blender_web_pipelines_pending() : -1);
/* The simulation of Safari compiles inside of the call: with a warm cache nothing may stay pending long enough to be seen. There it is only a note. */
const busy = async (n) => { const p = await until(async () => (await pend()) > 0, sim ? 15 : 90); if (sim) console.log("note " + n + ": " + (p ? "compiles" : "compiled at once")); else check(n + ": something compiles", !!p, await pend()); };
const settle = async () => { let z = 0; await until(async () => { z = (await pend()) === 0 && (await t.py("r = 1", SLOW)) === 1 ? z + 1 : 0; return z > 12; }, SLOW); return pend(); };
const F12 = "bpy.ops.render.render(write_still=True)", GL = "bpy.ops.render.opengl(write_still=True)";
await t.go(url("autosave=900&restore=no")); await wait(3000); await t.input(); await page.keyboard.press("Escape"); await t.py(SCENE, 60); await wait(1500);
await t.py("bpy.ops.wm.save_as_mainfile(filepath='/tmp/scene.blend', copy=True); r = 1", 30);
await t.py(VIEW("RENDERED"), SLOW); await busy("F12"); check("F12 while compiling", /FINISHED/.test(await t.py(RENDER("f1", F12), SLOW) || ""));
check("afterwards nothing is pending", (await settle()) === 0); await t.py(RENDER("f2", F12), SLOW); let d = await t.py(DIFF("f1", "f2"), 30); check("the render is complete", d && d[0] < .3 && d[1] > 10, d);
await t.py(VIEW("SOLID"), SLOW); await t.py(FRESH(1), 30); await t.py(VIEW("RENDERED"), SLOW); await busy("viewport render"); check("viewport render while compiling", /FINISHED/.test(await t.py(RENDER("g1", GL), SLOW) || ""));
await settle(); await t.py(RENDER("g2", GL), SLOW); d = await t.py(DIFF("g1", "g2"), 30); check("the viewport render is complete", d && d[0] < 1 && d[1] > 10, d);
await t.py(VIEW("SOLID"), SLOW); await t.py(FRESH(1) + "\nbpy.ops.ed.undo_push(message='fresh')", 30); await t.py(VIEW("RENDERED"), SLOW); await busy("delete materials");
await t.py("for m in list(bpy.data.materials)[::2]: bpy.data.materials.remove(m)\nbpy.ops.ed.undo_push(message='del'); r = 1", SLOW); check("answers after deleting 12 materials", (await t.py("r = len(bpy.data.materials)", SLOW)) < 14);
await wait(700); await t.py("w = bpy.context.window_manager.windows[0]\nwith bpy.context.temp_override(window=w): bpy.ops.ed.undo()\nr = 1", SLOW); check("undo while compiling brings them back", (await t.py("r = len([m for m in bpy.data.materials if m.name.startswith('T')])", SLOW)) === 24);
check("all compiled after the undo", (await settle()) === 0); await wait(3000); await t.py(RENDER("u1", GL), SLOW); await t.py("s = bpy.context.scene; r = 1"); await t.py(RENDER("u2", F12), SLOW); d = await t.py(DIFF("u1", "u2"), 30); check("the view shows every material (= F12)", d && d[0] < 4 && d[1] > 10, d);
await t.py(VIEW("SOLID"), SLOW); await t.py(FRESH(2), 30); await t.py(VIEW("RENDERED"), SLOW); await busy("open a file"); await t.py("bpy.ops.wm.open_mainfile(filepath='/tmp/scene.blend'); r = 1", SLOW); check("opens a file while compiling", (await t.py("r = bpy.data.filepath", SLOW)) === "/tmp/scene.blend");
await t.py(VIEW("RENDERED"), SLOW); check("the file's view compiles to the end", (await settle()) === 0); await t.py(RENDER("o1", F12), SLOW); d = await t.py(DIFF("o1", "f2"), 30); check("same picture as at the beginning", d && d[0] < .3, d);
await t.py(FRESH(3), 30); await busy("close the view"); await t.py("w = bpy.context.window_manager.windows[0]; a = max((a for a in w.screen.areas if a.type == 'VIEW_3D'), key=lambda a: a.width * a.height); a.type = 'TEXT_EDITOR'; r = 1", SLOW); await wait(1500); check("closed: answers", (await t.py("r = 1", SLOW)) === 1); check("closed: nothing stays pending", !!(await until(async () => (await pend()) === 0, SLOW)), await pend());
check("no Python error", !t.saw(/^Traceback/)); const inv = t.lines.filter((l) => /PIPE_ASYNC|PIPE_INVALID|WGPU_ASYNC|WGPU_ERROR|Validation/i.test(l)); check("no rejected pipeline", !inv.length, inv.slice(0, 3)); check("alive", !t.dead && (await t.py("r = 1", 60)) === 1);
await save("f1", "f2", "g1", "g2", "u1", "u2", "o1"); await finish("asyncrisk");
