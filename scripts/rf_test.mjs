// Stage 6.1: a real .blend (served by rf_win.sh on :4182) opened like a user does (File ▸ Open, picker faked) → errors, screenshots, orbit fps,
// memory, dump of all data (rf_dump.py), saved again. RF_NAME = output folder out/rf_<name>, RF_STOP=open = only open.
import { readFileSync, appendFileSync, mkdirSync } from "node:fs";
import { exec } from "node:child_process";
import { stacks } from "./hang_stack.mjs";
import { newTab, url, wait, until, check, finish, browser } from "./g13_lib.mjs";
const NAME = process.env.RF_NAME, O = process.env.RF_OUTDIR; mkdirSync(O, { recursive: true });
const rep = (k, v) => console.log("RF " + k + " " + (typeof v === "string" ? v : JSON.stringify(v)));
const t = await newTab(() => { window.__P = []; new BroadcastChannel("blender-perf").addEventListener("message", (e) => { if (e.data && e.data.frame) window.__P = [e.data]; }); new BroadcastChannel("blender-memtop").addEventListener("message", (e) => { window.__MT = e.data; }); }), { page } = t;
const errs = new Map(); let crashed = false;
page.on("crash", () => { crashed = true; rep("CRASH", "the tab died"); }); page.on("pageerror", (e) => errs.set("PAGEERROR " + String(e).slice(0, 200), 1));
page.on("console", (m) => { const s = m.text(); appendFileSync(O + "/console.txt", s + "\n"); if (/G13R|^AUTOSAVE \d/.test(s)) return;
  if (m.type() === "error" || /error|traceback|warn|invalid|abort|null: len|fail|missing|not found|lost/i.test(s)) { const k = s.replace(/\d+(\.\d+)?/g, "#").slice(0, 200); errs.set(k, (errs.get(k) || 0) + 1); } });
/* private memory (MB) of the tab + the GPU process, every 3 s in the background */
const cdp = await browser.newBrowserCDPSession(); let peak = {}, now = {}, stop = false;
const sample = async () => {
  const inf = (await cdp.send("SystemInfo.getProcessInfo")).processInfo.filter((p) => /renderer|GPU/i.test(p.type));
  const txt = await new Promise((res) => exec(`powershell -NoProfile -Command "Get-Process -Id ${inf.map((p) => p.id).join(",")} -ErrorAction SilentlyContinue | % { $_.Id.ToString() + ' ' + [int]($_.PrivateMemorySize64/1MB) }"`, (e, so) => res(so || "")));
  const m = Object.fromEntries(txt.trim().split(/\r?\n/).map((l) => l.split(" ").map(Number))), n = { r: 0, g: 0 };
  for (const p of inf) if (/GPU/i.test(p.type)) n.g += m[p.id] || 0; else n.r = Math.max(n.r, m[p.id] || 0);
  const w = await page.evaluate(() => [window.__HEAP_MB__ || 0, (window.__MEMHUD__ || {}).est || 0, (window.__P[0] || {}).tex_mb || 0, (window.__P[0] || {}).heap_used_mb || 0]).catch(() => [0, 0, 0, 0]);
  Object.assign(n, { heap: w[0], est: w[1], tex: Math.round(w[2]), used: Math.round(w[3]) }); now = n; for (const k in n) peak[k] = Math.max(peak[k] || 0, n[k]); };
