// G10 #12 #19 #20 #22 #25: painted image + sound reach the autosave, a relative texture path survives a web save, an unreadable picked
// file does not block the next picker, two dropped folders of the same name stay separate, iPad-only limits never get into the saved file.
// node g10_files_test.mjs   (BASE = server, Q = query; Safari/iPad path: webkit_sim=1&ipad=1)
import { readFileSync } from "node:fs";
const { chromium } = await import(process.env.PW || "playwright-core");
const Q = process.env.Q || "", SIM = /webkit_sim=1/.test(Q + (process.env.SIM_Q || "")), BASE = process.env.BASE || "http://localhost:5173/";
const file = "blends/blend64_ref.blend", bytes = [...readFileSync(file)];
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const PY = `import bpy, os, json
def _g10():
    p = '/tmp/g10_cmd'
    if os.path.exists(p):
        with open(p) as f: src = f.read()
        os.remove(p)
        g = {'bpy': bpy, 'os': os, 'r': None}
        try: exec(src, g)
        except Exception as e: g['r'] = 'ERR ' + str(e)
        print('G10R ' + json.dumps(g['r']), flush=True)
    return 0.1
bpy.app.timers.register(_g10, first_interval=6.0, persistent=True)
import shutil
def _cp(fp, *a):
    if '_autosave' not in fp: shutil.copy(fp, '/tmp/g10_last.blend') # /tmp/websave goes away after the download
bpy.app.handlers.save_post.append(bpy.app.handlers.persistent(_cp))
bpy.app.handlers.save_post.append(bpy.app.handlers.persistent(lambda fp, *a: print('G10SAVE', fp, flush=True)))`;
const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const page = await (await browser.newContext({ viewport: { width: 1400, height: 850 }, acceptDownloads: true })).newPage();
const lines = [], replies = [], dialogs = [], downloads = []; let navs = 0;
page.on("console", (m) => { const t = m.text(); lines.push([Date.now(), t]); const i = t.indexOf("G10R "); if (i >= 0) replies.push(JSON.parse(t.slice(i + 5))); if (process.env.G10_LOG && /G10|AUTOSAVE|ERR|Saved|saved|download/.test(t)) console.log("   ", t.slice(0, 200)); });
page.on("dialog", (d) => { dialogs.push(d.type()); (d.type() === "beforeunload" ? d.dismiss() : d.accept()).catch(() => {}); });
page.on("download", async (d) => { const e = { name: d.suggestedFilename(), size: -1 }; downloads.push(e); try { e.size = readFileSync(await d.path()).length; } catch (_) { e.size = -2; } });
page.on("framenavigated", (f) => { if (f === page.mainFrame()) navs++; });
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, PY);
await page.goto(BASE + "?tel=0&autosave=900" + (Q ? "&" + Q : ""), { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
await page.getByRole("button", { name: /Launch Blender/ }).click();
const until = async (f, s) => { for (let i = 0; i < s * 5; i++) { const v = await f(); if (v) return v; await wait(200); } return null; };
const py = async (src, s = 20) => { const n = replies.length; await page.evaluate((c) => window.__fsw ? window.__fsw("/tmp/g10_cmd", c) : window.Module.FS.writeFile("/tmp/g10_cmd", c), src); await until(() => replies.length > n, s); return replies[n]; };
const res = []; const check = (n, ok, info) => { res.push(ok); console.log((ok ? "ok   " : "BAD  ") + n + (info === undefined ? "" : "  " + JSON.stringify(info))); };
await until(() => page.evaluate(() => (window.__BGUI__ || {}).window).catch(() => false), 200);
if ((await until(async () => (await py("r = 1", 3)) === 1, 90)) !== true) { console.log("FAIL g10_files (Blender never ready)"); await browser.close(); process.exit(1); }
await wait(2000); await page.mouse.move(700, 400); await page.keyboard.press("Escape"); await wait(500);
const lastSaved = () => lines.filter(([, t]) => t.startsWith("G10SAVE") && !t.includes("_autosave")).length;
const ctrlS = async () => { const n = lastSaved(); await page.mouse.move(700, 400); await wait(300); await page.keyboard.press("Control+s"); const ok = await until(() => lastSaved() > n, 20); await wait(2500); return !!ok; };
const edit = async (name) => { const r = await py(`bpy.ops.object.add(location=(1,2,3)); bpy.context.object.name='${name}'; bpy.ops.ed.undo_push(message='g10'); r = bpy.data.is_dirty`); await until(() => page.evaluate(() => { try { return new TextDecoder().decode(window.Module.FS.readFile("/tmp/dirty.txt")) === "1"; } catch (_) { return false; } }), 5); /* the page learns it from a 0.3 s timer */ return r; };


/* look into a .blend without opening it */
const inFile = (path, coll, expr) => py(`with bpy.data.libraries.load('${path}') as (a, b): b.${coll} = list(a.${coll})
r = [(${expr}) for x in b.${coll}]
for x in list(b.${coll}): bpy.data.${coll}.remove(x)`);

/* #12 painted image, sound from the device: in the autosave */
await page.evaluate(() => { const FS = window.Module.FS; try { FS.mkdir("/uploads"); } catch (_) {}
  const n = 800, d = new DataView(new ArrayBuffer(44 + n)); const w = (o, s) => [...s].forEach((c, i) => d.setUint8(o + i, c.charCodeAt(0)));
  w(0, "RIFF"); d.setUint32(4, 36 + n, true); w(8, "WAVEfmt "); d.setUint32(16, 16, true); d.setUint16(20, 1, true); d.setUint16(22, 1, true); d.setUint32(24, 8000, true); d.setUint32(28, 8000, true); d.setUint16(32, 1, true); d.setUint16(34, 8, true); w(36, "data"); d.setUint32(40, n, true);
  window.__upl(FS, "/uploads/beep.wav", new Uint8Array(d.buffer)); });
await py(`im = bpy.data.images.new('G10PAINT', 8, 8); im.pixels = [0.25, 0.5, 0.75, 1.0] * 64; im.update(); im.use_fake_user = True
s = bpy.data.sounds.load('/uploads/beep.wav'); s.use_fake_user = True; s.name = 'G10SND'; bpy.ops.object.add(); bpy.ops.ed.undo_push(message='g10'); r = im.is_dirty`);
await wait(2000);
const n0 = lines.length; await page.evaluate(() => window.Module.FS.writeFile("/tmp/autosave_req.txt", "1"));
await until(() => lines.slice(n0).some(([, t]) => t.startsWith("G10SAVE") && t.includes("_autosave.blend")), 30); await wait(500);
const im = await inFile("/opfs/home/_autosave.blend", "images", "x.name[:8], x.source, [round(v, 1) for v in x.pixels[:4]]");
check("painted image is in the autosave", !!im && im.some && im.some((x) => x[0] === "G10PAINT" && x[2] && Math.abs(x[2][2] - 0.75) < 0.06), im);
const sn = await inFile("/opfs/home/_autosave.blend", "sounds", "x.name[:6], x.packed_file is not None");
check("sound is in the autosave", !!sn && sn.some && sn.some((x) => x[0] === "G10SND" && x[1]), sn);

/* #19 #25: a project with //tex.png, own shadow pool and shadows on; opened, scene renamed, Ctrl+S */
await py(`import os
bpy.data.images.remove(bpy.data.images['G10PAINT'])
os.makedirs('/tmp/proj', exist_ok=True)
i = bpy.data.images.new('T', 4, 4); i.filepath_raw = '/tmp/proj/tex.png'; i.file_format = 'PNG'; i.save(); bpy.data.images.remove(i)
i = bpy.data.images.load('/tmp/proj/tex.png'); i.name = 'G10TEX'; i.use_fake_user = True; i.filepath = '//tex.png'
bpy.ops.wm.save_as_mainfile(filepath='/tmp/proj/g10proj.blend', copy=True)`);
await py("bpy.ops.wm.open_mainfile(filepath='/tmp/proj/g10proj.blend')"); await wait(3000);
await py("s = bpy.context.scene; s.eevee.shadow_pool_size = '512'; s.eevee.use_shadows = True; s.render.preview_pixel_size = '1'; bpy.data.images['G10TEX'].filepath = '//tex.png'\nh = [f for f in bpy.app.handlers.save_pre if f.__name__ in ('_ml_save_pre', '_pool_save_pre')]\nfor f in h: bpy.app.handlers.save_pre.remove(f)\nbpy.ops.wm.save_mainfile('EXEC_DEFAULT')\nfor f in h: bpy.app.handlers.save_pre.append(f)");
await py("bpy.ops.wm.open_mainfile(filepath='/tmp/proj/g10proj.blend')"); await wait(3000);
const live = await py("s = bpy.context.scene; s.name = 'G10REN'; bpy.ops.ed.undo_push(message='g10'); r = [s.eevee.shadow_pool_size, s.eevee.use_shadows, s.render.preview_pixel_size, bpy.data.filepath]");
const n1 = lines.length; await page.mouse.move(700, 400); await wait(300); await page.keyboard.press("Control+s");
const saved = await until(() => { const l = lines.slice(n1).find(([, t]) => t.startsWith("G10SAVE") && !t.includes("_autosave")); return l && l[1].slice(8).trim(); }, 25); await wait(2000);
if (!saved) await page.screenshot({ path: "out/g10_files_nosave.png" });
const tx = await inFile("/tmp/g10_last.blend", "images", "x.name, x.filepath"), sc = await inFile("/tmp/g10_last.blend", "scenes", "x.name, x.eevee.shadow_pool_size, x.eevee.use_shadows, x.render.preview_pixel_size");
if (SIM) check("live scene has the iPad limits", live && live[1] === false && live[2] !== "1" && (!/mp=0/.test(Q) || live[0] !== "512"), live);
/* appending re-bases //tex.png of /tmp/g10_last.blend onto the open /tmp/proj/g10proj.blend = //../tex.png */
check("relative path stays relative", !!tx && tx.some && tx.some((x) => x[0].startsWith("G10TEX") && x[1] === "//../tex.png"), [saved, tx]);
check("session keeps its file path", (await py("r = [bpy.data.filepath, bpy.data.images['G10TEX'].filepath]") || []).join() === "/tmp/proj/g10proj.blend,//tex.png");
check("saved file has the user's values", !!sc && sc.some && sc.some((x) => x[0].startsWith("G10REN") && x[1] === "512" && x[2] === true && x[3] === "1"), sc);

if (SIM) {
  /* #22 two dropped folders with the same name */
  const drop = async (txt) => {
    await page.evaluate(() => { window.__blenderFileOpenHook(); }); await page.locator("#localdir-dropzone").waitFor({ timeout: 5000 });
    await page.evaluate((t) => { const f = { name: "a.txt", isDirectory: false, isFile: true, file: (ok) => ok(new File([t], "a.txt")) };
      const d = { name: "tex", isDirectory: true, createReader: () => { let n = 0; return { readEntries: (ok) => ok(n++ ? [] : [f]) }; } };
      const e = new Event("drop", { bubbles: true, cancelable: true }); e.dataTransfer = { items: [{ webkitGetAsEntry: () => d }], files: [] };
      document.getElementById("localdir-dropzone").dispatchEvent(e); }, txt);
    await wait(3000); await page.locator("#dz-cancel").click({ timeout: 500 }).catch(() => {}); };
  await drop("first"); await drop("second!");
  const d2 = await py("r = [open('/mnt/%s/a.txt' % d).read() for d in sorted(os.listdir('/mnt'))]");
  check("two dropped folders of one name stay separate", !!d2 && d2.join() === "first,second!", d2);
}
if (/openchooser=1/.test(Q)) {
  /* #20 unreadable file, then a good one */
  await page.evaluate(([b]) => { const ck = HTMLInputElement.prototype.click;
    HTMLInputElement.prototype.click = function () { if (this.type !== "file") return ck.call(this); const f = new File([new Uint8Array(b)], "pick.blend");
      if (window.__PICK === "bad") f.arrayBuffer = async () => { throw new DOMException("mock: iCloud", "NotReadableError"); };
      Object.defineProperty(this, "files", { value: [f] }); this.dispatchEvent(new Event("change")); }; }, [bytes]);
  for (const k of ["bad", "ok"]) { await page.evaluate((v) => { window.__PICK = v; window.__blenderFileOpenHook(); }, k); await page.locator("#oc-file").click({ timeout: 3000 }).catch(() => {}); await wait(2000); }
  check("unreadable file is reported", dialogs.includes("alert"), dialogs);
  check("picker works after an unreadable file", !!(await until(async () => ((await py("r = bpy.data.filepath")) || "").endsWith("pick.blend"), 15)));
}
console.log(res.every(Boolean) ? "PASS g10_files" : "FAIL g10_files"); await browser.close(); process.exit(0);
