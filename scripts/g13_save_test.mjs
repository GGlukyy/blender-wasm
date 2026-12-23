// Review 22. 12. (architect): (1) iPad/Safari: File ▸ Save from the MENU (exec, not Ctrl+S) must download too, also incremental and from the
// "Save changes?" dialog; (2) restoring an autosave from the menu keeps the open scene's unsaved work; (3) Ctrl+S never writes over another
// file of the same name; (4) the "It crashed last time" banner opens the offered work; (5) every undelivered export stops an update;
// (6) "Update now" does not reload when the save failed; (7) an export into a dropped folder is offered; (8) a save directly in /mnt.
import { readFileSync } from "node:fs";
import { newTab, url, wait, until, check, finish } from "./g13_lib.mjs";
const SIMQ = "webkit_sim=1", isSim = /webkit_sim=1/.test(process.env.SIM_Q + "" + process.env.Q);
const U = (r, x) => url("sw=1&autosave=900&restore=" + r + (x ? "&" + x : ""));
const INIT = (blend) => {
  const sw = new EventTarget(); sw.msgs = []; sw.send = (d) => sw.dispatchEvent(new MessageEvent("message", { data: d }));
  sw.controller = { postMessage: (m) => { sw.msgs.push(m); if (m.type === "check") setTimeout(() => sw.send({ type: "version-ok" }), 50); } };
  sw.ready = Promise.resolve({ active: sw.controller }); sw.register = async () => ({}); window.__SW = sw;
  Object.defineProperty(Navigator.prototype, "serviceWorker", { configurable: true, get: () => sw });
  window.__WR = []; window.__BL = blend;
  window.__pick = (tag, name) => { window.showOpenFilePicker = async () => [{ name, kind: "file", getFile: async () => new File([new Uint8Array(blend)], name), queryPermission: async () => "granted", requestPermission: async () => "granted",
    createWritable: async () => ({ write: async () => { window.__WR.push(tag); }, close: async () => {}, abort: async () => {} }) }]; };
  window.showDirectoryPicker = async () => { throw new DOMException("mock cancel", "AbortError"); };
};
const t = await newTab(INIT, [...readFileSync("blends/blend64_ref.blend")]), { page } = t;
let answer = true; page.removeAllListeners("dialog"); page.on("dialog", (d) => (answer ? d.accept() : d.dismiss()).catch(() => {}));
const dls = []; page.on("download", (d) => dls.push(d.suggestedFilename()));
const EXEC = (x) => `w = bpy.context.window_manager.windows[0]; a = [a for a in w.screen.areas if a.type == 'VIEW_3D'][0]
with bpy.context.temp_override(window=w, area=a, region=a.regions[-1]): r = str(${x})`;
const send = (d) => page.evaluate((x) => window.__SW.send(x), d), asked = () => page.evaluate(() => window.__SW.msgs.filter((m) => m.type === "update").length);
const bar = () => page.evaluate(() => { const b = document.getElementById("sw-update"); return b ? b.textContent : null; });

/* 1 */
await t.go(U("no", SIMQ)); await wait(2500); await t.input(); await page.keyboard.press("Escape"); await t.edit("G13_1"); await t.input();
await page.keyboard.press("Control+s"); await until(() => dls.length, 15); check("Ctrl+S downloads (once)", dls.length === 1, dls); await wait(2500);
await t.edit("G13_2"); let r = await t.py(EXEC("bpy.ops.wm.save_mainfile('EXEC_AREA')")); await wait(3000);
check("File ▸ Save downloads", dls.length === 2, { r, dls });
await t.edit("G13_3"); r = await t.py(EXEC("bpy.ops.wm.save_mainfile('EXEC_AREA', incremental=True)")); await wait(3000);
check("File ▸ Save Incremental downloads", dls.length === 3 && dls[2] !== dls[1], { r, dls });
await t.edit("G13_4"); await t.py(EXEC("bpy.ops.wm.save_mainfile('EXEC_AREA')") + "\nbpy.ops.wm.read_homefile(app_template='')"); await wait(4000);
check("save, then a new file at once: downloaded", dls.length === 4, dls);
const f = await t.py("with bpy.data.libraries.load('/opfs/home/_autosave.blend') as (a, b): r = sorted(o for o in a.objects if o.startswith('G13'))");
check("… and the empty scene does not replace the autosave", Array.isArray(f) && f.includes("G13_3"), f);

