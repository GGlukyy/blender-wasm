// A1: a ~200 MB .blend: File ▸ Open (picker) → edit → Ctrl+S → the file handed back (PC: written to the picked file, iPad: download) opens on desktop.
import { readFileSync, writeFileSync, copyFileSync } from "node:fs";
import { newTab, url, wait, until, check, finish, BASE } from "./g13_lib.mjs";
const isSim = /webkit_sim=1/.test(process.env.SIM_Q + "" + process.env.Q);
const t = await newTab(() => { window.__GOT = null; }), { page } = t;
await t.go(url("autosave=30&restore=no")); await wait(2500); await t.input(); await page.keyboard.press("Escape");
await page.evaluate(async () => { const b = await (await fetch("http://localhost:4181/")).blob(); const f = new File([b], "big.blend"); let parts = [];
  window.showOpenFilePicker = async () => [{ name: "big.blend", kind: "file", getFile: async () => f, queryPermission: async () => "granted", requestPermission: async () => "granted", createWritable: async () => ({ write: async (x) => { parts.push(x); }, close: async () => { window.__GOT = new Blob(parts); parts = []; }, abort: async () => {} }) }];
  const ck = HTMLInputElement.prototype.click; HTMLInputElement.prototype.click = function () { if (this.type !== "file") return ck.call(this); const dt = new DataTransfer(); dt.items.add(f); this.files = dt.files; this.dispatchEvent(new Event("change")); }; });
let t0 = Date.now(); await page.evaluate(() => { window.__blenderFileOpenHook(); }); await wait(1000); if (await page.locator("#dz-files").isVisible().catch(() => false)) await page.locator("#dz-files").click();
const n = await until(async () => { const r = await t.py("r = len(bpy.data.objects['BIG'].data.vertices) if 'BIG' in bpy.data.objects else 0", 30); return r > 1000 ? r : 0; }, 120); check("opens", n === 811801, [n, Math.round((Date.now() - t0) / 1000) + " s"]);
await t.edit("G13_BIG"); await t.input(); const dl = isSim ? page.waitForEvent("download", { timeout: 180000 }).catch(() => null) : null; t0 = Date.now(); await page.keyboard.press("Control+s");
let size = 0;
if (isSim) { const d = await dl; if (d) { await d.saveAs("out/big_out.blend"); size = 1; } }
else { size = await until(() => page.evaluate(() => window.__GOT && window.__GOT.size), 180); if (size) { const d2 = page.waitForEvent("download"); await page.evaluate(() => { const a = document.createElement("a"); a.href = URL.createObjectURL(window.__GOT); a.download = "o.blend"; a.click(); }); await (await d2).saveAs("out/big_out.blend"); } }
check("Ctrl+S gives the file back", !!size, [size, Math.round((Date.now() - t0) / 1000) + " s"]);
await wait(20000); t0 = Date.now(); check("autosave of the big file", !!(await until(() => t.saw(/^AUTOSAVE (after save )?\d{6}/), 90)), t.lines.filter((l) => /^AUTOSAVE/.test(l)).slice(-3));
check("heap MB", true, await page.evaluate(() => window.__HEAP_MB__)); check("still alive", (await t.py("r = len(bpy.data.objects)")) > 0);
await finish("a1_big_web");
