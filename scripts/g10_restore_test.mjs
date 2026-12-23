// G10 #11/#13: restore of the autosave = recovery: a never saved scene stays unsaved (Ctrl+S must not write into _autosave_prev.blend),
// a file keeps its original path; after a manual save the autosave is not older than the file; Discard is for good and valid once.
import { readFileSync } from "node:fs";
const { chromium } = await import(process.env.PW || "playwright-core");
const Q = process.env.Q || "", SIM = /webkit_sim=1/.test(Q + (process.env.SIM_Q || "")), BASE = process.env.BASE || "http://localhost:5173/";
const bytes = [...readFileSync("blends/blend64_ref.blend")];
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
bpy.app.handlers.save_post.append(bpy.app.handlers.persistent(lambda fp, *a: print('G10SAVE', fp, flush=True)))`;
const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const page = await (await browser.newContext({ viewport: { width: 1400, height: 850 }, acceptDownloads: true })).newPage();
let lines = [], replies = [];
page.on("console", (m) => { const t = m.text(); lines.push(t); const i = t.indexOf("G10R "); if (i >= 0) replies.push(JSON.parse(t.slice(i + 5))); if (process.env.G10_LOG && /G10|AUTOSAVE|ERR|RESTOR|Error/.test(t)) console.log("   ", t.slice(0, 200)); });
page.on("dialog", (d) => d.accept().catch(() => {}));
await page.addInitScript(([e, b]) => { window.__BARGS = ["--python-expr", e]; window.__HOOK = 0;
  window.showDirectoryPicker = async () => { window.__HOOK++; throw new DOMException("mock cancel", "AbortError"); };
  window.showOpenFilePicker = async () => [{ name: "hero.blend", kind: "file", getFile: async () => new File([new Uint8Array(b)], "hero.blend"), queryPermission: async () => "granted", requestPermission: async () => "granted",
    createWritable: async () => ({ write: async () => {}, close: async () => {}, abort: async () => {} }) }];
  const ck = HTMLInputElement.prototype.click;
  HTMLInputElement.prototype.click = function () { if (this.type !== "file") return ck.call(this); const dt = new DataTransfer(); dt.items.add(new File([new Uint8Array(b)], "hero.blend")); this.files = dt.files; this.dispatchEvent(new Event("change")); };
}, [PY, bytes]);
const until = async (f, s) => { for (let i = 0; i < s * 5; i++) { const v = await f(); if (v) return v; await wait(200); } return null; };
const py = async (src, s = 20) => { const n = replies.length; await page.evaluate((c) => { const FS = window.Module.FS; try { FS.unlink("/tmp/g10_cmd"); } catch (_) {} FS.writeFile("/tmp/g10_cmd", c); }, src); await until(() => replies.length > n, s); return replies[n]; };
const res = []; const check = (n, ok, info) => { res.push(ok); console.log((ok ? "ok   " : "BAD  ") + n + (info === undefined ? "" : "  " + JSON.stringify(info))); };
const boot = async () => {
  await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
  await page.getByRole("button", { name: /Launch Blender/ }).click();
  await until(() => page.evaluate(() => (window.__BGUI__ || {}).window).catch(() => false), 200);
  if ((await until(async () => (await py("r = 1", 3)) === 1, 90)) !== true) { console.log("FAIL g10_restore (Blender never ready)"); await browser.close(); process.exit(1); }
  await wait(3000); await page.mouse.move(700, 400); await page.keyboard.press("Escape"); await wait(500);
};
const url = (r) => BASE + "?tel=0&autosave=900" + (r ? "&restore=" + r : "") + (Q ? "&" + Q : "");
const edit = async (n) => { await py(`bpy.ops.object.add(location=(1,2,3)); bpy.context.object.name='${n}'; bpy.ops.ed.undo_push(message='g10')`); await wait(700); };
const hide = async () => { const n = lines.length; await page.evaluate(() => { Object.defineProperty(document, "hidden", { configurable: true, get: () => true }); document.dispatchEvent(new Event("visibilitychange")); }); const ok = await until(() => lines.slice(n).some((t) => /^AUTOSAVE hidden/.test(t)), 6); await page.evaluate(() => { delete document.hidden; }); await wait(500); return !!ok; };
const go = async (u) => { lines = []; replies = []; await page.goto(u, { waitUntil: "load" }); await boot(); };
const state = () => py("r = [bpy.data.filepath, sorted(o.name for o in bpy.data.objects if o.name.startswith('G10')), bpy.data.is_dirty]");
const ctrlS = async () => { const n = lines.length; await page.mouse.move(700, 400); await wait(300); await page.keyboard.press("Control+s"); await wait(5000); return lines.slice(n).filter((t) => t.startsWith("G10SAVE") && !t.includes("/_autosave.blend")).map((t) => t.slice(8)); };

/* 1. a never saved scene */
await go(url("no")); await edit("G10_NEW"); check("autosave on hide", await hide());
await go(url("auto")); let s = await state();
check("restored", lines.some((t) => t.startsWith("WEB_RESTORED")) && s[1].includes("G10_NEW"), s);
check("never saved scene has no path", s[0] === "", s[0]);
check("restored scene counts as unsaved", s[2] === true, s[2]);
let sv = await ctrlS();
check("Ctrl+S does not go to the autosave file", !sv.some((f) => f.includes("_autosave")), sv);
if (!SIM) check("Ctrl+S asks for a place", (await page.evaluate(() => window.__HOOK)) === 1);
else check("Ctrl+S downloads", sv.length === 1 && sv[0].startsWith("/tmp/websave/"), sv);
await page.keyboard.press("Escape");

/* 2. Discard */
await page.locator("#restored-note button", { hasText: "Discard" }).click();
await wait(3000); lines = []; replies = []; await boot(); s = await state();
check("Discard: the scene is not restored", s[1].length === 0, s);
check("Discard: valid once (not in the URL, S1: only our button can ask for it)", !/restore=discard/.test(page.url()) && (await page.evaluate(() => sessionStorage.getItem("restore_once"))) === null, page.url());
const fl = await py("r = sorted(f for f in os.listdir('/opfs/home') if f.startswith('_autosave'))");
check("Discard: the file is moved aside", fl.includes("_autosave_discarded.blend") && !fl.includes("_autosave_prev.blend"), fl);

/* 3. an opened file */
await page.evaluate(() => { window.__blenderFileOpenHook(); }); await wait(1500);
if (await page.locator("#dz-files").isVisible().catch(() => false)) await page.locator("#dz-files").click();
await until(async () => ((await state()) || [""])[0].endsWith("hero.blend"), 30); await wait(1500);
await edit("G10_A"); sv = await ctrlS(); await wait(2000);
check("opened file saved", sv.length === 1, sv);
/* the tab dies right after the manual save: the restored scene must not be older than the save */
await go(url("auto")); s = await state();
check("restored state is not older than the manual save", s[1].includes("G10_A"), s);
check("the original name is kept", /\/hero\.blend$/.test(s[0]), s[0]);
sv = await ctrlS();
check("Ctrl+S after the restore: not the autosave, no error", !sv.some((f) => f.includes("_autosave")) && !lines.some((t) => /Cannot open file|No such file/.test(t)), sv);
if (!SIM) check("Ctrl+S after the restore asks for a place", (await page.evaluate(() => window.__HOOK)) === 1);
else check("Ctrl+S after the restore downloads hero.blend", sv.length === 1 && sv[0].endsWith("/hero.blend"), sv);
/* 4. File ▸ Quit with unsaved work: the banner promises it is in the autosave */
await page.keyboard.press("Escape"); await edit("G10_QUIT"); let n4 = lines.length;
await page.evaluate(() => { const FS = window.Module.FS; FS.writeFile("/tmp/g10_cmd", "bpy.app.timers.register(lambda: (bpy.ops.wm.quit_blender(), None)[1], first_interval=0.3)"); });
await until(() => page.evaluate(() => !!document.getElementById("blender-quit")).catch(() => false), 15);
check("quit saves unsaved work", lines.slice(n4).some((t) => /^AUTOSAVE quit \d/.test(t)));
await go(url("auto")); s = await state();
check("work from the quit session is restored", s[1].includes("G10_QUIT"), s);
console.log(res.every(Boolean) ? "PASS g10_restore" : "FAIL g10_restore"); await browser.close(); process.exit(0);
