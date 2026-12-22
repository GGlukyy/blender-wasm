// 23. 12.: the web shell in a REAL WebKit engine (Playwright WebKit, no WebGPU on Windows, so Blender itself cannot run): first visit with
// the service worker, launcher up to "Ready" with a fake adapter, storage calls the way WasmFS makes them, offline start, touch / Pencil layer.
import { rmSync } from "node:fs";
import { webkit } from "playwright-core";
const BASE = process.env.BASE, wait = (ms) => new Promise((r) => setTimeout(r, ms)); let bad = 0;
const check = (n, ok, info) => { if (!ok) bad++; console.log((ok ? "ok   " : "BAD  ") + n + (info === undefined ? "" : "  " + JSON.stringify(info))); };
const until = async (f, s) => { for (let i = 0; i < s * 5; i++) { const v = await f().catch(() => null); if (v) return v; await wait(200); } return null; };
const GPU = () => { Object.defineProperty(Navigator.prototype, "gpu", { configurable: true, get: () => ({ requestAdapter: async () => ({ features: new Set(), limits: {}, info: { vendor: "apple", architecture: "fake" } }) }) }); Object.defineProperty(Navigator.prototype, "maxTouchPoints", { get: () => 5 }); };
const br = await webkit.launch(); const errs = [];
const open = async (ctx) => { const p = await ctx.newPage(); p.on("pageerror", (e) => errs.push(String(e).slice(0, 200))); p.on("console", (m) => { if (m.type() === "error" || process.env.LOG) (m.type() === "error" ? errs : []).push(m.text().slice(0, 200)); if (process.env.LOG) console.log("  ", m.text().slice(0, 160)); }); return p; };
let ctx = await br.newContext({ viewport: { width: 1180, height: 820 } }), p = await open(ctx); await p.goto(BASE);
let m = await until(() => p.evaluate(() => { const e = document.getElementById("gpu-warning"); return !e.hidden && e.innerText; }), 40); check("no WebGPU: isolated by the service worker, clear message", !!m && await p.evaluate(() => crossOriginIsolated), m); await ctx.close();
/* persistent profile: a throw-away one is like a private window, there WebKit has no OPFS */
rmSync("wk_profile", { recursive: true, force: true }); ctx = await webkit.launchPersistentContext("wk_profile", { viewport: { width: 1180, height: 820 } }); await ctx.addInitScript(GPU); p = await open(ctx); let t0 = Date.now(); await p.goto(BASE);
const ready = () => p.evaluate(() => document.getElementById("stage-card").dataset.phase === "ready" && !document.getElementById("start-btn").disabled);
check("iPad profile gets to Ready to launch", !!(await until(ready, 90)), [Math.round((Date.now() - t0) / 1000) + " s", await p.evaluate(() => [document.getElementById("sp-edition").innerText, document.getElementById("oom-overlay")?.innerText])]);
/* the storage calls of the WasmFS OPFS backend: sync access handle in a worker, then move() over an existing file */
const fsr = await p.evaluate(async () => { const src = `onmessage = async () => { const o = []; try { const d = await (await navigator.storage.getDirectory()).getDirectoryHandle("wkt", { create: true });
  const put = async (n, s) => { const h = await (await d.getFileHandle(n, { create: true })).createSyncAccessHandle(); h.truncate(0); h.write(new TextEncoder().encode(s), { at: 0 }); h.flush(); h.close(); };
  const get = async (n) => { try { return await (await (await d.getFileHandle(n)).getFile()).text(); } catch (e) { return e.name; } };
  await put("a.blend", "old"); for (const s of ["one", "two"]) { await put("a.blend@", s); try { await (await d.getFileHandle("a.blend@")).move(d, "a.blend"); } catch (e) { o.push("move " + e); } o.push(await get("a.blend"), await get("a.blend@")); }
  const f = await (await d.getFileHandle("a.blend")).getFile(); o.push(Math.abs(Date.now() - f.lastModified) < 60000); } catch (e) { o.push("ERR " + e); } postMessage(o); }`;
  const w = new Worker(URL.createObjectURL(new Blob([src], { type: "text/javascript" }))); return await new Promise((r) => { w.onmessage = (e) => r(e.data); w.postMessage(1); }); });
if (/NotSupported/.test(fsr.join())) console.log("     (WebKit on Windows has no sync access handles, saving is not testable here)"); else check("save = write x.blend@, move over x.blend", fsr.join() === "one,NotFoundError,two,NotFoundError,true", fsr);
/* touch layer (no Blender: every place counts as a 3D View) */
const seq = (body) => p.evaluate(async (b) => { const c = document.getElementById("canvas"); if (!window.__M) { window.__M = []; for (const n of ["mousedown", "mouseup", "mousemove"]) c.addEventListener(n, (e) => window.__M.push([n.slice(5), e.button, Math.round(e.clientX), e.screenX, e.screenY, e.shiftKey, e.ctrlKey]), true); c.setPointerCapture = () => {}; c.releasePointerCapture = () => {}; }
  window.__M.length = 0; const P = (type, id, kind, x, o = {}) => c.dispatchEvent(new PointerEvent("pointer" + type, { pointerId: id, pointerType: kind, clientX: x, clientY: 300, pressure: type === "up" ? 0 : 0.5, bubbles: true, cancelable: true, ...o })), Z = (ms) => new Promise((r) => setTimeout(r, ms));
  await new Function("P", "Z", "return (async () => {" + b + "})()")(P, Z); await Z(250); return window.__M; }, body);
let r = await seq(`P("down",1,"pen",300,{pressure:0.1,tiltX:45}); for (let i=1;i<4;i++) P("move",1,"pen",300+i*10,{pressure:i*0.25,tiltX:45}); P("up",1,"pen",330);`);
const pr = r.filter((e) => e[0] === "move" && e[2] > 300).map((e) => Math.round((-1000000 - e[3]) / 40.95) / 100); check("Pencil pressure and tilt are in every event", pr.join() === "0.25,0.5,0.75" && r.every((e) => e[4] % 512 === 256 + 128), [pr, r[0]]);
r = await seq(`P("down",1,"touch",300); await Z(10); P("up",1,"touch",300); await Z(35); P("down",2,"pen",400); await Z(30); P("move",2,"pen",430); await Z(60); P("up",2,"pen",430);`); check("tap, then a stroke at once", r.filter((e) => e[0] !== "move").map((e) => e[0] + e[2]).join() === "down300,up300,down400,up430", r.filter((e) => e[0] !== "move").map((e) => e[0] + e[2]));
r = await seq(`P("down",1,"touch",300); await Z(40); P("cancel",1,"touch",300);`); check("cancelled palm", !r.some((e) => e[0] === "down"));
/* second start from the cache without a network */
await wait(6000); await ctx.setOffline(true); await p.reload().catch(() => {}); check("offline: the launcher loads from the cache", !!(await until(ready, 60)), await p.evaluate(() => document.getElementById("oom-overlay")?.innerText).catch((e) => String(e).slice(0, 80)));
errs.length = 0; await p.locator("#start-btn").click().catch(() => {}); await wait(9000); const real = errs.filter((e) => !/WebGPU|adapter|gpu|requestDevice/i.test(e)); check("Launch: blender.js loads and starts (it ends at the fake GPU)", await p.evaluate(() => !!window.Module && !!window.Module.arguments), real.slice(0, 4));
await ctx.close(); console.log(bad ? "FAIL wk_shell" : "PASS wk_shell"); await br.close(); process.exit(0);
