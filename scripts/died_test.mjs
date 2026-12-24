// Stage 6: Blender that dies while it runs says so (before: the last picture + "working…" for ever), a tab killed while opening a file says at the
// next start which file it was, "missing textures" is offered only when something is missing.
import { newTab, url, wait, until, check, finish, ctx, Q } from "./g13_lib.mjs";
const sim = /webkit_sim=1/.test(Q);
let t = await newTab(), { page } = t; const start = async () => { await t.go(url("autosave=900&restore=no")); await wait(2500); await t.input(); await page.keyboard.press("Escape"); };
await start(); check("a normal start: no note", !(await page.locator("#opening-crashed-note").count()));
await t.py(`import numpy
i = bpy.data.images.new('T', 64, 64); i.filepath_raw = '/tmp/tx.png'; i.file_format = 'PNG'; i.save()
bpy.ops.wm.save_as_mainfile(filepath='/opfs/home/ok.blend', copy=True)
m = bpy.data.objects['Cube'].active_material.node_tree; n = m.nodes.new('ShaderNodeTexImage'); i.source = 'FILE'; i.filepath = '/tmp/tx.png'; n.image = i; m.links.new(n.outputs[0], m.nodes['Principled BSDF'].inputs[0])
os.remove('/tmp/tx.png'); bpy.ops.wm.save_as_mainfile(filepath='/opfs/home/miss.blend', copy=True); r = 1`, 40);
const pick = async (n) => { await t.py("bpy.ops.wm.save_as_mainfile(filepath='/tmp/x_clean.blend')"); /* not dirty */ await wait(800);
  await page.evaluate((n) => { const f = new File([window.Module.FS.readFile("/opfs/home/" + n)], n); window.showOpenFilePicker = async () => [{ name: n, kind: "file", getFile: async () => f, queryPermission: async () => "granted", requestPermission: async () => "granted" }];
    if (!window.__ck) window.__ck = HTMLInputElement.prototype.click; const ck = window.__ck; HTMLInputElement.prototype.click = function () { if (this.type !== "file") return ck.call(this); const dt = new DataTransfer(); dt.items.add(f); this.files = dt.files; this.dispatchEvent(new Event("change")); };
    window.__blenderFileOpenHook(); }, n);
  await wait(500); if (await page.locator("#dz-files").isVisible().catch(() => false)) await page.locator("#dz-files").click();
  await until(async () => String(await t.py("r = bpy.data.filepath")).endsWith(n), 40); await wait(1500); };
await pick("ok.blend"); check("nothing missing: no offer", !(await page.locator("#open-folder-offer").count()));
const key = () => page.evaluate(() => localStorage.getItem("opening_file"));
check("remembered while it opens", /ok\.blend/.test((await key()) || "")); await wait(10000); check("forgotten when it runs", !(await key()));
await pick("miss.blend"); const txt = (s) => page.evaluate((s) => (document.querySelector(s) || {}).textContent || "", s).catch(() => ""), offer = await txt("#open-folder-offer"); check(sim ? "Safari: no folder offer" : "a missing texture: offer", sim ? !offer : /^1 texture or library is missing/.test(offer), offer);
/* the tab is killed while it opens a file (no pagehide) */
await page.goto("chrome://crash").catch(() => {}); await wait(1500); t = await newTab(); page = t.page; await start();
const note = await txt("#opening-crashed-note"); check("killed while opening: said at the next start", /“miss\.blend” \([\d.]+ MB\)/.test(note), note);
/* a short stall with an unrelated error is not a death */
await page.evaluate(() => setTimeout(() => { throw new Error("test"); }, 0)); await wait(6000); check("a harmless error: no bar", !(await page.locator("#blender-died").count()));
/* one step does not fit: Blender refuses it and goes on, the page says so */
await t.py("L = []\nfor i in range(8):\n    m = bpy.data.meshes.new('m%d' % i); m.vertices.add(60000000); L.append(len(m.vertices))\nr = L", 90); await wait(1500);
const warn = await txt("#oom-warn"); check("a step that does not fit: Blender lives and says it", /memory is full/i.test(warn) && (await t.py("r = 1")) === 1 && !(await page.locator("#blender-died").count()), warn.slice(0, 80));
/* no memory at all → it stops */
page.evaluate(() => window.__fsw("/tmp/g13_cmd", "L = []\ntry:\n    while True: L.append(bytearray(1000000))\nexcept MemoryError: pass\nr = str(bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=8))")).catch(() => {});
const bar = await until(async () => (await page.locator("#blender-died").count()) && (await page.locator("#blender-died").textContent()), 90); check("memory full: the bar", /ran out of memory/.test(bar || ""), bar || t.lines.slice(-3));
await page.screenshot({ path: "out/died.png" }).catch(() => {}); await page.locator("#blender-died button").click({ timeout: 3000 }).catch(() => {}); await wait(3000);
check("Reload works", await until(() => page.evaluate(() => !!document.querySelector("button") && !document.getElementById("blender-died")).catch(() => false), 60));
await finish("died");