const mem = async (n) => { await sample().catch(() => {}); rep("mem " + n, now); };
const bmem = async (n) => rep("blender_mem " + n, await t.py(`r = ${NS}['rf_mem']()`, 60));
const end = async (n) => { stop = true; rep("peak", peak); for (const [k, c] of [...errs].slice(0, 40)) rep("console", c + "x " + k); await finish("rf " + NAME + (n ? " " + n : "")); };
const bars = async () => page.evaluate(() => [...document.querySelectorAll("body > div")].filter((d) => getComputedStyle(d).display !== "none" && d.innerText && d.innerText.trim()).map((d) => (d.id || "?") + ": " + d.innerText.trim().replace(/\s+/g, " ").slice(0, 260))).catch(() => []);
const shot = (n) => page.screenshot({ path: O + "/" + n + ".png", timeout: 60000 }).catch((e) => rep("noshot " + n, String(e).slice(0, 80)));
const alive = async (s = 120) => !crashed && (await t.py("r = 1", s)) === 1;
await t.go(url("autosave=900&restore=no")); await wait(3000); await t.input(); await page.keyboard.press("Escape"); await mem("start"); peak = {};
(async () => { while (!stop) { await sample().catch(() => {}); await wait(3000); } })();
await page.evaluate(async (n) => { const b = await (await fetch("http://localhost:4182/")).blob(), f = new File([b], n + ".blend");
  window.showOpenFilePicker = async () => [{ name: f.name, kind: "file", getFile: async () => f, queryPermission: async () => "granted", requestPermission: async () => "granted", createWritable: async () => ({ write: async () => {}, close: async () => {}, abort: async () => {} }) }];
  const ck = HTMLInputElement.prototype.click; HTMLInputElement.prototype.click = function () { if (this.type !== "file") return ck.call(this); const dt = new DataTransfer(); dt.items.add(f); this.files = dt.files; this.dispatchEvent(new Event("change")); }; }, NAME);
let t0 = Date.now(); await page.evaluate(() => { window.__blenderFileOpenHook(); }); await wait(500);
if (await page.locator("#dz-files").isVisible().catch(() => false)) await page.locator("#dz-files").click();
let quiet = 0;
const P = await until(async () => { if (crashed) return "CRASH"; const r = await t.py("r = bpy.data.filepath", 90); if (r === undefined && ++quiet > 1) return "HANG"; return typeof r === "string" && r.includes(NAME) ? r : 0; }, 90);
rep("open_s", (Date.now() - t0) / 1000); const bad = !P || P === "CRASH" || P === "HANG"; check("opens", !bad, P);
if (bad) { await shot("open"); rep("bars", await bars()); await mem("fail"); if (!crashed) await stacks(browser).catch(() => {}); rep("tail", t.lines.slice(-12).map((l) => l.slice(0, 160))); await end(); }
/* settled = no 3D view draw for 2.5 s, asked in Python (the answer itself is the heartbeat) */
const VIEW = readFileSync("rf_view.py").toString("base64");
await t.py(`import base64, time, sys
D = sys.rf = {}; exec(compile(base64.b64decode('${VIEW}').decode(), 'v', 'exec'), D); D['ST'] = []
def _s(): D['ST'].append(time.time())
D['H'] = bpy.types.SpaceView3D.draw_handler_add(_s, (), 'WINDOW', 'POST_PIXEL')
r = 1`, 120);
var NS = "__import__('sys').rf"; /* a file load clears bpy.app.driver_namespace */
const settle = async (max) => { const s = Date.now(); let ok = false;
  while (Date.now() - s < max * 1000 && !crashed) { await wait(1500); const r = await t.py(`import time; S = ${NS}['ST']; r = [len(S), time.time() - S[-1] if S else 9]`, 180); if (!r) { rep("STUCK", "no answer for 180 s"); break; } if (r[1] > 2.5 && !(await page.evaluate(() => [...document.querySelectorAll('body > div')].some((d) => /Compiling shaders/.test(d.innerText) && getComputedStyle(d).display !== 'none')))) { ok = true; break; } }
  rep("settle", ((Date.now() - s) / 1000).toFixed(1) + (ok ? "" : " (not settled)")); };