/* 1b: a restored session whose place is gone: a 2nd copy (/uploads/2), a dropped folder */
for (const d of ["/uploads/2", "/mnt/gone"]) {
  await t.go(U("no", SIMQ)); await wait(2500); await t.py(`os.makedirs('${d}', exist_ok=True)\nbpy.ops.wm.save_as_mainfile(filepath='${d}/hero.blend')`); await wait(1500); await t.edit("G13_P"); await t.hide();
  await t.go(U("auto", SIMQ)); await until(() => t.saw(/^WEB_RESTORED/), 15); await wait(1500); const n0 = dls.length;
  r = await t.py(EXEC("bpy.ops.wm.save_mainfile('EXEC_AREA')")); await wait(2500); check("File ▸ Save after a restore, file was in " + d, dls.length === n0 + 1 && dls[n0] === "hero.blend", { r, dls: dls.slice(n0), p: await t.py("r = bpy.data.filepath") }); }
await t.go(U("no", SIMQ)); await wait(2500);
/* 7 */
await page.evaluate(() => { window.__blenderFileOpenHook(); }); await page.locator("#localdir-dropzone").waitFor({ timeout: 5000 });
await page.evaluate(() => { const f = { name: "a.txt", isDirectory: false, isFile: true, file: (ok) => ok(new File(["x"], "a.txt")) };
  const d = { name: "proj", isDirectory: true, createReader: () => { let n = 0; return { readEntries: (ok) => ok(n++ ? [] : [f, { name: "p.blend", isDirectory: false, isFile: true, file: (k) => k(new File([new Uint8Array(window.__BL)], "p.blend")) }]) }; } };
  const e = new Event("drop", { bubbles: true, cancelable: true }); e.dataTransfer = { items: [{ webkitGetAsEntry: () => d }], files: [] }; document.getElementById("localdir-dropzone").dispatchEvent(e); });
await wait(3000); await page.locator("#dz-cancel").click({ timeout: 500 }).catch(() => {}); await page.keyboard.press("Escape");
r = await t.py("bpy.ops.mesh.primitive_cube_add()\nr = [str(bpy.ops.wm.obj_export(filepath='/mnt/proj/m.obj', export_materials=False)), os.path.exists('/mnt/proj/m.obj') and os.path.getsize('/mnt/proj/m.obj')]", 30);
const b7 = page.locator("#export-bar .export-dl", { hasText: "m.obj" }); await b7.waitFor({ timeout: 8000 }).catch(() => {}); let n = dls.length; await b7.click({ timeout: 1000 }).catch(() => {}); await wait(1500);
check("export into a dropped folder is offered", dls.length === n + 1 && dls[n] === "m.obj", { r, dls });

await t.py("bpy.ops.wm.open_mainfile(filepath='/mnt/proj/p.blend')", 40); await wait(1500); await t.edit("G13_D"); n = dls.length; r = await t.py(EXEC("bpy.ops.wm.save_mainfile('EXEC_AREA')")); await wait(3000);
check("File ▸ Save, project open from a dropped folder", dls.length === n + 1 && dls[n] === "p.blend", { r, dls: dls.slice(n) });
/* 5 */
await t.go(U("no")); await wait(4500); await t.input();
await t.py("os.makedirs('/uploads', exist_ok=True)\nfor i in range(8): bpy.ops.wm.stl_export(filepath='/uploads/e%d.stl' % i)", 30); await until(() => page.locator("#export-bar .export-dl").count(), 10); await wait(1500);
for (const b of await page.locator("#export-bar .export-dl").all()) await b.click();
n = t.loads; await send({ type: "update-available", v: 21 }); await until(bar, 12); await wait(2500);
check("exports beyond the first six stop the update", t.loads === n && (await asked()) === 0 && /export/.test((await bar()) || ""), await bar());
await t.py("bpy.ops.wm.stl_export(filepath='/uploads/late.stl')"); await wait(2500);
/* 6 */
await t.py("p = '/opfs/home/_autosave.blend@'\nif os.path.isfile(p): os.remove(p)\nos.mkdir(p)"); await t.edit("G13_6"); await t.input();
await page.locator("#sw-update-go").click({ timeout: 2000 }).catch(() => {}); await wait(7000);
check("Update now, but the save fails: no reload, the bar says so", t.loads === n && (await asked().catch(() => 9)) === 0 && /fail/.test((await bar().catch(() => "")) || ""), await bar().catch(() => null));
await t.py("os.rmdir('/opfs/home/_autosave.blend@')"); await t.input(); await page.locator("#sw-update-go").click({ timeout: 2000 }).catch(() => {}); await until(asked, 12).catch(() => {});
if (t.loads === n) { await send({ type: "updated" }).catch(() => {}); await until(() => t.loads > n, 20); }
await until(() => page.evaluate(() => (window.__BGUI__ || {}).window).catch(() => false), 60); t.replies.length = 0; await wait(3000);
const h6 = await t.py("r = sorted(os.listdir('/opfs/home'))", 40); check("Update now: the exports are in the browser files", (h6 || []).includes("late.stl"), h6);

