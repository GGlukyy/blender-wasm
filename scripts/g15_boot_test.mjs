// G15 boot audit (docs/BOOT_AUDIT.md): first visit on a bad network, no isolation, no WebGPU, phones. Published build (out/pages_s1) on a
// static server without COOP/COEP headers; failures by route mocking.
const { chromium, devices } = await import("playwright-core");
const BASE = process.env.BASE, STALL = process.env.STALL, wait = (ms) => new Promise((r) => setTimeout(r, ms)); let bad = 0;
const check = (n, ok, info) => { if (!ok) bad++; console.log((ok ? "ok   " : "BAD  ") + n + (info === undefined ? "" : "  " + JSON.stringify(info))); };
const until = async (f, s) => { for (let i = 0; i < s * 5; i++) { const v = await f().catch(() => null); if (v) return v; await wait(200); } return null; };
const br = await chromium.launch({ headless: true, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist"] });
const open = async (o = {}, init, prep) => { const ctx = await br.newContext({ viewport: { width: 1200, height: 800 }, ...o }); if (init) await ctx.addInitScript(init); const urls = []; ctx.on("request", (r) => urls.push(r.url().split("/").pop().split("?")[0])); if (prep) await prep(ctx); const p = await ctx.newPage(); await p.goto(BASE, { waitUntil: "commit" }); return { ctx, p, urls }; };
const ready = (p) => p.evaluate(() => document.getElementById("stage-card").dataset.phase === "ready" && !document.getElementById("start-btn").disabled); const panel = (p) => p.evaluate(() => { const e = document.getElementById("oom-overlay"); return e ? e.innerText : null; });
const reloadBtn = (p) => p.evaluate(() => !!document.querySelector("#oom-overlay button"));
let t = await open({}, () => { try { localStorage.setItem("autolaunch", "1"); } catch {} }, (c) => c.route("**/manifest.json*", (r) => r.fulfill({ status: 503, body: "x" })));
let m = await until(() => panel(t.p), 20); check("#1 manifest fails: message + Reload, no auto-launch chip", !!m && await reloadBtn(t.p) && await t.p.evaluate(() => { const c = document.getElementById("al-chip"); return !c || c.hidden; }), m); await t.ctx.close();
t = await open({}, null, (c) => c.route("**/assets.tar.zst*", (r) => r.fulfill({ status: 500, body: "x" }))); m = await until(() => panel(t.p), 30); check("#1 a download fails 4×: message + Reload", !!m && await reloadBtn(t.p), m); await t.ctx.close();
t = await open({}, null, (c) => c.route("**/sw.js", (r) => r.abort())); m = await until(() => panel(t.p), 25); check("#2 no service worker: said at once, nothing downloaded", !!m && !t.urls.some((u) => /\.zst$/.test(u)), m); await t.ctx.close();
t = await open({}, () => { Object.defineProperty(Navigator.prototype, "gpu", { get: () => undefined }); }); m = await until(() => t.p.evaluate(() => { const e = document.getElementById("gpu-warning"); return !e.hidden && e.innerText; }), 25); await wait(4000);
check("#8 no WebGPU: Mac Safari is named, nothing downloaded", /Mac/.test(m || "") && !t.urls.some((u) => /\.zst$/.test(u)) && !(await ready(t.p)), m); await t.ctx.close();
for (const d of ["iPhone 15 Pro", "Pixel 7"]) { t = await open(devices[d], () => { Object.defineProperty(Navigator.prototype, "maxTouchPoints", { get: () => 5 }); }); await until(async () => t.urls.some((u) => /^blender.*\.wasm\.zst$/.test(u)), 30);
  const w = t.urls.filter((u) => /^(blender.*\.wasm\.zst|font-cjk)/.test(u)); check("#7 " + d + " gets the lean build and a note", w.length > 0 && w.every((u) => u === "blender.wasm.zst") && /iPad/.test(await t.p.evaluate(() => document.getElementById("al-note").innerText)), [...new Set(w)]); await t.ctx.close(); }
/* #4: 1 MB, then silence (own server STALL answers the first request like that) */
t = await open({}, null, async (c) => { let n = 0; await c.route("**/assets.tar.zst*", (r) => { if (r.request().method() === "HEAD") return r.continue(); return n++ ? r.continue() : r.continue({ url: STALL }); }); }); const t0 = Date.now();
check("#4 a stalled download is started again", !!(await until(() => ready(t.p), 90)), Math.round((Date.now() - t0) / 1000) + " s");
/* #6 network lost before Launch */
await wait(5000); await t.ctx.setOffline(true); await t.p.locator("#start-btn").click({ timeout: 3000 }).catch(() => {}); const w6 = await until(() => t.p.evaluate(() => (window.__BGUI__ || {}).window), 60); check("#6 offline before Launch: starts anyway", !!w6, await panel(t.p)); await t.ctx.close();
/* #3 wifi login page instead of a file, later the real network */
{ let portal = true; t = await open({}, null, (c) => c.route(/blender-pc\.wasm\.zst|wgsl-cache\.json|blender-pc\.js/, (r) => portal && r.request().serviceWorker?.() !== undefined ? r.fulfill({ status: 200, contentType: "text/html", body: "<html>login</html>" }) : r.continue()));
  await until(() => panel(t.p), 40); portal = false; const poisoned = await t.p.evaluate(async () => { const o = []; for (const k of await caches.keys()) { const c = await caches.open(k); for (const r of await c.keys()) { const x = await c.match(r); if (/\.(zst|js|json)$/.test(new URL(r.url).pathname) && /html/.test(x.headers.get("content-type") || "")) o.push(r.url.split("/").pop()); } } return o; });
  await t.p.goto(BASE); check("#3 after the login page of a wifi the next load works", !!(await until(() => ready(t.p), 60)) && poisoned.length === 0, poisoned); await t.ctx.close(); }
/* CJK font of the PC build: never-ending or a login page */
t = await open({}, null, (c) => c.route("**/font-cjk.woff2*", (r) => r.continue({ url: STALL }))); check("the CJK font stalls: the start goes on", !!(await until(() => ready(t.p), 40))); await t.ctx.close();
t = await open({}, null, (c) => c.route("**/font-cjk.woff2*", (r) => r.fulfill({ status: 200, contentType: "text/html", body: "<html>login</html>" }))); await until(() => ready(t.p), 40);
check("a login page is not kept as the CJK font", await t.p.evaluate(async () => !(await (await caches.open("blender-bin-v1")).match("font-cjk.woff2"))) && await ready(t.p)); await t.ctx.close();
/* #9 worker that dies while decoding */
t = await open({}, () => { const W = window.Worker; let n = 0; window.Worker = class extends W { postMessage(m, x) { if (m && m.buf && n++ < 1) { setTimeout(() => this.onerror && this.onerror({ message: "killed" }), 50); return; } super.postMessage(m, x); } }; });
check("#9 the unpacking worker dies: goes on without a new download", !!(await until(() => ready(t.p), 60)) && t.urls.filter((u) => u === "assets.tar.zst").length <= 4, t.urls.filter((u) => /\.zst$/.test(u)).length); await t.ctx.close();
/* private window: no OPFS */
t = await open({}, () => { StorageManager.prototype.getDirectory = async () => { throw new DOMException("private", "UnknownError"); }; }); await until(() => ready(t.p), 60); await t.p.locator("#start-btn").click({ timeout: 3000 }).catch(() => {});
check("private window (no OPFS): Blender starts and says there is no autosave", !!(await until(() => t.p.evaluate(() => { const e = document.getElementById("autosave-bad"); return e && e.innerText; }), 60)), await t.p.evaluate(() => document.getElementById("start-hang")?.innerText || document.getElementById("autosave-bad")?.innerText)); await t.ctx.close();
/* #2 hard reload */
t = await open(); await until(() => ready(t.p), 60); const cdp = await t.ctx.newCDPSession(t.p); await cdp.send("Page.reload", { ignoreCache: true }); await wait(1500);
check("#2 hard reload recovers", !!(await until(() => t.p.evaluate(() => crossOriginIsolated && !document.getElementById("start-btn").disabled), 60)), await panel(t.p)); await t.ctx.close();
console.log(bad ? "FAIL g15_boot" : "PASS g15_boot"); await br.close(); process.exit(0);
