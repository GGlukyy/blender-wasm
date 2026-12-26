// A rendered image sequence = one ZIP (export bar + 📁 panel) and can be deleted from the memory. TEST=zip scripts/asyncpipe_win.sh
import { newTab, url, wait, until, check, finish } from "./g13_lib.mjs"; import { readFileSync, mkdirSync } from "node:fs"; import { crc32 } from "node:zlib"; mkdirSync("out", { recursive: true });
const t = await newTab(), { page } = t; page.on("pageerror", (e) => console.log("BAD  page error", String(e)));
await t.go(url("autosave=900&restore=no")); await wait(3000); await page.keyboard.press("Escape"); await wait(500);
const read = (f) => { const b = readFileSync(f), n = b.length, end = b.lastIndexOf(Buffer.from([0x50, 0x4b, 5, 6])), out = {}; let p = b.readUInt32LE(end + 16); /* own reader: central directory → local header → data */
  for (let i = 0; i < b.readUInt16LE(end + 10); i++) { const crc = b.readUInt32LE(p + 16), size = b.readUInt32LE(p + 24), l = b.readUInt16LE(p + 28), off = b.readUInt32LE(p + 42), name = b.toString("utf8", p + 46, p + 46 + l), at = off + 30 + b.readUInt16LE(off + 26), d = b.subarray(at, at + size);
    out[name] = { size, ok: b.readUInt32LE(off) === 0x04034b50 && b.toString("utf8", off + 30, off + 30 + l) === name && crc32(d) === crc && b.readUInt32LE(off + 14) === crc, png: d.toString("latin1", 1, 4) === "PNG" }; p += 46 + l; } return { n, end: end === n - 22 && p === end, files: out }; };
const get = async (click, f) => { const [d] = await Promise.all([page.waitForEvent("download", { timeout: 30000 }), click()]); await d.saveAs(f); return [d.suggestedFilename(), read(f)]; };
await t.py(`s = bpy.context.scene; s.render.engine = 'BLENDER_WORKBENCH'; s.render.resolution_x, s.render.resolution_y = 160, 90; s.frame_start, s.frame_end = 1, 12; s.render.filepath = '/tmp/websave/seq/čáp_'
w = bpy.context.window_manager.windows[0]; a = w.screen.areas[0]
with bpy.context.temp_override(window=w, area=a, region=a.regions[0]): bpy.ops.render.render(animation=True)`, 60);
const sizes = await t.py("r = {f: os.path.getsize('/tmp/websave/seq/' + f) for f in os.listdir('/tmp/websave/seq')}"), all = page.locator("#export-bar .export-all");
check("the bar offers all frames", await until(async () => /All 12 files/.test(await all.textContent({ timeout: 500 }).catch(() => "")), 20), await page.locator("#export-bar").textContent().catch(() => null));
const same = (z) => Object.keys(z.files).length === 12 && z.end && Object.entries(z.files).every(([n, f]) => f.ok && f.png && sizes[n.normalize()] === f.size);
const [n1, z1] = await get(() => all.click(), "out/zip1.zip"); check("one ZIP with the 12 frames, sizes and checksums right", same(z1) && /^čáp\.zip$/.test(n1.normalize()), [n1, z1.n, Object.keys(z1.files).slice(0, 2)]);
await wait(500); check("they count as downloaded", await page.evaluate(() => /✓/.test(document.querySelector("#export-bar .export-all").textContent)));
await page.evaluate(() => window.__openFileManager()); const row = page.locator(".file-row", { hasText: "12 files" }); check("📁 shows one row for the sequence", (await row.count()) === 1, await page.locator(".file-row").allTextContents());
await page.screenshot({ path: "out/zip_panel.png" });
const [, z2] = await get(() => row.getByText("⬇ ZIP").click(), "out/zip2.zip"); check("ZIP from the panel", same(z2), z2.n);
await row.getByText("🗑").click(); await wait(800); check("delete frees them", JSON.stringify(await t.py("r = os.listdir('/tmp/websave/seq')")) === "[]" && (await row.count()) === 0);
await finish("zip");