/* 2 + 4 */
await t.go(U("no")); await t.edit("G13_OLD"); await t.hide(); await t.go(U("no")); await t.edit("G13_CUR");
const M = `class L:
    def __init__(s, o): s.__dict__['o'] = o
    def __getattr__(s, n): return s
    def __setattr__(s, n, v): s.o.append((n, v))
    def operator(s, idn, **k): s.o.append(('op', idn)); return s
    def __call__(s, *x, **k): return s
o = []
class M: layout = L(o)
for f in bpy.types.TOPBAR_MT_file._dyn_ui_initialize():
    if f.__name__ == '_file_menu_restore': f(M, bpy.context)
idn = [v for n, v in o if n == 'op'][0]; fp = [v for n, v in o if n == 'filepath'][0]
bpy.app.timers.register(lambda: (getattr(bpy.ops.wm, idn.split('.')[1])(filepath=fp), None)[1], first_interval=0.1); r = [idn, fp]`;
r = await t.py(M); await wait(2500); check("menu: the old work opens", ((await t.objs()) || []).includes("G13_OLD"), r); await t.hide();
const find = (o) => t.py(`r = []
for f in sorted(os.listdir('/opfs/home')):
    if f.startswith('_autosave') and f.endswith('.blend'):
        with bpy.data.libraries.load('/opfs/home/' + f) as (a, b):
            if '${o}' in a.objects: r.append(f)`);
r = await find("G13_CUR"); check("menu: the scene that was open is still in an autosave", Array.isArray(r) && r.length > 0, r);
await page.evaluate(() => localStorage.setItem("restoring", "1")); await t.edit("G13_REAL"); await t.hide(); await t.go(url("sw=1&autosave=900"));
await page.evaluate(() => 0); const crash = await until(() => page.locator("#restore-crashed-note").isVisible().catch(() => false), 12);
if (crash) { await t.edit("G13_TINY"); await t.hide(); n = t.loads; await page.locator("#restore-crashed-note button", { hasText: "Open" }).click(); await wait(3000);
  if (t.loads > n) { await until(() => page.evaluate(() => (window.__BGUI__ || {}).window).catch(() => false), 60); if (!(await page.evaluate(() => !!window.__blenderStarted).catch(() => 1))) { await page.getByRole("button", { name: /Launch Blender/ }).click().catch(() => {}); } t.replies.length = 0; await t.ready(); await wait(6000); } }
check("crash banner opens the work it offered", !!crash && ((await t.objs()) || []).includes("G13_REAL"), { crash, o: await t.objs() });
r = await find("G13_TINY"); check("… and keeps what was made since", Array.isArray(r) && r.length > 0, r);

/* 3 + 8 (File System Access: PC Chrome only) */
if (!isSim) {
  await t.go(U("no")); await wait(3000); await t.input(); await page.keyboard.press("Escape");
  const open = async (tag, ok) => { answer = ok; await page.evaluate((x) => { window.__pick(x, "level.blend"); window.__blenderFileOpenHook(); }, tag); await wait(3500); };
  await open("A", true); await t.edit("G13_A"); await wait(1500); await open("B", false); answer = true;
  check("still the first file", ((await t.objs()) || []).includes("G13_A"), await t.py("r = bpy.data.filepath"));
  await t.input(); await page.keyboard.press("Control+s"); await wait(3500);
  check("Ctrl+S writes the first file, not the other one of this name", (await page.evaluate(() => window.__WR.join())) === "A", await page.evaluate(() => window.__WR));
  n = dls.length; await t.py("bpy.ops.wm.save_as_mainfile(filepath='/mnt/x.blend')"); await wait(3000); check("a save directly in /mnt is downloaded", dls.length === n + 1 && dls[n] === "x.blend", dls);
}
await finish("g13_save");
