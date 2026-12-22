// G10 (data safety, docs/DATA_SAFETY_AUDIT.md): File ▸ Open + Ctrl+S reaches the real file, failed write → download,
// beforeunload only with unsaved work, autosave when the page is hidden, re-upload of a smaller file, download again.
// node g10_safety_test.mjs   (BASE = server, Q = query; Q with webkit_sim=1 = Safari/iPad path: save = download)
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
if ((await until(async () => (await py("r = 1", 3)) === 1, 90)) !== true) { console.log("FAIL g10_safety (Blender never ready)"); await browser.close(); process.exit(1); }
await wait(2000); await page.mouse.move(700, 400); await page.keyboard.press("Escape"); await wait(500);
const lastSaved = () => lines.filter(([, t]) => t.startsWith("G10SAVE") && !t.includes("_autosave")).length;
const ctrlS = async () => { const n = lastSaved(); await page.mouse.move(700, 400); await wait(300); await page.keyboard.press("Control+s"); const ok = await until(() => lastSaved() > n, 20); await wait(2500); return !!ok; };
const edit = async (name) => { const r = await py(`bpy.ops.object.add(location=(1,2,3)); bpy.context.object.name='${name}'; bpy.ops.ed.undo_push(message='g10'); r = bpy.data.is_dirty`); await until(() => page.evaluate(() => { try { return new TextDecoder().decode(window.Module.FS.readFile("/tmp/dirty.txt")) === "1"; } catch (_) { return false; } }), 5); /* the page learns it from a 0.3 s timer */ return r; };

/* re-upload: a smaller file must not keep the tail of the old one */
check("re-upload truncates", (await page.evaluate(() => { const FS = window.Module.FS; try { FS.mkdir("/uploads"); } catch (_) {} window.__upl(FS, "/uploads/t.bin", new Uint8Array(1000)); window.__upl(FS, "/uploads/t.bin", new Uint8Array(10)); return FS.stat("/uploads/t.bin").size; })) === 10);

/* open one .blend */
await page.evaluate(([b]) => { window.__W = []; window.__DENY = false;
  const h = { name: "hero.blend", kind: "file", getFile: async () => new File([new Uint8Array(b)], "hero.blend"), queryPermission: async () => "granted", requestPermission: async () => "granted",
    createWritable: async () => { if (window.__DENY) throw new DOMException("mock: denied", "NotAllowedError"); const parts = []; return { write: async (d) => { parts.push(d); }, close: async () => { window.__W.push((await new Blob(parts).arrayBuffer()).byteLength); }, abort: async () => {} }; } };
  window.showOpenFilePicker = async () => [h];
  const ck = HTMLInputElement.prototype.click;
  HTMLInputElement.prototype.click = function () { if (this.type !== "file") return ck.call(this); const dt = new DataTransfer(); dt.items.add(new File([new Uint8Array(b)], "hero.blend")); this.files = dt.files; this.dispatchEvent(new Event("change")); };
}, [bytes]);
await page.evaluate(() => { window.__blenderFileOpenHook(); });
await wait(1500); if (await page.locator("#dz-files").isVisible().catch(() => false)) await page.locator("#dz-files").click();
const fp = await until(async () => { const v = await py("r = bpy.data.filepath"); return v && v.endsWith("hero.blend") ? v : null; }, 30);
check("opened", !!fp, fp); await wait(2000);

/* unsaved work: reload asks, page hidden → autosave now */
check("dirty after edit", (await edit("G10_A")) === true);
const n0 = navs; await page.evaluate(() => { location.reload(); }).catch(() => {}); await wait(3000);
check("dirty reload asks", dialogs.filter((d) => d === "beforeunload").length === 1 && navs === n0, dialogs);
if (navs !== n0) { console.log("FAIL g10_safety (page left without asking; the rest cannot run)"); await browser.close(); process.exit(1); }
const t0 = Date.now();
await page.evaluate(() => { Object.defineProperty(document, "hidden", { configurable: true, get: () => true }); document.dispatchEvent(new Event("visibilitychange")); });
const as = await until(() => lines.find(([t, s]) => t >= t0 && /^AUTOSAVE hidden/.test(s)), 6);
check("hidden → autosave within 1.5 s", !!as && as[0] - t0 < 1500, as && as[0] - t0);
await page.evaluate(() => { delete document.hidden; document.dispatchEvent(new Event("visibilitychange")); });

/* Ctrl+S */
check("Ctrl+S saved", await ctrlS());
const st = await page.evaluate(() => ({ w: window.__W, note: (document.getElementById("saved-note") || {}).textContent, vis: (document.getElementById("saved-note") || { style: {} }).style.display }));
if (!SIM) {
  const sz = await page.evaluate(() => window.Module.FS.stat("/uploads/hero.blend").size);
  check("Ctrl+S reached the picked file", st.w.length === 1 && st.w[0] === sz, { written: st.w, mem: sz });
  check("no download when the file was written", downloads.length === 0, downloads);
  await page.evaluate(() => { window.__DENY = true; }); await edit("G10_B"); await ctrlS();
  check("write refused → download", downloads.length === 1 && downloads[0].name === "hero.blend" && downloads[0].size > 1000, downloads);
  check("write refused → bar with a retry", await page.evaluate(() => !!document.getElementById("save-retry")));
  await page.evaluate(() => { window.__DENY = false; }); await page.locator("#save-retry").click().catch(() => {}); await wait(1000);
  check("retry writes the file", (await page.evaluate(() => window.__W.length)) === 2);
} else {
  check("Ctrl+S downloads", downloads.length === 1 && downloads[0].name === "hero.blend" && downloads[0].size > 1000, downloads);
  await wait(16000);
  await page.locator("#save-again").click({ timeout: 2000 }).catch(() => {}); await wait(1500);
  check("download again after 15 s", downloads.length === 2 && downloads[1].size === downloads[0].size, downloads);
  await page.evaluate(() => { window.__CO = URL.createObjectURL; URL.createObjectURL = () => { throw new Error("mock: blocked"); }; }); await edit("G10_B"); await ctrlS();
  const e = await page.evaluate(() => ({ err: !!document.getElementById("save-error"), saved: (document.getElementById("saved-note") || { style: { display: "none" } }).style.display }));
  check("failed download is shown, no 'Saved'", e.err && e.saved === "none", e);
  await page.evaluate(() => { URL.createObjectURL = window.__CO; }); await page.locator("#save-retry").click({ timeout: 2000 }).catch(() => {}); await wait(1500);
  check("retry downloads", downloads.length === 3, downloads);
}
/* the autosave always holds the latest state, also after a manual save */
const am = await until(() => { const s = lines.filter(([, t]) => t.startsWith("G10SAVE")); return s.length && s[s.length - 1][1].includes("_autosave.blend") ? 1 : 0; }, 5);
check("autosave refreshed after a manual save", !!am);
/* clean: no question */
await wait(1000); const d0 = dialogs.length, n1 = navs; await page.evaluate(() => { location.reload(); }).catch(() => {}); await wait(4000);
check("clean reload does not ask", dialogs.length === d0 && navs > n1, { dialogs, navs });
console.log(res.every(Boolean) ? "PASS g10_safety" : "FAIL g10_safety"); await browser.close(); process.exit(0);
