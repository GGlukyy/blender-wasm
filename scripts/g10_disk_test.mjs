// G10 #5/#18: saving into a picked folder. A write that fails when the file is closed (disk full, permission revoked) must be an
// error in Blender and must not replace the good file; two folders of the same name are two mounts. OPFS folders stand in for the picker.
const { chromium } = await import(process.env.PW || "playwright-core");
const BASE = process.env.BASE || "http://localhost:5173/";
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
bpy.app.timers.register(_g10, first_interval=6.0, persistent=True)`;
const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const page = await (await browser.newContext({ viewport: { width: 1400, height: 850 } })).newPage();
const replies = []; let armed = 0;
page.on("console", (m) => { const t = m.text(); if (t.startsWith("G10ARM")) armed++; const i = t.indexOf("G10R "); if (i >= 0) replies.push(JSON.parse(t.slice(i + 5))); if (process.env.G10_LOG && /G10|localdir|mount|rror/.test(t)) console.log("   ", t.slice(0, 200)); });
/* every worker: close() of a writable stream fails like a full disk while the flag is on */
page.on("worker", (w) => { w.evaluate(() => { if (!self.FileSystemWritableFileStream || self.__g10) return; self.__g10 = 1; let on = false;
  new BroadcastChannel("g10fail").onmessage = (e) => { on = e.data; };
  const c = FileSystemWritableFileStream.prototype.close;
  FileSystemWritableFileStream.prototype.close = async function () { if (!on) return c.call(this); await this.abort(); throw new DOMException("mock: disk full", "QuotaExceededError"); };
}).catch(() => {}); });
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, PY);
await page.goto(BASE + "?tel=0&autosave=900", { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
await page.getByRole("button", { name: /Launch Blender/ }).click();
const until = async (f, s) => { for (let i = 0; i < s * 5; i++) { const v = await f(); if (v) return v; await wait(200); } return null; };
const py = async (src, s = 20) => { const n = replies.length; await page.evaluate((c) => { const FS = window.Module.FS; try { FS.unlink("/tmp/g10_cmd"); } catch (_) {} FS.writeFile("/tmp/g10_cmd", c); }, src); await until(() => replies.length > n, s); return replies[n]; };
const res = []; const check = (n, ok, info) => { res.push(ok); console.log((ok ? "ok   " : "BAD  ") + n + (info === undefined ? "" : "  " + JSON.stringify(info))); };
await until(() => page.evaluate(() => (window.__BGUI__ || {}).window).catch(() => false), 200);
if ((await until(async () => (await py("r = 1", 3)) === 1, 90)) !== true) { console.log("FAIL g10_disk (Blender never ready)"); await browser.close(); process.exit(1); }
await wait(2000); await page.mouse.move(700, 400); await page.keyboard.press("Escape");
await page.evaluate(async () => { const root = await navigator.storage.getDirectory();
  for (const g of ["GameA", "GameB"]) { try { await root.removeEntry(g, { recursive: true }); } catch (_) {}
    const d = await (await root.getDirectoryHandle(g, { create: true })).getDirectoryHandle("scenes", { create: true });
    const w = await (await d.getFileHandle(g + ".txt", { create: true })).createWritable(); await w.write(g); await w.close(); }
  window.showDirectoryPicker = async () => (await root.getDirectoryHandle(window.__GAME)).getDirectoryHandle("scenes"); });
const mount = async (g) => { await page.evaluate((x) => { window.__GAME = x; return window.__blenderSaveHook(); }, g); await wait(2500); await page.mouse.move(700, 400); await page.keyboard.press("Escape"); await wait(500); };
const disk = (g) => page.evaluate(async (x) => { const d = await (await (await navigator.storage.getDirectory()).getDirectoryHandle(x)).getDirectoryHandle("scenes"); const o = {};
  for await (const [n, h] of d.entries()) { const f = await h.getFile(); const b = new Uint8Array(await crypto.subtle.digest("SHA-1", await f.arrayBuffer())); o[n] = f.size + ":" + [...b.slice(0, 4)].join("."); } return o; }, g);
await mount("GameA");
check("folder mounted", (await py("r = os.path.exists('/mnt/scenes/GameA.txt')")) === true);
const save = (n) => py(`bpy.ops.object.add(location=(1,2,3)); bpy.context.object.name='${n}'; r = str(bpy.ops.wm.save_as_mainfile(filepath='/mnt/scenes/hero.blend', check_existing=False))`, 40);
const s1 = await save("One"); await wait(1500); const d1 = await disk("GameA");
check("save", s1 === "{'FINISHED'}" && !!d1["hero.blend"], { s1, d1 });
await page.evaluate(() => { window.__FB = new BroadcastChannel("g10fail"); window.__FB.postMessage(true); }); await wait(500);
const s2 = await save("Two"); await wait(1500); const d2 = await disk("GameA");
check("disk full: the save reports an error", /^ERR/.test(s2 || ""), s2);
check("disk full: the good file is untouched", d2["hero.blend"] === d1["hero.blend"], d2);
await page.evaluate(() => { window.__FB.postMessage(false); }); await wait(500);
const s3 = await save("Three"); await wait(1500); const d3 = await disk("GameA");
check("saving works again afterwards", s3 === "{'FINISHED'}" && !!d3["hero.blend"] && d3["hero.blend"] !== d1["hero.blend"], { s3, d3 });
const re = await py("bpy.ops.wm.open_mainfile(filepath='/mnt/scenes/hero.blend'); r = sorted(o.name for o in bpy.data.objects)", 30);
check("the saved file opens", Array.isArray(re) && re.includes("Three"), re);
await mount("GameB");
const l = await py("r = {d: sorted(os.listdir('/mnt/' + d)) for d in os.listdir('/mnt')}");
check("a second folder of the same name has its own mount", !!l && l.scenes && l.scenes.includes("GameA.txt") && Object.values(l).some((v) => v.includes("GameB.txt")), l);
console.log(res.every(Boolean) ? "PASS g10_disk" : "FAIL g10_disk"); await browser.close(); process.exit(0);