rep("file", await t.py("r = [len(bpy.data.objects), len(bpy.data.materials), len(bpy.data.images), bpy.context.scene.render.engine, list(bpy.data.version), sorted(set(a.type for w in bpy.context.window_manager.windows for a in w.screen.areas))]"));
await wait(3000); await settle(90); await shot("open"); await bmem("open"); rep("bars", await bars()); await mem("open");
if (process.env.RF_STOP === "open") await end();
t0 = Date.now(); await t.py(`bpy.ops.wm.open_mainfile(filepath='${P}', load_ui=False); r = 1`, 200); rep("open2_s", (Date.now() - t0) / 1000); await wait(1500);
const orbit = async (n) => { await t.py(`${NS}['ST'].clear(); r = 1`, 60);
  const [cx, cy] = await t.py(`c = ${NS}['rf_v3d'](); g = c['region'] if c else None; w = bpy.context.window_manager.windows[0]; r = [g.x + g.width / 2, w.height - g.y - g.height / 2] if g else [500, 400]`, 60) || [500, 400];
  await page.evaluate(([cx, cy]) => new Promise((res) => { const c = document.getElementById("canvas"), e = (y, x, b, bs) => c.dispatchEvent(new MouseEvent(y, { bubbles: true, cancelable: true, clientX: cx + x, clientY: cy, screenX: cx + x, screenY: cy, button: b, buttons: bs }));
    e("mousemove", 0, 0, 0); e("mousedown", 0, 1, 4); const s = performance.now(); const f = () => { const d = performance.now() - s; if (d > 4000) { e("mouseup", 0, 1, 0); res(); } else { e("mousemove", 60 * Math.sin(d / 400), 0, 4); requestAnimationFrame(f); } }; requestAnimationFrame(f); }), [cx, cy]).catch(() => {});
  const r = await t.py(`S = ${NS}['ST']; G = sorted(b - a for a, b in zip(S, S[1:])); r = [len(S), round((len(S) - 1) / (S[-1] - S[0]), 1) if len(S) > 2 else 0, round(G[-1] * 1000) if G else 0]`, 180); rep("orbit " + n, { draws: r && r[0], fps: r && r[1], worst_ms: r && r[2] }); };
for (const m of ["SOLID", "MATERIAL", "RENDERED"]) {
  t0 = Date.now(); const eng = await t.py(`r = ${NS}['rf_set']('${m}')`, 200); rep("mode " + m, eng); await wait(1000); await settle(m === "SOLID" ? 40 : 150); rep("ready_s " + m, (Date.now() - t0) / 1000);
  await shot(m.toLowerCase()); await bmem(m); await mem(m); { const x = await page.evaluate(() => window.__MT); if (x) { const d = JSON.parse(x); rep("memtop " + m, { ...d, pipeLabels: undefined, top: d.top.slice(0, 16).map((g) => [g.k, g.label, g.fmt, g.dim, g.n, g.mb].join(" ")) }); } } /* ?memtop=1 */ if (!(await alive(200))) { rep("DEAD", m); if (!crashed) await stacks(browser).catch(() => {}); await end(); }
  await orbit(m); await t.py(`${NS}['rf_set']('SOLID'); r = 1`, 100);
}
if (process.env.RF_STOP === "view") await end();
rep("bars", await bars());
const get = async (p, out) => { const d = page.waitForEvent("download", { timeout: 120000 }).catch(() => null);
  const sz = await page.evaluate((x) => { try { const b = new Blob([window.Module.FS.readFile(x)]), a = document.createElement("a"); a.href = URL.createObjectURL(b); a.download = "x.bin"; a.click(); return b.size; } catch (e) { return String(e); } }, p);
  const f = typeof sz === "number" && await d; if (f) await f.saveAs(O + "/" + out); return sz; };
t0 = Date.now(); let r = await t.py("r = str(bpy.ops.wm.save_as_mainfile(filepath='/opfs/home/rf_out.blend', copy=True, compress=True))", 300); rep("save_s", (Date.now() - t0) / 1000);
check("saves", /FINISHED/.test(r || ""), r); rep("saved_bytes", await get("/opfs/home/rf_out.blend", "saved.blend")); await mem("save");
const dump = readFileSync("rf_dump.py").toString("base64"); t0 = Date.now();
r = await t.py(`import base64; os.environ['RF_OUT'] = '/tmp/rfdump.txt'; exec(compile(base64.b64decode('${dump}').decode(), 'dump', 'exec'), {'__name__': 'rf'}); r = os.path.getsize('/tmp/rfdump.txt')`, 600);
rep("dump_s", (Date.now() - t0) / 1000); check("dump", r > 1000, r); if (r > 1000) await get("/tmp/rfdump.txt", "web.txt"); await mem("dump");
check("still alive", await alive());
await end();
